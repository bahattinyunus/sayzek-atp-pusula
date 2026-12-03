import json
from pathlib import Path

import numpy as np
import pytest

from pusula.dataset_pipeline import DatasetStats, SyntheticDatasetBuilder
from pusula.eo_ir_targeting import SmallObjectDetector, fuse_eo_ir
from pusula.vision_metrics import (
    DetectionEvalReport,
    compute_iou_xywh,
    evaluate_detections,
)


def test_compute_iou_xywh_cases() -> None:
    # Özdeş kutular -> IoU = 1.0
    assert compute_iou_xywh((10, 20, 30, 40), (10, 20, 30, 40)) == pytest.approx(1.0)

    # Ayrık kutular -> IoU = 0.0
    assert compute_iou_xywh((0, 0, 10, 10), (20, 20, 10, 10)) == pytest.approx(0.0)

    # Yalnızca kenardan temas eden kutular -> IoU = 0.0
    assert compute_iou_xywh((0, 0, 10, 10), (10, 0, 10, 10)) == pytest.approx(0.0)

    # Kısmi örtüşme: kesişim = 5x10 = 50, birleşim = 100 + 100 - 50 = 150 -> 1/3
    assert compute_iou_xywh((0, 0, 10, 10), (5, 0, 10, 10)) == pytest.approx(1.0 / 3.0)

    # İç içe kutu: küçük 4x4=16, büyük 8x8=64 -> IoU = 0.25
    assert compute_iou_xywh((0, 0, 8, 8), (2, 2, 4, 4)) == pytest.approx(0.25)

    # Sıfır veya negatif boyutlu geçersiz kutular -> 0.0
    assert compute_iou_xywh((0, 0, 0, 10), (0, 0, 10, 10)) == 0.0
    assert compute_iou_xywh((0, 0, 10, -5), (0, 0, 10, 10)) == 0.0


def test_evaluate_detections_perfect() -> None:
    gt = [
        [(10.0, 10.0, 8.0, 8.0), (50.0, 60.0, 10.0, 10.0)],
        [(30.0, 40.0, 6.0, 6.0)],
    ]
    preds = [
        [((10.0, 10.0, 8.0, 8.0), 0.95), ((50.5, 60.0, 10.0, 10.0), 0.88)],
        [((30.0, 40.0, 6.0, 6.0), 0.92)],
    ]

    report = evaluate_detections(gt, preds, iou_threshold=0.5)
    assert isinstance(report, DetectionEvalReport)
    assert report.true_positives == 3
    assert report.false_positives == 0
    assert report.false_negatives == 0
    assert report.precision == pytest.approx(1.0)
    assert report.recall == pytest.approx(1.0)
    assert report.f1_score == pytest.approx(1.0)
    assert report.ap50 == pytest.approx(1.0)
    assert report.false_alarm_rate_per_frame == pytest.approx(0.0)


def test_evaluate_detections_noisy_and_duplicate() -> None:
    # 2 kare, toplam 3 GT kutusu:
    # Kare 0: 1 yüksek skorlu FP, 1 TP, 1 aynı GT üzerine yinelenen düşük skorlu FP
    # Kare 1: 1 TP, 1 kaçırılan hedef (FN)
    gt = [
        [(10.0, 10.0, 10.0, 10.0)],
        [(40.0, 40.0, 10.0, 10.0), (80.0, 80.0, 10.0, 10.0)],
    ]
    preds = [
        [
            ((100.0, 100.0, 10.0, 10.0), 0.99),  # FP (en yüksek skorlu yanlış alarm)
            ((10.0, 10.0, 10.0, 10.0), 0.90),    # TP
            ((10.5, 10.5, 10.0, 10.0), 0.80),    # FP (aynı GT zaten eşleşti)
        ],
        [
            ((40.0, 40.0, 10.0, 10.0), 0.85),    # TP
        ],
    ]

    report = evaluate_detections(gt, preds, iou_threshold=0.5)
    assert report.true_positives == 2
    assert report.false_positives == 2
    assert report.false_negatives == 1
    assert report.precision == pytest.approx(0.5)
    assert report.recall == pytest.approx(2.0 / 3.0, abs=1e-4)
    expected_f1 = 2.0 * 0.5 * (2.0 / 3.0) / (0.5 + 2.0 / 3.0)
    assert report.f1_score == pytest.approx(expected_f1, abs=1e-4)
    # Skor sırası: FP(0.99), TP(0.90)->P=1/2,R=1/3, TP(0.85)->P=2/3,R=2/3, FP(0.80)->P=2/4,R=2/3
    # Zarf: R in (0, 2/3] için P=2/3 => AP = (2/3)*(2/3) = 4/9
    assert report.ap50 == pytest.approx(4.0 / 9.0, abs=1e-4)
    assert report.false_alarm_rate_per_frame == pytest.approx(1.0)


def test_evaluate_detections_edge_cases() -> None:
    # Hiç tahmin yok
    empty_pred_report = evaluate_detections([[(10, 10, 8, 8)]], [[]])
    assert empty_pred_report.true_positives == 0
    assert empty_pred_report.false_negatives == 1
    assert empty_pred_report.precision == 0.0
    assert empty_pred_report.recall == 0.0
    assert empty_pred_report.ap50 == 0.0
    assert empty_pred_report.false_alarm_rate_per_frame == 0.0

    # 5 elemanlı (x, y, w, h, score) format desteği ve boş GT ile yanlış alarm
    fa_report = evaluate_detections([[], []], [[(5.0, 5.0, 6.0, 6.0, 0.7)], []])
    assert fa_report.false_positives == 1
    assert fa_report.false_alarm_rate_per_frame == pytest.approx(0.5)
    assert fa_report.ap50 == 0.0

    # Kare sayıları uyuşmazsa ValueError
    with pytest.raises(ValueError):
        evaluate_detections([[]], [[], []])


def test_synthetic_dataset_builder_export_and_eval(tmp_path: Path) -> None:
    builder = SyntheticDatasetBuilder(width=128, height=128, seed=123)
    out_dir = tmp_path / "eoir_dataset"
    stats = builder.build(
        output_dir=out_dir,
        num_scenes=12,
        val_ratio=0.25,
        targets_per_scene=(2, 3),
    )

    assert isinstance(stats, DatasetStats)
    assert stats.total_scenes == 12
    assert stats.train_scenes == 9
    assert stats.val_scenes == 3
    assert stats.train_scenes + stats.val_scenes == stats.total_scenes
    assert sum(stats.weather_counts.values()) == 12
    assert set(stats.weather_counts.keys()) == {
        "clear",
        "foggy_night",
        "sandstorm",
        "thermal_clutter",
    }
    assert all(count == 3 for count in stats.weather_counts.values())
    assert sum(stats.category_counts.values()) == stats.total_annotations
    assert 24 <= stats.total_annotations <= 36

    # COCO annotations.json doğrulaması
    ann_path = out_dir / "annotations.json"
    assert ann_path.exists()
    coco = json.loads(ann_path.read_text(encoding="utf-8"))
    assert len(coco["images"]) == 12
    assert len(coco["annotations"]) == stats.total_annotations
    assert len(coco["categories"]) == 4
    assert len(coco["splits"]["train"]) == 9
    assert len(coco["splits"]["val"]) == 3

    # Sıkıştırılmış .npz tensör arşivi doğrulaması
    npz_path = out_dir / "dataset_tensors.npz"
    assert npz_path.exists()
    with np.load(npz_path) as tensors:
        eo_frames = tensors["eo_frames"]
        ir_frames = tensors["ir_frames"]

    assert eo_frames.shape == (12, 128, 128)
    assert ir_frames.shape == (12, 128, 128)
    assert eo_frames.dtype == np.float32
    assert ir_frames.dtype == np.float32
    assert float(np.min(eo_frames)) >= 0.0
    assert float(np.max(eo_frames)) <= 1.0
    assert float(np.min(ir_frames)) >= 0.0
    assert float(np.max(ir_frames)) <= 1.0

    # Uçtan uca EO/IR füzyon + SmallObjectDetector + evaluate_detections testi
    detector = SmallObjectDetector(threshold_sigma=4.0, nms_radius=5)
    gt_by_img = {img["id"]: [] for img in coco["images"]}
    for ann in coco["annotations"]:
        gt_by_img[ann["image_id"]].append(tuple(ann["bbox"]))

    gt_frames = []
    pred_frames = []
    for img in coco["images"]:
        idx = int(img["tensor_index"])
        fused = fuse_eo_ir(eo_frames[idx], ir_frames[idx])
        dets = detector.detect(fused)
        gt_frames.append(gt_by_img[img["id"]])
        pred_frames.append([((d.x - 4.0, d.y - 4.0, 8.0, 8.0), d.score) for d in dets])

    report = evaluate_detections(gt_frames, pred_frames, iou_threshold=0.5)
    assert report.recall >= 0.6
    assert report.ap50 >= 0.5
