"""5. Sentetik Veri Üretimi ve Taktik Karar Destek (Harp Oyunları) Modülü.

Kısıtlı muharebe verisi sorununu aşmak için sentetik EO/IR + etiketli veri üreteci,
kapalı ağlarda (air-gapped) çalışan çevrimdışı doktrin arama/RAG motoru ve
deterministik harp oyunu hareket tarzı (COA) değerlendiricisi içerir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import re
from typing import Dict, List, Tuple
import numpy as np


@dataclass(frozen=True)
class SyntheticTargetAnnotation:
    """Sentetik sahnedeki hedef yer-gerçeği (ground-truth) etiketi."""

    target_id: int
    category: str
    x: float
    y: float
    bbox_xywh: Tuple[float, float, float, float]
    thermal_signature: float


@dataclass
class SyntheticScene:
    """Sentetik EO/IR muharebe sahnesi paketi."""

    scene_id: str
    eo_frame: np.ndarray
    ir_frame: np.ndarray
    annotations: List[SyntheticTargetAnnotation]
    weather: str = "foggy_night"

    def to_coco_dict(self) -> Dict[str, object]:
        return {
            "scene_id": self.scene_id,
            "weather": self.weather,
            "height": int(self.eo_frame.shape[0]),
            "width": int(self.eo_frame.shape[1]),
            "annotations": [
                {
                    "id": ann.target_id,
                    "category": ann.category,
                    "center": [round(ann.x, 2), round(ann.y, 2)],
                    "bbox": [round(v, 2) for v in ann.bbox_xywh],
                    "thermal_signature": round(ann.thermal_signature, 3),
                }
                for ann in self.annotations
            ],
        }


class SyntheticBattlefieldGenerator:
    """Düşük görünürlüklü / kamuflajlı muharebe sahneleri için sentetik EO ve IR veri üreteci."""

    CATEGORIES = ("mini_uav", "armored_vehicle", "periscope", "radar_emitter")

    def __init__(self, width: int = 128, height: int = 128, seed: int = 42) -> None:
        self.width = width
        self.height = height
        self.rng = np.random.default_rng(seed)

    def generate_scene(
        self,
        scene_id: str = "scene_001",
        num_targets: int = 3,
        weather: str = "foggy_night",
    ) -> SyntheticScene:
        # Arka plan dokusu (sis/gece koşullarında EO zayıf, IR termal kontrast güçlü)
        eo = self.rng.normal(0.22 if weather == "foggy_night" else 0.45, 0.05, (self.height, self.width))
        ir = self.rng.normal(0.18, 0.035, (self.height, self.width))

        yy, xx = np.mgrid[0 : self.height, 0 : self.width]
        annotations: List[SyntheticTargetAnnotation] = []

        for idx in range(1, num_targets + 1):
            cx = float(self.rng.uniform(16, self.width - 16))
            cy = float(self.rng.uniform(16, self.height - 16))
            category = str(self.rng.choice(self.CATEGORIES))
            sigma = 1.6 if category in ("mini_uav", "periscope") else 2.6
            thermal_sig = float(self.rng.uniform(0.55, 0.85))
            eo_contrast = float(self.rng.uniform(0.12, 0.25)) if weather == "foggy_night" else 0.45

            blob = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * sigma**2))
            ir += thermal_sig * blob
            eo += eo_contrast * blob

            box_size = sigma * 4.0
            annotations.append(
                SyntheticTargetAnnotation(
                    target_id=idx,
                    category=category,
                    x=cx,
                    y=cy,
                    bbox_xywh=(cx - box_size / 2.0, cy - box_size / 2.0, box_size, box_size),
                    thermal_signature=thermal_sig,
                )
            )

        return SyntheticScene(
            scene_id=scene_id,
            eo_frame=np.clip(eo, 0.0, 1.0).astype(np.float32),
            ir_frame=np.clip(ir, 0.0, 1.0).astype(np.float32),
            annotations=annotations,
            weather=weather,
        )


@dataclass(frozen=True)
class DoctrineEntry:
    doc_id: str
    title: str
    domain: str
    content: str


DEFAULT_DOCTRINE_KB: List[DoctrineEntry] = [
    DoctrineEntry(
        doc_id="DOC-SWAPC-01",
        title="SWaP-C ve Gerçek Zamanlı Determinizm İlkesi",
        domain="Edge-AI",
        content=(
            "Muharebe sahasındaki İHA, İDA ve İKA platformlarında yapay zeka modelleri "
            "bulut bağlantısına bağımlı olmadan INT8/FP16 niceleme ve yapısal budama ile "
            "kısıtlı güç, ağırlık ve hacim bütçesinde deterministik WCET sınırları içinde çalışmalıdır."
        ),
    ),
    DoctrineEntry(
        doc_id="DOC-EW-02",
        title="Bilişsel Elektronik Harp ve Bilinmeyen Tehdit Müdahalesi",
        domain="Cognitive-EW",
        content=(
            "Geleneksel tehdit kütüphanelerinde bulunmayan unknown-unknown RF emisyonları "
            "kör spektrum analizi ile tespit edilmeli, pekiştirmeli öğrenme tabanlı ajanlar "
            "saniyeler içinde DRFM aldatma veya frekans atlamalı karıştırma taktiği üretmelidir."
        ),
    ),
    DoctrineEntry(
        doc_id="DOC-SWARM-03",
        title="Merkeziyetsiz Sürü Dayanıklılığı ve GPS-Denied Seyrüsefer",
        domain="Swarm",
        content=(
            "Sürü mimarilerinde tek hata noktası (single point of failure) bulunmamalıdır. "
            "Bir unsur kaybedildiğinde görevler konsensüs algoritmasıyla devredilmeli, "
            "GPS karıştırmasında IMU ve görsel odometri V-SLAM füzyonu ile seyrüsefer sürdürülmelidir."
        ),
    ),
    DoctrineEntry(
        doc_id="DOC-EOIR-04",
        title="Çoklu Spektral EO/IR Füzyon ve Küçük Hedef Kilitleme",
        domain="EO-IR",
        content=(
            "Gece, sis ve kamuflaj altında elektro-optik ve termal IR sensör verileri birleştirilerek "
            "mini-İHA ve periskop gibi küçük hedefler tespit edilmeli, Kalman filtresi ve PID gimbal "
            "kontrolü ile yüksek hızlı manevralarda hedef takibi korunmalıdır."
        ),
    ),
    DoctrineEntry(
        doc_id="DOC-ROE-05",
        title="İnsan-Döngüde (Human-in-the-Loop) ve Kapalı Ağ Taktik Karar Destek",
        domain="Tactical-DSS",
        content=(
            "Taktik karar destek sistemleri kapalı ağlarda (air-gapped) çalışmalı, komutanın "
            "OODA döngüsünü hızlandırırken angajman kurallarına (ROE) uygun şekilde kritik kararlarda "
            "insan onay mekanizmasını (Human-in-the-Loop) korumalıdır."
        ),
    ),
]


class AirGappedDoctrineRAG:
    """İnternet bağlantısı olmadan (air-gapped) çalışan BM25 tabanlı taktik doktrin arama motoru."""

    def __init__(self, entries: List[DoctrineEntry] | None = None) -> None:
        self.entries = entries if entries is not None else list(DEFAULT_DOCTRINE_KB)
        self._tokenized = [self._tokenize(f"{e.title} {e.domain} {e.content}") for e in self.entries]
        self._avg_dl = sum(len(doc) for doc in self._tokenized) / max(len(self._tokenized), 1)
        self._df: Dict[str, int] = {}
        for doc in self._tokenized:
            for token in set(doc):
                self._df[token] = self._df.get(token, 0) + 1

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-zA-ZçğıöşüÇĞİÖŞÜ0-9]+", text.lower())

    def query(self, question: str, top_k: int = 3) -> List[Tuple[DoctrineEntry, float]]:
        q_tokens = self._tokenize(question)
        n_docs = len(self.entries)
        k1, b = 1.5, 0.75
        scored: List[Tuple[DoctrineEntry, float]] = []

        for entry, doc_tokens in zip(self.entries, self._tokenized):
            score = 0.0
            dl = len(doc_tokens)
            tf_map: Dict[str, int] = {}
            for tok in doc_tokens:
                tf_map[tok] = tf_map.get(tok, 0) + 1

            for qt in q_tokens:
                df = self._df.get(qt, 0)
                if df == 0:
                    continue
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                tf = tf_map.get(qt, 0)
                score += idf * ((tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / max(self._avg_dl, 1.0))))

            scored.append((entry, round(score, 4)))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]


@dataclass(frozen=True)
class WargameScenario:
    friendly_uavs: int
    enemy_radars: int
    gps_jammed: bool
    visibility: str  # "clear" | "foggy_night"


@dataclass(frozen=True)
class CourseOfAction:
    name: str
    success_probability: float
    expected_attrition: float
    rationale: str


class TacticalWargameEngine:
    """Harp oyunu hareket tarzı (COA) değerlendirici ve taktik öneri motoru."""

    def evaluate_coas(self, scenario: WargameScenario) -> List[CourseOfAction]:
        gps_penalty = 0.12 if scenario.gps_jammed else 0.0
        vis_penalty = 0.10 if scenario.visibility == "foggy_night" else 0.0
        force_ratio = scenario.friendly_uavs / max(scenario.enemy_radars, 1)

        coas = [
            CourseOfAction(
                name="COA-1: Dağıtık Sürü + Bilişsel EH + EO/IR Sızma",
                success_probability=round(
                    min(0.95, 0.68 + 0.08 * force_ratio - 0.3 * gps_penalty - 0.25 * vis_penalty), 3
                ),
                expected_attrition=round(max(0.05, 0.22 - 0.03 * force_ratio + 0.2 * gps_penalty), 3),
                rationale=(
                    "V-SLAM tabanlı GPS-Denied seyrüsefer, IR destekli hedefleme ve "
                    "bilişsel EH bastırması ile yüksek hayatta kalma oranı sağlar."
                ),
            ),
            CourseOfAction(
                name="COA-2: Doğrudan Yüksek İrtifa Keşif ve Taarruz",
                success_probability=round(
                    max(0.15, 0.55 + 0.05 * force_ratio - 1.2 * gps_penalty - 1.1 * vis_penalty), 3
                ),
                expected_attrition=round(min(0.85, 0.35 + 0.9 * gps_penalty + 0.4 * vis_penalty), 3),
                rationale=(
                    "Yüksek hız sağlar ancak GPS karıştırması ve düşman radar ağına karşı "
                    "yüksek kayıp riski taşır."
                ),
            ),
            CourseOfAction(
                name="COA-3: Pasif İstihbarat (SIGINT/ELINT) ve Bekleme",
                success_probability=round(min(0.90, 0.72 - 0.2 * vis_penalty), 3),
                expected_attrition=0.06,
                rationale=(
                    "RF emisyonu yapmadan düşman radar paternlerini toplar; düşük riskli "
                    "ancak hedef imha etkisi yoktur."
                ),
            ),
        ]
        coas.sort(key=lambda c: c.success_probability - 0.5 * c.expected_attrition, reverse=True)
        return coas
