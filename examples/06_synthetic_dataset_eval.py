"""Örnek 06: Çoklu Hava Sentetik EO/IR Veri Seti Üretimi ve Tespit Değerlendirme Raporu.

Bu betik:
1. `SyntheticDatasetBuilder` ile 4 farklı hava/ortam koşulunda (`clear`, `foggy_night`,
   `sandstorm`, `thermal_clutter`) sentetik EO/IR veri seti üretir ve geçici bir dizine
   COCO uyumlu `annotations.json` + sıkıştırılmış `dataset_tensors.npz` olarak dışa aktarır.
2. Dışa aktarılan veri setini geri yükleyerek `fuse_eo_ir` + `SmallObjectDetector`
   hattını tüm kareler üzerinde çalıştırır.
3. `evaluate_detections` ile genel ve hava koşulu bazlı `Precision`, `Recall`, `F1`,
   `AP@0.5` ve `FAR` (kare başına yanlış alarm) metriklerini `rich` tablolarıyla raporlar.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
from typing import Dict, List, Tuple

import numpy as np

# Paket editable olarak kurulmamışsa src/ dizinini otomatik ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pusula.dataset_pipeline import SyntheticDatasetBuilder
from pusula.eo_ir_targeting import SmallObjectDetector, fuse_eo_ir
from pusula.vision_metrics import BoxXYWH, evaluate_detections


def _detection_to_box(x: float, y: float, box_size: float = 8.0) -> BoxXYWH:
    """Tespit merkezinden `(x, y, w, h)` sınırlayıcı kutusu üretir."""
    half = box_size / 2.0
    return (x - half, y - half, box_size, box_size)


def main() -> None:
    console = Console()
    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | Çoklu Hava Sentetik EO/IR Veri Seti & Tespit Değerlendirmesi[/bold cyan]",
            expand=False,
        )
    )

    builder = SyntheticDatasetBuilder(width=128, height=128, seed=42)
    detector = SmallObjectDetector(threshold_sigma=4.0, nms_radius=5)

    with tempfile.TemporaryDirectory(prefix="pusula_synth_") as tmp_dir:
        out_dir = Path(tmp_dir)
        stats = builder.build(
            output_dir=out_dir,
            num_scenes=24,
            val_ratio=0.25,
            targets_per_scene=(2, 4),
        )

        # Veri seti özet tablosu
        ds_table = Table(title="Sentetik EO/IR Veri Seti Dışa Aktarım Özeti")
        ds_table.add_column("Özellik", style="bold")
        ds_table.add_column("Değer", justify="right", style="cyan")
        ds_table.add_row("Toplam Sahne", str(stats.total_scenes))
        ds_table.add_row("Eğitim / Doğrulama (Train / Val)", f"{stats.train_scenes} / {stats.val_scenes}")
        ds_table.add_row("Toplam Yer-Gerçeği Etiketi", str(stats.total_annotations))
        ds_table.add_row(
            "Hava Dağılımı",
            ", ".join(f"{w}={c}" for w, c in stats.weather_counts.items()),
        )
        ds_table.add_row(
            "Kategori Dağılımı",
            ", ".join(f"{k}={v}" for k, v in stats.category_counts.items()),
        )
        console.print(ds_table)

        # Dışa aktarılan COCO JSON ve NPZ tensörlerini geri yükle
        coco = json.loads((out_dir / "annotations.json").read_text(encoding="utf-8"))
        with np.load(out_dir / "dataset_tensors.npz") as tensors:
            eo_frames = tensors["eo_frames"]
            ir_frames = tensors["ir_frames"]

        gt_by_image_id: Dict[int, List[BoxXYWH]] = {img["id"]: [] for img in coco["images"]}
        for ann in coco["annotations"]:
            x, y, w, h = ann["bbox"]
            gt_by_image_id[ann["image_id"]].append((float(x), float(y), float(w), float(h)))

        gt_per_frame: List[List[BoxXYWH]] = []
        preds_per_frame: List[List[Tuple[BoxXYWH, float]]] = []
        weather_buckets: Dict[str, Tuple[List[List[BoxXYWH]], List[List[Tuple[BoxXYWH, float]]]]] = {}

        for img in coco["images"]:
            idx = int(img["tensor_index"])
            weather = str(img["weather"])
            fused = fuse_eo_ir(eo_frames[idx], ir_frames[idx])
            dets = detector.detect(fused)

            frame_gt = gt_by_image_id[img["id"]]
            frame_preds = [(_detection_to_box(d.x, d.y), d.score) for d in dets]

            gt_per_frame.append(frame_gt)
            preds_per_frame.append(frame_preds)

            if weather not in weather_buckets:
                weather_buckets[weather] = ([], [])
            weather_buckets[weather][0].append(frame_gt)
            weather_buckets[weather][1].append(frame_preds)

        overall = evaluate_detections(gt_per_frame, preds_per_frame, iou_threshold=0.5)

        # Genel değerlendirme raporu tablosu
        eval_table = Table(title="Genel EO/IR Füzyon + SmallObjectDetector Değerlendirme Raporu")
        eval_table.add_column("Metrik", style="bold")
        eval_table.add_column("Değer", justify="right", style="green")
        eval_table.add_row("Precision (Kesinlik)", f"{overall.precision:.4f}")
        eval_table.add_row("Recall (Duyarlılık)", f"{overall.recall:.4f}")
        eval_table.add_row("F1 Skoru", f"{overall.f1_score:.4f}")
        eval_table.add_row("AP@0.5", f"{overall.ap50:.4f}")
        eval_table.add_row("FAR (Yanlış Alarm / Kare)", f"{overall.false_alarm_rate_per_frame:.4f}")
        eval_table.add_row(
            "TP / FP / FN",
            f"{overall.true_positives} / {overall.false_positives} / {overall.false_negatives}",
        )
        console.print(eval_table)

        # Hava koşulu bazlı kırılım tablosu
        weather_table = Table(title="Hava Koşulu Bazlı Tespit Başarımı (IoU >= 0.5)")
        weather_table.add_column("Hava / Ortam", style="bold magenta")
        weather_table.add_column("Precision", justify="right")
        weather_table.add_column("Recall", justify="right")
        weather_table.add_column("F1", justify="right")
        weather_table.add_column("AP@0.5", justify="right", style="cyan")
        weather_table.add_column("FAR/Kare", justify="right")

        for weather, (w_gt, w_preds) in weather_buckets.items():
            rep = evaluate_detections(w_gt, w_preds, iou_threshold=0.5)
            weather_table.add_row(
                weather,
                f"{rep.precision:.4f}",
                f"{rep.recall:.4f}",
                f"{rep.f1_score:.4f}",
                f"{rep.ap50:.4f}",
                f"{rep.false_alarm_rate_per_frame:.4f}",
            )
        console.print(weather_table)


if __name__ == "__main__":
    main()
