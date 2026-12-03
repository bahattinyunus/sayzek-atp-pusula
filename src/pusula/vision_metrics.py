"""EO/IR Hedef Tespit Değerlendirme Metrikleri Modülü.

Sınırlayıcı kutu IoU (Intersection over Union) hesabı, güven skoru sıralı açgözlü
(greedy) eşleştirme, Kesinlik (Precision), Duyarlılık (Recall), F1 skoru,
AP@0.5 (PR eğrisi altı alan) ve kare başına yanlış alarm oranı (FAR) metriklerini içerir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence, Tuple, Union
import numpy as np

BoxXYWH = Tuple[float, float, float, float]
PredItem = Union[Tuple[BoxXYWH, float], Tuple[float, float, float, float, float]]


@dataclass(frozen=True)
class DetectionEvalReport:
    """Hedef tespit değerlendirme raporu."""

    precision: float
    recall: float
    f1_score: float
    ap50: float
    false_alarm_rate_per_frame: float
    true_positives: int
    false_positives: int
    false_negatives: int


def compute_iou_xywh(box_a: Sequence[float], box_b: Sequence[float]) -> float:
    """`(x, y, w, h)` biçimindeki iki sınırlayıcı kutu arasındaki IoU değerini hesaplar.

    Args:
        box_a: Birinci kutu `(x, y, w, h)`.
        box_b: İkinci kutu `(x, y, w, h)`.

    Returns:
        [0.0, 1.0] aralığında IoU değeri.
    """
    ax, ay, aw, ah = (float(box_a[0]), float(box_a[1]), float(box_a[2]), float(box_a[3]))
    bx, by, bw, bh = (float(box_b[0]), float(box_b[1]), float(box_b[2]), float(box_b[3]))

    if aw <= 0.0 or ah <= 0.0 or bw <= 0.0 or bh <= 0.0:
        return 0.0

    ax2, ay2 = ax + aw, ay + ah
    bx2, by2 = bx + bw, by + bh

    inter_x1 = max(ax, bx)
    inter_y1 = max(ay, by)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    if inter_area <= 0.0:
        return 0.0

    union_area = aw * ah + bw * bh - inter_area
    if union_area <= 0.0:
        return 0.0

    return float(inter_area / union_area)


def _unpack_prediction(pred: PredItem) -> Tuple[BoxXYWH, float]:
    """Tahmin girdisini `((x, y, w, h), score)` biçimine normalize eder."""
    if len(pred) == 2:
        box, score = pred  # type: ignore[misc]
        return (
            (float(box[0]), float(box[1]), float(box[2]), float(box[3])),
            float(score),
        )
    if len(pred) == 5:
        x, y, w, h, score = pred  # type: ignore[misc]
        return ((float(x), float(y), float(w), float(h)), float(score))
    raise ValueError(
        "Her tahmin `((x, y, w, h), score)` veya `(x, y, w, h, score)` biçiminde olmalıdır."
    )


def _compute_ap_from_pr(recalls: np.ndarray, precisions: np.ndarray) -> float:
    """Monoton kesinlik zarfı (all-point interpolation) ile PR eğrisi altı alanı hesaplar."""
    if recalls.size == 0 or precisions.size == 0:
        return 0.0

    mrec = np.concatenate(([0.0], recalls, [1.0]))
    mpre = np.concatenate(([0.0], precisions, [0.0]))

    for i in range(mpre.size - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])

    change_idx = np.where(mrec[1:] != mrec[:-1])[0]
    ap = float(np.sum((mrec[change_idx + 1] - mrec[change_idx]) * mpre[change_idx + 1]))
    return float(np.clip(ap, 0.0, 1.0))


def evaluate_detections(
    gt_boxes_per_frame: Sequence[Sequence[Sequence[float]]],
    pred_boxes_with_scores_per_frame: Sequence[Sequence[PredItem]],
    iou_threshold: float = 0.5,
) -> DetectionEvalReport:
    """Çoklu kare hedef tespitlerini güven skoru sıralı açgözlü eşleştirme ile değerlendirir.

    Args:
        gt_boxes_per_frame: Her kare için yer-gerçeği `(x, y, w, h)` kutu listeleri.
        pred_boxes_with_scores_per_frame: Her kare için `((x, y, w, h), score)` tahmin listeleri.
        iou_threshold: Doğru pozitif (TP) kabulü için minimum IoU eşiği.

    Returns:
        Precision, Recall, F1, AP@0.5 ve kare başına FAR içeren `DetectionEvalReport`.
    """
    if len(gt_boxes_per_frame) != len(pred_boxes_with_scores_per_frame):
        raise ValueError(
            "Yer-gerçeği ve tahmin kare sayıları eşleşmelidir "
            f"({len(gt_boxes_per_frame)} != {len(pred_boxes_with_scores_per_frame)})."
        )

    num_frames = len(gt_boxes_per_frame)
    total_gt = sum(len(frame_gts) for frame_gts in gt_boxes_per_frame)

    # Tüm karelerdeki tahminleri güven skoruna göre azalan sırada tek listede topla
    flat_preds: List[Tuple[int, BoxXYWH, float]] = []
    for frame_idx, frame_preds in enumerate(pred_boxes_with_scores_per_frame):
        for pred in frame_preds:
            box, score = _unpack_prediction(pred)
            flat_preds.append((frame_idx, box, score))

    flat_preds.sort(key=lambda item: item[2], reverse=True)

    matched_gt_per_frame: List[set[int]] = [set() for _ in range(num_frames)]
    tp_flags = np.zeros(len(flat_preds), dtype=np.float64)
    fp_flags = np.zeros(len(flat_preds), dtype=np.float64)

    for idx, (frame_idx, pred_box, _score) in enumerate(flat_preds):
        frame_gts = gt_boxes_per_frame[frame_idx]
        best_iou = 0.0
        best_gt_idx = -1

        for gt_idx, gt_box in enumerate(frame_gts):
            if gt_idx in matched_gt_per_frame[frame_idx]:
                continue
            iou = compute_iou_xywh(pred_box, gt_box)
            if iou > best_iou:
                best_iou = iou
                best_gt_idx = gt_idx

        if best_gt_idx >= 0 and best_iou >= iou_threshold:
            matched_gt_per_frame[frame_idx].add(best_gt_idx)
            tp_flags[idx] = 1.0
        else:
            fp_flags[idx] = 1.0

    cum_tp = np.cumsum(tp_flags)
    cum_fp = np.cumsum(fp_flags)

    true_positives = int(cum_tp[-1]) if cum_tp.size > 0 else 0
    false_positives = int(cum_fp[-1]) if cum_fp.size > 0 else 0
    false_negatives = total_gt - true_positives

    total_preds = true_positives + false_positives
    precision = float(true_positives / total_preds) if total_preds > 0 else 0.0
    recall = float(true_positives / total_gt) if total_gt > 0 else 0.0
    f1_score = (
        float(2.0 * precision * recall / (precision + recall))
        if (precision + recall) > 0.0
        else 0.0
    )

    if total_gt > 0 and cum_tp.size > 0:
        recalls = cum_tp / float(total_gt)
        precisions = cum_tp / np.maximum(cum_tp + cum_fp, 1e-12)
        ap50 = _compute_ap_from_pr(recalls, precisions)
    else:
        ap50 = 0.0

    far_per_frame = float(false_positives / num_frames) if num_frames > 0 else 0.0

    return DetectionEvalReport(
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1_score=round(f1_score, 4),
        ap50=round(ap50, 4),
        false_alarm_rate_per_frame=round(far_per_frame, 4),
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
    )
