"""Katmanlı Anti-İHA (Counter-UAS) Sensör Füzyonu, Tehdit Önceliklendirme ve ROE Denetimi.

Radar, RF bağlantı, akustik ve EO/IR sensörlerinden gelen olasılık kestirimlerini
Bayesçi log-odds füzyonu ile birleştirir; hedefe varış süresi (TTI) ve tehdit
aciliyet skoruna göre katmanlı etki aracı (effector) seçerek her angajman
önerisini ``NeuroSymbolicROEVerifier`` üzerinden geçirir.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Dict, List, Sequence

from pusula.roe_verifier import NeuroSymbolicROEVerifier, ProposedAction


_EPS: float = 1e-4

# Sensör güvenilirlik ağırlıkları (Bayesçi log-odds füzyonu için)
_SENSOR_WEIGHTS: Dict[str, float] = {
    "radar": 0.90,
    "rf_link": 0.75,
    "acoustic": 0.50,
    "eoir": 0.85,
}

# Katmanlı C-UAS etki aracı -> ROE eylem türü eşlemesi
_EFFECTOR_TO_ROE_ACTION: Dict[str, str] = {
    "TRACK_ONLY": "RECON",
    "RF_JAM": "EW_JAM",
    "DIRECTED_ENERGY": "EW_JAM",
    "KINETIC_INTERCEPT": "KINETIC_ENGAGE",
}


def _logit(prob: float) -> float:
    """Olasılık değerini güvenli şekilde log-odds uzayına dönüştürür."""
    p = min(max(prob, _EPS), 1.0 - _EPS)
    return math.log(p / (1.0 - p))


def _sigmoid(log_odds: float) -> float:
    """Log-odds değerini sayısal kararlılıkla [0, 1] olasılığına dönüştürür."""
    if log_odds >= 0.0:
        z = math.exp(-log_odds)
        return 1.0 / (1.0 + z)
    z = math.exp(log_odds)
    return z / (1.0 + z)


@dataclass(frozen=True)
class CUASSensorEvidence:
    """Çoklu C-UAS sensörlerinden gelen hedef tehdit olasılıkları ve OOD skoru."""

    radar_prob: float
    rf_link_prob: float
    acoustic_prob: float
    eoir_prob: float
    ood_score: float = 0.0

    def __post_init__(self) -> None:
        for field_name, value in (
            ("radar_prob", self.radar_prob),
            ("rf_link_prob", self.rf_link_prob),
            ("acoustic_prob", self.acoustic_prob),
            ("eoir_prob", self.eoir_prob),
            ("ood_score", self.ood_score),
        ):
            if not (0.0 <= value <= 1.0):
                raise ValueError(f"{field_name} [0.0, 1.0] aralığında olmalıdır.")


def fuse_cuas_sensors(evidence: CUASSensorEvidence, prior: float = 0.15) -> float:
    """Dört C-UAS sensör kanıtını Bayesçi log-odds yöntemiyle birleştirir.

    Parametreler:
        evidence: Radar, RF, akustik ve EO/IR sensör olasılıkları.
        prior: Önsel tehdit olasılığı, (0, 1) aralığında.

    Döndürür:
        [0.0, 1.0] aralığında kalibre edilmiş sonsal tehdit olasılığı.
    """
    if not (0.0 < prior < 1.0):
        raise ValueError("prior (0.0, 1.0) açık aralığında olmalıdır.")

    log_odds = _logit(prior)
    log_odds += _SENSOR_WEIGHTS["radar"] * _logit(evidence.radar_prob)
    log_odds += _SENSOR_WEIGHTS["rf_link"] * _logit(evidence.rf_link_prob)
    log_odds += _SENSOR_WEIGHTS["acoustic"] * _logit(evidence.acoustic_prob)
    log_odds += _SENSOR_WEIGHTS["eoir"] * _logit(evidence.eoir_prob)

    return _sigmoid(log_odds)


@dataclass(frozen=True)
class AirThreatTrack:
    """Hava savunma sensör ağında izlenen yaklaşan İHA / hava teması."""

    track_id: str
    range_m: float
    closing_speed_mps: float
    altitude_m: float
    evidence: CUASSensorEvidence
    in_civilian_zone: bool = False
    collateral_risk: float = 0.05
    human_approved: bool = False

    def __post_init__(self) -> None:
        if self.range_m < 0.0:
            raise ValueError("range_m negatif olamaz.")
        if self.altitude_m < 0.0:
            raise ValueError("altitude_m negatif olamaz.")
        if not (0.0 <= self.collateral_risk <= 1.0):
            raise ValueError("collateral_risk [0.0, 1.0] aralığında olmalıdır.")


@dataclass(frozen=True)
class CUASRecommendation:
    """Önceliklendirilmiş ve ROE doğrulamasından geçmiş C-UAS angajman önerisi."""

    track_id: str
    posterior_prob: float
    tti_seconds: float
    threat_score: float
    recommended_effector: str  # "RF_JAM" | "DIRECTED_ENERGY" | "KINETIC_INTERCEPT" | "TRACK_ONLY"
    roe_status: str  # "APPROVED" | "HOLD_FOR_HUMAN" | "DENIED"
    violated_rules: List[str]


class CUASDefenseCoordinator:
    """Katmanlı Anti-İHA tehdit önceliklendirme ve ROE kontrollü etki aracı koordinatörü."""

    def __init__(
        self,
        verifier: NeuroSymbolicROEVerifier | None = None,
        prior: float = 0.15,
    ) -> None:
        if not (0.0 < prior < 1.0):
            raise ValueError("prior (0.0, 1.0) açık aralığında olmalıdır.")
        self.verifier = verifier if verifier is not None else NeuroSymbolicROEVerifier()
        self.prior = prior

    @staticmethod
    def compute_tti(track: AirThreatTrack) -> float:
        """Temasın korunan bölgeye tahmini varış süresini (TTI, saniye) hesaplar."""
        if track.range_m == 0.0:
            return 0.0
        if track.closing_speed_mps <= 0.0:
            return math.inf
        return track.range_m / track.closing_speed_mps

    @staticmethod
    def compute_threat_score(
        posterior_prob: float,
        tti_seconds: float,
        track: AirThreatTrack,
    ) -> float:
        """Sonsal olasılık, TTI, menzil ve alçak irtifa profiline göre [0, 1] tehdit skoru."""
        if math.isinf(tti_seconds):
            time_urgency = 0.05
        else:
            time_urgency = 1.0 / (1.0 + tti_seconds / 30.0)

        proximity = 1.0 / (1.0 + track.range_m / 1000.0)
        low_alt_factor = 1.0 / (1.0 + track.altitude_m / 200.0)

        urgency = 0.65 * time_urgency + 0.25 * proximity + 0.10 * low_alt_factor
        return posterior_prob * urgency

    @staticmethod
    def select_effector(track: AirThreatTrack, posterior_prob: float) -> str:
        """Menzil katmanı ve tehdit olasılığına göre uygun C-UAS etki aracını seçer.

        Katmanlar:
            - Olasılık < 0.50 veya menzil > 3000 m : ``TRACK_ONLY``
            - 1200 m < menzil <= 3000 m            : ``RF_JAM`` (dış katman yumuşak önleme)
            - 500 m < menzil <= 1200 m             : ``DIRECTED_ENERGY`` (orta katman HEL/HPM)
            - menzil <= 500 m                      : ``KINETIC_INTERCEPT`` (yakın nokta savunma)
        """
        if posterior_prob < 0.50 or track.range_m > 3000.0:
            return "TRACK_ONLY"
        if track.range_m > 1200.0:
            return "RF_JAM"
        if track.range_m > 500.0:
            return "DIRECTED_ENERGY"
        return "KINETIC_INTERCEPT"

    def evaluate_track(self, track: AirThreatTrack) -> CUASRecommendation:
        """Tek bir hava temasını füzyon, önceliklendirme ve ROE doğrulamasından geçirir."""
        posterior_prob = fuse_cuas_sensors(track.evidence, prior=self.prior)
        tti_seconds = self.compute_tti(track)
        threat_score = self.compute_threat_score(posterior_prob, tti_seconds, track)
        effector = self.select_effector(track, posterior_prob)

        proposed_action = ProposedAction(
            action_id=f"CUAS-{track.track_id}",
            action_type=_EFFECTOR_TO_ROE_ACTION[effector],
            target_confidence=posterior_prob,
            ood_score=track.evidence.ood_score,
            in_civilian_exclusion_zone=track.in_civilian_zone,
            collateral_risk=track.collateral_risk,
            human_approved=track.human_approved,
        )
        verdict = self.verifier.verify(proposed_action)

        return CUASRecommendation(
            track_id=track.track_id,
            posterior_prob=posterior_prob,
            tti_seconds=tti_seconds,
            threat_score=threat_score,
            recommended_effector=effector,
            roe_status=verdict.status,
            violated_rules=list(verdict.violated_rules),
        )

    def prioritize_threats(self, tracks: Sequence[AirThreatTrack]) -> List[CUASRecommendation]:
        """Tüm hava temaslarını değerlendirir ve tehdit aciliyetine göre sıralar."""
        recommendations = [self.evaluate_track(track) for track in tracks]
        recommendations.sort(key=lambda rec: (-rec.threat_score, rec.tti_seconds, rec.track_id))
        return recommendations
