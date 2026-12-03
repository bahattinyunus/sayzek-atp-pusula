"""Elektronik Harp (EH) RF Şelale Spektrogramı ve Elektronik Koruma (EP) Modülü.

Bu modül, temel bant (baseband) IQ örneklerinden STFT tabanlı zaman-frekans
şelale (waterfall) spektrogramı üretir, uyarlanabilir medyan/MAD eşiği ile aktif
spektral tepeleri (karıştırıcı/yayıcı) tespit eder ve Frequency Agility (Frekans
Çevikliği) tabanlı Elektronik Koruma (EP) kanal seçicisi sunar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple
import numpy as np


@dataclass(frozen=True)
class WaterfallResult:
    """STFT tabanlı RF şelale spektrogramı ve tehdit tespit çıktısı."""

    times_s: np.ndarray
    freqs_hz: np.ndarray
    power_db: np.ndarray
    detected_peaks_hz: Tuple[float, ...]
    jammed_band_ratio: float


@dataclass(frozen=True)
class EPPerformanceReport:
    """Frekans çevikliği (EP) ile sabit kanal haberleşme dayanıklılık kıyaslaması."""

    num_packets: int
    static_channel: int
    static_survival_rate: float
    adaptive_ep_survival_rate: float
    survival_gain: float
    channel_switches: int
    jammed_channels_detected: Tuple[int, ...]


def compute_rf_waterfall(
    iq_samples: np.ndarray,
    sample_rate_hz: float = 1e6,
    nfft: int = 256,
    hop_size: int = 128,
    mad_sigma: float = 4.5,
) -> WaterfallResult:
    """IQ sinyalinden STFT zaman-frekans şelale spektrogramı (dB) ve aktif tepe frekanslarını hesaplar.

    Args:
        iq_samples: Karmaşık (complex) temel bant IQ örnekleri.
        sample_rate_hz: Örnekleme hızı (Hz).
        nfft: FFT pencere boyutu.
        hop_size: Ardışık STFT çerçeveleri arasındaki kaydırma adımı (örnek).
        mad_sigma: Medyan + MAD uyarlanabilir tespit eşiği çarpanı.

    Returns:
        WaterfallResult: Zaman/frekans eksenleri, dB güç matrisi, tespit edilen tepeler ve karıştırma oranı.
    """
    x = np.asarray(iq_samples, dtype=np.complex128).ravel()
    if sample_rate_hz <= 0.0:
        raise ValueError("sample_rate_hz pozitif olmalıdır.")
    if nfft < 16:
        raise ValueError("nfft en az 16 olmalıdır.")
    if hop_size < 1:
        raise ValueError("hop_size en az 1 olmalıdır.")
    if x.size < nfft:
        raise ValueError(f"IQ örnek sayısı ({x.size}) nfft ({nfft}) değerinden küçük olamaz.")

    n_frames = 1 + (x.size - nfft) // hop_size
    window = np.hanning(nfft)
    win_norm = float(np.sqrt(np.sum(window**2)))
    if win_norm <= 0.0:
        win_norm = 1.0

    power_db = np.empty((n_frames, nfft), dtype=np.float64)
    for frame_idx in range(n_frames):
        start = frame_idx * hop_size
        segment = x[start : start + nfft] * window
        spectrum = np.fft.fftshift(np.fft.fft(segment, n=nfft)) / win_norm
        power_lin = np.abs(spectrum) ** 2
        power_db[frame_idx] = 10.0 * np.log10(power_lin + 1e-12)

    times_s = (np.arange(n_frames, dtype=np.float64) * hop_size + 0.5 * nfft) / sample_rate_hz
    freqs_hz = np.fft.fftshift(np.fft.fftfreq(nfft, d=1.0 / sample_rate_hz))

    # Uyarlanabilir medyan / MAD eşiği ile karıştırılmış zaman-frekans oranı
    global_med = float(np.median(power_db))
    global_mad = float(np.median(np.abs(power_db - global_med)))
    global_sigma = max(1.4826 * global_mad, 0.25)
    tf_threshold_db = global_med + mad_sigma * global_sigma
    jammed_band_ratio = float(np.mean(power_db > tf_threshold_db))

    # Spektral profil (85. yüzdelik) üzerinden aktif yayıcı/karıştırıcı tepelerini tespit et
    spec_profile_db = np.percentile(power_db, 85, axis=0)
    spec_med = float(np.median(spec_profile_db))
    spec_mad = float(np.median(np.abs(spec_profile_db - spec_med)))
    spec_sigma = max(1.4826 * spec_mad, 0.25)
    peak_threshold_db = spec_med + mad_sigma * spec_sigma

    candidate_bins: List[Tuple[float, int]] = []
    for k in range(1, nfft - 1):
        val = float(spec_profile_db[k])
        if (
            val > peak_threshold_db
            and val >= float(spec_profile_db[k - 1])
            and val >= float(spec_profile_db[k + 1])
        ):
            candidate_bins.append((val, k))

    # Komşu kutucuklarda (min_sep=3 bin) yerel maksimum dışı bastırma (NMS)
    candidate_bins.sort(key=lambda item: item[0], reverse=True)
    selected_bins: List[int] = []
    min_bin_sep = 3
    for _, bin_idx in candidate_bins:
        if all(abs(bin_idx - prev) >= min_bin_sep for prev in selected_bins):
            selected_bins.append(bin_idx)

    selected_bins.sort()
    detected_peaks_hz = tuple(round(float(freqs_hz[b]), 1) for b in selected_bins)

    return WaterfallResult(
        times_s=times_s,
        freqs_hz=freqs_hz,
        power_db=power_db,
        detected_peaks_hz=detected_peaks_hz,
        jammed_band_ratio=round(jammed_band_ratio, 4),
    )


class FrequencyAgilityEP:
    """Elektronik Koruma (EP) uyarlanabilir frekans çevikliği kanal seçicisi.

    Şelale spektrogramı doluluk kestirimlerini kullanarak yüksek girişimli /
    karıştırılmış kanallardan kaçınır ve sabit kanal referansına karşı paket
    hayatta kalma oranını ölçer.
    """

    def __init__(
        self,
        num_channels: int = 8,
        sample_rate_hz: float = 1e6,
        jam_margin_db: float = 6.0,
    ) -> None:
        if num_channels < 2:
            raise ValueError("num_channels en az 2 olmalıdır.")
        if sample_rate_hz <= 0.0:
            raise ValueError("sample_rate_hz pozitif olmalıdır.")

        self.num_channels = num_channels
        self.sample_rate_hz = sample_rate_hz
        self.jam_margin_db = jam_margin_db

        edges = np.linspace(-0.5 * sample_rate_hz, 0.5 * sample_rate_hz, num_channels + 1)
        self.channel_edges_hz: np.ndarray = edges
        self.channel_centers_hz: np.ndarray = 0.5 * (edges[:-1] + edges[1:])

    def channel_interference_db(self, waterfall: WaterfallResult) -> np.ndarray:
        """Her alt kanal için şelale spektrogramından ortalama girişim gücünü (dB) hesaplar."""
        freqs = waterfall.freqs_hz
        # Her kanal için zaman boyunca 85. yüzdelik spektrumun tepe/ortalama gücü
        profile_db = np.percentile(waterfall.power_db, 85, axis=0)
        ch_scores = np.empty(self.num_channels, dtype=np.float64)

        for ch in range(self.num_channels):
            low = self.channel_edges_hz[ch]
            high = self.channel_edges_hz[ch + 1]
            if ch == self.num_channels - 1:
                mask = (freqs >= low) & (freqs <= high)
            else:
                mask = (freqs >= low) & (freqs < high)
            if not np.any(mask):
                ch_scores[ch] = float(np.median(profile_db))
            else:
                # Dar bantlı spot karıştırıcıyı yakalamak için kanal içi tepe + ortalama karışımı
                sub = profile_db[mask]
                ch_scores[ch] = 0.65 * float(np.max(sub)) + 0.35 * float(np.mean(sub))
        return ch_scores

    def detect_jammed_channels(self, waterfall: WaterfallResult) -> Tuple[int, ...]:
        """Gürültü tabanına göre karıştırılmış olduğu tespit edilen kanal indekslerini döndürür."""
        scores = self.channel_interference_db(waterfall)
        floor_db = float(np.median(scores))
        jammed = [int(i) for i, val in enumerate(scores) if val > floor_db + self.jam_margin_db]
        return tuple(jammed)

    def select_channel(
        self,
        waterfall: WaterfallResult,
        exclude_channels: Optional[Sequence[int]] = None,
    ) -> int:
        """Şelale doluluk kestirimine göre en temiz (en düşük girişimli) kanalı seçer."""
        scores = self.channel_interference_db(waterfall).copy()
        if exclude_channels:
            for ch in exclude_channels:
                if 0 <= ch < self.num_channels:
                    scores[ch] = np.inf
        return int(np.argmin(scores))

    def evaluate_antijam_survival(
        self,
        num_packets: int = 40,
        static_channel: int = 2,
        jammed_channels: Optional[Sequence[int]] = None,
        sweep_jammer: bool = True,
        jammer_power_db: float = 18.0,
        samples_per_slot: int = 1024,
        nfft: int = 256,
        hop_size: int = 128,
        seed: int = 42,
    ) -> EPPerformanceReport:
        """Karıştırma altında uyarlanabilir EP kanal seçimi ile sabit kanal başarımını kıyaslar."""
        if not (0 <= static_channel < self.num_channels):
            raise ValueError("static_channel geçerli kanal aralığında olmalıdır.")
        if num_packets < 1:
            raise ValueError("num_packets en az 1 olmalıdır.")

        rng = np.random.default_rng(seed)
        base_jammed = (
            [static_channel, (static_channel + 3) % self.num_channels]
            if jammed_channels is None
            else [int(c) % self.num_channels for c in jammed_channels]
        )

        t = np.arange(samples_per_slot, dtype=np.float64) / self.sample_rate_hz
        jam_amp = 10.0 ** (jammer_power_db / 20.0)

        static_survived = 0
        adaptive_survived = 0
        channel_switches = 0
        prev_ep_channel: Optional[int] = None
        detected_jammed_union: set[int] = set()

        for pkt_idx in range(num_packets):
            active_jammed = set(base_jammed)
            if sweep_jammer:
                swept_ch = (pkt_idx // 5) % self.num_channels
                active_jammed.add(swept_ch)

            # Sentetik AWGN + aktif karıştırıcı tonları
            noise = (
                rng.standard_normal(samples_per_slot) + 1j * rng.standard_normal(samples_per_slot)
            ) / np.sqrt(2.0)
            iq = noise.astype(np.complex128)
            for ch in active_jammed:
                f_jam = float(self.channel_centers_hz[ch])
                phase0 = float(rng.uniform(0.0, 2.0 * np.pi))
                iq += jam_amp * np.exp(1j * (2.0 * np.pi * f_jam * t + phase0))

            wf = compute_rf_waterfall(
                iq,
                sample_rate_hz=self.sample_rate_hz,
                nfft=nfft,
                hop_size=hop_size,
            )
            detected_now = self.detect_jammed_channels(wf)
            detected_jammed_union.update(detected_now)

            chosen_ch = self.select_channel(wf)
            if prev_ep_channel is not None and chosen_ch != prev_ep_channel:
                channel_switches += 1
            prev_ep_channel = chosen_ch

            if static_channel not in active_jammed:
                static_survived += 1
            if chosen_ch not in active_jammed:
                adaptive_survived += 1

        static_rate = static_survived / float(num_packets)
        adaptive_rate = adaptive_survived / float(num_packets)
        return EPPerformanceReport(
            num_packets=num_packets,
            static_channel=static_channel,
            static_survival_rate=round(static_rate, 4),
            adaptive_ep_survival_rate=round(adaptive_rate, 4),
            survival_gain=round(adaptive_rate - static_rate, 4),
            channel_switches=channel_switches,
            jammed_channels_detected=tuple(sorted(detected_jammed_union)),
        )
