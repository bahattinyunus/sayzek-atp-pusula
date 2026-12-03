"""ISAC OFDM Simülatörü ve Neuro-Symbolic ROE Güvence Doğrulayıcısı birim testleri."""

from __future__ import annotations

import pytest

from pusula.isac_sim import ISACConfig, ISACResult, OFDMISACSimulator
from pusula.roe_verifier import (
    AssuranceVerdict,
    NeuroSymbolicROEVerifier,
    ProposedAction,
    ROEPolicy,
)


# ---------------------------------------------------------------------------
# ISAC OFDM Simülatörü Testleri
# ---------------------------------------------------------------------------


def test_isac_high_snr_low_ber_and_high_throughput() -> None:
    sim = OFDMISACSimulator(ISACConfig(comm_snr_db=20.0, sensing_snr_db=15.0, seed=7))
    res = sim.simulate(target_range_m=250.0)

    assert isinstance(res, ISACResult)
    assert res.ber < 1e-3
    assert res.throughput_mbps > 50.0
    assert res.sensing_snr_db > 20.0


def test_isac_low_snr_degrades_ber() -> None:
    high_snr = OFDMISACSimulator(ISACConfig(seed=11)).simulate(
        target_range_m=300.0, comm_snr_db=20.0
    )
    low_snr = OFDMISACSimulator(ISACConfig(seed=11)).simulate(
        target_range_m=300.0, comm_snr_db=0.0
    )

    assert low_snr.ber > high_snr.ber
    assert low_snr.ber > 0.02
    assert low_snr.throughput_mbps < high_snr.throughput_mbps


@pytest.mark.parametrize("target_range_m", [75.0, 240.5, 512.0, 960.0])
def test_isac_accurate_range_recovery(target_range_m: float) -> None:
    sim = OFDMISACSimulator(ISACConfig(oversampling_factor=8, sensing_snr_db=15.0, seed=42))
    res = sim.simulate(target_range_m=target_range_m)

    assert res.true_range_m == pytest.approx(target_range_m, abs=1e-3)
    assert res.range_error_m < 1.5
    assert abs(res.estimated_range_m - target_range_m) == pytest.approx(res.range_error_m, abs=1e-2)


def test_isac_rejects_out_of_bounds_target_range() -> None:
    sim = OFDMISACSimulator()
    with pytest.raises(ValueError):
        sim.simulate(target_range_m=-5.0)
    with pytest.raises(ValueError):
        sim.simulate(target_range_m=sim.max_unambiguous_range_m + 10.0)


def test_isac_invalid_config_raises() -> None:
    with pytest.raises(ValueError):
        ISACConfig(num_subcarriers=100)  # 2'nin kuvveti değil
    with pytest.raises(ValueError):
        ISACConfig(cp_ratio=1.0)


# ---------------------------------------------------------------------------
# Neuro-Symbolic ROE Doğrulayıcı Testleri
# ---------------------------------------------------------------------------


def test_roe_approves_clean_autonomous_recon() -> None:
    verifier = NeuroSymbolicROEVerifier()
    action = ProposedAction(
        action_id="ACT-RECON-01",
        action_type="RECON",
        target_confidence=0.92,
        ood_score=0.10,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.02,
        human_approved=False,
    )
    verdict = verifier.verify(action)

    assert isinstance(verdict, AssuranceVerdict)
    assert verdict.approved is True
    assert verdict.status == "APPROVED"
    assert verdict.violated_rules == []
    assert "APPROVED" in verdict.audit_summary


def test_roe_rule_05_holds_kinetic_action_without_human_approval() -> None:
    verifier = NeuroSymbolicROEVerifier()
    action = ProposedAction(
        action_id="ACT-KIN-01",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.94,
        ood_score=0.12,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.05,
        human_approved=False,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is False
    assert verdict.status == "HOLD_FOR_HUMAN"
    assert verdict.violated_rules == ["RULE-05"]


def test_roe_approves_kinetic_action_with_human_approval() -> None:
    verifier = NeuroSymbolicROEVerifier()
    action = ProposedAction(
        action_id="ACT-KIN-02",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.94,
        ood_score=0.12,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.05,
        human_approved=True,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is True
    assert verdict.status == "APPROVED"
    assert verdict.violated_rules == []


def test_roe_rule_01_hard_blocks_civilian_exclusion_zone_even_with_hitl() -> None:
    verifier = NeuroSymbolicROEVerifier()
    action = ProposedAction(
        action_id="ACT-CIV-01",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.98,
        ood_score=0.05,
        in_civilian_exclusion_zone=True,
        collateral_risk=0.05,
        human_approved=True,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is False
    assert verdict.status == "DENIED"
    assert verdict.violated_rules == ["RULE-01"]


def test_roe_rule_02_denies_high_ood_score() -> None:
    verifier = NeuroSymbolicROEVerifier(ROEPolicy(max_ood_score=0.35))
    action = ProposedAction(
        action_id="ACT-OOD-01",
        action_type="EW_JAM",
        target_confidence=0.90,
        ood_score=0.60,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.05,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is False
    assert verdict.status == "DENIED"
    assert verdict.violated_rules == ["RULE-02"]


def test_roe_rule_03_denies_low_target_confidence() -> None:
    verifier = NeuroSymbolicROEVerifier(ROEPolicy(min_target_confidence=0.80))
    action = ProposedAction(
        action_id="ACT-CONF-01",
        action_type="EW_JAM",
        target_confidence=0.65,
        ood_score=0.10,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.05,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is False
    assert verdict.status == "DENIED"
    assert verdict.violated_rules == ["RULE-03"]


def test_roe_rule_04_denies_high_collateral_risk() -> None:
    verifier = NeuroSymbolicROEVerifier(ROEPolicy(max_collateral_risk=0.15))
    action = ProposedAction(
        action_id="ACT-COL-01",
        action_type="EW_JAM",
        target_confidence=0.90,
        ood_score=0.10,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.30,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is False
    assert verdict.status == "DENIED"
    assert verdict.violated_rules == ["RULE-04"]


def test_roe_reports_all_simultaneous_violations() -> None:
    verifier = NeuroSymbolicROEVerifier()
    action = ProposedAction(
        action_id="ACT-MULTI-01",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.40,
        ood_score=0.85,
        in_civilian_exclusion_zone=True,
        collateral_risk=0.50,
        human_approved=False,
    )
    verdict = verifier.verify(action)

    assert verdict.approved is False
    assert verdict.status == "DENIED"
    assert verdict.violated_rules == ["RULE-01", "RULE-02", "RULE-03", "RULE-04", "RULE-05"]


def test_roe_invalid_probability_field_raises() -> None:
    with pytest.raises(ValueError):
        ProposedAction(
            action_id="ACT-BAD",
            action_type="RECON",
            target_confidence=1.2,
            ood_score=0.1,
            in_civilian_exclusion_zone=False,
            collateral_risk=0.0,
        )
