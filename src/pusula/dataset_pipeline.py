"""Sentetik EO/IR Veri Seti Üretim ve Dışa Aktarım Hattı (Pipeline).

Çoklu hava/ortam koşullarında (`clear`, `foggy_night`, `sandstorm`, `thermal_clutter`)
sentetik EO/IR muharebe sahneleri üretir, eğitim/doğrulama (train/val) ayrımı yapar ve
COCO uyumlu `annotations.json` ile sıkıştırılmış `.npz` tensör arşivi olarak dışa aktarır.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Dict, List, Sequence, Tuple
import numpy as np
from scipy.ndimage import gaussian_filter

from pusula.tactical_dss import SyntheticBattlefieldGenerator, SyntheticScene


@dataclass(frozen=True)
class DatasetStats:
    """Üretilen sentetik EO/IR veri setinin özet istatistikleri."""

    total_scenes: int
    train_scenes: int
    val_scenes: int
    total_annotations: int
    category_counts: Dict[str, int]
    weather_counts: Dict[str, int]


class SyntheticDatasetBuilder:
    """Çoklu hava koşullu sentetik EO/IR veri seti oluşturucu ve dışa aktarıcı."""

    SUPPORTED_WEATHERS: Tuple[str, ...] = (
        "clear",
        "foggy_night",
        "sandstorm",
        "thermal_clutter",
    )

    def __init__(
        self,
        width: int = 128,
        height: int = 128,
        seed: int = 42,
        weathers: Sequence[str] | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.seed = seed
        self.weathers: Tuple[str, ...] = (
            tuple(weathers) if weathers is not None else self.SUPPORTED_WEATHERS
        )
        if not self.weathers:
            raise ValueError("En az bir hava/ortam koşulu belirtilmelidir.")
        invalid = [w for w in self.weathers if w not in self.SUPPORTED_WEATHERS]
        if invalid:
            raise ValueError(
                f"Desteklenmeyen hava koşulları: {invalid}. "
                f"Desteklenenler: {self.SUPPORTED_WEATHERS}"
            )
        self._generator = SyntheticBattlefieldGenerator(
            width=width, height=height, seed=seed
        )
        self._rng = np.random.default_rng(seed + 1009)

    def _apply_weather_effects(self, scene: SyntheticScene) -> SyntheticScene:
        """Hava/ortam koşuluna özgü gerçekçi EO/IR bozulmalarını uygular."""
        eo = scene.eo_frame.astype(np.float32, copy=True)
        ir = scene.ir_frame.astype(np.float32, copy=True)

        if scene.weather == "sandstorm":
            # Kum fırtınasında EO kanalı belirgin biçimde puslanır ve ince toz gürültüsü artar
            haze = 0.35
            eo = eo * (1.0 - haze) + 0.52 * haze
            eo += self._rng.normal(0.0, 0.035, size=eo.shape).astype(np.float32)
            ir += self._rng.normal(0.0, 0.015, size=ir.shape).astype(np.float32)
        elif scene.weather == "thermal_clutter":
            # Termal karmaşada IR arka planında yumuşak sıcak zemin yamaları oluşur
            raw_clutter = self._rng.normal(0.0, 1.0, size=ir.shape).astype(np.float32)
            smooth_clutter = gaussian_filter(raw_clutter, sigma=9.0)
            max_abs = float(np.max(np.abs(smooth_clutter)))
            if max_abs > 1e-6:
                smooth_clutter = smooth_clutter / max_abs
            ir = ir + 0.10 * smooth_clutter
        elif scene.weather == "clear":
            # Açık havada EO kanalı daha temiz ve net kontrastlıdır
            eo = np.clip(eo * 1.05, 0.0, 1.0)

        return SyntheticScene(
            scene_id=scene.scene_id,
            eo_frame=np.clip(eo, 0.0, 1.0).astype(np.float32),
            ir_frame=np.clip(ir, 0.0, 1.0).astype(np.float32),
            annotations=scene.annotations,
            weather=scene.weather,
        )

    def generate_scenes(
        self,
        num_scenes: int = 20,
        targets_per_scene: int | Tuple[int, int] = (2, 4),
    ) -> List[SyntheticScene]:
        """Dengeli hava dağılımına sahip sentetik EO/IR sahneleri üretir."""
        if num_scenes <= 0:
            raise ValueError("num_scenes pozitif bir tam sayı olmalıdır.")

        scenes: List[SyntheticScene] = []
        for idx in range(num_scenes):
            weather = self.weathers[idx % len(self.weathers)]
            if isinstance(targets_per_scene, tuple):
                low, high = targets_per_scene
                num_targets = int(self._rng.integers(low, high + 1))
            else:
                num_targets = int(targets_per_scene)

            raw_scene = self._generator.generate_scene(
                scene_id=f"scene_{idx + 1:04d}",
                num_targets=num_targets,
                weather=weather,
            )
            scenes.append(self._apply_weather_effects(raw_scene))

        return scenes

    def build(
        self,
        output_dir: str | Path,
        num_scenes: int = 20,
        val_ratio: float = 0.2,
        targets_per_scene: int | Tuple[int, int] = (2, 4),
    ) -> DatasetStats:
        """Sentetik veri setini üretir, train/val olarak böler ve diske aktarır.

        Args:
            output_dir: `annotations.json` ve `dataset_tensors.npz` çıktılarının yazılacağı dizin.
            num_scenes: Toplam üretilecek sahne sayısı.
            val_ratio: Doğrulama (validation) kümesi oranı ([0.0, 1.0) aralığında).
            targets_per_scene: Sahne başına hedef sayısı (sabit tam sayı veya `(min, max)` aralığı).

        Returns:
            Üretilen veri setine ilişkin `DatasetStats` özeti.
        """
        if not (0.0 <= val_ratio < 1.0):
            raise ValueError("val_ratio [0.0, 1.0) aralığında olmalıdır.")

        scenes = self.generate_scenes(
            num_scenes=num_scenes,
            targets_per_scene=targets_per_scene,
        )

        # Deterministik train/val ayrımı
        if val_ratio == 0.0 or num_scenes < 2:
            val_count = 0
        else:
            val_count = max(1, min(num_scenes - 1, int(round(num_scenes * val_ratio))))
        train_count = num_scenes - val_count

        perm = self._rng.permutation(num_scenes)
        val_idx_set = set(int(i) for i in perm[:val_count])

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        categories = [
            {"id": i + 1, "name": name}
            for i, name in enumerate(SyntheticBattlefieldGenerator.CATEGORIES)
        ]
        cat_to_id = {c["name"]: c["id"] for c in categories}

        images_json: List[Dict[str, object]] = []
        annotations_json: List[Dict[str, object]] = []
        train_scene_ids: List[str] = []
        val_scene_ids: List[str] = []
        category_counts: Dict[str, int] = {
            name: 0 for name in SyntheticBattlefieldGenerator.CATEGORIES
        }
        weather_counts: Dict[str, int] = {w: 0 for w in self.weathers}

        eo_stack = np.empty((num_scenes, self.height, self.width), dtype=np.float32)
        ir_stack = np.empty((num_scenes, self.height, self.width), dtype=np.float32)
        scene_ids_arr: List[str] = []
        splits_arr: List[str] = []
        weathers_arr: List[str] = []

        ann_global_id = 1
        for i, scene in enumerate(scenes):
            split = "val" if i in val_idx_set else "train"
            if split == "val":
                val_scene_ids.append(scene.scene_id)
            else:
                train_scene_ids.append(scene.scene_id)

            weather_counts[scene.weather] = weather_counts.get(scene.weather, 0) + 1
            eo_stack[i] = scene.eo_frame
            ir_stack[i] = scene.ir_frame
            scene_ids_arr.append(scene.scene_id)
            splits_arr.append(split)
            weathers_arr.append(scene.weather)

            image_id = i + 1
            images_json.append(
                {
                    "id": image_id,
                    "scene_id": scene.scene_id,
                    "file_name": f"{scene.scene_id}.npz",
                    "tensor_index": i,
                    "split": split,
                    "weather": scene.weather,
                    "width": int(scene.eo_frame.shape[1]),
                    "height": int(scene.eo_frame.shape[0]),
                }
            )

            for ann in scene.annotations:
                x, y, w, h = ann.bbox_xywh
                category_counts[ann.category] = category_counts.get(ann.category, 0) + 1
                annotations_json.append(
                    {
                        "id": ann_global_id,
                        "image_id": image_id,
                        "scene_id": scene.scene_id,
                        "split": split,
                        "category_id": cat_to_id[ann.category],
                        "category": ann.category,
                        "bbox": [round(float(x), 2), round(float(y), 2), round(float(w), 2), round(float(h), 2)],
                        "area": round(float(w * h), 2),
                        "center": [round(float(ann.x), 2), round(float(ann.y), 2)],
                        "thermal_signature": round(float(ann.thermal_signature), 3),
                        "iscrowd": 0,
                    }
                )
                ann_global_id += 1

        coco_payload = {
            "info": {
                "description": "SAYZEK-ATP-PUSULA Sentetik Çoklu Hava EO/IR Veri Seti",
                "version": "1.0",
                "seed": self.seed,
            },
            "categories": categories,
            "splits": {
                "train": train_scene_ids,
                "val": val_scene_ids,
            },
            "images": images_json,
            "annotations": annotations_json,
        }

        annotations_path = out_path / "annotations.json"
        annotations_path.write_text(
            json.dumps(coco_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        tensors_path = out_path / "dataset_tensors.npz"
        np.savez_compressed(
            tensors_path,
            eo_frames=eo_stack,
            ir_frames=ir_stack,
            scene_ids=np.asarray(scene_ids_arr),
            splits=np.asarray(splits_arr),
            weathers=np.asarray(weathers_arr),
        )

        return DatasetStats(
            total_scenes=num_scenes,
            train_scenes=train_count,
            val_scenes=val_count,
            total_annotations=len(annotations_json),
            category_counts=category_counts,
            weather_counts=weather_counts,
        )
