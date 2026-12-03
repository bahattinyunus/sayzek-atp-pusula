"""9. Deniz Otonomisi (İDA — İnsansız Deniz Aracı) ve COLREGs Çatışma Önleme Modülü.

İnsansız Deniz Araçlarının (İDA / USV) deniz devriye görevlerinde uluslararası
denizde çatışmayı önleme tüzüğüne (COLREGs — 1972) uygun otonom sakınma kararları
üretmesini sağlar.

Koordinat Çerçevesi (ENU — Doğu / Kuzey):
    - ``x_m``: Doğu (+x) ekseni [metre]
    - ``y_m``: Kuzey (+y) ekseni [metre]
    - ``heading_rad``: +x (Doğu) ekseninden saat yönünün tersine (CCW) ölçülen
      pruva açısı [radyan] (``vx = v * cos(heading)``, ``vy = v * sin(heading)``).
    - Bu çerçevede:
        * İskele (Port / Sol): pozitif açısal değişim (``+delta_heading_rad``),
          bağıl kerteriz ``(0, +pi)``.
        * Sancak (Starboard / Sağ): negatif açısal değişim (``-delta_heading_rad``),
          bağıl kerteriz ``(-pi, 0)``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import List, Optional, Sequence, Tuple, Union

import numpy as np


def _wrap_angle(angle_rad: float) -> float:
    """Açıyı ``(-pi, pi]`` aralığına normalize eder."""
    wrapped = (angle_rad + math.pi) % (2.0 * math.pi) - math.pi
    if wrapped <= -math.pi:
        return math.pi
    return wrapped


@dataclass
class VesselState:
    """Deniz üstü aracının (İDA veya hedef gemi) anlık kinematik durumu.

    Attributes:
        vessel_id: Aracın benzersiz tanımlayıcısı (ör. ``"IDA-01"``).
        x_m: Doğu (+x) eksenindeki konum [m].
        y_m: Kuzey (+y) eksenindeki konum [m].
        heading_rad: ENU çerçevesinde pruva açısı [rad].
        speed_mps: Sürat [m/s].
        is_civilian: Hedefin sivil deniz aracı olup olmadığı.
    """

    vessel_id: str
    x_m: float
    y_m: float
    heading_rad: float
    speed_mps: float
    is_civilian: bool = False

    @property
    def vx_mps(self) -> float:
        """Doğu (+x) yönündeki hız bileşeni [m/s]."""
        return self.speed_mps * math.cos(self.heading_rad)

    @property
    def vy_mps(self) -> float:
        """Kuzey (+y) yönündeki hız bileşeni [m/s]."""
        return self.speed_mps * math.sin(self.heading_rad)


class EncounterType(str, Enum):
    """COLREGs (1972) karşılaşma sınıflandırma türleri."""

    SAFE = "SAFE"
    HEAD_ON = "HEAD_ON"
    CROSSING_GIVE_WAY = "CROSSING_GIVE_WAY"
    OVERTAKING = "OVERTAKING"


@dataclass(frozen=True)
class ManeuverLogEntry:
    """Benzetim sırasında kaydedilen tekil COLREGs sakınma olayı."""

    step: int
    time_s: float
    target_id: str
    encounter: EncounterType
    cpa_m: float
    tcpa_s: float
    delta_heading_deg: float
    target_speed_mps: float


@dataclass(frozen=True)
class MaritimeMissionSummary:
    """İDA deniz devriye görevi benzetim özet raporu.

    Attributes:
        steps: Tamamlanan toplam benzetim adımı sayısı.
        min_cpa_m: Görev boyunca hedeflerle gerçekleşen en yakın mesafe [m].
        colregs_maneuvers: COLREGs kapsamında yürütülen sakınma adımı sayısı.
        reached_goal: İDA'nın tüm devriye yol noktalarına ulaşıp ulaşmadığı.
        collision_free: Görevin güvenli ayırma mesafesi ihlal edilmeden tamamlandığı.
    """

    steps: int
    min_cpa_m: float
    colregs_maneuvers: int
    reached_goal: bool
    collision_free: bool


def compute_cpa(own: VesselState, target: VesselState) -> Tuple[float, float]:
    """İki deniz aracı arasındaki En Yakın Yaklaşma Noktasını (CPA) ve süresini (TCPA) hesaplar.

    Doğrusal sabit hızlı kinematik kestirim kullanır. Araçlar birbirinden
    uzaklaşıyorsa (``tcpa <= 0``) veya bağıl hız sıfırsa, en yakın gelecek
    yaklaşma anı şimdiki an (``tcpa_s = 0.0``) kabul edilir.

    Args:
        own: Kendi İDA'mızın anlık durumu.
        target: Hedef deniz aracının anlık durumu.

    Returns:
        ``(cpa_m, tcpa_s)`` demeti:
            - ``cpa_m``: En yakın yaklaşma mesafesi [m] (>= 0).
            - ``tcpa_s``: En yakın yaklaşmaya kalan süre [s] (>= 0).
    """
    rx = target.x_m - own.x_m
    ry = target.y_m - own.y_m
    vx_rel = target.vx_mps - own.vx_mps
    vy_rel = target.vy_mps - own.vy_mps

    v_rel_sq = vx_rel * vx_rel + vy_rel * vy_rel
    if v_rel_sq <= 1e-12:
        return math.hypot(rx, ry), 0.0

    tcpa_raw = -(rx * vx_rel + ry * vy_rel) / v_rel_sq
    if tcpa_raw <= 0.0:
        return math.hypot(rx, ry), 0.0

    cpa_x = rx + vx_rel * tcpa_raw
    cpa_y = ry + vy_rel * tcpa_raw
    return math.hypot(cpa_x, cpa_y), float(tcpa_raw)


def classify_colregs_encounter(
    own: VesselState,
    target: VesselState,
    safe_cpa_m: float = 120.0,
    max_tcpa_s: float = 300.0,
) -> EncounterType:
    """İki araç arasındaki karşılaşmayı COLREGs Kuralları 13, 14 ve 15'e göre sınıflandırır.

    Öncelik sırası COLREGs tüzüğüne uygundur:
        1. Çatışma riski yoksa (``tcpa_s <= 0``, ``tcpa_s > max_tcpa_s`` veya
           ``cpa_m >= safe_cpa_m``) -> ``EncounterType.SAFE``.
        2. **Kural 13 (Yetişme / Overtaking):** Kendi aracımız, hedef geminin
           kemeresinin 22.5° gerisinden (pupa sektörü, ``|kerteriz| > 112.5°``)
           yaklaşıyorsa -> ``EncounterType.OVERTAKING``.
        3. **Kural 14 (Pruva Pruvaya / Head-On):** Hedef pruvamızın ``±15°``
           içinde ve rotalar neredeyse zıt yöndeyse (``|Δψ| >= 165°``) ->
           ``EncounterType.HEAD_ON``.
        4. **Kural 15 (Aykırı Geçiş / Crossing Give-Way):** Hedef sancak
           tarafımızda (``-112.5° <= bağıl kerteriz < 0°``) ise yol verme
           yükümlülüğü doğar -> ``EncounterType.CROSSING_GIVE_WAY``.
        5. Aksi halde (ör. hedef iskelede, yol hakkı bizde) -> ``EncounterType.SAFE``.

    Args:
        own: Kendi İDA'mızın durumu.
        target: Hedef deniz aracının durumu.
        safe_cpa_m: Çatışma riski eşiği olan güvenli CPA mesafesi [m].
        max_tcpa_s: Değerlendirmeye alınacak azami yaklaşma süresi ufku [s].

    Returns:
        Sınıflandırılmış ``EncounterType`` değeri.
    """
    if safe_cpa_m <= 0.0:
        raise ValueError("safe_cpa_m pozitif olmalıdır.")

    cpa_m, tcpa_s = compute_cpa(own, target)
    if tcpa_s <= 0.0 or tcpa_s > max_tcpa_s or cpa_m >= safe_cpa_m:
        return EncounterType.SAFE

    # Hedefin kendi pruvamıza göre bağıl kerterizi (ENU: < 0 sancak, > 0 iskele)
    los_own_to_target = math.atan2(target.y_m - own.y_m, target.x_m - own.x_m)
    rel_bearing = _wrap_angle(los_own_to_target - own.heading_rad)

    # Kendi aracımızın hedef gemiye göre bağıl kerterizi (Kural 13 kontrolü)
    los_target_to_own = math.atan2(own.y_m - target.y_m, own.x_m - target.x_m)
    own_bearing_from_target = _wrap_angle(los_target_to_own - target.heading_rad)

    # İki aracın rota farkı
    rel_heading = _wrap_angle(target.heading_rad - own.heading_rad)

    abaft_beam_rad = math.radians(112.5)  # 90° + 22.5°
    head_on_bearing_tol = math.radians(15.0)
    head_on_heading_min = math.radians(165.0)

    # COLREGs Kural 13: Yetişme (Overtaking) — diğer kurallara önceliklidir
    if abs(own_bearing_from_target) > abaft_beam_rad and abs(rel_bearing) < math.pi / 2.0:
        return EncounterType.OVERTAKING

    # COLREGs Kural 14: Pruva pruvaya (Head-On)
    if abs(rel_bearing) <= head_on_bearing_tol and abs(rel_heading) >= head_on_heading_min:
        return EncounterType.HEAD_ON

    # COLREGs Kural 15: Sancaktan aykırı geçiş (Crossing Give-Way)
    if -abaft_beam_rad <= rel_bearing < 0.0:
        return EncounterType.CROSSING_GIVE_WAY

    return EncounterType.SAFE


class COLREGsAvoidanceController:
    """COLREGs uyumlu sancak yönlü dümen ve sürat sakınma denetleyicisi.

    Çatışma riski tespit edildiğinde, CPA değerini ``safe_cpa_m`` eşiğinin
    üzerine taşıyacak en küçük belirgin **sancak** (saat yönünde,
    ``delta_heading_rad < 0``) rota değişikliğini ve gerekirse sürat
    düşürme komutunu hesaplar.
    """

    def __init__(
        self,
        safe_cpa_m: float = 120.0,
        cpa_margin_m: float = 35.0,
        max_turn_rad: float = math.radians(65.0),
        min_speed_ratio: float = 0.55,
        max_tcpa_s: float = 300.0,
    ) -> None:
        if safe_cpa_m <= 0.0:
            raise ValueError("safe_cpa_m pozitif olmalıdır.")
        if cpa_margin_m < 0.0:
            raise ValueError("cpa_margin_m negatif olamaz.")
        if max_turn_rad <= 0.0 or max_turn_rad > math.pi:
            raise ValueError("max_turn_rad (0, pi] aralığında olmalıdır.")
        if not (0.1 <= min_speed_ratio <= 1.0):
            raise ValueError("min_speed_ratio [0.1, 1.0] aralığında olmalıdır.")

        self.safe_cpa_m = float(safe_cpa_m)
        self.cpa_margin_m = float(cpa_margin_m)
        self.max_turn_rad = float(max_turn_rad)
        self.min_speed_ratio = float(min_speed_ratio)
        self.max_tcpa_s = float(max_tcpa_s)

    def _min_cpa_for_candidate(
        self,
        own: VesselState,
        delta_heading_rad: float,
        speed_mps: float,
        targets: Sequence[VesselState],
    ) -> float:
        candidate = VesselState(
            vessel_id=own.vessel_id,
            x_m=own.x_m,
            y_m=own.y_m,
            heading_rad=_wrap_angle(own.heading_rad + delta_heading_rad),
            speed_mps=speed_mps,
            is_civilian=own.is_civilian,
        )
        return min(compute_cpa(candidate, tgt)[0] for tgt in targets)

    def compute_maneuver(
        self,
        own: VesselState,
        targets: Union[VesselState, Sequence[VesselState]],
        nominal_speed_mps: Optional[float] = None,
    ) -> Tuple[float, float]:
        """Güvenli sancak sakınma manevrasını hesaplar.

        Args:
            own: Kendi İDA'mızın anlık durumu.
            targets: Tek bir hedef gemi veya hedef gemiler listesi.
            nominal_speed_mps: İsteğe bağlı nominal seyir sürati [m/s].

        Returns:
            ``(delta_heading_rad, target_speed_mps)`` demeti:
                - ``delta_heading_rad``: Önerilen pruva değişikliği [rad].
                  Sakınma gerektiğinde COLREGs gereği sancak yönlüdür (``< 0``).
                - ``target_speed_mps``: Önerilen hedef sürat [m/s].
        """
        target_list: List[VesselState] = (
            [targets] if isinstance(targets, VesselState) else list(targets)
        )
        base_speed = own.speed_mps if nominal_speed_mps is None else float(nominal_speed_mps)

        if not target_list:
            return 0.0, base_speed

        threats = [
            tgt
            for tgt in target_list
            if classify_colregs_encounter(
                own,
                tgt,
                safe_cpa_m=self.safe_cpa_m,
                max_tcpa_s=self.max_tcpa_s,
            )
            != EncounterType.SAFE
        ]
        if not threats:
            return 0.0, base_speed

        desired_cpa = self.safe_cpa_m + self.cpa_margin_m

        # Belirgin ve kademeli sancak (negatif açı) adayları: 10° .. max_turn_rad
        step_deg = 5.0
        max_deg = math.degrees(self.max_turn_rad)
        turn_candidates_rad = [
            -math.radians(deg)
            for deg in np.arange(10.0, max_deg + 1e-6, step_deg)
        ]
        if not turn_candidates_rad:
            turn_candidates_rad = [-self.max_turn_rad]

        speed_ratios = [1.0, 0.85, 0.70, self.min_speed_ratio]
        # Tekrarları temizle ve azalan sırada tut (hız korumayı tercih et)
        unique_ratios = sorted(
            {max(self.min_speed_ratio, min(1.0, r)) for r in speed_ratios},
            reverse=True,
        )

        # 1. Öncelik: safe_cpa_m + cpa_margin_m sağlayan en küçük sancak dönüşü
        for ratio in unique_ratios:
            cand_speed = base_speed * ratio
            for delta_rad in turn_candidates_rad:
                min_cpa = self._min_cpa_for_candidate(own, delta_rad, cand_speed, target_list)
                if min_cpa >= desired_cpa:
                    return float(delta_rad), float(cand_speed)

        # 2. Öncelik: En azından safe_cpa_m eşiğini sağlayan en küçük sancak dönüşü
        for ratio in unique_ratios:
            cand_speed = base_speed * ratio
            for delta_rad in turn_candidates_rad:
                min_cpa = self._min_cpa_for_candidate(own, delta_rad, cand_speed, target_list)
                if min_cpa >= self.safe_cpa_m:
                    return float(delta_rad), float(cand_speed)

        # 3. Acil durum: CPA'yı maksimize eden sancak manevrasını seç
        best_delta = turn_candidates_rad[-1]
        best_speed = base_speed * self.min_speed_ratio
        best_cpa = -1.0
        for ratio in unique_ratios:
            cand_speed = base_speed * ratio
            for delta_rad in turn_candidates_rad:
                min_cpa = self._min_cpa_for_candidate(own, delta_rad, cand_speed, target_list)
                if min_cpa > best_cpa:
                    best_cpa = min_cpa
                    best_delta = delta_rad
                    best_speed = cand_speed

        return float(best_delta), float(best_speed)


class IDASwarmPatrolSimulator:
    """Dalga sürüklenmesi altında COLREGs uyumlu İDA deniz devriye benzetim motoru.

    İDA'nın verilen devriye yol noktalarını takip ederken deniz durumu (sea-state)
    kaynaklı dalga/akıntı sürüklenmesine karşı koymasını ve sancaktan aykırı
    geçiş yapan sivil gemilerden COLREGs Kurallarına uygun olarak sakınmasını
    benzetir.
    """

    def __init__(
        self,
        safe_cpa_m: float = 120.0,
        collision_radius_m: float = 50.0,
        dt_s: float = 1.0,
        max_steps: int = 300,
        max_yaw_rate_rad_s: float = math.radians(15.0),
        sea_state: int = 3,
        waypoint_tolerance_m: float = 35.0,
        seed: int = 42,
    ) -> None:
        if safe_cpa_m <= 0.0:
            raise ValueError("safe_cpa_m pozitif olmalıdır.")
        if collision_radius_m <= 0.0:
            raise ValueError("collision_radius_m pozitif olmalıdır.")
        if dt_s <= 0.0:
            raise ValueError("dt_s pozitif olmalıdır.")
        if max_steps < 1:
            raise ValueError("max_steps en az 1 olmalıdır.")
        if sea_state < 0 or sea_state > 6:
            raise ValueError("sea_state [0, 6] aralığında olmalıdır.")

        self.safe_cpa_m = float(safe_cpa_m)
        self.collision_radius_m = float(collision_radius_m)
        self.dt_s = float(dt_s)
        self.max_steps = int(max_steps)
        self.max_yaw_rate_rad_s = float(max_yaw_rate_rad_s)
        self.sea_state = int(sea_state)
        self.waypoint_tolerance_m = float(waypoint_tolerance_m)
        self.seed = int(seed)

        self.controller = COLREGsAvoidanceController(
            safe_cpa_m=self.safe_cpa_m,
            cpa_margin_m=45.0,
            max_turn_rad=math.radians(65.0),
            min_speed_ratio=0.55,
        )
        self.last_maneuver_log: List[ManeuverLogEntry] = []
        self.last_own_trajectory: List[Tuple[float, float]] = []

    def _wave_drift(self, time_s: float, rng: np.random.Generator) -> Tuple[float, float]:
        """Douglas deniz durumuna (sea-state) bağlı dalga/akıntı sürüklenme hızı [m/s]."""
        if self.sea_state == 0:
            return 0.0, 0.0
        amp = 0.14 * self.sea_state
        dx = amp * (0.6 + 0.4 * math.sin(0.08 * time_s)) + float(rng.normal(0.0, 0.04 * self.sea_state))
        dy = amp * (0.5 * math.cos(0.06 * time_s)) + float(rng.normal(0.0, 0.04 * self.sea_state))
        return dx, dy

    def run(
        self,
        own_start: Optional[VesselState] = None,
        waypoints: Optional[Sequence[Tuple[float, float]]] = None,
        traffic: Optional[Sequence[VesselState]] = None,
    ) -> MaritimeMissionSummary:
        """İDA devriye görevini adım adım benzetir ve görev özetini döndürür.

        Args:
            own_start: İDA'nın başlangıç durumu. Belirtilmezse varsayılan devriye
                başlangıcı kullanılır.
            waypoints: İDA'nın sırayla uğrayacağı ``(x_m, y_m)`` yol noktaları.
            traffic: Sahadaki sivil veya diğer deniz araçlarının başlangıç durumları.

        Returns:
            ``MaritimeMissionSummary`` özet raporu.
        """
        rng = np.random.default_rng(self.seed)

        own = (
            VesselState(
                vessel_id="IDA-01",
                x_m=0.0,
                y_m=0.0,
                heading_rad=0.0,
                speed_mps=12.0,
                is_civilian=False,
            )
            if own_start is None
            else VesselState(
                vessel_id=own_start.vessel_id,
                x_m=own_start.x_m,
                y_m=own_start.y_m,
                heading_rad=own_start.heading_rad,
                speed_mps=own_start.speed_mps,
                is_civilian=own_start.is_civilian,
            )
        )
        nominal_speed = own.speed_mps

        wp_list: List[Tuple[float, float]] = (
            [(650.0, 0.0), (1250.0, 180.0)] if waypoints is None else list(waypoints)
        )
        if not wp_list:
            raise ValueError("En az bir devriye yol noktası (waypoint) gereklidir.")

        ships: List[VesselState] = (
            [
                VesselState(
                    vessel_id="SIVIL-TR-01",
                    x_m=480.0,
                    y_m=-400.0,
                    heading_rad=math.pi / 2.0,
                    speed_mps=10.0,
                    is_civilian=True,
                )
            ]
            if traffic is None
            else [
                VesselState(
                    vessel_id=s.vessel_id,
                    x_m=s.x_m,
                    y_m=s.y_m,
                    heading_rad=s.heading_rad,
                    speed_mps=s.speed_mps,
                    is_civilian=s.is_civilian,
                )
                for s in traffic
            ]
        )

        self.last_maneuver_log = []
        self.last_own_trajectory = [(own.x_m, own.y_m)]

        wp_idx = 0
        min_distance_m = (
            min(math.hypot(s.x_m - own.x_m, s.y_m - own.y_m) for s in ships)
            if ships
            else float("inf")
        )
        colregs_maneuvers = 0
        reached_goal = False
        steps_executed = 0

        for step in range(1, self.max_steps + 1):
            time_s = step * self.dt_s
            steps_executed = step

            # Aktif yol noktasına nominal pruva açısı
            wp_x, wp_y = wp_list[wp_idx]
            nominal_heading = math.atan2(wp_y - own.y_m, wp_x - own.x_m)

            # Salınımı önlemek için önce nominal yol noktası rotasında COLREGs kontrolü
            nominal_probe = VesselState(
                vessel_id=own.vessel_id,
                x_m=own.x_m,
                y_m=own.y_m,
                heading_rad=nominal_heading,
                speed_mps=nominal_speed,
                is_civilian=own.is_civilian,
            )

            delta_nom, speed_nom = self.controller.compute_maneuver(
                nominal_probe, ships, nominal_speed_mps=nominal_speed
            )
            delta_cur, speed_cur = self.controller.compute_maneuver(
                own, ships, nominal_speed_mps=nominal_speed
            )

            if delta_cur != 0.0:
                desired_heading = _wrap_angle(own.heading_rad + delta_cur)
                desired_speed = speed_cur
                active_delta = delta_cur
                probe_used = own
            elif delta_nom != 0.0:
                desired_heading = _wrap_angle(nominal_heading + delta_nom)
                desired_speed = speed_nom
                active_delta = delta_nom
                probe_used = nominal_probe
            else:
                desired_heading = nominal_heading
                desired_speed = nominal_speed
                active_delta = 0.0
                probe_used = nominal_probe

            if active_delta != 0.0:
                colregs_maneuvers += 1
                # En kritik tehdidi logla
                for tgt in ships:
                    enc = classify_colregs_encounter(
                        probe_used, tgt, safe_cpa_m=self.safe_cpa_m
                    )
                    if enc != EncounterType.SAFE:
                        cpa_val, tcpa_val = compute_cpa(probe_used, tgt)
                        self.last_maneuver_log.append(
                            ManeuverLogEntry(
                                step=step,
                                time_s=time_s,
                                target_id=tgt.vessel_id,
                                encounter=enc,
                                cpa_m=cpa_val,
                                tcpa_s=tcpa_val,
                                delta_heading_deg=math.degrees(active_delta),
                                target_speed_mps=desired_speed,
                            )
                        )
                        break

            # Dümen dönüş hızı kısıtı altında pruva güncellemesi
            heading_err = _wrap_angle(desired_heading - own.heading_rad)
            max_step_turn = self.max_yaw_rate_rad_s * self.dt_s
            applied_turn = max(-max_step_turn, min(max_step_turn, heading_err))
            own.heading_rad = _wrap_angle(own.heading_rad + applied_turn)
            own.speed_mps = desired_speed

            # Dalga/akıntı sürüklenmesi ile konum güncellemesi
            drift_x, drift_y = self._wave_drift(time_s, rng)
            own.x_m += (own.vx_mps + drift_x) * self.dt_s
            own.y_m += (own.vy_mps + drift_y) * self.dt_s
            self.last_own_trajectory.append((own.x_m, own.y_m))

            # Hedef gemilerin hareketi
            for ship in ships:
                ship.x_m += ship.vx_mps * self.dt_s
                ship.y_m += ship.vy_mps * self.dt_s

            # Anlık minimum ayrılma mesafesini güncelle
            if ships:
                step_min_dist = min(
                    math.hypot(s.x_m - own.x_m, s.y_m - own.y_m) for s in ships
                )
                if step_min_dist < min_distance_m:
                    min_distance_m = step_min_dist

            # Yol noktası varış kontrolü
            dist_to_wp = math.hypot(wp_x - own.x_m, wp_y - own.y_m)
            if dist_to_wp <= self.waypoint_tolerance_m:
                wp_idx += 1
                if wp_idx >= len(wp_list):
                    reached_goal = True
                    break

        collision_free = bool(min_distance_m >= self.collision_radius_m)
        return MaritimeMissionSummary(
            steps=steps_executed,
            min_cpa_m=float(min_distance_m),
            colregs_maneuvers=colregs_maneuvers,
            reached_goal=reached_goal,
            collision_free=collision_free,
        )
