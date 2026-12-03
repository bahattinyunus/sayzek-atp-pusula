"""İDA Deniz Otonomisi ve COLREGs Çatışma Önleme modülü birim testleri."""

from __future__ import annotations

import math

import pytest

from pusula.maritime_ida import (
    COLREGsAvoidanceController,
    EncounterType,
    IDASwarmPatrolSimulator,
    MaritimeMissionSummary,
    VesselState,
    classify_colregs_encounter,
    compute_cpa,
)


class TestComputeCPA:
    """CPA ve TCPA kinematik hesaplama testleri."""

    def test_head_on_exact_collision(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 10.0)
        target = VesselState("TGT-01", 1000.0, 0.0, math.pi, 10.0, is_civilian=True)

        cpa_m, tcpa_s = compute_cpa(own, target)

        assert cpa_m == pytest.approx(0.0, abs=1e-6)
        assert tcpa_s == pytest.approx(50.0, abs=1e-6)

    def test_parallel_passing_offset(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 10.0)
        target = VesselState("TGT-02", 1000.0, 200.0, math.pi, 10.0, is_civilian=True)

        cpa_m, tcpa_s = compute_cpa(own, target)

        assert cpa_m == pytest.approx(200.0, abs=1e-6)
        assert tcpa_s == pytest.approx(50.0, abs=1e-6)

    def test_perpendicular_crossing_collision(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 10.0)
        target = VesselState("TGT-03", 400.0, -400.0, math.pi / 2.0, 10.0, is_civilian=True)

        cpa_m, tcpa_s = compute_cpa(own, target)

        assert cpa_m == pytest.approx(0.0, abs=1e-6)
        assert tcpa_s == pytest.approx(40.0, abs=1e-6)

    def test_diverging_vessels_clamp_tcpa_to_zero(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, math.pi, 10.0)
        target = VesselState("TGT-04", 500.0, 0.0, 0.0, 10.0, is_civilian=True)

        cpa_m, tcpa_s = compute_cpa(own, target)

        assert tcpa_s == 0.0
        assert cpa_m == pytest.approx(500.0, abs=1e-6)

    def test_zero_relative_velocity(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 10.0)
        target = VesselState("TGT-05", 300.0, 400.0, 0.0, 10.0)

        cpa_m, tcpa_s = compute_cpa(own, target)

        assert tcpa_s == 0.0
        assert cpa_m == pytest.approx(500.0, abs=1e-6)


class TestCOLREGsClassification:
    """COLREGs Kuralları 13, 14 ve 15 karşılaşma sınıflandırma testleri."""

    def test_head_on_rule_14(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)
        target = VesselState("SIVIL-14", 600.0, 10.0, math.pi, 10.0, is_civilian=True)

        assert classify_colregs_encounter(own, target, safe_cpa_m=120.0) == EncounterType.HEAD_ON

    def test_starboard_crossing_rule_15(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)
        target = VesselState("SIVIL-15", 480.0, -400.0, math.pi / 2.0, 10.0, is_civilian=True)

        assert (
            classify_colregs_encounter(own, target, safe_cpa_m=120.0)
            == EncounterType.CROSSING_GIVE_WAY
        )

    def test_port_crossing_stand_on_is_safe(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)
        # İskele (+y) tarafından güneye inen gemi -> yol hakkı İDA'da
        target = VesselState("SIVIL-PORT", 480.0, 400.0, -math.pi / 2.0, 10.0, is_civilian=True)

        assert classify_colregs_encounter(own, target, safe_cpa_m=120.0) == EncounterType.SAFE

    def test_overtaking_rule_13(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)
        target = VesselState("BALIKCI-13", 300.0, 0.0, 0.0, 5.0, is_civilian=True)

        assert classify_colregs_encounter(own, target, safe_cpa_m=120.0) == EncounterType.OVERTAKING

    def test_safe_when_cpa_exceeds_threshold(self) -> None:
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)
        target = VesselState("FERIBOT", 600.0, -250.0, math.pi, 10.0, is_civilian=True)

        assert classify_colregs_encounter(own, target, safe_cpa_m=120.0) == EncounterType.SAFE


class TestCOLREGsAvoidanceController:
    """Sancak yönlü sakınma manevra denetleyicisi testleri."""

    def test_no_maneuver_when_safe(self) -> None:
        controller = COLREGsAvoidanceController(safe_cpa_m=120.0)
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)
        target = VesselState("SAFE-01", 600.0, -300.0, math.pi, 10.0, is_civilian=True)

        delta_rad, speed_mps = controller.compute_maneuver(own, target)

        assert delta_rad == 0.0
        assert speed_mps == pytest.approx(12.0)

    @pytest.mark.parametrize(
        "target",
        [
            # Head-On (Kural 14)
            VesselState("SIVIL-14", 600.0, 0.0, math.pi, 10.0, is_civilian=True),
            # Starboard Crossing (Kural 15)
            VesselState("SIVIL-15", 480.0, -400.0, math.pi / 2.0, 10.0, is_civilian=True),
            # Overtaking (Kural 13)
            VesselState("BALIKCI-13", 350.0, 0.0, 0.0, 5.0, is_civilian=True),
        ],
    )
    def test_starboard_maneuver_restores_safe_cpa(self, target: VesselState) -> None:
        safe_cpa = 120.0
        controller = COLREGsAvoidanceController(safe_cpa_m=safe_cpa)
        own = VesselState("IDA-01", 0.0, 0.0, 0.0, 12.0)

        delta_rad, target_speed = controller.compute_maneuver(own, target)

        # ENU çerçevesinde sancak dönüşü negatif pruva değişikliğidir
        assert delta_rad < 0.0
        assert 0.0 < target_speed <= own.speed_mps

        maneuvered_own = VesselState(
            vessel_id=own.vessel_id,
            x_m=own.x_m,
            y_m=own.y_m,
            heading_rad=own.heading_rad + delta_rad,
            speed_mps=target_speed,
        )
        new_cpa_m, _ = compute_cpa(maneuvered_own, target)
        assert new_cpa_m >= safe_cpa


class TestIDASwarmPatrolSimulator:
    """Dalga sürüklenmeli İDA deniz devriye benzetimi testleri."""

    def test_default_crossing_patrol_is_collision_free_and_reaches_goal(self) -> None:
        sim = IDASwarmPatrolSimulator(
            safe_cpa_m=120.0,
            collision_radius_m=50.0,
            sea_state=3,
            seed=42,
        )
        summary = sim.run()

        assert isinstance(summary, MaritimeMissionSummary)
        assert summary.reached_goal is True
        assert summary.collision_free is True
        assert summary.colregs_maneuvers > 0
        assert summary.min_cpa_m >= 120.0
        assert summary.steps > 0

    def test_patrol_under_high_sea_state_remains_safe(self) -> None:
        sim = IDASwarmPatrolSimulator(
            safe_cpa_m=120.0,
            collision_radius_m=50.0,
            sea_state=5,
            seed=7,
        )
        summary = sim.run()

        assert summary.reached_goal is True
        assert summary.collision_free is True
        assert summary.min_cpa_m >= 100.0
        assert summary.colregs_maneuvers > 0

    def test_invalid_inputs_raise_value_error(self) -> None:
        with pytest.raises(ValueError):
            IDASwarmPatrolSimulator(safe_cpa_m=-10.0)

        sim = IDASwarmPatrolSimulator()
        with pytest.raises(ValueError):
            sim.run(waypoints=[])
