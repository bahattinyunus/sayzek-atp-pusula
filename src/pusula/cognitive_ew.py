"""2. Bilişsel Elektronik Harp (Cognitive Electronic Warfare) Modülü.

Yazılım Tanımlı Radyo (SDR) akışları için sentetik IQ sinyal üretimi,
kör spektrum analizi (unknown-unknown tehdit tespiti), pekiştirmeli öğrenme (RL)
tabanlı otonom karşı tedbir seçimi ve FHSS frekans atlama tahmini içerir.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Sequence, Tuple
import numpy as np


class SignalModulation(str, Enum):
    BPSK = "BPSK"
    QPSK = "QPSK"
    LFM_CHIRP = "LFM_CHIRP"
    FHSS = "FHSS"
    PULSE_RADAR = "PULSE_RADAR"
    UNKNOWN_UNKNOWN = "UNKNOWN_UNKNOWN"


class CountermeasureTactic(str, Enum):
    PASSIVE_LISTEN = "PASSIVE_LISTEN"
    SPOT_JAMMING = "SPOT_JAMMING"
    BARRAGE_NOISE = "BARRAGE_NOISE"
    SWEEP_JAMMING = "SWEEP_JAMMING"
    DRFM_DECEPTION = "DRFM_DECEPTION"


@dataclass(frozen=True)
class SpectrumAnalysisResult:
    """Kör RF spektrum analizi çıktısı."""

    predicted_modulation: SignalModulation
    is_unknown_threat: bool
    confidence: float
    dominant_freq_hz: float
    occupied_bandwidth_hz: float
    spectral_entropy: float
    papr_db: float
    anomaly_score: float


class SyntheticRFGenerator:
    """Eğitim ve doğrulama amaçlı sentetik temel bant (baseband) IQ sinyal üreteci."""

    def __init__(self, sample_rate_hz: float = 1e6, seed: int = 42) -> None:
        self.sample_rate_hz = sample_rate_hz
        self.rng = np.random.default_rng(seed)

    def _add_awgn(self, signal: np.ndarray, snr_db: float) -> np.ndarray:
        sig_power = float(np.mean(np.abs(signal) ** 2))
        snr_linear = 10.0 ** (snr_db / 10.0)
        noise_power = sig_power / max(snr_linear, 1e-9)
        noise = np.sqrt(noise_power / 2.0) * (
            self.rng.standard_normal(signal.shape) + 1j * self.rng.standard_normal(signal.shape)
        )
        return (signal + noise).astype(np.complex64)

    def generate(
        self,
        modulation: SignalModulation,
        num_samples: int = 2048,
        snr_db: float = 15.0,
        carrier_offset_hz: float = 50_000.0,
    ) -> np.ndarray:
        t = np.arange(num_samples, dtype=np.float64) / self.sample_rate_hz

        if modulation == SignalModulation.BPSK:
            sps = 16
            n_sym = int(np.ceil(num_samples / sps))
            symbols = self.rng.choice([-1.0, 1.0], size=n_sym)
            base = np.repeat(symbols, sps)[:num_samples]
            sig = base * np.exp(1j * 2.0 * np.pi * carrier_offset_hz * t)

        elif modulation == SignalModulation.QPSK:
            sps = 16
            n_sym = int(np.ceil(num_samples / sps))
            constellation = np.array([1 + 1j, 1 - 1j, -1 + 1j, -1 - 1j]) / np.sqrt(2.0)
            symbols = self.rng.choice(constellation, size=n_sym)
            base = np.repeat(symbols, sps)[:num_samples]
            sig = base * np.exp(1j * 2.0 * np.pi * carrier_offset_hz * t)

        elif modulation == SignalModulation.LFM_CHIRP:
            bw = self.sample_rate_hz * 0.35
            duration = num_samples / self.sample_rate_hz
            k = bw / duration
            phase = 2.0 * np.pi * (-bw / 2.0 * t + 0.5 * k * (t**2))
            sig = np.exp(1j * phase)

        elif modulation == SignalModulation.FHSS:
            n_hops = 8
            hop_len = num_samples // n_hops
            freqs = self.rng.choice(
                np.linspace(-0.35 * self.sample_rate_hz, 0.35 * self.sample_rate_hz, 16),
                size=n_hops,
                replace=True,
            )
            sig = np.zeros(num_samples, dtype=np.complex128)
            for idx, f_hop in enumerate(freqs):
                start = idx * hop_len
                end = min((idx + 1) * hop_len, num_samples)
                sig[start:end] = np.exp(1j * 2.0 * np.pi * f_hop * t[start:end])

        elif modulation == SignalModulation.PULSE_RADAR:
            sig = np.zeros(num_samples, dtype=np.complex128)
            pri = 256
            pw = 24
            for start in range(0, num_samples, pri):
                end = min(start + pw, num_samples)
                sig[start:end] = 3.0 * np.exp(1j * 2.0 * np.pi * carrier_offset_hz * t[start:end])

        else:  # UNKNOWN_UNKNOWN: kaotik çoklu-ton + rastgele darbe birleşimi
            f1 = 0.17 * self.sample_rate_hz
            f2 = -0.29 * self.sample_rate_hz
            am = 1.0 + 0.8 * np.sin(2.0 * np.pi * 4200.0 * t)
            burst = (np.sin(2.0 * np.pi * 1500.0 * t) > 0.3).astype(np.float64)
            sig = burst * am * (
                np.exp(1j * 2.0 * np.pi * f1 * t) + 0.9 * np.exp(1j * 2.0 * np.pi * f2 * t)
            )

        return self._add_awgn(sig, snr_db=snr_db)


class BlindSpectrumAnalyzer:
    """Kör (blind) RF sinyallerini spektral özniteliklerle sınıflandıran ve bilinmeyen tehditleri işaretleyen analizör."""

    def __init__(self, sample_rate_hz: float = 1e6) -> None:
        self.sample_rate_hz = sample_rate_hz

    def analyze(self, iq_samples: np.ndarray) -> SpectrumAnalysisResult:
        x = np.asarray(iq_samples, dtype=np.complex128)
        n = x.size
        if n < 64:
            raise ValueError("Analiz için en az 64 IQ örneği gereklidir.")

        window = np.hanning(n)
        spec = np.fft.fftshift(np.fft.fft(x * window))
        psd = np.abs(spec) ** 2
        psd_norm = psd / max(float(np.sum(psd)), 1e-12)
        freqs = np.fft.fftshift(np.fft.fftfreq(n, d=1.0 / self.sample_rate_hz))

        dominant_freq_hz = float(freqs[int(np.argmax(psd))])

        # 90% güç bant genişliği
        cum_power = np.cumsum(psd_norm)
        low_idx = int(np.searchsorted(cum_power, 0.05))
        high_idx = int(np.searchsorted(cum_power, 0.95))
        occupied_bw = float(abs(freqs[min(high_idx, n - 1)] - freqs[min(low_idx, n - 1)]))

        # Normalize spektral entropi [0, 1]
        entropy = float(-np.sum(psd_norm * np.log2(psd_norm + 1e-12)) / np.log2(n))

        # PAPR (dB)
        power_inst = np.abs(x) ** 2
        mean_power = float(np.mean(power_inst))
        peak_power = float(np.max(power_inst))
        papr_db = float(10.0 * np.log10(peak_power / max(mean_power, 1e-12)))

        # Anlık genlik değişim katsayısı (duty cycle / darbe tespiti için)
        amp = np.abs(x)
        amp_cv = float(np.std(amp) / max(float(np.mean(amp)), 1e-9))

        # Zaman-frekans dilimleri arası tepe frekans değişimi (FHSS & Chirp tespiti için)
        n_slices = 8
        slice_len = n // n_slices
        slice_peaks: List[float] = []
        for i in range(n_slices):
            seg = x[i * slice_len : (i + 1) * slice_len]
            seg_fft = np.fft.fftshift(np.fft.fft(seg * np.hanning(slice_len)))
            seg_freqs = np.fft.fftshift(np.fft.fftfreq(slice_len, d=1.0 / self.sample_rate_hz))
            slice_peaks.append(float(seg_freqs[int(np.argmax(np.abs(seg_fft)))]))

        peak_diffs = np.diff(slice_peaks)
        freq_monotonicity = float(np.mean(peak_diffs > 0)) if peak_diffs.size > 0 else 0.0
        freq_std_ratio = float(np.std(slice_peaks) / self.sample_rate_hz)

        # Kural + öznitelik tabanlı sınıflandırma ve unknown-unknown anomali skoru
        anomaly_score = 0.0
        if papr_db > 8.5 and amp_cv > 0.75 and occupied_bw < 0.25 * self.sample_rate_hz:
            pred = SignalModulation.PULSE_RADAR
            conf = 0.88
        elif freq_monotonicity >= 0.75 and freq_std_ratio > 0.06:
            pred = SignalModulation.LFM_CHIRP
            conf = 0.90
        elif freq_std_ratio > 0.08 and amp_cv < 0.55:
            pred = SignalModulation.FHSS
            conf = 0.84
        elif occupied_bw < 0.25 * self.sample_rate_hz and amp_cv < 0.45:
            # BPSK vs QPSK ayrımı için faz dağılımı varyansı
            phase_diff = np.angle(x[1:] * np.conj(x[:-1]))
            quad_score = float(np.mean(np.abs(np.sin(2.0 * phase_diff))))
            pred = SignalModulation.QPSK if quad_score > 0.55 else SignalModulation.BPSK
            conf = 0.80
        else:
            pred = SignalModulation.UNKNOWN_UNKNOWN
            conf = 0.45
            anomaly_score = min(1.0, 0.65 + 0.35 * amp_cv)

        is_unknown = pred == SignalModulation.UNKNOWN_UNKNOWN or anomaly_score >= 0.65
        return SpectrumAnalysisResult(
            predicted_modulation=pred,
            is_unknown_threat=is_unknown,
            confidence=round(conf, 3),
            dominant_freq_hz=round(dominant_freq_hz, 1),
            occupied_bandwidth_hz=round(occupied_bw, 1),
            spectral_entropy=round(entropy, 4),
            papr_db=round(papr_db, 2),
            anomaly_score=round(anomaly_score, 3),
        )


class CognitiveJammerAgent:
    """Bilinmeyen radar/haberleşme tehditlerine karşı UCB1 tabanlı pekiştirmeli öğrenme karşı tedbir ajanı."""

    TACTICS: Tuple[CountermeasureTactic, ...] = (
        CountermeasureTactic.PASSIVE_LISTEN,
        CountermeasureTactic.SPOT_JAMMING,
        CountermeasureTactic.BARRAGE_NOISE,
        CountermeasureTactic.SWEEP_JAMMING,
        CountermeasureTactic.DRFM_DECEPTION,
    )

    def __init__(self, exploration_c: float = 1.4) -> None:
        self.exploration_c = exploration_c
        self._counts: Dict[Tuple[SignalModulation, CountermeasureTactic], int] = {}
        self._values: Dict[Tuple[SignalModulation, CountermeasureTactic], float] = {}
        self._threat_totals: Dict[SignalModulation, int] = {}

    def select_tactic(self, threat: SignalModulation) -> CountermeasureTactic:
        total = self._threat_totals.get(threat, 0)
        for tactic in self.TACTICS:
            if self._counts.get((threat, tactic), 0) == 0:
                return tactic

        best_tactic = self.TACTICS[0]
        best_ucb = -1e9
        for tactic in self.TACTICS:
            key = (threat, tactic)
            n_k = self._counts[key]
            q_k = self._values[key]
            ucb = q_k + self.exploration_c * np.sqrt(np.log(max(total, 1)) / n_k)
            if ucb > best_ucb:
                best_ucb = float(ucb)
                best_tactic = tactic
        return best_tactic

    def update(self, threat: SignalModulation, tactic: CountermeasureTactic, reward: float) -> None:
        key = (threat, tactic)
        n_k = self._counts.get(key, 0) + 1
        old_q = self._values.get(key, 0.0)
        self._counts[key] = n_k
        self._values[key] = old_q + (reward - old_q) / n_k
        self._threat_totals[threat] = self._threat_totals.get(threat, 0) + 1

    def best_known_tactic(self, threat: SignalModulation) -> CountermeasureTactic:
        return max(
            self.TACTICS,
            key=lambda t: self._values.get((threat, t), -1.0),
        )


def simulate_ew_engagement_reward(
    threat: SignalModulation,
    tactic: CountermeasureTactic,
    rng: np.random.Generator,
) -> float:
    """Sentetik EH etkileşim ortamı: seçilen taktiğin etkinliğini [0, 1] aralığında döndürür."""
    effectiveness_table: Dict[SignalModulation, Dict[CountermeasureTactic, float]] = {
        SignalModulation.PULSE_RADAR: {
            CountermeasureTactic.DRFM_DECEPTION: 0.92,
            CountermeasureTactic.SPOT_JAMMING: 0.68,
            CountermeasureTactic.SWEEP_JAMMING: 0.55,
            CountermeasureTactic.BARRAGE_NOISE: 0.45,
            CountermeasureTactic.PASSIVE_LISTEN: 0.15,
        },
        SignalModulation.LFM_CHIRP: {
            CountermeasureTactic.DRFM_DECEPTION: 0.88,
            CountermeasureTactic.SWEEP_JAMMING: 0.78,
            CountermeasureTactic.BARRAGE_NOISE: 0.52,
            CountermeasureTactic.SPOT_JAMMING: 0.30,
            CountermeasureTactic.PASSIVE_LISTEN: 0.15,
        },
        SignalModulation.FHSS: {
            CountermeasureTactic.BARRAGE_NOISE: 0.80,
            CountermeasureTactic.SWEEP_JAMMING: 0.76,
            CountermeasureTactic.SPOT_JAMMING: 0.25,
            CountermeasureTactic.DRFM_DECEPTION: 0.35,
            CountermeasureTactic.PASSIVE_LISTEN: 0.20,
        },
        SignalModulation.BPSK: {
            CountermeasureTactic.SPOT_JAMMING: 0.90,
            CountermeasureTactic.BARRAGE_NOISE: 0.60,
            CountermeasureTactic.SWEEP_JAMMING: 0.45,
            CountermeasureTactic.DRFM_DECEPTION: 0.40,
            CountermeasureTactic.PASSIVE_LISTEN: 0.15,
        },
        SignalModulation.QPSK: {
            CountermeasureTactic.SPOT_JAMMING: 0.88,
            CountermeasureTactic.BARRAGE_NOISE: 0.62,
            CountermeasureTactic.SWEEP_JAMMING: 0.45,
            CountermeasureTactic.DRFM_DECEPTION: 0.42,
            CountermeasureTactic.PASSIVE_LISTEN: 0.15,
        },
        SignalModulation.UNKNOWN_UNKNOWN: {
            CountermeasureTactic.SWEEP_JAMMING: 0.75,
            CountermeasureTactic.BARRAGE_NOISE: 0.70,
            CountermeasureTactic.PASSIVE_LISTEN: 0.50,
            CountermeasureTactic.DRFM_DECEPTION: 0.40,
            CountermeasureTactic.SPOT_JAMMING: 0.30,
        },
    }
    base = effectiveness_table[threat][tactic]
    noise = float(rng.normal(0.0, 0.05))
    return float(np.clip(base + noise, 0.0, 1.0))


class FHSSPredictor:
    """Frekans atlama (FHSS) kanalları arasındaki geçiş olasılıklarını öğrenip bir sonraki kanalı tahmin eder."""

    def __init__(self, num_channels: int = 16) -> None:
        self.num_channels = num_channels
        self.transitions = np.ones((num_channels, num_channels), dtype=np.float64) * 1e-3

    def fit(self, channel_sequence: Sequence[int]) -> None:
        if len(channel_sequence) < 2:
            raise ValueError("Geçiş öğrenimi için en az 2 kanal gözlemi gereklidir.")
        for cur_ch, nxt_ch in zip(channel_sequence[:-1], channel_sequence[1:]):
            if not (0 <= cur_ch < self.num_channels and 0 <= nxt_ch < self.num_channels):
                raise ValueError("Kanal indeksi sınır dışında.")
            self.transitions[cur_ch, nxt_ch] += 1.0

    def predict_next(self, current_channel: int) -> Tuple[int, float]:
        row = self.transitions[current_channel]
        probs = row / np.sum(row)
        best_next = int(np.argmax(probs))
        return best_next, float(probs[best_next])
