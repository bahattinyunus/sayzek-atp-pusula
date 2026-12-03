"""4. Elektro-Optik (EO/IR) İstihbarat ve Hedefleme Modülü.

Gündüz (EO) ve Termal (IR) sensör füzyonu, uzak/küçük hedef tespiti (Small Object
Detection - CFAR/yerel kontrast), Kalman + Macar algoritması tabanlı çoklu hedef
takibi (SORT benzeri) ve otonom gimbal PID yönlendirme kontrolcüsü içerir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.optimize import linear_sum_assignment


@dataclass(frozen=True)
class Detection:
    """Tespit edilen küçük hedef (ör. mini-İHA, periskop, zırhlı araç)."""

    x: float
    y: float
    score: float
    radius_px: float = 3.0


@dataclass
class TrackState:
    """Takip edilen hedefin Kalman durum bilgisi."""

    track_id: int
    x: float
    y: float
    vx: float
    vy: float
    hits: int = 1
    missed: int = 0


def fuse_eo_ir(
    eo_frame: np.ndarray,
    ir_frame: np.ndarray,
    thermal_weight: float = 0.55,
) -> np.ndarray:
    """Gündüz (EO) ve Termal (IR) görüntülerini termal belirginlik ağırlıklı olarak birleştirir.

    Args:
        eo_frame: [0, 1] aralığında normalize gri seviye EO görüntüsü (H, W).
        ir_frame: [0, 1] aralığında normalize termal IR görüntüsü (H, W).
        thermal_weight: Termal kanalın temel füzyon ağırlığı.

    Returns:
        [0, 1] aralığında birleştirilmiş füzyon görüntüsü (H, W).
    """
    eo = np.asarray(eo_frame, dtype=np.float32)
    ir = np.asarray(ir_frame, dtype=np.float32)
    if eo.shape != ir.shape:
        raise ValueError("EO ve IR görüntü boyutları eşleşmelidir.")

    # Yüksek frekanslı doku detayları EO'dan, sıcak nokta belirginliği IR'dan alınır
    ir_smooth = gaussian_filter(ir, sigma=2.5)
    thermal_saliency = np.clip((ir - ir_smooth) * 3.0 + 0.5, 0.0, 1.0)
    adaptive_w = np.clip(thermal_weight * (0.6 + 0.8 * thermal_saliency), 0.15, 0.90)

    fused = adaptive_w * ir + (1.0 - adaptive_w) * eo
    return np.clip(fused, 0.0, 1.0)


class SmallObjectDetector:
    """Uzak ve küçük hedefler için yerel arka plan bastırmalı (CFAR benzeri) tespit motoru."""

    def __init__(self, threshold_sigma: float = 4.2, nms_radius: int = 5) -> None:
        self.threshold_sigma = threshold_sigma
        self.nms_radius = nms_radius

    def detect(self, frame: np.ndarray) -> List[Detection]:
        img = np.asarray(frame, dtype=np.float32)
        bg = gaussian_filter(img, sigma=3.0)
        residual = img - bg
        std = float(np.std(residual))
        if std < 1e-6:
            return []

        z_map = (residual - float(np.mean(residual))) / std
        local_max = maximum_filter(z_map, size=2 * self.nms_radius + 1)
        peaks = (z_map == local_max) & (z_map >= self.threshold_sigma)

        ys, xs = np.where(peaks)
        detections = [
            Detection(x=float(x), y=float(y), score=float(z_map[y, x]))
            for y, x in zip(ys, xs)
        ]
        detections.sort(key=lambda d: d.score, reverse=True)
        return detections


class KalmanTargetTracker:
    """Sabit hızlı Kalman filtresi ve Hungarian eşleştirmesi ile görsel hedef takipçisi."""

    def __init__(self, max_distance_px: float = 18.0, max_missed: int = 4) -> None:
        self.max_distance_px = max_distance_px
        self.max_missed = max_missed
        self._next_id = 1
        self.tracks: Dict[int, TrackState] = {}

    def step(self, detections: List[Detection], dt: float = 1.0) -> List[TrackState]:
        # 1. Tahmin adımı
        for tr in self.tracks.values():
            tr.x += tr.vx * dt
            tr.y += tr.vy * dt
            tr.missed += 1

        track_ids = list(self.tracks.keys())
        matched_tracks = set()
        matched_dets = set()

        # 2. Hungarian veri ilişkilendirme
        if track_ids and detections:
            cost = np.zeros((len(track_ids), len(detections)), dtype=np.float64)
            for i, tid in enumerate(track_ids):
                tr = self.tracks[tid]
                for j, det in enumerate(detections):
                    cost[i, j] = np.hypot(tr.x - det.x, tr.y - det.y)

            row_idx, col_idx = linear_sum_assignment(cost)
            for r, c in zip(row_idx, col_idx):
                if cost[r, c] <= self.max_distance_px:
                    tid = track_ids[r]
                    det = detections[c]
                    tr = self.tracks[tid]
                    # Alfa-beta Kalman güncellemesi
                    alpha, beta = 0.65, 0.30
                    rx = det.x - tr.x
                    ry = det.y - tr.y
                    tr.x += alpha * rx
                    tr.y += alpha * ry
                    tr.vx += (beta / max(dt, 1e-6)) * rx
                    tr.vy += (beta / max(dt, 1e-6)) * ry
                    tr.hits += 1
                    tr.missed = 0
                    matched_tracks.add(tid)
                    matched_dets.add(c)

        # 3. Eşleşmeyen tespitler için yeni iz aç
        for j, det in enumerate(detections):
            if j not in matched_dets:
                tid = self._next_id
                self._next_id += 1
                self.tracks[tid] = TrackState(track_id=tid, x=det.x, y=det.y, vx=0.0, vy=0.0)

        # 4. Uzun süre kaybolan izleri sil
        stale_ids = [tid for tid, tr in self.tracks.items() if tr.missed > self.max_missed]
        for tid in stale_ids:
            del self.tracks[tid]

        return list(self.tracks.values())


class GimbalPIDController:
    """Hedefi kamera optik merkezinde (reticle) kilitleyen otonom Pan/Tilt PID kontrolcüsü."""

    def __init__(
        self,
        frame_width: int = 128,
        frame_height: int = 128,
        kp: float = 0.45,
        ki: float = 0.05,
        kd: float = 0.12,
        max_rate_deg_s: float = 45.0,
    ) -> None:
        self.cx = frame_width / 2.0
        self.cy = frame_height / 2.0
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.max_rate = max_rate_deg_s
        self._integral = np.zeros(2, dtype=np.float64)
        self._prev_err = np.zeros(2, dtype=np.float64)

    def compute_command(self, target_x: float, target_y: float, dt: float = 0.033) -> Tuple[float, float]:
        """Hedef piksel konumuna göre (pan_rate_deg_s, tilt_rate_deg_s) komutunu üretir."""
        err = np.array([target_x - self.cx, target_y - self.cy], dtype=np.float64)
        self._integral += err * dt
        deriv = (err - self._prev_err) / max(dt, 1e-6)
        self._prev_err = err

        cmd = self.kp * err + self.ki * self._integral + self.kd * deriv
        cmd = np.clip(cmd, -self.max_rate, self.max_rate)
        return float(cmd[0]), float(cmd[1])
