"""8. GPS-Denied ve RF-Sessiz Arazi Bağıl Seyrüsefer (Terrain-Relative Navigation — TRN) Modülü.

Uydu konumlama (GNSS/GPS) karıştırması ve radyo sessizliği (EMCON / RF-silent) altında
İHA'nın aşağı bakan (nadir) elektro-optik/yükseklik sensörüyle aldığı yerel arazi
yama (patch) görüntüsünü, dahili Sayısal Yükseklik Modeli (DEM) referans haritası
üzerinde Normalize Çapraz Korelasyon (NCC) ile eşleştirerek sürüklenmesiz konum kestirir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates


@dataclass(frozen=True)
class TRNLocalizationResult:
    """Arazi Bağıl Seyrüsefer (TRN) tek adım konumlandırma sonucu."""

    est_x: float
    est_y: float
    true_x: float
    true_y: float
    error_m: float
    ncc_confidence: float


def generate_synthetic_dem(size: int = 128, seed: int = 42) -> np.ndarray:
    """Çok oktavlı pürüzsüz sentetik Sayısal Yükseklik Modeli (DEM) haritası üretir.

    Args:
        size: Kare DEM haritasının kenar uzunluğu (piksel).
        seed: Deterministik tekrarlanabilirlik için rastgelelik tohumu.

    Returns:
        `(size, size)` boyutunda, metre cinsinden yükseklik değerleri içeren `float64` dizi.
    """
    if size < 16:
        raise ValueError("DEM harita boyutu en az 16 piksel olmalıdır.")

    rng = np.random.default_rng(seed)
    terrain = np.zeros((size, size), dtype=np.float64)

    # Çok oktavlı fraktal/Gauss pürüzsüzleştirilmiş kabartı katmanları
    octaves: List[Tuple[float, float]] = [
        (14.0, 1.00),
        (7.0, 0.55),
        (3.5, 0.30),
        (1.8, 0.16),
        (0.9, 0.08),
    ]
    for sigma, weight in octaves:
        raw = rng.standard_normal((size, size))
        layer = gaussian_filter(raw, sigma=sigma, mode="reflect")
        std = float(np.std(layer))
        if std > 1e-9:
            layer = (layer - float(np.mean(layer))) / std
        terrain += weight * layer

    # Belirgin vadi/sırt topografyası ekleyerek yerel yamaların benzersizliğini artır
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    ridge = 0.35 * np.sin(2.0 * np.pi * xx / (size * 0.45)) * np.cos(
        2.0 * np.pi * yy / (size * 0.60)
    )
    terrain += ridge

    t_min = float(np.min(terrain))
    t_max = float(np.max(terrain))
    norm = (terrain - t_min) / max(t_max - t_min, 1e-9)
    # 150 m – 850 m arası gerçekçi topoğrafik yükseklik aralığı
    return 150.0 + norm * 700.0


class TerrainRelativeNavigator:
    """Nadir sensör yamasını referans DEM üzerinde NCC ile eşleştiren GPS-Denied TRN motoru."""

    def __init__(
        self,
        reference_dem: np.ndarray,
        meters_per_pixel: float = 1.0,
        patch_size: int = 21,
        search_radius_px: int = 18,
    ) -> None:
        dem = np.asarray(reference_dem, dtype=np.float64)
        if dem.ndim != 2:
            raise ValueError("reference_dem 2 boyutlu bir matris olmalıdır.")
        if patch_size < 5 or patch_size % 2 == 0:
            raise ValueError("patch_size en az 5 ve tek sayı olmalıdır.")
        if meters_per_pixel <= 0.0:
            raise ValueError("meters_per_pixel pozitif olmalıdır.")
        if search_radius_px < 1:
            raise ValueError("search_radius_px en az 1 olmalıdır.")

        self.reference_dem = dem
        self.height, self.width = dem.shape
        self.meters_per_pixel = float(meters_per_pixel)
        self.patch_size = int(patch_size)
        self.half_patch = self.patch_size // 2
        self.search_radius_px = int(search_radius_px)

    def extract_sensor_patch(
        self,
        true_x: float,
        true_y: float,
        noise_std_m: float = 2.0,
        bias_m: float = 0.0,
        scale_factor: float = 1.0,
        rng: Optional[np.random.Generator] = None,
    ) -> np.ndarray:
        """İHA'nın gerçek konumu etrafında gürültülü nadir yükseklik/optik sensör yaması çıkarır."""
        offsets = np.arange(-self.half_patch, self.half_patch + 1, dtype=np.float64)
        grid_y, grid_x = np.meshgrid(true_y + offsets, true_x + offsets, indexing="ij")
        patch = map_coordinates(
            self.reference_dem,
            [grid_y, grid_x],
            order=1,
            mode="nearest",
        )
        patch = patch * float(scale_factor) + float(bias_m)
        if noise_std_m > 0.0:
            gen = np.random.default_rng() if rng is None else rng
            patch = patch + gen.normal(0.0, noise_std_m, size=patch.shape)
        return patch

    @staticmethod
    def _subpixel_offset(v_minus: float, v_center: float, v_plus: float) -> float:
        denom = 2.0 * (v_minus - 2.0 * v_center + v_plus)
        if abs(denom) < 1e-12:
            return 0.0
        delta = (v_minus - v_plus) / denom
        return float(np.clip(delta, -0.5, 0.5))

    def localize_patch(
        self,
        sensor_patch: np.ndarray,
        prior_x: float,
        prior_y: float,
        true_x: float,
        true_y: float,
    ) -> TRNLocalizationResult:
        """Verilen sensör yamasını sınırlı arama penceresinde NCC ile DEM üzerinde konumlandırır."""
        patch = np.asarray(sensor_patch, dtype=np.float64)
        if patch.shape != (self.patch_size, self.patch_size):
            raise ValueError(
                f"sensor_patch boyutu ({self.patch_size}, {self.patch_size}) olmalıdır."
            )

        p_zero = patch - float(np.mean(patch))
        p_norm = float(np.linalg.norm(p_zero))
        if p_norm < 1e-12:
            err = float(np.hypot(prior_x - true_x, prior_y - true_y) * self.meters_per_pixel)
            return TRNLocalizationResult(
                est_x=float(prior_x),
                est_y=float(prior_y),
                true_x=float(true_x),
                true_y=float(true_y),
                error_m=err,
                ncc_confidence=0.0,
            )

        # Sınırlı arama penceresi (harita sınırları içinde kalacak şekilde)
        cx0 = max(self.half_patch, int(round(prior_x)) - self.search_radius_px)
        cx1 = min(self.width - 1 - self.half_patch, int(round(prior_x)) + self.search_radius_px)
        cy0 = max(self.half_patch, int(round(prior_y)) - self.search_radius_px)
        cy1 = min(self.height - 1 - self.half_patch, int(round(prior_y)) + self.search_radius_px)

        if cx0 > cx1 or cy0 > cy1:
            raise ValueError("Arama penceresi DEM harita sınırları dışında kaldı.")

        ncc_map = np.full((cy1 - cy0 + 1, cx1 - cx0 + 1), -1.0, dtype=np.float64)
        hp = self.half_patch

        for iy, cy in enumerate(range(cy0, cy1 + 1)):
            y_start = cy - hp
            y_end = cy + hp + 1
            for ix, cx in enumerate(range(cx0, cx1 + 1)):
                cand = self.reference_dem[y_start:y_end, cx - hp : cx + hp + 1]
                c_zero = cand - float(np.mean(cand))
                c_norm = float(np.linalg.norm(c_zero))
                if c_norm > 1e-12:
                    ncc_map[iy, ix] = float(np.sum(p_zero * c_zero) / (p_norm * c_norm))

        best_iy, best_ix = np.unravel_index(int(np.argmax(ncc_map)), ncc_map.shape)
        best_ncc = float(np.clip(ncc_map[best_iy, best_ix], -1.0, 1.0))

        # Parabolik alt-piksel (sub-pixel) tepe iyileştirmesi
        dx_sub = 0.0
        dy_sub = 0.0
        if 0 < best_ix < ncc_map.shape[1] - 1:
            dx_sub = self._subpixel_offset(
                ncc_map[best_iy, best_ix - 1],
                ncc_map[best_iy, best_ix],
                ncc_map[best_iy, best_ix + 1],
            )
        if 0 < best_iy < ncc_map.shape[0] - 1:
            dy_sub = self._subpixel_offset(
                ncc_map[best_iy - 1, best_ix],
                ncc_map[best_iy, best_ix],
                ncc_map[best_iy + 1, best_ix],
            )

        est_x = float(cx0 + best_ix + dx_sub)
        est_y = float(cy0 + best_iy + dy_sub)
        error_m = float(np.hypot(est_x - true_x, est_y - true_y) * self.meters_per_pixel)

        return TRNLocalizationResult(
            est_x=est_x,
            est_y=est_y,
            true_x=float(true_x),
            true_y=float(true_y),
            error_m=error_m,
            ncc_confidence=best_ncc,
        )

    def localize(
        self,
        true_x: float,
        true_y: float,
        prior_x: Optional[float] = None,
        prior_y: Optional[float] = None,
        noise_std_m: float = 2.0,
        bias_m: float = 0.0,
        scale_factor: float = 1.0,
        seed: Optional[int] = None,
    ) -> TRNLocalizationResult:
        """Gerçek konumdan gürültülü nadir yama çıkarır ve referans DEM üzerinde konumlandırır."""
        rng = np.random.default_rng(seed)
        patch = self.extract_sensor_patch(
            true_x=true_x,
            true_y=true_y,
            noise_std_m=noise_std_m,
            bias_m=bias_m,
            scale_factor=scale_factor,
            rng=rng,
        )
        px = true_x if prior_x is None else prior_x
        py = true_y if prior_y is None else prior_y
        return self.localize_patch(
            sensor_patch=patch,
            prior_x=px,
            prior_y=py,
            true_x=true_x,
            true_y=true_y,
        )


def simulate_trn_mission(
    dem_size: int = 128,
    num_waypoints: int = 8,
    ins_drift_px: float = 8.5,
    noise_std_m: float = 3.0,
    seed: int = 42,
) -> List[TRNLocalizationResult]:
    """GPS kesintisi ve RF sessizliğinde çok noktalı TRN uçuş konumlandırmasını simüle eder."""
    dem = generate_synthetic_dem(size=dem_size, seed=seed)
    navigator = TerrainRelativeNavigator(
        reference_dem=dem,
        meters_per_pixel=1.0,
        patch_size=21,
        search_radius_px=18,
    )
    rng = np.random.default_rng(seed + 100)

    margin = navigator.half_patch + navigator.search_radius_px + 2
    xs = np.linspace(margin, dem_size - margin - 1, num_waypoints)
    ys = dem_size * 0.5 + (dem_size * 0.14) * np.sin(np.linspace(0.0, 2.0 * np.pi, num_waypoints))

    results: List[TRNLocalizationResult] = []
    for i, (tx, ty) in enumerate(zip(xs, ys)):
        # INS sürüklenmesi simülasyonu (zamanla artan öncül konum hatası)
        angle = float(rng.uniform(0.0, 2.0 * np.pi))
        drift_mag = ins_drift_px * (0.4 + 0.6 * (i + 1) / num_waypoints)
        prior_x = float(tx + drift_mag * np.cos(angle))
        prior_y = float(ty + drift_mag * np.sin(angle))

        res = navigator.localize(
            true_x=float(tx),
            true_y=float(ty),
            prior_x=prior_x,
            prior_y=prior_y,
            noise_std_m=noise_std_m,
            bias_m=12.5,  # Barometrik altimetre sapması (NCC buna duyarsızdır)
            seed=seed + 200 + i,
        )
        results.append(res)
    return results
