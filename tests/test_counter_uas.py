"""Katmanlı Anti-İHA (Counter-UAS) sensör füzyonu, önceliklendirme ve ROE testleri."""

from __future__ import annotations

import math
import pytest

from pusula.counter_uas import (
    AirThreatTrack,
    CUASDefenseCoordinator,
    CUASSensorEvidence,
    fuse_cuas_sensors,
)


def _high_threat_evidence(ood_score: float = 0.10) -> CUASSensorEvidence:
    return CUASSensorEvidence(
        radar_prob=0.90,
        rf_link_prob=0.86,
        acoustic_prob=0.82,
        eoir_prob=0.92,
        ood_score=ood_score,
    )


def test_bayesian_fusion_neutral_returns_prior() -> None:
    neutral = CUASSensorEvidence(0.5, 0.5, 0.5, 0.5, ood_score=0.05)
    assert fuse_cuas_sensors(neutral, prior=0.15) == pytest.approx(0.15, abs=1e-9)
    assert fuse_cuas_sensors(neutral, prior=0.40) == pytest.approx(0.40, abs=1e-9)


@pytest.mark.parametrize("field", ["radar_prob", "rf_link_prob", "acoustic_prob", "eoir_prob"])
def test_bayesian_fusion_strict_monotonicity_per_sensor(field: str) -> None:
    base = {
        "radar_prob": 0.55,
        "rf_link_prob": 0.55,
        "acoustic_prob": 0.55,
        "eoir_prob": 0.55,
        "ood_score": 0.10,
    }
    low_kwargs = dict(base, **{field: 0.30})
    mid_kwargs = dict(base, **{field: 0.60})
    high_kwargs = dict(base, **{field: 0.90})

    p_low = fuse_cuas_sensors(CUASSensorEvidence(**low_kwargs))
    p_mid = fuse_cuas_sensors(CUASSensorEvidence(**mid_kwargs))
    p_high = fuse_cuas_sensors(CUASSensorEvidence(**high_kwargs))

    assert 0.0 <= p_low < p_mid < p_high <= 1.0


def test_bayesian_fusion_prior_monotonicity_and_extremes() -> None:
    ev = CUASSensorEvidence(0.75, 0.70, 0.65, 0.72, ood_score=0.10)
    assert fuse_cuas_sensors(ev, prior=0.05) < fuse_cuas_sensors(ev, prior=0.25) < fuse_cuas_sensors(ev, prior=0.60)

    all_zero = CUASSensorEvidence(0.0, 0.0, 0.0, 0.0, ood_score=0.0)
    all_one = CUASSensorEvidence(1.0, 1.0, 1.0, 1.0, ood_score=0.0)
    p_zero = fuse_cuas_sensors(all_zero)
    p_one = fuse_cuas_sensors(all_one)

    assert math.isfinite(p_zero) and 0.0 <= p_zero < 0.01
    assert math.isfinite(p_one) and 0.99 < p_one <= 1.0


def test_validation_errors() -> None:
    with pytest.raises(ValueError):
        CUASSensorEvidence(1.2, 0.5, 0.5, 0.5, 0.1)
    with pytest.raises(ValueError):
        fuse_cuas_sensors(_high_threat_evidence(), prior=0.0)
    with pytest.raises(ValueError):
        fuse_cuas_sensors(_high_threat_evidence(), prior=1.0)
    with pytest.raises(ValueError):
        AirThreatTrack("BAD-1", -10.0, 20.0, 50.0, _high_threat_evidence())
    with pytest.raises(ValueError):
        AirThreatTrack("BAD-2", 500.0, 20.0, -5.0, _high_threat_evidence())
    with pytest.raises(ValueError):
        AirThreatTrack("BAD-3", 500.0, 20.0, 50.0, _high_threat_evidence(), collateral_risk=1.5)


def test_tti_computation_and_threat_ranking_order() -> None:
    coordinator = CUASDefenseCoordinator()

    fpv_close = AirThreatTrack(
        track_id="FPV-CLOSE",
        range_m=360.0,
        closing_speed_mps=45.0,
        altitude_m=30.0,
        evidence=_high_threat_evidence(),
    )
    swarm_mid = AirThreatTrack(
        track_id="SWARM-MID",
        range_m=1500.0,
        closing_speed_mps=25.0,
        altitude_m=120.0,
        evidence=_high_threat_evidence(),
    )
    receding = AirThreatTrack(
        track_id="RECEDING",
        range_m=1000.0,
        closing_speed_mps=-10.0,
        altitude_m=150.0,
        evidence=_high_threat_evidence(),
    )
    decoy_far = AirThreatTrack(
        track_id="DECOY-FAR",
        range_m=3400.0,
        closing_speed_mps=15.0,
        altitude_m=250.0,
        evidence=CUASSensorEvidence(0.60, 0.15, 0.10, 0.20, ood_score=0.50),
    )

    assert coordinator.compute_tti(fpv_close) == pytest.approx(8.0)
    assert coordinator.compute_tti(swarm_mid) == pytest.approx(60.0)
    assert math.isinf(coordinator.compute_tti(receding))

    ranked = coordinator.prioritize_threats([decoy_far, receding, swarm_mid, fpv_close])
    ranked_ids = [rec.track_id for rec in ranked]

    assert ranked_ids[0] == "FPV-CLOSE"
    assert ranked_ids.index("SWARM-MID") < ranked_ids.index("DECOY-FAR")
    assert ranked_ids[-1] == "DECOY-FAR"
    assert all(ranked[i].threat_score >= ranked[i + 1].threat_score for i in range(len(ranked) - 1))


def test_layered_effector_selection() -> None:
    coordinator = CUASDefenseCoordinator()
    ev = _high_threat_evidence()

    kinetic_track = AirThreatTrack("T-KIN", 400.0, 40.0, 40.0, ev)
    de_track = AirThreatTrack("T-DE", 900.0, 20.0, 80.0, ev)
    rf_track = AirThreatTrack("T-RF", 2000.0, 20.0, 120.0, ev)
    out_of_range_track = AirThreatTrack("T-FAR", 3500.0, 20.0, 200.0, ev)
    low_prob_track = AirThreatTrack(
        "T-LOW",
        400.0,
        20.0,
        60.0,
        CUASSensorEvidence(0.45, 0.30, 0.25, 0.35, ood_score=0.10),
    )

    assert coordinator.evaluate_track(kinetic_track).recommended_effector == "KINETIC_INTERCEPT"
    assert coordinator.evaluate_track(de_track).recommended_effector == "DIRECTED_ENERGY"
    assert coordinator.evaluate_track(rf_track).recommended_effector == "RF_JAM"
    assert coordinator.evaluate_track(out_of_range_track).recommended_effector == "TRACK_ONLY"
    assert coordinator.evaluate_track(low_prob_track).recommended_effector == "TRACK_ONLY"


def test_roe_gating_approved_hold_and_denied() -> None:
    coordinator = CUASDefenseCoordinator()

    # 1. Outer layer RF_JAM, clean evidence -> APPROVED
    rf_approved = coordinator.evaluate_track(
        AirThreatTrack(
            track_id="ROE-OK",
            range_m=1800.0,
            closing_speed_mps=20.0,
            altitude_m=100.0,
            evidence=_high_threat_evidence(ood_score=0.12),
            in_civilian_zone=False,
            collateral_risk=0.05,
            human_approved=False,
        )
    )
    assert rf_approved.recommended_effector == "RF_JAM"
    assert rf_approved.roe_status == "APPROVED"
    assert rf_approved.violated_rules == []

    # 2. Inner layer KINETIC_INTERCEPT without HITL -> HOLD_FOR_HUMAN (RULE-05)
    kinetic_hold = coordinator.evaluate_track(
        AirThreatTrack(
            track_id="ROE-HOLD",
            range_m=350.0,
            closing_speed_mps=40.0,
            altitude_m=35.0,
            evidence=_high_threat_evidence(ood_score=0.12),
            in_civilian_zone=False,
            collateral_risk=0.07,
            human_approved=False,
        )
    )
    assert kinetic_hold.recommended_effector == "KINETIC_INTERCEPT"
    assert kinetic_hold.roe_status == "HOLD_FOR_HUMAN"
    assert kinetic_hold.violated_rules == ["RULE-05"]

    # 3. Inner layer KINETIC_INTERCEPT with HITL -> APPROVED
    kinetic_approved = coordinator.evaluate_track(
        AirThreatTrack(
            track_id="ROE-HITL",
            range_m=350.0,
            closing_speed_mps=40.0,
            altitude_m=35.0,
            evidence=_high_threat_evidence(ood_score=0.12),
            in_civilian_zone=False,
            collateral_risk=0.07,
            human_approved=True,
        )
    )
    assert kinetic_approved.roe_status == "APPROVED"
    assert kinetic_approved.violated_rules == []

    # 4. Civilian exclusion zone -> DENIED (RULE-01), even with HITL
    civilian_denied = coordinator.evaluate_track(
        AirThreatTrack(
            track_id="ROE-CIV",
            range_m=800.0,
            closing_speed_mps=15.0,
            altitude_m=70.0,
            evidence=_high_threat_evidence(ood_score=0.10),
            in_civilian_zone=True,
            collateral_risk=0.05,
            human_approved=True,
        )
    )
    assert civilian_denied.roe_status == "DENIED"
    assert "RULE-01" in civilian_denied.violated_rules

    # 5. High OOD + high collateral risk -> DENIED (RULE-02, RULE-04)
    ood_collateral_denied = coordinator.evaluate_track(
        AirThreatTrack(
            track_id="ROE-OOD-COL",
            range_m=1500.0,
            closing_speed_mps=20.0,
            altitude_m=90.0,
            evidence=_high_threat_evidence(ood_score=0.62),
            in_civilian_zone=False,
            collateral_risk=0.30,
            human_approved=False,
        )
    )
    assert ood_collateral_denied.roe_status == "DENIED"
    assert "RULE-02" in ood_collateral_denied.violated_rules
    assert "RULE-04" in ood_collateral_denied.violated_rules
