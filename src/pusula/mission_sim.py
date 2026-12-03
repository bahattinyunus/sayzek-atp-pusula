"""Birleşik Elektronik Harp ve Sürü Otonomisi Görev Simülatörü (Mission Simulator).

Çoklu İHA sürüsünün RF karıştırma (jamming) bölgeleri etrafında ve içinde görev
noktalarını (waypoint) icra etmesini simüle eder:
- Karıştırma bölgesi içinde otomatik `GPSDeniedEKF` (IMU + V-SLAM) geçişi
- Düşman RF yayımına karşı `BlindSpectrumAnalyzer` + `CognitiveJammerAgent`
- Görev ortası platform kaybında `DecentralizedConsensusAllocator.handle_agent_loss`
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set
import numpy as np

from pusula.cognitive_ew import (
    BlindSpectrumAnalyzer,
    CognitiveJammerAgent,
    CountermeasureTactic,
    SignalModulation,
    SyntheticRFGenerator,
    simulate_ew_engagement_reward,
)
from pusula.swarm_autonomy import (
    DecentralizedConsensusAllocator,
    GPSDeniedEKF,
    MissionTask,
    SwarmAgent,
)


@dataclass(frozen=True)
class JammingZone:
    """RF karıştırma (jamming) ve düşman yayım bölgesi tanımı."""

    center: np.ndarray  # [x, y] metre
    radius_m: float
    emitter_type: SignalModulation

    def contains(self, position: np.ndarray) -> bool:
        """Verilen 2B konumun karıştırma bölgesi içinde olup olmadığını döndürür."""
        pos = np.asarray(position, dtype=np.float64)
        ctr = np.asarray(self.center, dtype=np.float64)
        return float(np.linalg.norm(pos - ctr)) <= self.radius_m


@dataclass(frozen=True)
class EWEvent:
    """Görev sırasında gerçekleşen elektronik harp tespit ve karşı tedbir kaydı."""

    step: int
    agent_id: str
    emitter_type: SignalModulation
    predicted_modulation: SignalModulation
    selected_tactic: CountermeasureTactic
    reward: float


@dataclass(frozen=True)
class MissionSummary:
    """Birleşik EH + Sürü görev simülasyonu özet raporu."""

    total_steps: int
    jamming_encounters: int
    consensus_reallocations: int
    max_ekf_error_m: float
    mission_success: bool
    completed_tasks: int = 0
    total_tasks: int = 0
    surviving_agents: int = 0
    ekf_activations: int = 0
    ew_events: List[EWEvent] = field(default_factory=list)
    final_assignment: Dict[str, str] = field(default_factory=dict)


class SwarmMissionSimulator:
    """Çoklu İHA sürüsünün EH tehditleri altında otonom görev icra simülatörü."""

    def __init__(
        self,
        agents: Sequence[SwarmAgent],
        tasks: Sequence[MissionTask],
        jamming_zones: Sequence[JammingZone],
        max_steps: int = 200,
        dt: float = 0.5,
        cruise_speed_mps: float = 15.0,
        waypoint_tolerance_m: float = 5.0,
        vo_update_interval: int = 2,
        max_tasks_per_agent: int = 4,
        loss_schedule: Optional[Dict[int, str]] = None,
        seed: int = 42,
    ) -> None:
        self._initial_agents = [
            SwarmAgent(
                agent_id=ag.agent_id,
                position=np.asarray(ag.position, dtype=np.float64).copy(),
                battery_pct=ag.battery_pct,
                alive=ag.alive,
                assigned_tasks=list(ag.assigned_tasks),
            )
            for ag in agents
        ]
        self.tasks: List[MissionTask] = list(tasks)
        self.jamming_zones: List[JammingZone] = list(jamming_zones)
        self.max_steps = max_steps
        self.dt = dt
        self.cruise_speed_mps = cruise_speed_mps
        self.waypoint_tolerance_m = waypoint_tolerance_m
        self.vo_update_interval = max(1, vo_update_interval)
        self.max_tasks_per_agent = max_tasks_per_agent
        self.loss_schedule: Dict[int, str] = dict(loss_schedule) if loss_schedule else {}
        self.seed = seed

        # Son çalıştırmanın iç bileşenleri (inceleme ve test için erişilebilir)
        self.agents: List[SwarmAgent] = []
        self.allocator = DecentralizedConsensusAllocator(max_tasks_per_agent=self.max_tasks_per_agent)
        self.spectrum_analyzer = BlindSpectrumAnalyzer()
        self.jammer_agent = CognitiveJammerAgent()

    def _detect_jamming_zone(self, position: np.ndarray) -> Optional[JammingZone]:
        """Konum herhangi bir karıştırma bölgesi içindeyse ilgili bölgeyi döndürür."""
        for zone in self.jamming_zones:
            if zone.contains(position):
                return zone
        return None

    def run(self, loss_schedule: Optional[Dict[int, str]] = None) -> MissionSummary:
        """Görev simülasyonunu deterministik tohumla baştan sona yürütür."""
        rng = np.random.default_rng(self.seed)
        rf_generator = SyntheticRFGenerator(seed=self.seed)
        self.spectrum_analyzer = BlindSpectrumAnalyzer()
        self.jammer_agent = CognitiveJammerAgent()
        self.allocator = DecentralizedConsensusAllocator(max_tasks_per_agent=self.max_tasks_per_agent)

        active_loss_schedule = dict(self.loss_schedule)
        if loss_schedule is not None:
            active_loss_schedule = dict(loss_schedule)

        # Başlangıç ajan kopyaları
        self.agents = [
            SwarmAgent(
                agent_id=ag.agent_id,
                position=np.asarray(ag.position, dtype=np.float64).copy(),
                battery_pct=ag.battery_pct,
                alive=ag.alive,
                assigned_tasks=[],
            )
            for ag in self._initial_agents
        ]
        task_map: Dict[str, MissionTask] = {t.task_id: t for t in self.tasks}
        completed_task_ids: Set[str] = set()
        task_executors: Dict[str, str] = {}

        # Başlangıç konsensüs görev tahsisi
        assignment = self.allocator.allocate(self.agents, self.tasks)
        task_executors.update(assignment)

        true_positions: Dict[str, np.ndarray] = {
            ag.agent_id: ag.position.copy() for ag in self.agents
        }
        true_velocities: Dict[str, np.ndarray] = {
            ag.agent_id: np.zeros(2, dtype=np.float64) for ag in self.agents
        }
        active_ekfs: Dict[str, Optional[GPSDeniedEKF]] = {
            ag.agent_id: None for ag in self.agents
        }
        ekf_step_counts: Dict[str, int] = {ag.agent_id: 0 for ag in self.agents}

        jamming_encounters = 0
        consensus_reallocations = 0
        ekf_activations = 0
        max_ekf_error_m = 0.0
        ew_events: List[EWEvent] = []
        total_steps = 0
        imu_bias = np.array([0.25, -0.20], dtype=np.float64)

        for step in range(1, self.max_steps + 1):
            total_steps = step

            # 1. Planlı platform kaybı kontrolü -> otonom konsensüs yeniden tahsisi
            if step in active_loss_schedule:
                lost_id = active_loss_schedule[step]
                target_agent = next(
                    (ag for ag in self.agents if ag.agent_id == lost_id and ag.alive),
                    None,
                )
                if target_agent is not None:
                    remaining_tasks = [
                        t for t in self.tasks if t.task_id not in completed_task_ids
                    ]
                    assignment = self.allocator.handle_agent_loss(
                        self.agents,
                        remaining_tasks,
                        lost_agent_id=lost_id,
                    )
                    task_executors.update(assignment)
                    active_ekfs[lost_id] = None
                    consensus_reallocations += 1

            alive_agents = [ag for ag in self.agents if ag.alive]
            if not alive_agents:
                break

            # 2. Her aktif İHA için hareket, karıştırma tespiti, EKF ve EH döngüsü
            for ag in alive_agents:
                aid = ag.agent_id
                pending_for_agent = [
                    tid for tid in ag.assigned_tasks if tid not in completed_task_ids
                ]
                ag.assigned_tasks = pending_for_agent

                prev_pos = true_positions[aid].copy()
                prev_vel = true_velocities[aid].copy()

                if pending_for_agent:
                    target_task = task_map[pending_for_agent[0]]
                    est_pos = (
                        active_ekfs[aid].x[:2]
                        if active_ekfs[aid] is not None
                        else prev_pos
                    )
                    diff = np.asarray(target_task.position, dtype=np.float64) - est_pos
                    dist = float(np.linalg.norm(diff))
                    if dist > 1e-6:
                        desired_speed = min(self.cruise_speed_mps, dist / self.dt)
                        desired_vel = (diff / dist) * desired_speed
                    else:
                        desired_vel = np.zeros(2, dtype=np.float64)
                else:
                    target_task = None
                    desired_vel = np.zeros(2, dtype=np.float64)

                true_acc = (desired_vel - prev_vel) / self.dt
                new_pos = prev_pos + prev_vel * self.dt + 0.5 * true_acc * (self.dt**2)
                new_vel = prev_vel + true_acc * self.dt
                true_positions[aid] = new_pos
                true_velocities[aid] = new_vel
                ag.battery_pct = max(0.0, ag.battery_pct - 0.05 * self.dt)

                # Karıştırma bölgesi kontrolü
                zone = self._detect_jamming_zone(new_pos)
                if zone is not None:
                    jamming_encounters += 1

                    # GPS kesintisi -> GPSDeniedEKF aktivasyonu ve kestirim
                    if active_ekfs[aid] is None:
                        init_state = np.array(
                            [prev_pos[0], prev_pos[1], prev_vel[0], prev_vel[1]],
                            dtype=np.float64,
                        )
                        active_ekfs[aid] = GPSDeniedEKF(initial_state=init_state)
                        ekf_step_counts[aid] = 0
                        ekf_activations += 1

                    ekf = active_ekfs[aid]
                    assert ekf is not None
                    noisy_imu = true_acc + imu_bias + rng.normal(0.0, 0.12, size=2)
                    ekf.predict_imu(noisy_imu, self.dt)
                    ekf_step_counts[aid] += 1

                    if ekf_step_counts[aid] % self.vo_update_interval == 0:
                        vo_meas = new_pos + rng.normal(0.0, 0.30, size=2)
                        ekf.update_visual_odometry(vo_meas)

                    ekf_err = float(np.linalg.norm(ekf.x[:2] - new_pos))
                    if ekf_err > max_ekf_error_m:
                        max_ekf_error_m = ekf_err
                    ag.position = ekf.x[:2].copy()

                    # Bilişsel EH: Kör spektrum analizi + RL karşı tedbir seçimi
                    iq = rf_generator.generate(zone.emitter_type, num_samples=1024, snr_db=15.0)
                    analysis = self.spectrum_analyzer.analyze(iq)
                    tactic = self.jammer_agent.select_tactic(analysis.predicted_modulation)
                    reward = simulate_ew_engagement_reward(
                        analysis.predicted_modulation, tactic, rng
                    )
                    self.jammer_agent.update(analysis.predicted_modulation, tactic, reward)
                    ew_events.append(
                        EWEvent(
                            step=step,
                            agent_id=aid,
                            emitter_type=zone.emitter_type,
                            predicted_modulation=analysis.predicted_modulation,
                            selected_tactic=tactic,
                            reward=reward,
                        )
                    )
                else:
                    # GPS geri geldi -> EKF devre dışı, doğrudan konum güncellemesi
                    active_ekfs[aid] = None
                    ekf_step_counts[aid] = 0
                    ag.position = new_pos.copy()

                # Waypoint (görev noktası) tamamlama kontrolü
                if target_task is not None:
                    dist_to_target = float(
                        np.linalg.norm(new_pos - np.asarray(target_task.position, dtype=np.float64))
                    )
                    if dist_to_target <= self.waypoint_tolerance_m:
                        completed_task_ids.add(target_task.task_id)
                        task_executors[target_task.task_id] = aid
                        ag.assigned_tasks = [
                            tid for tid in ag.assigned_tasks if tid != target_task.task_id
                        ]

            # Atanmamış bekleyen görev varsa yeniden tahsis et
            remaining_tasks = [t for t in self.tasks if t.task_id not in completed_task_ids]
            if not remaining_tasks:
                break

            currently_assigned = {
                tid for ag in self.agents if ag.alive for tid in ag.assigned_tasks
            }
            if any(t.task_id not in currently_assigned for t in remaining_tasks):
                assignment = self.allocator.allocate(self.agents, remaining_tasks)
                task_executors.update(assignment)
                consensus_reallocations += 1

        surviving_agents = sum(1 for ag in self.agents if ag.alive)
        mission_success = len(completed_task_ids) == len(self.tasks)

        return MissionSummary(
            total_steps=total_steps,
            jamming_encounters=jamming_encounters,
            consensus_reallocations=consensus_reallocations,
            max_ekf_error_m=round(max_ekf_error_m, 4),
            mission_success=mission_success,
            completed_tasks=len(completed_task_ids),
            total_tasks=len(self.tasks),
            surviving_agents=surviving_agents,
            ekf_activations=ekf_activations,
            ew_events=ew_events,
            final_assignment=task_executors,
        )
