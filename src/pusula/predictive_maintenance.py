"""Uçta Kestirimci Bakım (PHM) ve Kalan Faydalı Ömür (RUL) Kestirimi Modülü.

Bu modül, insansız savunma platformları (İHA/İDA/İKA) için tahrik sistemi ve
batarya telemetrisini uçta (edge) analiz ederek anlık sağlık indeksi (Health Index),
doğrusal bozunma eğimi tabanlı kalan faydalı ömür (RUL) tahmini ve bakım/RTB
(Üsse Dönüş) kararları üretir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence
import numpy as np


@dataclass(frozen=True)
class PlatformTelemetrySample:
    """Platform tahrik ve güç alt sistemine ait tek bir uçuş döngüsü telemetri örneği."""

    cycle: int
    vibration_rms_g: float
    motor_temp_c: float
    battery_voltage_v: float
    current_a: float


@dataclass(frozen=True)
class PHMStatus:
    """Kestirimci bakım (PHM) sağlık değerlendirmesi ve karar çıktısı."""

    health_index: float
    estimated_rul_cycles: float
    anomaly_flags: List[str]
    maintenance_action: str


class PropulsionPHMEngine:
    """Tahrik ve batarya telemetrisi üzerinden sağlık indeksi ve RUL kestirimi yapan motor."""

    RUL_FAILURE_THRESHOLD: float = 0.20
    MAX_RUL_CYCLES: float = 500.0

    def __init__(
        self,
        vib_limit_g: float = 4.5,
        temp_limit_c: float = 95.0,
        min_voltage_v: float = 21.0,
        trend_window: int = 15,
    ) -> None:
        if vib_limit_g <= 0.0:
            raise ValueError("vib_limit_g pozitif olmalıdır.")
        if temp_limit_c <= 0.0:
            raise ValueError("temp_limit_c pozitif olmalıdır.")
        if min_voltage_v <= 0.0:
            raise ValueError("min_voltage_v pozitif olmalıdır.")
        if trend_window < 2:
            raise ValueError("trend_window en az 2 olmalıdır.")

        self.vib_limit_g = float(vib_limit_g)
        self.temp_limit_c = float(temp_limit_c)
        self.min_voltage_v = float(min_voltage_v)
        self.trend_window = int(trend_window)

        # Nominal referans taban değerleri (sağlıklı başlangıç çalışma noktası)
        self._vib_nominal_g = min(0.5, 0.2 * self.vib_limit_g)
        self._temp_nominal_c = min(45.0, 0.5 * self.temp_limit_c)
        self._voltage_nominal_v = max(self.min_voltage_v + 4.2, self.min_voltage_v * 1.2)

    def _compute_sample_health(self, sample: PlatformTelemetrySample) -> float:
        """Tek bir telemetri örneğinin alt sistem paylarından [0, 1] sağlık indeksini hesaplar."""
        vib_span = max(self.vib_limit_g - self._vib_nominal_g, 1e-6)
        temp_span = max(self.temp_limit_c - self._temp_nominal_c, 1e-6)
        volt_span = max(self._voltage_nominal_v - self.min_voltage_v, 1e-6)

        vib_margin = float(np.clip((self.vib_limit_g - sample.vibration_rms_g) / vib_span, 0.0, 1.0))
        temp_margin = float(np.clip((self.temp_limit_c - sample.motor_temp_c) / temp_span, 0.0, 1.0))
        volt_margin = float(np.clip((sample.battery_voltage_v - self.min_voltage_v) / volt_span, 0.0, 1.0))

        weighted_mean = 0.40 * vib_margin + 0.35 * temp_margin + 0.25 * volt_margin
        worst_margin = min(vib_margin, temp_margin, volt_margin)
        health = 0.50 * weighted_mean + 0.50 * worst_margin
        return float(np.clip(health, 0.0, 1.0))

    def _estimate_rul(self, recent_samples: Sequence[PlatformTelemetrySample], current_health: float) -> float:
        """Son sağlık indeksleri üzerine doğrusal eğim oturtarak RUL (döngü) tahmini yapar."""
        if current_health <= self.RUL_FAILURE_THRESHOLD:
            return 0.0

        remaining_health = current_health - self.RUL_FAILURE_THRESHOLD
        if len(recent_samples) < 2:
            return float(min(remaining_health / 0.002, self.MAX_RUL_CYCLES))

        health_series = np.array(
            [self._compute_sample_health(s) for s in recent_samples],
            dtype=np.float64,
        )
        cycles = np.array([float(s.cycle) for s in recent_samples], dtype=np.float64)
        if np.ptp(cycles) <= 0.0:
            cycles = np.arange(len(recent_samples), dtype=np.float64)

        x_centered = cycles - np.mean(cycles)
        denom = float(np.dot(x_centered, x_centered))
        if denom <= 1e-12:
            return float(min(remaining_health / 0.002, self.MAX_RUL_CYCLES))

        y_centered = health_series - np.mean(health_series)
        slope = float(np.dot(x_centered, y_centered) / denom)

        if slope >= -1e-4:
            return float(self.MAX_RUL_CYCLES)

        rul = remaining_health / (-slope)
        return float(np.clip(rul, 0.0, self.MAX_RUL_CYCLES))

    def assess(self, history: Sequence[PlatformTelemetrySample]) -> PHMStatus:
        """Telemetri geçmişini değerlendirerek sağlık indeksi, RUL, anormallik bayrakları ve aksiyonu döndürür.

        Args:
            history: Kronolojik sıradaki telemetri örnekleri dizisi.

        Returns:
            PHMStatus değerlendirme sonucu.

        Raises:
            ValueError: Telemetri geçmişi boşsa.
        """
        if not history:
            raise ValueError("Telemetri geçmişi boş olamaz.")

        latest = history[-1]
        health_index = self._compute_sample_health(latest)
        recent = history[-self.trend_window :]
        estimated_rul_cycles = self._estimate_rul(recent, health_index)

        anomaly_flags: List[str] = []
        if latest.vibration_rms_g >= self.vib_limit_g:
            anomaly_flags.append("HIGH_VIBRATION")
        if latest.motor_temp_c >= self.temp_limit_c:
            anomaly_flags.append("OVER_TEMPERATURE")
        if latest.battery_voltage_v <= self.min_voltage_v:
            anomaly_flags.append("VOLTAGE_SAG")

        if health_index < 0.35 or len(anomaly_flags) > 0:
            maintenance_action = "RTB_IMMEDIATE"
        elif health_index < 0.65 or estimated_rul_cycles < 25.0:
            maintenance_action = "SCHEDULE_INSPECTION"
        else:
            maintenance_action = "NOMINAL"

        return PHMStatus(
            health_index=round(health_index, 4),
            estimated_rul_cycles=round(estimated_rul_cycles, 2),
            anomaly_flags=anomaly_flags,
            maintenance_action=maintenance_action,
        )


def simulate_uav_degradation_profile(
    cycles: int = 80,
    seed: int = 42,
) -> List[PlatformTelemetrySample]:
    """Belirtilen uçuş döngüsü boyunca kademeli bozunma gösteren İHA tahrik/batarya telemetrisi üretir.

    Args:
        cycles: Simüle edilecek uçuş döngüsü sayısı.
        seed: Tekrarlanabilir rastgele gürültü tohumu.

    Returns:
        PlatformTelemetrySample listesi.

    Raises:
        ValueError: cycles 1'den küçükse.
    """
    if cycles < 1:
        raise ValueError("cycles en az 1 olmalıdır.")

    rng = np.random.default_rng(seed)
    samples: List[PlatformTelemetrySample] = []

    denom = max(cycles - 1, 1)
    for idx in range(cycles):
        progress = idx / denom
        # Rulman aşınması ve batarya iç direnç artışı nedeniyle ivmelenen bozunma profili
        accel = progress**2.1

        vib = 0.55 + 1.15 * progress + 3.25 * accel + float(rng.normal(0.0, 0.012))
        temp = 46.0 + 16.0 * progress + 38.0 * accel + float(rng.normal(0.0, 0.12))
        volt = 25.05 - 1.30 * progress - 3.20 * accel + float(rng.normal(0.0, 0.015))
        current = 18.2 + 3.8 * progress + 8.5 * accel + float(rng.normal(0.0, 0.08))

        samples.append(
            PlatformTelemetrySample(
                cycle=idx + 1,
                vibration_rms_g=round(max(0.1, vib), 3),
                motor_temp_c=round(max(20.0, temp), 2),
                battery_voltage_v=round(max(16.0, volt), 3),
                current_a=round(max(1.0, current), 2),
            )
        )

    return samples
