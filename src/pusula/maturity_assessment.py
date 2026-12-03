"""SAYZEK Geliştirici Olgunluk Değerlendirme Modülü (Seviye 1 -> Seviye 4).

Savunma sanayii yapay zekâ mühendislerinin 6 temel yetkinlik eksenindeki
(Uçta Bilişim/SWaP-C, C++/RTOS, Bilişsel EH, Sürü/V-SLAM, EO/IR Hedefleme,
Kapalı Ağ C2) puanlarını analiz eder; geliştiriciyi Seviye 1 (Araştırmacı) ile
Seviye 4 (Sistem Mimarı) arasında sınıflandırır ve zayıf eksenlere yönelik
doğrudan `pusula` modülleri ile somut mühendislik kilometre taşları önerir.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Dict, List, Mapping, Optional, Tuple


AXIS_KEYS: Tuple[str, ...] = (
    "edge_swap_c",
    "cpp_rtos",
    "cognitive_ew",
    "swarm_vslam",
    "eo_ir_targeting",
    "air_gapped_c2",
)

AXIS_LABELS: Dict[str, str] = {
    "edge_swap_c": "Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu",
    "cpp_rtos": "C++17 Gerçek Zamanlı Sistemler ve RTOS",
    "cognitive_ew": "Bilişsel Elektronik Harp ve RF Spektrum",
    "swarm_vslam": "Sürü Zekâsı, ROS 2 ve GPS-Denied V-SLAM",
    "eo_ir_targeting": "EO/IR Sensör Füzyonu ve Hedefleme",
    "air_gapped_c2": "Kapalı Ağ (Air-Gapped) C2 ve Sentetik Veri",
}

AXIS_MODULES: Dict[str, Tuple[str, ...]] = {
    "edge_swap_c": ("pusula.edge_ai", "pusula.benchmarks"),
    "cpp_rtos": ("cpp/edge_rt_demo.cpp", "pusula.edge_ai"),
    "cognitive_ew": ("pusula.cognitive_ew", "pusula.mission_sim"),
    "swarm_vslam": ("pusula.swarm_autonomy", "ros2/pusula_autonomy_node.py"),
    "eo_ir_targeting": ("pusula.eo_ir_targeting", "pusula.opord"),
    "air_gapped_c2": ("pusula.tactical_dss", "pusula.opord"),
}

AXIS_MILESTONES: Dict[str, str] = {
    "edge_swap_c": (
        "INT8/FP16 niceleme ve yapısal budama uygulayarak SWaP-C Pareto cephesini "
        "çıkarın; uç donanım (Jetson Orin/Xavier) için güç-gecikme bütçesini doğrulayın."
    ),
    "cpp_rtos": (
        "Dinamik bellek tahsisi içermeyen (zero-allocation) C++17 çıkarım çekirdeği "
        "geliştirin; Linux PREEMPT_RT üzerinde WCET ve deterministik jitter (<1 ms) ölçün."
    ),
    "cognitive_ew": (
        "STFT şelale spektrogramı ile kör RF modülasyon tespiti yapın ve Q-Learning/MARL "
        "tabanlı otonom frekans çevikliği (FHSS) karşı tedbir döngüsünü doğrulayın."
    ),
    "swarm_vslam": (
        "Merkeziyetsiz konsensüs görev tahsisini ve IMU+V-SLAM tabanlı GPS-Denied EKF "
        "filtresini ROS 2 / PX4 MAVLink (20 Hz Offboard) döngüsüne entegre edin."
    ),
    "eo_ir_targeting": (
        "Gece/sis koşullarında EO+IR sensör füzyonu ile küçük hedef tespiti (AP@0.5 ve "
        "FAR ölçümü), Kalman çoklu-kare iz takibi ve Gimbal PID kilitleme testlerini geçin."
    ),
    "air_gapped_c2": (
        "Çoklu-hava sentetik muharebe veri seti üretim hattı kurun; kapalı ağ BM25 RAG "
        "ve harp oyunu (COA) motoruyla 5 paragraflı Türkçe OPORD üretimini doğrulayın."
    ),
}

LEVEL_DEFINITIONS: Tuple[Tuple[float, int, str], ...] = (
    (85.0, 4, "Sistem Mimarı"),
    (65.0, 3, "Sistem Entegratörü"),
    (40.0, 2, "Gömülü Yapay Zekâ Mühendisi"),
    (0.0, 1, "Araştırmacı"),
)

LEVEL_NEXT_STEPS: Dict[int, str] = {
    1: (
        "Seviye 2'ye geçiş için Python prototiplerini ONNX/INT8 niceleme ve "
        "C++17 deterministik çıkarım hattına taşıyın."
    ),
    2: (
        "Seviye 3'e geçiş için optimize edilmiş modelleri ROS 2 DDS (Best-Effort/Reliable "
        "QoS) ve PX4/MAVLink kapalı döngü otonomi mimarisine bağlayın."
    ),
    3: (
        "Seviye 4'e geçiş için çoklu-platform merkeziyetsiz sürü konsensüsü, bilişsel "
        "elektronik koruma ve kapalı ağ C2 karar destek mimarisini uçtan uca tasarlayın."
    ),
    4: (
        "Sistem Mimarı seviyesinde çoklu-alan (multi-domain) hata toleransı, donanım "
        "döngüsünde (HIL) stres testleri ve doktrin uyumlu saha doğrulamasına liderlik edin."
    ),
}


def _validate_score(name: str, value: float) -> float:
    """Tek bir yetkinlik puanının [0, 100] aralığında sonlu bir sayı olduğunu doğrular."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"'{name}' puanı sayısal olmalıdır; alınan: {type(value).__name__}.")
    numeric = float(value)
    if not math.isfinite(numeric) or numeric < 0.0 or numeric > 100.0:
        raise ValueError(
            f"'{name}' puanı 0 ile 100 arasında sonlu bir değer olmalıdır; alınan: {value}."
        )
    return numeric


@dataclass(frozen=True)
class CompetencyProfile:
    """Savunma sanayii yapay zekâ geliştiricisinin 6 eksenli yetkinlik profili (0–100)."""

    edge_swap_c: float
    cpp_rtos: float
    cognitive_ew: float
    swarm_vslam: float
    eo_ir_targeting: float
    air_gapped_c2: float

    def __post_init__(self) -> None:
        for axis in AXIS_KEYS:
            validated = _validate_score(axis, getattr(self, axis))
            object.__setattr__(self, axis, validated)

    def as_dict(self) -> Dict[str, float]:
        """Eksen adlarını 0–100 arası puanlara eşleyen sözlüğü döndürür."""
        return {axis: getattr(self, axis) for axis in AXIS_KEYS}


@dataclass(frozen=True)
class MaturityReport:
    """Geliştirici olgunluk değerlendirme raporu."""

    overall_score: float
    level: int
    role_title: str
    strongest_axes: List[str]
    weakest_axes: List[str]
    recommended_modules: List[str]
    action_plan: List[str]

    def to_markdown(self) -> str:
        """Değerlendirme raporunu Türkçe GitHub uyumlu Markdown formatında döndürür."""
        strongest_str = ", ".join(
            f"`{axis}` ({AXIS_LABELS.get(axis, axis)})" for axis in self.strongest_axes
        )
        weakest_str = ", ".join(
            f"`{axis}` ({AXIS_LABELS.get(axis, axis)})" for axis in self.weakest_axes
        )
        modules_md = "\n".join(f"- `{mod}`" for mod in self.recommended_modules)
        plan_md = "\n".join(
            f"{idx}. {step}" for idx, step in enumerate(self.action_plan, start=1)
        )

        lines = [
            "# SAYZEK Geliştirici Olgunluk Değerlendirme Raporu",
            "",
            "| Metrik | Değer |",
            "| :--- | :--- |",
            f"| **Genel Puan** | `{self.overall_score:.2f} / 100` |",
            f"| **Olgunluk Seviyesi** | **Seviye {self.level}** |",
            f"| **Rol Ünvanı** | **{self.role_title}** |",
            "",
            "## Yetkinlik Özeti",
            "",
            f"- **En Güçlü Eksenler:** {strongest_str}",
            f"- **Öncelikli Gelişim Eksenleri:** {weakest_str}",
            "",
            "## Önerilen `pusula` Modülleri",
            "",
            modules_md,
            "",
            "## Mühendislik Eylem Planı",
            "",
            plan_md,
            "",
        ]
        return "\n".join(lines)


class MaturityAssessor:
    """6 eksenli savunma YZ yetkinlik profilini Seviye 1–4 arasında değerlendirir."""

    def __init__(
        self,
        weights: Optional[Mapping[str, float]] = None,
        top_k: int = 2,
        weak_k: int = 2,
    ) -> None:
        if top_k < 1 or top_k > len(AXIS_KEYS):
            raise ValueError(f"top_k 1 ile {len(AXIS_KEYS)} arasında olmalıdır.")
        if weak_k < 1 or weak_k > len(AXIS_KEYS):
            raise ValueError(f"weak_k 1 ile {len(AXIS_KEYS)} arasında olmalıdır.")

        if weights is None:
            self._weights: Dict[str, float] = {axis: 1.0 for axis in AXIS_KEYS}
        else:
            missing = set(AXIS_KEYS) - set(weights.keys())
            extra = set(weights.keys()) - set(AXIS_KEYS)
            if missing or extra:
                raise ValueError(
                    f"Ağırlıklar tam olarak 6 ekseni içermelidir. Eksik: {sorted(missing)}, Fazla: {sorted(extra)}"
                )
            parsed: Dict[str, float] = {}
            for axis in AXIS_KEYS:
                w = weights[axis]
                if isinstance(w, bool) or not isinstance(w, (int, float)) or not math.isfinite(float(w)) or float(w) <= 0.0:
                    raise ValueError(f"'{axis}' ağırlığı pozitif ve sonlu olmalıdır.")
                parsed[axis] = float(w)
            self._weights = parsed

        self._top_k = top_k
        self._weak_k = weak_k

    @staticmethod
    def classify_level(overall_score: float) -> Tuple[int, str]:
        """Genel puana göre (Seviye 1..4, Rol Ünvanı) ikilisini döndürür."""
        for threshold, level, role_title in LEVEL_DEFINITIONS:
            if overall_score >= threshold:
                return level, role_title
        return 1, "Araştırmacı"

    def evaluate(self, profile: CompetencyProfile) -> MaturityReport:
        """Verilen `CompetencyProfile` için eksiksiz `MaturityReport` üretir."""
        scores = profile.as_dict()
        total_weight = sum(self._weights.values())
        weighted_sum = sum(scores[axis] * self._weights[axis] for axis in AXIS_KEYS)
        overall_score = round(weighted_sum / total_weight, 2)

        level, role_title = self.classify_level(overall_score)

        # Eşit puanlarda deterministik sıralama için AXIS_KEYS sırasını koru
        axis_order = {axis: idx for idx, axis in enumerate(AXIS_KEYS)}
        sorted_desc = sorted(
            AXIS_KEYS, key=lambda ax: (-scores[ax], axis_order[ax])
        )
        sorted_asc = sorted(
            AXIS_KEYS, key=lambda ax: (scores[ax], axis_order[ax])
        )

        strongest_axes = sorted_desc[: self._top_k]
        weakest_axes = sorted_asc[: self._weak_k]

        recommended_modules: List[str] = []
        seen_modules: set[str] = set()
        action_plan: List[str] = []

        for axis in weakest_axes:
            for mod in AXIS_MODULES[axis]:
                if mod not in seen_modules:
                    seen_modules.add(mod)
                    recommended_modules.append(mod)
            action_plan.append(
                f"[{AXIS_LABELS[axis]} — {scores[axis]:.1f}/100] {AXIS_MILESTONES[axis]}"
            )

        action_plan.append(f"[Seviye {level} → Hedef] {LEVEL_NEXT_STEPS[level]}")

        return MaturityReport(
            overall_score=overall_score,
            level=level,
            role_title=role_title,
            strongest_axes=strongest_axes,
            weakest_axes=weakest_axes,
            recommended_modules=recommended_modules,
            action_plan=action_plan,
        )


def assess_profile(profile: CompetencyProfile) -> MaturityReport:
    """Varsayılan ağırlıklarla hızlı olgunluk değerlendirmesi yapan yardımcı fonksiyon."""
    return MaturityAssessor().evaluate(profile)
