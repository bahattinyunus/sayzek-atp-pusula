"""3B Tehdit Farkındalıklı Rota Planlama & DEM Radar Görüş Hattı (LOS) Maskeleme Modülü.

Bu modül, Sayısal Yükseklik Modeli (DEM) üzerinde düşman radar tehditlerinin
arazi engellemesi (terrain masking / radar line-of-sight occlusion) kaynaklı kör
bölgelerini hesaplar ve 8-komşuluklu A* algoritması ile mesafe, radar tehdit
maruziyeti ve tırmanma maliyetini birlikte optimize eden düşük görünürlüklü
(low-observable) rota planlaması gerçekleştirir.
"""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import math
from typing import List, Optional, Sequence, Tuple

import numpy as np


@dataclass(frozen=True)
class RadarThreatDome:
    """Radar veya hava savunma tehdit kubbesi tanımı."""

    x: int
    y: int
    radius_cells: float
    lethal_weight: float = 8.0

    def __post_init__(self) -> None:
        if self.radius_cells <= 0.0:
            raise ValueError("radius_cells pozitif olmalıdır.")
        if self.lethal_weight < 0.0:
            raise ValueError("lethal_weight negatif olamaz.")


@dataclass(frozen=True)
class RoutePlanResult:
    """Tehdit farkındalıklı A* rota planlama çıktısı."""

    path: List[Tuple[int, int]]
    total_distance_m: float
    threat_exposure: float
    terrain_masked_ratio: float
    found: bool


def compute_radar_visibility_map(
    dem: np.ndarray,
    radar_xy: Tuple[int, int],
    radar_height_m: float = 15.0,
    flight_agl_m: float = 35.0,
    max_range_cells: float = 60.0,
) -> np.ndarray:
    """DEM üzerinde bir radarın 3B görüş hattı (LOS) görünürlük haritasını hesaplar.

    Bir `(cx, cy)` hücresi yalnızca `(rx, ry)` radar konumuna en fazla
    `max_range_cells` Öklid uzaklığında ise ve `(rx, ry, dem[ry, rx] + radar_height_m)`
    ile `(cx, cy, dem[cy, cx] + flight_agl_m)` arasındaki doğrusal ışın boyunca
    hiçbir ara DEM örneği görüş hattını kesmiyorsa görünür (`True`) kabul edilir.

    Args:
        dem: `(H, W)` boyutunda metre cinsinden yükseklik matrisi.
        radar_xy: Radarın `(x, y)` (sütun, satır) ızgara koordinatı.
        radar_height_m: Radar anteninin yerel arazi üzerindeki yüksekliği (m).
        flight_agl_m: Hava aracının yerel arazi üzerindeki uçuş yüksekliği (AGL, m).
        max_range_cells: Maksimum radar algılama menzili (ızgara hücresi).

    Returns:
        `(H, W)` boyutunda `bool` görünürlük haritası (`True`: radara açık,
        `False`: menzil dışı veya arazi tarafından maskelenmiş).
    """
    dem_arr = np.asarray(dem, dtype=np.float64)
    if dem_arr.ndim != 2 or dem_arr.shape[0] == 0 or dem_arr.shape[1] == 0:
        raise ValueError("dem boş olmayan 2 boyutlu bir matris olmalıdır.")
    if max_range_cells < 0.0:
        raise ValueError("max_range_cells negatif olamaz.")

    height, width = dem_arr.shape
    rx, ry = int(radar_xy[0]), int(radar_xy[1])
    if not (0 <= rx < width and 0 <= ry < height):
        raise ValueError(
            f"radar_xy ({rx}, {ry}) DEM sınırları ({width}x{height}) dışında."
        )

    visibility = np.zeros((height, width), dtype=bool)
    visibility[ry, rx] = True

    if max_range_cells == 0.0:
        return visibility

    yy, xx = np.mgrid[0:height, 0:width]
    dx_all = xx.astype(np.float64) - float(rx)
    dy_all = yy.astype(np.float64) - float(ry)
    dist_all = np.hypot(dx_all, dy_all)

    in_range_mask = (dist_all > 0.0) & (dist_all <= float(max_range_cells))
    ys, xs = np.nonzero(in_range_mask)
    if xs.size == 0:
        return visibility

    z_start = float(dem_arr[ry, rx]) + float(radar_height_m)
    z_end = dem_arr[ys, xs] + float(flight_agl_m)
    dx = xs.astype(np.float64) - float(rx)
    dy = ys.astype(np.float64) - float(ry)

    # En uzun ışında dahi her ara hücrenin en az ~2 kez örneklenmesi için 0.5 hücre adımı
    n_steps = max(int(math.ceil(float(max_range_cells) * 2.0)), 2)
    t_vals = np.linspace(0.0, 1.0, n_steps + 1)[1:-1]

    blocked = np.zeros(xs.size, dtype=bool)
    for t in t_vals:
        ix = np.rint(float(rx) + t * dx).astype(np.intp)
        iy = np.rint(float(ry) + t * dy).astype(np.intp)
        is_intermediate = ~(((ix == rx) & (iy == ry)) | ((ix == xs) & (iy == ys)))
        z_los = z_start + t * (z_end - z_start)
        blocked |= is_intermediate & (dem_arr[iy, ix] >= z_los)

    visibility[ys, xs] = ~blocked
    return visibility


class ThreatAwareAStarPlanner:
    """DEM ve radar LOS maskelemesi kullanan 8-komşuluklu tehdit farkındalıklı A* planlayıcı."""

    _NEIGHBORS: Tuple[Tuple[int, int, float], ...] = (
        (1, 0, 1.0),
        (-1, 0, 1.0),
        (0, 1, 1.0),
        (0, -1, 1.0),
        (1, 1, math.sqrt(2.0)),
        (1, -1, math.sqrt(2.0)),
        (-1, 1, math.sqrt(2.0)),
        (-1, -1, math.sqrt(2.0)),
    )

    def __init__(self, dem: np.ndarray, cell_size_m: float = 25.0) -> None:
        dem_arr = np.asarray(dem, dtype=np.float64)
        if dem_arr.ndim != 2 or dem_arr.shape[0] == 0 or dem_arr.shape[1] == 0:
            raise ValueError("dem boş olmayan 2 boyutlu bir matris olmalıdır.")
        if cell_size_m <= 0.0:
            raise ValueError("cell_size_m pozitif olmalıdır.")

        self.dem = dem_arr
        self.height, self.width = dem_arr.shape
        self.cell_size_m = float(cell_size_m)

    def _validate_point(self, point: Tuple[int, int], label: str) -> Tuple[int, int]:
        px, py = int(point[0]), int(point[1])
        if not (0 <= px < self.width and 0 <= py < self.height):
            raise ValueError(
                f"{label} ({px}, {py}) DEM sınırları ({self.width}x{self.height}) dışında."
            )
        return px, py

    def _build_effective_threat_map(
        self,
        threats: Sequence[RadarThreatDome],
        radar_visibility: Optional[np.ndarray],
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Tehdit kubbeleri ve opsiyonel radar LOS haritasından etkin tehdit alanını üretir."""
        raw_threat = np.zeros((self.height, self.width), dtype=np.float64)
        if threats:
            yy, xx = np.mgrid[0 : self.height, 0 : self.width]
            xx_f = xx.astype(np.float64)
            yy_f = yy.astype(np.float64)
            for dome in threats:
                dist = np.hypot(xx_f - float(dome.x), yy_f - float(dome.y))
                inside = dist <= dome.radius_cells
                if np.any(inside):
                    norm_d = dist[inside] / dome.radius_cells
                    raw_threat[inside] += dome.lethal_weight * (1.0 - 0.75 * (norm_d**2))

        if radar_visibility is None:
            return raw_threat, None

        vis_arr = np.asarray(radar_visibility, dtype=bool)
        if vis_arr.shape != (self.height, self.width):
            raise ValueError(
                f"radar_visibility boyutu {(self.height, self.width)} olmalıdır."
            )
        # Arazi arkasında (LOS dışında) kalan hücreler radar tehdidinden maskelenir
        effective_threat = np.where(vis_arr, raw_threat, 0.0)
        return effective_threat, vis_arr

    def _octile_heuristic(self, x: int, y: int, gx: int, gy: int) -> float:
        dx = abs(gx - x)
        dy = abs(gy - y)
        d_min = min(dx, dy)
        d_max = max(dx, dy)
        return (d_max + (math.sqrt(2.0) - 1.0) * d_min) * self.cell_size_m

    def plan(
        self,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        threats: Sequence[RadarThreatDome],
        radar_visibility: Optional[np.ndarray] = None,
        threat_penalty: float = 12.0,
        climb_penalty: float = 0.05,
    ) -> RoutePlanResult:
        """Mesafe, radar tehdit maruziyeti ve tırmanma maliyetini en aza indiren rotayı planlar.

        Args:
            start: Başlangıç `(x, y)` ızgara koordinatı.
            goal: Hedef `(x, y)` ızgara koordinatı.
            threats: Radar tehdit kubbeleri dizisi.
            radar_visibility: Opsiyonel `(H, W)` radar LOS görünürlük haritası.
            threat_penalty: Tehdit maruziyeti maliyet ağırlığı (`0.0` ile saf/naif rota).
            climb_penalty: Yükselti tırmanma maliyeti katsayısı.

        Returns:
            Bulunan rota ve harekât metriklerini içeren `RoutePlanResult`.
        """
        if threat_penalty < 0.0:
            raise ValueError("threat_penalty negatif olamaz.")
        if climb_penalty < 0.0:
            raise ValueError("climb_penalty negatif olamaz.")

        sx, sy = self._validate_point(start, "start")
        gx, gy = self._validate_point(goal, "goal")
        effective_threat, vis_arr = self._build_effective_threat_map(
            threats=threats,
            radar_visibility=radar_visibility,
        )

        if (sx, sy) == (gx, gy):
            masked_ratio = (
                1.0 if (vis_arr is not None and not bool(vis_arr[sy, sx])) else 0.0
            )
            return RoutePlanResult(
                path=[(sx, sy)],
                total_distance_m=0.0,
                threat_exposure=0.0,
                terrain_masked_ratio=masked_ratio,
                found=True,
            )

        total_cells = self.height * self.width
        start_idx = sy * self.width + sx
        goal_idx = gy * self.width + gx

        g_score = np.full(total_cells, np.inf, dtype=np.float64)
        g_score[start_idx] = 0.0
        parent = np.full(total_cells, -1, dtype=np.intp)
        closed = np.zeros(total_cells, dtype=bool)

        open_heap: List[Tuple[float, int]] = [
            (self._octile_heuristic(sx, sy, gx, gy), start_idx)
        ]

        dem = self.dem
        width = self.width
        height = self.height
        cell_size = self.cell_size_m

        found = False
        while open_heap:
            _, cur_idx = heapq.heappop(open_heap)
            if closed[cur_idx]:
                continue
            if cur_idx == goal_idx:
                found = True
                break
            closed[cur_idx] = True

            cy, cx = divmod(cur_idx, width)
            cur_g = float(g_score[cur_idx])
            cur_elev = float(dem[cy, cx])
            cur_threat = float(effective_threat[cy, cx])

            for dx, dy, step_len in self._NEIGHBORS:
                nx = cx + dx
                ny = cy + dy
                if not (0 <= nx < width and 0 <= ny < height):
                    continue
                n_idx = ny * width + nx
                if closed[n_idx]:
                    continue

                step_dist_m = step_len * cell_size
                climb_m = max(0.0, float(dem[ny, nx]) - cur_elev)
                step_exposure = 0.5 * (cur_threat + float(effective_threat[ny, nx])) * step_len
                tentative_g = (
                    cur_g
                    + step_dist_m
                    + threat_penalty * step_exposure
                    + climb_penalty * climb_m
                )

                if tentative_g < float(g_score[n_idx]):
                    g_score[n_idx] = tentative_g
                    parent[n_idx] = cur_idx
                    f_score = tentative_g + self._octile_heuristic(nx, ny, gx, gy)
                    heapq.heappush(open_heap, (f_score, n_idx))

        if not found:
            return RoutePlanResult(
                path=[],
                total_distance_m=0.0,
                threat_exposure=0.0,
                terrain_masked_ratio=0.0,
                found=False,
            )

        path: List[Tuple[int, int]] = []
        trace_idx = goal_idx
        while trace_idx != -1:
            py, px = divmod(trace_idx, width)
            path.append((px, py))
            trace_idx = int(parent[trace_idx])
        path.reverse()

        total_distance_m = 0.0
        threat_exposure = 0.0
        for (x0, y0), (x1, y1) in zip(path[:-1], path[1:]):
            step_len = math.hypot(x1 - x0, y1 - y0)
            total_distance_m += step_len * cell_size
            threat_exposure += (
                0.5
                * (float(effective_threat[y0, x0]) + float(effective_threat[y1, x1]))
                * step_len
            )

        if vis_arr is not None:
            masked_cells = sum(1 for px, py in path if not bool(vis_arr[py, px]))
            terrain_masked_ratio = float(masked_cells / len(path))
        else:
            terrain_masked_ratio = 0.0

        return RoutePlanResult(
            path=path,
            total_distance_m=float(total_distance_m),
            threat_exposure=float(threat_exposure),
            terrain_masked_ratio=terrain_masked_ratio,
            found=True,
        )
