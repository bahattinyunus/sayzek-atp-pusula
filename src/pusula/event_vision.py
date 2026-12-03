"""7. Olay Tabanlı (Neuromorphic) Kamera Simülatörü ve Yüksek Hızlı Mini-İHA Tespit Modülü.

Geleneksel kare tabanlı (30-60 FPS) kameralarda hareket bulanıklığına (motion blur)
yol açan çok yüksek hızlı mini-İHA ve mühimmat hedeflerini, mikrosaniye çözünürlüklü
asenkron olay akışı (Dynamic Vision Sensor — DVS) ile simüle eder. Zaman yüzeyi
(time-surface), polarite aktivite haritası ve arka plan gürültü bastırma (BAF) ile
milisaniye altı (sub-ms) etkin gecikmeyle konum ve hız kestirimi yapar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple
import numpy as np
from scipy.ndimage import convolve


@dataclass(frozen=True)
class Event:
    """Asenkron nöromorfik kamera pikseli tarafından üretilen tekil parlaklık değişim olayı."""

    x: int
    y: int
    t_us: int
    polarity: int  # +1 (ON / parlaklık artışı) veya -1 (OFF / parlaklık azalışı)

    def __post_init__(self) -> None:
        if self.polarity not in (-1, 1):
            raise ValueError(f"Olay polaritesi +1 veya -1 olmalıdır, alınan: {self.polarity}")


@dataclass(frozen=True)
class EventMotionEstimate:
    """Kayan mikrosaniye penceresinden kestirilen yüksek hızlı hedef durum bilgisi."""

    cx: float
    cy: float
    vx_px_s: float
    vy_px_s: float
    event_rate_hz: float
    active_events: int
    effective_latency_ms: float
    detected: bool = True


class EventCameraSimulator:
    """Yüksek hızlı hareketli hedefler için mikrosaniye çözünürlüklü DVS olay akışı simülatörü."""

    def __init__(
        self,
        width: int = 128,
        height: int = 128,
        contrast_threshold: float = 0.28,
        seed: int = 42,
    ) -> None:
        if width < 8 or height < 8:
            raise ValueError("Sensör boyutları en az 8x8 piksel olmalıdır.")
        self.width = width
        self.height = height
        self.contrast_threshold = float(contrast_threshold)
        self.seed = seed

    @staticmethod
    def true_position_at(
        start_pos: Tuple[float, float],
        velocity_px_s: Tuple[float, float],
        t_us: int,
        start_t_us: int = 0,
    ) -> Tuple[float, float]:
        """Verilen mikrosaniye zaman damgasında hedefin yer-gerçeği (x, y) konumunu döndürür."""
        dt_s = (t_us - start_t_us) * 1e-6
        return (
            float(start_pos[0] + velocity_px_s[0] * dt_s),
            float(start_pos[1] + velocity_px_s[1] * dt_s),
        )

    def _render_target_intensity(
        self,
        cx: float,
        cy: float,
        radius_px: float,
        x0: int,
        x1: int,
        y0: int,
        y1: int,
    ) -> np.ndarray:
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dist_sq = (xs - cx) ** 2 + (ys - cy) ** 2
        sigma_sq = max(radius_px * 0.75, 0.75) ** 2
        return np.exp(-0.5 * dist_sq / sigma_sq)

    def simulate_moving_target(
        self,
        start_pos: Tuple[float, float] = (20.0, 40.0),
        velocity_px_s: Tuple[float, float] = (800.0, 320.0),
        duration_us: int = 50_000,
        dt_us: int = 250,
        target_radius_px: float = 3.0,
        noise_rate_hz: float = 2_000.0,
        start_t_us: int = 0,
        seed: Optional[int] = None,
    ) -> List[Event]:
        """Hızlı hareket eden mini-İHA hedefi ve arka plan shot noise için olay akışı üretir.

        Args:
            start_pos: Hedefin başlangıç (x, y) piksel konumu.
            velocity_px_s: Hedefin (vx, vy) piksel/saniye hızı.
            duration_us: Simülasyon süresi (mikrosaniye).
            dt_us: İç örnekleme adımı (mikrosaniye).
            target_radius_px: Hedefin sensör üzerindeki yarıçapı (piksel).
            noise_rate_hz: Sensör geneli arka plan rastgele gürültü (shot noise) oranı (Hz).
            start_t_us: Başlangıç zaman damgası (mikrosaniye).
            seed: İsteğe bağlı rastgelelik tohumu.

        Returns:
            Zaman damgasına göre artan sırada `Event` listesi.
        """
        if duration_us <= 0 or dt_us <= 0:
            raise ValueError("duration_us ve dt_us pozitif olmalıdır.")

        rng = np.random.default_rng(self.seed if seed is None else seed)
        ref_intensity = np.zeros((self.height, self.width), dtype=np.float64)

        # İlk konumda referans yoğunluk haritasını başlat (hedef sahnede mevcut)
        pad = int(np.ceil(target_radius_px * 3.5)) + 2
        x0 = max(0, int(np.floor(start_pos[0])) - pad)
        x1 = min(self.width, int(np.ceil(start_pos[0])) + pad + 1)
        y0 = max(0, int(np.floor(start_pos[1])) - pad)
        y1 = min(self.height, int(np.ceil(start_pos[1])) + pad + 1)
        if x0 < x1 and y0 < y1:
            ref_intensity[y0:y1, x0:x1] = self._render_target_intensity(
                start_pos[0], start_pos[1], target_radius_px, x0, x1, y0, y1
            )

        events: List[Event] = []
        prev_cx, prev_cy = start_pos
        num_steps = max(1, duration_us // dt_us)

        for step in range(1, num_steps + 1):
            t_us = start_t_us + step * dt_us
            cx, cy = self.true_position_at(start_pos, velocity_px_s, t_us, start_t_us)

            # Önceki ve şimdiki hedef konumlarını kapsayan yerel pencere
            bx0 = max(0, int(np.floor(min(prev_cx, cx))) - pad)
            bx1 = min(self.width, int(np.ceil(max(prev_cx, cx))) + pad + 1)
            by0 = max(0, int(np.floor(min(prev_cy, cy))) - pad)
            by1 = min(self.height, int(np.ceil(max(prev_cy, cy))) + pad + 1)

            if bx0 < bx1 and by0 < by1:
                cur_patch = self._render_target_intensity(
                    cx, cy, target_radius_px, bx0, bx1, by0, by1
                )
                ref_patch = ref_intensity[by0:by1, bx0:bx1]
                delta = cur_patch - ref_patch

                pos_ys, pos_xs = np.where(delta >= self.contrast_threshold)
                neg_ys, neg_xs = np.where(delta <= -self.contrast_threshold)

                for dy, dx in zip(pos_ys, pos_xs):
                    jitter = int(rng.integers(0, max(1, dt_us // 2)))
                    events.append(
                        Event(
                            x=int(bx0 + dx),
                            y=int(by0 + dy),
                            t_us=int(max(start_t_us, t_us - jitter)),
                            polarity=1,
                        )
                    )
                    ref_patch[dy, dx] = cur_patch[dy, dx]

                for dy, dx in zip(neg_ys, neg_xs):
                    jitter = int(rng.integers(0, max(1, dt_us // 2)))
                    events.append(
                        Event(
                            x=int(bx0 + dx),
                            y=int(by0 + dy),
                            t_us=int(max(start_t_us, t_us - jitter)),
                            polarity=-1,
                        )
                    )
                    ref_patch[dy, dx] = cur_patch[dy, dx]

            prev_cx, prev_cy = cx, cy

        # Arka plan rastgele shot noise olayları
        if noise_rate_hz > 0.0:
            expected_noise = noise_rate_hz * (duration_us * 1e-6)
            n_noise = int(rng.poisson(expected_noise))
            if n_noise > 0:
                nx = rng.integers(0, self.width, size=n_noise)
                ny = rng.integers(0, self.height, size=n_noise)
                nt = rng.integers(start_t_us, start_t_us + duration_us + 1, size=n_noise)
                np_pol = rng.choice([-1, 1], size=n_noise)
                for x, y, t, pol in zip(nx, ny, nt, np_pol):
                    events.append(Event(x=int(x), y=int(y), t_us=int(t), polarity=int(pol)))

        events.sort(key=lambda ev: ev.t_us)
        return events


class EventMotionDetector:
    """Zaman yüzeyi (time-surface) ve polarite aktivitesi ile yüksek hızlı hedef tespitçisi.

    Kayan mikrosaniye penceresi (`window_us`) içindeki olaylardan yalıtılmış gürültüleri
    (background activity) bastırır; zaman yüzeyi ağırlıklı uzay-zaman regresyonu ile
    milisaniye altı etkin gecikmede `(cx, cy, vx_px_s, vy_px_s, event_rate_hz)` kestirir.
    """

    def __init__(
        self,
        width: int = 128,
        height: int = 128,
        window_us: int = 5_000,
        tau_us: float = 2_000.0,
        min_neighbors: int = 2,
        neighbor_radius: int = 2,
        min_cluster_events: int = 5,
    ) -> None:
        if window_us <= 0 or tau_us <= 0:
            raise ValueError("window_us ve tau_us pozitif olmalıdır.")
        self.width = width
        self.height = height
        self.window_us = int(window_us)
        self.tau_us = float(tau_us)
        self.min_neighbors = int(min_neighbors)
        self.neighbor_radius = int(neighbor_radius)
        self.min_cluster_events = int(min_cluster_events)

    def _select_and_denoise(
        self,
        events: Sequence[Event],
        current_t_us: Optional[int] = None,
    ) -> Tuple[List[Event], int]:
        if not events:
            return [], 0 if current_t_us is None else int(current_t_us)

        t_now = int(events[-1].t_us if current_t_us is None else current_t_us)
        t_min = t_now - self.window_us

        window_events = [
            ev
            for ev in events
            if t_min <= ev.t_us <= t_now and 0 <= ev.x < self.width and 0 <= ev.y < self.height
        ]
        if not window_events:
            return [], t_now

        counts = np.zeros((self.height, self.width), dtype=np.int32)
        for ev in window_events:
            counts[ev.y, ev.x] += 1

        ksize = 2 * self.neighbor_radius + 1
        kernel = np.ones((ksize, ksize), dtype=np.int32)
        neighborhood_counts = convolve(counts, kernel, mode="constant", cval=0)

        # Kendisi hariç komşulukta en az `min_neighbors` olay bulunan pikseller korunur
        denoised = [
            ev
            for ev in window_events
            if (neighborhood_counts[ev.y, ev.x] - 1) >= self.min_neighbors
        ]
        return denoised, t_now

    def build_time_surface(
        self,
        events: Sequence[Event],
        current_t_us: Optional[int] = None,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Gürültüsü bastırılmış zaman yüzeyi ve polarite aktivite haritasını üretir.

        Returns:
            `(time_surface, polarity_map)` çifti; her ikisi de `(height, width)` boyutundadır.
        """
        denoised, t_now = self._select_and_denoise(events, current_t_us)
        time_surface = np.zeros((self.height, self.width), dtype=np.float64)
        polarity_map = np.zeros((self.height, self.width), dtype=np.float64)

        if not denoised:
            return time_surface, polarity_map

        last_ts = np.full((self.height, self.width), -1, dtype=np.int64)
        for ev in denoised:
            if ev.t_us >= last_ts[ev.y, ev.x]:
                last_ts[ev.y, ev.x] = ev.t_us
            polarity_map[ev.y, ev.x] += float(ev.polarity)

        active_mask = last_ts >= 0
        age_us = (t_now - last_ts[active_mask]).astype(np.float64)
        time_surface[active_mask] = np.exp(-age_us / self.tau_us)
        return time_surface, polarity_map

    def estimate(
        self,
        events: Sequence[Event],
        current_t_us: Optional[int] = None,
    ) -> EventMotionEstimate:
        """Kayan mikrosaniye penceresinden hedef merkezini, hızını ve olay oranını kestirir."""
        denoised, t_now = self._select_and_denoise(events, current_t_us)
        window_s = self.window_us * 1e-6

        if len(denoised) < self.min_cluster_events:
            return EventMotionEstimate(
                cx=0.0,
                cy=0.0,
                vx_px_s=0.0,
                vy_px_s=0.0,
                event_rate_hz=len(denoised) / window_s,
                active_events=len(denoised),
                effective_latency_ms=self.window_us / 1000.0,
                detected=False,
            )

        xs = np.array([ev.x for ev in denoised], dtype=np.float64)
        ys = np.array([ev.y for ev in denoised], dtype=np.float64)
        ts = np.array([ev.t_us for ev in denoised], dtype=np.float64)

        # Baskın hedef kümesi dışındaki olası eşleşmiş gürültü olaylarını ayıkla
        med_x = float(np.median(xs))
        med_y = float(np.median(ys))
        dists = np.hypot(xs - med_x, ys - med_y)
        mad = float(np.median(dists))
        inlier_radius = max(10.0, 4.0 * mad)
        inliers = dists <= inlier_radius
        if int(np.sum(inliers)) >= self.min_cluster_events:
            xs = xs[inliers]
            ys = ys[inliers]
            ts = ts[inliers]

        # t_now referanslı göreceli zaman (saniye, <= 0)
        # Hız kestirimi için tam pencere kaldıraç kolu (üniform ağırlıklı EKK) kullanılır
        dt_s = (ts - float(t_now)) * 1e-6
        t_mean = float(np.mean(dt_s))
        x_mean = float(np.mean(xs))
        y_mean = float(np.mean(ys))

        dt_centered = dt_s - t_mean
        var_t = float(np.mean(dt_centered**2))

        if var_t > 1e-12:
            cov_tx = float(np.mean(dt_centered * (xs - x_mean)))
            cov_ty = float(np.mean(dt_centered * (ys - y_mean)))
            vx_px_s = cov_tx / var_t
            vy_px_s = cov_ty / var_t
            # dt_s = 0 anındaki (t_now) anlık konum kestirimi -> pencere gecikmesini telafi eder
            cx = x_mean - vx_px_s * t_mean
            cy = y_mean - vy_px_s * t_mean
        else:
            weights = np.exp(-(float(t_now) - ts) / self.tau_us)
            w_sum = float(np.sum(weights))
            if w_sum <= 1e-12:
                weights = np.ones_like(ts)
                w_sum = float(len(ts))
            vx_px_s = 0.0
            vy_px_s = 0.0
            cx = float(np.sum(weights * xs) / w_sum)
            cy = float(np.sum(weights * ys) / w_sum)

        cx = float(np.clip(cx, 0.0, self.width - 1.0))
        cy = float(np.clip(cy, 0.0, self.height - 1.0))

        latest_ev_t = float(np.max(ts))
        effective_latency_ms = max(0.0, (float(t_now) - latest_ev_t) / 1000.0)
        event_rate_hz = float(len(ts) / window_s)

        return EventMotionEstimate(
            cx=cx,
            cy=cy,
            vx_px_s=float(vx_px_s),
            vy_px_s=float(vy_px_s),
            event_rate_hz=event_rate_hz,
            active_events=int(len(ts)),
            effective_latency_ms=effective_latency_ms,
            detected=True,
        )

    def process_stream(
        self,
        events: Sequence[Event],
        step_us: int = 2_000,
    ) -> List[Tuple[int, EventMotionEstimate]]:
        """Olay akışını düzenli mikrosaniye aralıklarıyla tarayıp zaman-serisi kestirimi üretir."""
        if not events or step_us <= 0:
            return []

        t_start = int(events[0].t_us) + self.window_us
        t_end = int(events[-1].t_us)
        if t_start > t_end:
            return [(t_end, self.estimate(events, current_t_us=t_end))]

        results: List[Tuple[int, EventMotionEstimate]] = []
        for t_cur in range(t_start, t_end + 1, step_us):
            results.append((t_cur, self.estimate(events, current_t_us=t_cur)))
        return results
