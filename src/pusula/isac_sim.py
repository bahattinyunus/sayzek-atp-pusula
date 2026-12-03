"""ISAC (Integrated Sensing and Communications) OFDM Simülatörü Modülü.

Tek bir QPSK-OFDM dalga formunu hem yüksek hızlı taktik veri haberleşmesi
hem de eşzamanlı radar menzil kestirimi (matched-filter / IFFT menzil profili)
için kullanan çift işlevli RF benzetim altyapısını sağlar.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

SPEED_OF_LIGHT_M_S: float = 299_792_458.0


@dataclass(frozen=True)
class ISACConfig:
    """OFDM-ISAC dalga formu ve kanal yapılandırma parametreleri."""

    num_subcarriers: int = 256
    subcarrier_spacing_hz: float = 120_000.0
    num_ofdm_symbols: int = 16
    cp_ratio: float = 0.125
    comm_snr_db: float = 18.0
    sensing_snr_db: float = 15.0
    oversampling_factor: int = 8
    seed: int = 42

    def __post_init__(self) -> None:
        if self.num_subcarriers < 16 or (self.num_subcarriers & (self.num_subcarriers - 1)) != 0:
            raise ValueError("num_subcarriers en az 16 ve 2'nin kuvveti olmalıdır.")
        if self.subcarrier_spacing_hz <= 0.0:
            raise ValueError("subcarrier_spacing_hz pozitif olmalıdır.")
        if self.num_ofdm_symbols < 1:
            raise ValueError("num_ofdm_symbols en az 1 olmalıdır.")
        if not (0.0 <= self.cp_ratio < 1.0):
            raise ValueError("cp_ratio [0, 1) aralığında olmalıdır.")
        if self.oversampling_factor < 1:
            raise ValueError("oversampling_factor en az 1 olmalıdır.")


@dataclass(frozen=True)
class ISACResult:
    """Eşzamanlı haberleşme ve radar algılama (ISAC) benzetim çıktısı."""

    ber: float
    throughput_mbps: float
    true_range_m: float
    estimated_range_m: float
    range_error_m: float
    sensing_snr_db: float


class OFDMISACSimulator:
    """QPSK-OFDM tabanlı çift işlevli haberleşme ve radar menzil kestirim simülatörü."""

    def __init__(self, config: ISACConfig | None = None) -> None:
        self.config = config if config is not None else ISACConfig()
        self.rng = np.random.default_rng(self.config.seed)

    @property
    def bandwidth_hz(self) -> float:
        """Toplam OFDM işgal bant genişliği (Hz)."""
        return float(self.config.num_subcarriers * self.config.subcarrier_spacing_hz)

    @property
    def range_resolution_m(self) -> float:
        """Temel radar menzil çözünürlüğü (ΔR = c / (2B), metre)."""
        return float(SPEED_OF_LIGHT_M_S / (2.0 * self.bandwidth_hz))

    @property
    def max_unambiguous_range_m(self) -> float:
        """Belirsiz olmayan azami radar menzili (R_max = c / (2Δf), metre)."""
        return float(SPEED_OF_LIGHT_M_S / (2.0 * self.config.subcarrier_spacing_hz))

    def _add_complex_awgn(self, signal: np.ndarray, snr_db: float) -> np.ndarray:
        sig_power = float(np.mean(np.abs(signal) ** 2))
        snr_linear = 10.0 ** (snr_db / 10.0)
        noise_power = sig_power / max(snr_linear, 1e-12)
        noise = np.sqrt(noise_power / 2.0) * (
            self.rng.standard_normal(signal.shape)
            + 1j * self.rng.standard_normal(signal.shape)
        )
        return signal + noise

    @staticmethod
    def _modulate_qpsk(bits: np.ndarray) -> np.ndarray:
        """Gray kodlu birim güçlü QPSK modülasyonu."""
        i_comp = 1.0 - 2.0 * bits[..., 0]
        q_comp = 1.0 - 2.0 * bits[..., 1]
        return (i_comp + 1j * q_comp) / np.sqrt(2.0)

    @staticmethod
    def _demodulate_qpsk(symbols: np.ndarray) -> np.ndarray:
        """QPSK sert karar (hard-decision) demodülasyonu."""
        b0 = (np.real(symbols) < 0.0).astype(np.int8)
        b1 = (np.imag(symbols) < 0.0).astype(np.int8)
        return np.stack([b0, b1], axis=-1)

    def simulate(
        self,
        target_range_m: float,
        comm_snr_db: float | None = None,
        sensing_snr_db: float | None = None,
    ) -> ISACResult:
        """Tek bir QPSK-OFDM çerçevesiyle eşzamanlı haberleşme ve hedef menzil kestirimi yapar.

        Args:
            target_range_m: Hedefin gerçek mesafesi (metre).
            comm_snr_db: Haberleşme kanalı SNR değeri (dB); None ise yapılandırmadan alınır.
            sensing_snr_db: Radar yansıma kanalı SNR değeri (dB); None ise yapılandırmadan alınır.

        Returns:
            ISACResult: BER, efektif veri hızı, gerçek/kestirilen menzil, menzil hatası ve
            işleme sonrası algılama SNR değerlerini içeren sonuç paketi.
        """
        if not (0.0 <= target_range_m < self.max_unambiguous_range_m):
            raise ValueError(
                f"target_range_m [0, {self.max_unambiguous_range_m:.1f}) m aralığında olmalıdır."
            )

        cfg = self.config
        eff_comm_snr = cfg.comm_snr_db if comm_snr_db is None else float(comm_snr_db)
        eff_sens_snr = cfg.sensing_snr_db if sensing_snr_db is None else float(sensing_snr_db)

        # 1. Rastgele bit üretimi ve QPSK-OFDM alt taşıyıcı modülasyonu
        tx_bits = self.rng.integers(
            0, 2, size=(cfg.num_ofdm_symbols, cfg.num_subcarriers, 2), dtype=np.int8
        )
        tx_symbols = self._modulate_qpsk(tx_bits)

        # 2. Haberleşme kanalı (OFDM zaman alanı -> AWGN -> alıcı FFT -> QPSK demodülasyon)
        tx_time = np.fft.ifft(tx_symbols, axis=1, norm="ortho")
        rx_comm_time = self._add_complex_awgn(tx_time, snr_db=eff_comm_snr)
        rx_comm_symbols = np.fft.fft(rx_comm_time, axis=1, norm="ortho")
        rx_bits = self._demodulate_qpsk(rx_comm_symbols)

        ber = float(np.mean(rx_bits != tx_bits))
        raw_bitrate_mbps = (2.0 * self.bandwidth_hz / (1.0 + cfg.cp_ratio)) / 1e6
        throughput_mbps = float(raw_bitrate_mbps * max(0.0, 1.0 - ber))

        # 3. Eşzamanlı radar algılama (aynı OFDM dalga formunun hedef gecikmeli yansıması)
        tau_s = 2.0 * target_range_m / SPEED_OF_LIGHT_M_S
        subcarrier_idx = np.arange(cfg.num_subcarriers, dtype=np.float64)
        delay_phase = np.exp(
            -1j * 2.0 * np.pi * subcarrier_idx * cfg.subcarrier_spacing_hz * tau_s
        )

        radar_echo_freq = tx_symbols * delay_phase[np.newaxis, :]
        rx_radar_freq = self._add_complex_awgn(radar_echo_freq, snr_db=eff_sens_snr)

        # Uyumlu süzgeç (matched filter): bilinen iletilen QPSK sembollerinin etkisini kaldır
        matched_channel = rx_radar_freq * np.conj(tx_symbols)
        coherent_channel = np.mean(matched_channel, axis=0)

        # Pencereleme ve sıfır dolgulu (zero-padded) IFFT ile menzil profili çıkarımı
        window = np.hanning(cfg.num_subcarriers)
        n_fft = cfg.num_subcarriers * cfg.oversampling_factor
        range_profile = np.fft.ifft(coherent_channel * window, n=n_fft)
        range_power = np.abs(range_profile) ** 2

        peak_idx = int(np.argmax(range_power))
        range_bin_m = SPEED_OF_LIGHT_M_S / (2.0 * n_fft * cfg.subcarrier_spacing_hz)
        estimated_range_m = float(peak_idx * range_bin_m)
        range_error_m = float(abs(estimated_range_m - target_range_m))

        # Menzil profilinden işleme sonrası algılama SNR hesabı (ana lob hariç gürültü tabanı)
        guard_bins = max(2 * cfg.oversampling_factor, 4)
        bin_indices = np.arange(n_fft)
        circular_dist = np.minimum(
            np.abs(bin_indices - peak_idx),
            n_fft - np.abs(bin_indices - peak_idx),
        )
        noise_bins = range_power[circular_dist > guard_bins]
        noise_floor = float(np.mean(noise_bins)) if noise_bins.size > 0 else 1e-12
        peak_power = float(range_power[peak_idx])
        post_sensing_snr_db = float(10.0 * np.log10(peak_power / max(noise_floor, 1e-15)))

        return ISACResult(
            ber=round(ber, 6),
            throughput_mbps=round(throughput_mbps, 3),
            true_range_m=round(float(target_range_m), 3),
            estimated_range_m=round(estimated_range_m, 3),
            range_error_m=round(range_error_m, 3),
            sensing_snr_db=round(post_sensing_snr_db, 2),
        )
