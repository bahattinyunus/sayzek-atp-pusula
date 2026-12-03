"""Birleşik EH + Sürü Görev Simülatörü (mission_sim) birim testleri."""

from __future__ import annotations

import numpy as np

from pusula.cognitive_ew import CountermeasureTactic, SignalModulation
from pusula.mission_sim import JammingZone, MissionSummary, SwarmMissionSimulator
from pusula.swarm_autonomy import MissionTask, SwarmAgent


def _build_default_scenario():
    agents = [
        SwarmAgent("IHA-1", np.array([0.0, 0.0]), battery_pct=95.0),
        SwarmAgent("IHA-2", np.array([0.0, 80.0]), battery_pct=90.0),
        SwarmAgent("IHA-3", np.array([20.0, 140.0]), battery_pct=88.0),
    ]
    tasks = [
        MissionTask("T1", np.array([120.0, 50.0]), priority=3.0),
        MissionTask("T2", np.array([100.0, 95.0]), priority=2.5),
        MissionTask("T3", np.array([150.0, 140.0]), priority=2.0),
    ]
    zones = [
        JammingZone(
            center=np.array([75.0, 55.0]),
            radius_m=45.0,
            emitter_type=SignalModulation.PULSE_RADAR,
        ),
        JammingZone(
            center=np.array([110.0, 125.0]),
            radius_m=35.0,
            emitter_type=SignalModulation.LFM_CHIRP,
        ),
    ]
    return agents, tasks, zones


def test_jamming_zone_contains_detection() -> None:
    zone = JammingZone(
        center=np.array([100.0, 100.0]),
        radius_m=30.0,
        emitter_type=SignalModulation.FHSS,
    )
    assert zone.contains(np.array([100.0, 100.0])) is True
    assert zone.contains(np.array([130.0, 100.0])) is True  # sınır üzerinde
    assert zone.contains(np.array([130.1, 100.0])) is False
    assert zone.contains(np.array([0.0, 0.0])) is False


def test_jamming_zone_detection_and_cognitive_ew_engagement() -> None:
    agents, tasks, zones = _build_default_scenario()
    sim = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=zones,
        max_steps=150,
        seed=42,
    )
    summary = sim.run()

    assert isinstance(summary, MissionSummary)
    assert summary.mission_success is True
    assert summary.completed_tasks == len(tasks)
    assert summary.jamming_encounters > 0
    assert len(summary.ew_events) == summary.jamming_encounters
    for ev in summary.ew_events:
        assert isinstance(ev.selected_tactic, CountermeasureTactic)
        assert 0.0 <= ev.reward <= 1.0


def test_ekf_activation_only_inside_jamming_zones() -> None:
    agents, tasks, zones = _build_default_scenario()

    # Karıştırma bölgesi yokken EKF hiç devreye girmemeli
    sim_clean = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=[],
        max_steps=150,
        seed=42,
    )
    summary_clean = sim_clean.run()
    assert summary_clean.mission_success is True
    assert summary_clean.jamming_encounters == 0
    assert summary_clean.ekf_activations == 0
    assert summary_clean.max_ekf_error_m == 0.0

    # Karıştırma bölgesi varken EKF otomatik devreye girmeli ve hata sınırlı kalmalı
    sim_jammed = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=zones,
        max_steps=150,
        seed=42,
    )
    summary_jammed = sim_jammed.run()
    assert summary_jammed.mission_success is True
    assert summary_jammed.ekf_activations > 0
    assert 0.0 < summary_jammed.max_ekf_error_m < 5.0


def test_agent_loss_triggers_consensus_reallocation_and_completes_mission() -> None:
    agents, tasks, zones = _build_default_scenario()
    sim = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=zones,
        max_steps=180,
        loss_schedule={8: "IHA-1"},
        seed=7,
    )
    summary = sim.run()

    assert summary.consensus_reallocations >= 1
    assert summary.surviving_agents == len(agents) - 1
    assert summary.mission_success is True
    assert summary.completed_tasks == len(tasks)

    lost_agent = next(ag for ag in sim.agents if ag.agent_id == "IHA-1")
    assert lost_agent.alive is False
    assert lost_agent.assigned_tasks == []
    assert "IHA-1" not in summary.final_assignment.values()


def test_deterministic_seeded_results() -> None:
    agents, tasks, zones = _build_default_scenario()
    sim1 = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=zones,
        max_steps=150,
        loss_schedule={10: "IHA-2"},
        seed=123,
    )
    sim2 = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=zones,
        max_steps=150,
        loss_schedule={10: "IHA-2"},
        seed=123,
    )

    res1 = sim1.run()
    res2 = sim2.run()

    assert res1.total_steps == res2.total_steps
    assert res1.jamming_encounters == res2.jamming_encounters
    assert res1.consensus_reallocations == res2.consensus_reallocations
    assert res1.max_ekf_error_m == res2.max_ekf_error_m
    assert res1.mission_success == res2.mission_success
    assert res1.ekf_activations == res2.ekf_activations
    assert res1.ew_events == res2.ew_events
    assert res1.final_assignment == res2.final_assignment


def test_all_agents_lost_fails_mission() -> None:
    agents = [SwarmAgent("IHA-1", np.array([0.0, 0.0]), battery_pct=90.0)]
    tasks = [MissionTask("T1", np.array([300.0, 300.0]), priority=3.0)]
    sim = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=[],
        max_steps=50,
        loss_schedule={3: "IHA-1"},
        seed=42,
    )
    summary = sim.run()

    assert summary.mission_success is False
    assert summary.surviving_agents == 0
    assert summary.consensus_reallocations == 1
    assert summary.completed_tasks == 0
