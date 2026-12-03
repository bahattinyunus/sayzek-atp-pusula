"""Hasmane Dayanıklılık (Adversarial Robustness) ve Dağılım-Dışı (OOD) Güvenlik Modülü.

EO/IR sensör karelerine yönelik yüksek kontrastlı hasmane yama (adversarial patch)
aldatma saldırılarını, hızlı uzamsal medyan tabanlı sanitizasyon savunmasını ve
sensör öznitelik vektörleri üzerinde Mahalanobis mesafesi ile dağılım-dışı (OOD)
anomali tespitini içerir.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import List, Tuple
import numpy as np
from scipy.ndimage import median_filter
from scipy.stats import chi2

from pusula.eo_ir_targeting import Detection, SmallObjectDetector


@dataclass(frozen=True)
class AdversarialImpactReport:
    """Hasmane yama saldırısı ve sanitizasyon savunmasının tespit etkisi raporu."""

    clean_detections: int
    attacked_detections: int
    defended_detections: int
    suppression_rate: float
    defense_recovery_rate: float


def apply_adversarial_patch(
    frame: np.ndarray,
    patch_xy: Tuple[int, int],
    patch_size: int = 12,
    intensity: float = 0.95,
) -> np.ndarray:
    """EO/IR karesine yüksek kontrastlı aldatıcı/bastırıcı hasmane yama enjekte eder.

    Yama, yerel arka plan kestirimini (CFAR/Gaussian) bozacak ve gerçek küçük
    hedefleri bastıracak biçimde yüksek kontrastlı dürtü (impulse) desenleri
    yerleştirir.

    Args:
        frame: [0, 1] aralığında normalize gri seviye EO/IR görüntüsü (H, W).
        patch_xy: Yamanın sol-üst piksel koordinatı (x, y).
        patch_size: Kare yama kenar uzunluğu (piksel).
        intensity: Yüksek kontrastlı parlak dürtü şiddeti ([0, 1]).

    Returns:
        Hasmane yama uygulanmış [0, 1] aralığında float32 görüntü kopyası (H, W).
    """
    img = np.asarray(frame, dtype=np.float32)
    if img.ndim != 2:
        raise ValueError("Giriş karesi 2 boyutlu (H, W) gri seviye görüntü olmalıdır.")
    if patch_size < 1:
        raise ValueError("patch_size en az 1 olmalıdır.")

    h, w = img.shape
    x0 = max(0, int(patch_xy[0]))
    y0 = max(0, int(patch_xy[1]))
    x1 = min(w, x0 + int(patch_size))
    y1 = min(h, y0 + int(patch_size))

    attacked = img.copy()
    if x0 >= x1 or y0 >= y1:
        return np.clip(attacked, 0.0, 1.0)

    hi = float(np.clip(intensity, 0.0, 1.0))
    lo = float(np.clip(1.0 - hi, 0.0, 1.0))

    patch_h = y1 - y0
    patch_w = x1 - x0
    rr, cc = np.mgrid[0:patch_h, 0:patch_w]

    # Yüksek frekanslı parlak/karanlık dürtü ızgarası: CFAR gürültü tabanını şişirir
    bright_mask = (rr % 2 == 0) & (cc % 2 == 0)
    dark_mask = (rr % 2 == 1) & (cc % 2 == 1)

    region = attacked[y0:y1, x0:x1]
    region[bright_mask] = hi
    region[dark_mask] = lo
    attacked[y0:y1, x0:x1] = region

    return np.clip(attacked, 0.0, 1.0).astype(np.float32)


def median_bilateral_sanitize(frame: np.ndarray, size: int = 3) -> np.ndarray:
    """Dürtü ve hasmane yama aldatmalarına karşı hızlı uzamsal medyan sanitizasyonu.

    Gerçek küçük hedeflerin (Gaussian termal/optik izler) yapısını korurken,
    yüksek frekanslı dürtü tabanlı hasmane yamaları bastırır.

    Args:
        frame: [0, 1] aralığında normalize gri seviye görüntü (H, W).
        size: Medyan filtre pencere boyutu (tek sayı önerilir, örn. 3).

    Returns:
        Sanitize edilmiş [0, 1] aralığında float32 görüntü (H, W).
    """
    img = np.asarray(frame, dtype=np.float32)
    if img.ndim != 2:
        raise ValueError("Giriş karesi 2 boyutlu (H, W) gri seviye görüntü olmalıdır.")
    if size < 1:
        raise ValueError("Filtre boyutu (size) en az 1 olmalıdır.")

    sanitized = median_filter(img, size=int(size))
    return np.clip(sanitized, 0.0, 1.0).astype(np.float32)


def _count_matched_detections(
    reference: List[Detection],
    candidates: List[Detection],
    match_radius_px: float,
) -> int:
    """Referans hedeflerin kaç tanesinin aday tespitlerle eşleştiğini sayar."""
    used = set()
    matched = 0
    for ref in reference:
        best_idx = -1
        best_dist = match_radius_px
        for idx, cand in enumerate(candidates):
            if idx in used:
                continue
            dist = float(math.hypot(ref.x - cand.x, ref.y - cand.y))
            if dist <= best_dist:
                best_dist = dist
                best_idx = idx
        if best_idx >= 0:
            used.add(best_idx)
            matched += 1
    return matched


def evaluate_adversarial_patch_defense(
    clean_frame: np.ndarray,
    patch_xy: Tuple[int, int],
    patch_size: int = 12,
    intensity: float = 0.95,
    sanitize_size: int = 3,
    detector: SmallObjectDetector | None = None,
    match_radius_px: float = 6.0,
) -> AdversarialImpactReport:
    """Temiz, saldırı altındaki ve savunulan kareler üzerinde tespit etkisini ölçer."""
    det = detector if detector is not None else SmallObjectDetector(threshold_sigma=3.8)
    clean_dets = det.detect(clean_frame)

    attacked_frame = apply_adversarial_patch(
        clean_frame,
        patch_xy=patch_xy,
        patch_size=patch_size,
        intensity=intensity,
    )
    attacked_dets = det.detect(attacked_frame)

    defended_frame = median_bilateral_sanitize(attacked_frame, size=sanitize_size)
    defended_dets = det.detect(defended_frame)

    n_clean = len(clean_dets)
    n_attacked = _count_matched_detections(clean_dets, attacked_dets, match_radius_px)
    n_defended = _count_matched_detections(clean_dets, defended_dets, match_radius_px)

    if n_clean == 0:
        suppression_rate = 0.0
        recovery_rate = 1.0
    else:
        suppression_rate = float(np.clip((n_clean - n_attacked) / n_clean, 0.0, 1.0))
        recovery_rate = float(np.clip(n_defended / n_clean, 0.0, 1.0))

    return AdversarialImpactReport(
        clean_detections=n_clean,
        attacked_detections=n_attacked,
        defended_detections=n_defended,
        suppression_rate=suppression_rate,
        defense_recovery_rate=recovery_rate,
    )


class MahalanobisOODDetector:
    """Sensör öznitelik vektörleri için Mahalanobis mesafesi tabanlı OOD dedektörü.

    Normal (dağılım-içi) sensör örnekleri üzerinden ortalama ve düzenlileştirilmiş
    ters kovaryans matrisini öğrenir; eğitim örnekleri ve ki-kare (chi-square)
    dağılımı ile kalibre edilen eşik üzerinden OOD skoru ([0, 1]) ve ikili karar
    üretir.
    """

    def __init__(
        self,
        reg_eps: float = 1e-4,
        threshold_percentile: float = 99.0,
    ) -> None:
        if reg_eps <= 0.0:
            raise ValueError("reg_eps pozitif olmalıdır.")
        if not (0.0 < threshold_percentile < 100.0):
            raise ValueError("threshold_percentile (0, 100) aralığında olmalıdır.")

        self.reg_eps = float(reg_eps)
        self.threshold_percentile = float(threshold_percentile)
        self.mean_: np.ndarray | None = None
        self.inv_cov_: np.ndarray | None = None
        self.threshold_: float | None = None
        self.feature_dim_: int = 0

    def fit(self, features: np.ndarray) -> MahalanobisOODDetector:
        """Dağılım-içi (N, D) sensör öznitelik matrisine modeli uydurur."""
        x_mat = np.asarray(features, dtype=np.float64)
        if x_mat.ndim != 2 or x_mat.shape[0] < 2 or x_mat.shape[1] < 1:
            raise ValueError("features en az 2 örnek içeren (N, D) boyutlu 2B dizi olmalıdır.")

        n_samples, dim = x_mat.shape
        self.feature_dim_ = dim
        self.mean_ = np.mean(x_mat, axis=0)

        centered = x_mat - self.mean_
        cov = (centered.T @ centered) / float(n_samples - 1)
        reg_cov = cov + self.reg_eps * np.eye(dim, dtype=np.float64)
        self.inv_cov_ = np.linalg.inv(reg_cov)

        # Eğitim örneklerinin Mahalanobis mesafeleri ve ki-kare kalibrasyonu
        sq_dists = np.einsum("ij,jk,ik->i", centered, self.inv_cov_, centered)
        train_dists = np.sqrt(np.clip(sq_dists, 0.0, None))

        emp_threshold = float(np.percentile(train_dists, self.threshold_percentile))
        chi2_threshold = float(math.sqrt(chi2.ppf(self.threshold_percentile / 100.0, df=dim)))
        self.threshold_ = max(emp_threshold, chi2_threshold)
        return self

    def _validate_fitted_and_vector(self, x: np.ndarray) -> np.ndarray:
        if self.mean_ is None or self.inv_cov_ is None or self.threshold_ is None:
            raise RuntimeError("MahalanobisOODDetector önce fit() ile eğitilmelidir.")
        vec = np.asarray(x, dtype=np.float64)
        if vec.ndim != 1 or vec.shape[0] != self.feature_dim_:
            raise ValueError(
                f"Öznitelik vektörü ({self.feature_dim_},) boyutunda 1B dizi olmalıdır."
            )
        return vec

    def mahalanobis_distance(self, x: np.ndarray) -> float:
        """Verilen sensör öznitelik vektörünün Mahalanobis mesafesini hesaplar."""
        vec = self._validate_fitted_and_vector(x)
        diff = vec - self.mean_  # type: ignore[operator]
        dist_sq = float(diff @ self.inv_cov_ @ diff)  # type: ignore[operator]
        return float(math.sqrt(max(dist_sq, 0.0)))

    def ood_score(self, x: np.ndarray) -> float:
        """Kalibre edilmiş [0, 1] aralığında dağılım-dışı (OOD) skoru döndürür.

        Eşik değerinde skor tam 0.5'tir; dağılım-içi örneklerde 0'a yakın,
        uzak/aldatılmış (OOD) vektörlerde 1'e yakın değer alır.
        """
        dist = self.mahalanobis_distance(x)
        assert self.threshold_ is not None
        scale = max(self.threshold_ * 0.25, 1e-6)
        z = (dist - self.threshold_) / scale
        if z >= 0.0:
            score = 1.0 / (1.0 + math.exp(-z))
        else:
            ez = math.exp(z)
            score = ez / (1.0 + ez)
        return float(np.clip(score, 0.0, 1.0))

    def is_ood(self, x: np.ndarray) -> bool:
        """Öznitelik vektörünün kalibre edilmiş OOD eşiğini aşıp aşmadığını döndürür."""
        dist = self.mahalanobis_distance(x)
        assert self.threshold_ is not None
        return bool(dist > self.threshold_)
