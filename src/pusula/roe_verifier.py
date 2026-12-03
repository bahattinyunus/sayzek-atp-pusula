"""Neuro-Symbolic Angajman Kuralları (ROE) ve Yapay Zekâ Güvence Doğrulayıcısı Modülü.

Derin öğrenme tabanlı algılama/karar modellerinin önerdiği taktik eylemleri
deterministik sembolik doktrin ve emniyet değişmezleri (safety invariants) ile
denetleyerek OOD sapmalarını, sivil bölge ihlallerini ve insan onayı gerektiren
yüksek etkili angajmanları kontrol altına alır.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


RULE_DESCRIPTIONS: Dict[str, str] = {
    "RULE-01": "Sivil yasak bölgesi (civilian exclusion zone) ihlali — kesin engelleme.",
    "RULE-02": "Dağılım dışı (OOD) anomali skoru güvenlik üst sınırını aşıyor.",
    "RULE-03": "Hedef sınıflandırma güven düzeyi asgari doktrin eşiğinin altında.",
    "RULE-04": "Tali hasar (collateral risk) olasılığı kabul edilebilir üst sınırı aşıyor.",
    "RULE-05": "Kinetik veya yüksek etkili eylem için İnsan-Döngüde (HITL) onayı zorunludur.",
}


@dataclass(frozen=True)
class ProposedAction:
    """Yapay zekâ karar bileşeninin doğrulamaya sunduğu taktik eylem önerisi."""

    action_id: str
    action_type: str  # "RECON" | "EW_JAM" | "KINETIC_ENGAGE"
    target_confidence: float
    ood_score: float
    in_civilian_exclusion_zone: bool
    collateral_risk: float
    human_approved: bool = False

    def __post_init__(self) -> None:
        for field_name, value in (
            ("target_confidence", self.target_confidence),
            ("ood_score", self.ood_score),
            ("collateral_risk", self.collateral_risk),
        ):
            if not (0.0 <= value <= 1.0):
                raise ValueError(f"{field_name} [0.0, 1.0] aralığında olmalıdır.")


@dataclass(frozen=True)
class AssuranceVerdict:
    """Sembolik ROE ve YZ güvence doğrulama sonucu."""

    approved: bool
    status: str  # "APPROVED" | "HOLD_FOR_HUMAN" | "DENIED"
    violated_rules: List[str]
    audit_summary: str


@dataclass(frozen=True)
class ROEPolicy:
    """Deterministik angajman kuralları ve YZ güvence eşik değerleri."""

    max_ood_score: float = 0.35
    min_target_confidence: float = 0.80
    max_collateral_risk: float = 0.15
    human_required_actions: Tuple[str, ...] = ("KINETIC_ENGAGE", "STRIKE", "LETHAL_ENGAGE")


class NeuroSymbolicROEVerifier:
    """Yapay zekâ önerilerini sembolik ROE ve emniyet kurallarıyla doğrulayan motor."""

    def __init__(self, policy: ROEPolicy | None = None) -> None:
        self.policy = policy if policy is not None else ROEPolicy()

    def verify(self, action: ProposedAction) -> AssuranceVerdict:
        """Önerilen eylemi 5 deterministik ROE / YZ güvence kuralına göre denetler.

        Kurallar:
            - RULE-01: Sivil yasak bölgesi (hard-block -> DENIED)
            - RULE-02: OOD anomali skoru üst sınırı (hard-block -> DENIED)
            - RULE-03: Asgari hedef güven eşiği (hard-block -> DENIED)
            - RULE-04: Tali hasar riski üst sınırı (hard-block -> DENIED)
            - RULE-05: Kinetik / yüksek etkili eylemlerde zorunlu HITL onayı (HOLD_FOR_HUMAN)
        """
        hard_violations: List[str] = []
        violated_rules: List[str] = []

        if action.in_civilian_exclusion_zone:
            hard_violations.append("RULE-01")
            violated_rules.append("RULE-01")

        if action.ood_score > self.policy.max_ood_score:
            hard_violations.append("RULE-02")
            violated_rules.append("RULE-02")

        if action.target_confidence < self.policy.min_target_confidence:
            hard_violations.append("RULE-03")
            violated_rules.append("RULE-03")

        if action.collateral_risk > self.policy.max_collateral_risk:
            hard_violations.append("RULE-04")
            violated_rules.append("RULE-04")

        requires_human = action.action_type.upper() in {
            act.upper() for act in self.policy.human_required_actions
        }
        if requires_human and not action.human_approved:
            violated_rules.append("RULE-05")

        if hard_violations:
            status = "DENIED"
            approved = False
            reasons = "; ".join(f"{r}: {RULE_DESCRIPTIONS[r]}" for r in violated_rules)
            audit_summary = (
                f"[{action.action_id} | {action.action_type}] REDDEDİLDİ (DENIED). "
                f"İhlal edilen kurallar -> {reasons}"
            )
        elif "RULE-05" in violated_rules:
            status = "HOLD_FOR_HUMAN"
            approved = False
            audit_summary = (
                f"[{action.action_id} | {action.action_type}] İNSAN ONAYI BEKLENİYOR (HOLD_FOR_HUMAN). "
                f"Emniyet eşikleri sağlandı ancak RULE-05: {RULE_DESCRIPTIONS['RULE-05']}"
            )
        else:
            status = "APPROVED"
            approved = True
            hitl_note = (
                "İnsan-döngüde (HITL) onayı doğrulandı."
                if requires_human
                else "Otonom icra kapsamındadır."
            )
            audit_summary = (
                f"[{action.action_id} | {action.action_type}] ONAYLANDI (APPROVED). "
                f"Tüm ROE ve YZ güvence değişmezleri sağlandı. {hitl_note}"
            )

        return AssuranceVerdict(
            approved=approved,
            status=status,
            violated_rules=violated_rules,
            audit_summary=audit_summary,
        )
