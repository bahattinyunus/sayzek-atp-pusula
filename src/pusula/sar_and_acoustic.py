"""12. Sentetik Açıklıklı Radar (SAR) Görüntüleme ve Akustik Mini-İHA Rotor Tespit Modülü.

Her hava koşulunda (bulut/sis/gece) çalışan Sentetik Açıklıklı Radar (SAR) için
çarpımsal Gamma benek (speckle) gürültüsü modellemesi, uyarlamalı Lee gürültü
giderme filtresi, 2B Hücre Ortalamalı Sabit Yanlış Alarm Oranlı (2D CA-CFAR)
hedef tespiti ile pasif akustik sensörler üzerinden mini-İHA pervane harmonik
tarak (FFT harmonic-comb) tespit motorunu içerir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter, median_filter, uniform_filter

from pusula.eo_ir_targeting import Detection


@dataclass(frozen=True)
class AcousticSignatureResult:
    """Pasif akustik mini-İHA rotor imza analizi sonucu."""

    detected: bool
    fundamental_hz: float
    harmonic_snr_db: float
    confidence: float


def compute_enl(sar_img: np.ndarray, exclude_bright_percentile: float = 95.0) -> float:
    """SAR görüntüsündeki homojen arka plan için Eşdeğer Bakış Sayısını (ENL) hesaplar.

    ENL = (ortalama^2) / varyans formülü ile ölçülür; daha yüksek ENL değeri
    benek (speckle) gürültüsünün daha etkili bastırıldığını gösterir.

    Args:
        sar_img: Pozitif yoğunluklu 2B SAR görüntüsü (H, W).
        exclude_bright_percentile: Parlak nokta hedefleri arka plan hesabından
            dışlamak için kullanılan üst yüzdelik eşik.

    Returns:
        Hesaplanan Eşdeğer Bakış Sayısı (ENL).
    """
    img = np.asarray(sar_img, dtype=np.float64)
    if img.ndim != 2 or img.size == 0:
        raise ValueError("SAR görüntüsü boş olmayan 2B bir dizi olmalıdır.")

    cutoff = float(np.percentile(img, exclude_bright_percentile))
    bg = img[img <= cutoff]
    if bg.size < 4:
        bg = img.ravel()

    mean_val = float(np.mean(bg))
    var_val = float(np.var(bg))
    if var_val < 1e-12:
        return float("inf") if mean_val > 0.0 else 0.0
    return (mean_val * mean_val) / var_val


def generate_synthetic_sar_scene(
    size: int = 128,
    num_targets: int = 3,
    num_looks: int = 4,
    seed: int = 42,
) -> Tuple[np.ndarray, List[Tuple[float, float]]]:
    """Çarpımsal Gamma benek gürültülü ve metalik hedefli sentetik SAR sahnesi üretir.

    Çok bakışlı (L-look) yoğunluk SAR fiziğine uygun olarak arka plan yansıtıcılığı
    ``Gamma(shape=L, scale=1/L)`` dağılımlı çarpımsal benek (speckle) ile modüle edilir.
    Gemi veya zırhlı araç gibi güçlü metalik radar yansıtıcıları sahneye gömülür.

    Args:
        size: Kare SAR görüntüsünün kenar boyutu (piksel).
        num_targets: Sahneye yerleştirilecek parlak metalik hedef sayısı.
        num_looks: Eşdeğer bakış sayısı (L >= 1; L arttıkça benek varyansı 1/L düşer).
        seed: Tekrarlanabilirlik için rastgele sayı üreteci tohumu.

    Returns:
        ``(sar_img, targets)`` demeti; ``sar_img`` (size, size) boyutunda ``float32``
        SAR yoğunluk görüntüsü, ``targets`` ise ``(x, y)`` piksel koordinat listesidir.
    """
    if size < 24:
        raise ValueError("SAR sahne boyutu en az 24 piksel olmalıdır.")
    if num_targets < 0:
        raise ValueError("Hedef sayısı negatif olamaz.")
    if num_looks < 1:
        raise ValueError("Bakış sayısı (num_looks) en az 1 olmalıdır.")

    rng = np.random.default_rng(seed)

    # Homojen deniz/arazi radar kesit alanı (RCS) tabanı
    reflectivity = np.ones((size, size), dtype=np.float64)

    margin = min(max(12, size // 8), size // 3)
    min_separation = max(10.0, min(20.0, (size - 2 * margin) / max(num_targets, 1)))

    targets: List[Tuple[float, float]] = []
    yy, xx = np.mgrid[0:size, 0:size]

    attempts = 0
    max_attempts = 2000
    while len(targets) < num_targets and attempts < max_attempts:
        attempts += 1
        tx = float(rng.integers(margin, size - margin))
        ty = float(rng.integers(margin, size - margin))
        if all(np.hypot(tx - ox, ty - oy) >= min_separation for ox, oy in targets):
            targets.append((tx, ty))
            # Güçlü metalik radar yansıtıcısı (gemi / zırhlı araç köşe yansıtıcısı)
            peak_rcs = float(rng.uniform(18.0, 26.0))
            sigma_px = float(rng.uniform(1.0, 1.35))
            dist2 = (xx - tx) ** 2 + (yy - ty) ** 2
            reflectivity += peak_rcs * np.exp(-0.5 * dist2 / (sigma_px * sigma_px))

    # Çarpımsal Gamma benek (speckle) gürültüsü: E[S] = 1, Var[S] = 1 / num_looks
    speckle = rng.gamma(shape=float(num_looks), scale=1.0 / float(num_looks), size=(size, size))
    sar_img = (reflectivity * speckle).astype(np.float32)
    return sar_img, targets


def lee_despeckle_filter(sar_img: np.ndarray, window_size: int = 5) -> np.ndarray:
    """Uyarlamalı Lee filtresi ile çarpımsal SAR benek (speckle) gürültüsünü bastırır.

    Homojen arka plan bölgelerinde yerel ortalama ile benek varyansını düşürürken,
    parlak metalik nokta hedefler ve keskin kenarlarda yerel varyansın yüksekliğini
    algılayarak hedef yoğunluğunu korur.

    Args:
        sar_img: 2B SAR yoğunluk görüntüsü (H, W).
        window_size: Tek tamsayı yerel pencere boyutu (en az 3).

    Returns:
        Benek gürültüsü bastırılmış ``float32`` SAR görüntüsü (H, W).
    """
    img = np.asarray(sar_img, dtype=np.float64)
    if img.ndim != 2:
        raise ValueError("SAR görüntüsü 2B olmalıdır.")
    if window_size < 3 or window_size % 2 == 0:
        raise ValueError("window_size en az 3 olan tek bir tamsayı olmalıdır.")

    eps = 1e-12
    local_mean = uniform_filter(img, size=window_size, mode="reflect")
    local_sq_mean = uniform_filter(img * img, size=window_size, mode="reflect")

    # Sonlu pencere için yansız (Bessel düzeltmeli) yerel varyans kestirimi
    n_pix = float(window_size * window_size)
    local_var = np.maximum(local_sq_mean - local_mean * local_mean, 0.0) * (n_pix / (n_pix - 1.0))

    # Görüntünün homojen arka planından çarpımsal gürültü varyansını (sigma_v^2 = 1/L) kestir
    valid = local_mean > 1e-8
    if not np.any(valid):
        return img.astype(np.float32)

    local_cv2 = np.zeros_like(img)
    local_cv2[valid] = local_var[valid] / (local_mean[valid] * local_mean[valid] + eps)

    # Parlak hedeflerin üst kuyruğunu dışlayarak arka plan sigma_v^2 kestirimi
    cv2_vals = local_cv2[valid]
    p80 = float(np.percentile(cv2_vals, 80.0))
    bg_cv2 = cv2_vals[cv2_vals <= p80]
    noise_var_coeff = float(np.mean(bg_cv2)) if bg_cv2.size > 0 else float(np.median(cv2_vals))
    noise_var_coeff = max(noise_var_coeff, 0.0)

    # Lee MMSE ağırlığı: homojen bölgede W -> 0 (yumuşatma), hedefte W -> 1 (koruma)
    expected_noise_var = (local_mean * local_mean) * noise_var_coeff
    signal_var = np.maximum(0.0, (local_var - expected_noise_var) / (1.0 + noise_var_coeff))
    weights = signal_var / (signal_var + expected_noise_var + eps)

    filtered = local_mean + weights * (img - local_mean)
    return np.maximum(filtered, 0.0).astype(np.float32)


def ca_cfar_2d_detect(
    sar_img: np.ndarray,
    guard_cells: int = 2,
    ref_cells: int = 5,
    threshold_factor: float = 3.5,
) -> List[Detection]:
    """2B Hücre Ortalamalı CFAR (CA-CFAR) ile parlak SAR hedeflerini tespit eder.

    Her test hücresini (CUT) çevreleyen koruma halkasını (guard band) dışlayıp
    dış referans halkasındaki yerel karmaşa (clutter) ortalamasını hesaplar ve
    uyarlamalı eşik ile hedef tespiti + yerel maksimum bastırması (NMS) uygular.

    Args:
        sar_img: 2B SAR yoğunluk görüntüsü (H, W).
        guard_cells: Test hücresi etrafındaki koruma bandı yarıçapı (piksel).
        ref_cells: Koruma bandı dışındaki referans (eğitim) halkası kalınlığı (piksel).
        threshold_factor: Yerel arka plan ortalaması çarpanı (alpha eşik katsayısı).

    Returns:
        Skora göre azalan sırada ``Detection`` listesi.
    """
    img = np.asarray(sar_img, dtype=np.float64)
    if img.ndim != 2:
        raise ValueError("SAR görüntüsü 2B olmalıdır.")
    if guard_cells < 0 or ref_cells < 1:
        raise ValueError("guard_cells >= 0 ve ref_cells >= 1 olmalıdır.")
    if threshold_factor <= 0.0:
        raise ValueError("threshold_factor pozitif olmalıdır.")

    outer_radius = guard_cells + ref_cells
    outer_size = 2 * outer_radius + 1
    guard_size = 2 * guard_cells + 1

    outer_area = float(outer_size * outer_size)
    guard_area = float(guard_size * guard_size)
    ref_area = outer_area - guard_area

    outer_sum = uniform_filter(img, size=outer_size, mode="reflect") * outer_area
    guard_sum = uniform_filter(img, size=guard_size, mode="reflect") * guard_area
    clutter_mean = np.maximum((outer_sum - guard_sum) / ref_area, 1e-8)

    ratio_map = img / clutter_mean

    # Aynı metalik yansıtıcıdaki komşu pikselleri tekilleştirmek için NMS
    nms_radius = max(guard_cells + 1, 3)
    local_max = maximum_filter(ratio_map, size=2 * nms_radius + 1)
    peaks = (ratio_map == local_max) & (ratio_map >= threshold_factor)

    ys, xs = np.where(peaks)
    detections = [
        Detection(
            x=float(x),
            y=float(y),
            score=float(ratio_map[y, x]),
            radius_px=float(guard_cells + 1),
        )
        for y, x in zip(ys, xs)
    ]
    detections.sort(key=lambda d: d.score, reverse=True)
    return detections


def generate_wind_noise(
    sample_rate_hz: float = 8000.0,
    duration_s: float = 0.5,
    seed: int = 42,
) -> np.ndarray:
    """Düşük frekans ağırlıklı rüzgâr uğultusu ve ortam gürültüsü üretir.

    Args:
        sample_rate_hz: Örnekleme frekansı (Hz).
        duration_s: Sinyal süresi (saniye).
        seed: Rastgele sayı üreteci tohumu.

    Returns:
        Birim standart sapmalı ``float32`` rüzgâr/ortam gürültüsü dizisi.
    """
    if sample_rate_hz <= 0.0 or duration_s <= 0.0:
        raise ValueError("sample_rate_hz ve duration_s pozitif olmalıdır.")

    n_samples = max(16, int(round(sample_rate_hz * duration_s)))
    rng = np.random.default_rng(seed)

    white = rng.standard_normal(n_samples)
    # Düşük frekanslı rüzgâr bileşeni (~120 Hz altı) + geniş bantlı ortam gürültüsü
    sigma_samples = max(1.0, sample_rate_hz / 600.0)
    wind_rumble = gaussian_filter1d(rng.standard_normal(n_samples), sigma=sigma_samples)
    wind_rumble /= max(float(np.std(wind_rumble)), 1e-12)

    combined = 0.75 * wind_rumble + 0.66 * white
    combined -= float(np.mean(combined))
    combined /= max(float(np.std(combined)), 1e-12)
    return combined.astype(np.float32)


def generate_drone_acoustic_signal(
    fundamental_hz: float = 185.0,
    sample_rate_hz: float = 8000.0,
    duration_s: float = 0.5,
    snr_db: float = 6.0,
    seed: int = 42,
) -> np.ndarray:
    """Çok harmonikli mini-İHA rotor sesi ve rüzgâr/ortam gürültüsü sentezler.

    Pervane kanat geçiş temel frekansı ``f0`` ile 2. ve 3. harmoniklerini
    (``2*f0``, ``3*f0``) rastgele fazlarla birleştirip hedef SNR değerinde
    rüzgâr ve ortam gürültüsü ekler.

    Args:
        fundamental_hz: Rotor temel kanat geçiş frekansı (Hz).
        sample_rate_hz: Örnekleme frekansı (Hz).
        duration_s: Sinyal süresi (saniye).
        snr_db: Rotor sinyalinin toplam gürültüye oranı (dB).
        seed: Tekrarlanabilirlik için tohum değeri.

    Returns:
        Sentezlenmiş ``float32`` zaman-domenli akustik sinyal.
    """
    if fundamental_hz <= 0.0:
        raise ValueError("fundamental_hz pozitif olmalıdır.")
    if sample_rate_hz <= 0.0 or duration_s <= 0.0:
        raise ValueError("sample_rate_hz ve duration_s pozitif olmalıdır.")
    if 3.0 * fundamental_hz >= sample_rate_hz / 2.0:
        raise ValueError("3 * fundamental_hz Nyquist frekansından küçük olmalıdır.")

    n_samples = max(32, int(round(sample_rate_hz * duration_s)))
    rng = np.random.default_rng(seed)
    t = np.arange(n_samples, dtype=np.float64) / sample_rate_hz

    # Pervane harmonikleri: f0, 2*f0, 3*f0
    harmonic_amps = (1.0, 0.65, 0.35)
    phases = rng.uniform(0.0, 2.0 * np.pi, size=len(harmonic_amps))
    clean = np.zeros(n_samples, dtype=np.float64)
    for idx, (amp, phase) in enumerate(zip(harmonic_amps, phases), start=1):
        clean += amp * np.sin(2.0 * np.pi * (idx * fundamental_hz) * t + phase)

    # Rüzgâr + geniş bantlı ortam gürültüsü
    noise = generate_wind_noise(
        sample_rate_hz=sample_rate_hz,
        duration_s=duration_s,
        seed=int(rng.integers(0, 2**31 - 1)),
    ).astype(np.float64)

    sig_power = float(np.mean(clean * clean))
    noise_power = float(np.mean(noise * noise))
    target_noise_power = sig_power / (10.0 ** (snr_db / 10.0))
    scaled_noise = noise * np.sqrt(target_noise_power / max(noise_power, 1e-12))

    return (clean + scaled_noise).astype(np.float32)


class AcousticRotorDetector:
    """FFT harmonik tarak (harmonic-comb) tabanlı pasif mini-İHA rotor tespit motoru.

    ``[80, 450] Hz`` aralığındaki olası temel kanat geçiş frekanslarını (BPF) tarar,
    yerel spektral gürültü tabanına göre beyazlaştırılmış spektrum üzerinde
    ``f0, 2*f0, 3*f0`` harmoniklerinin geometrik ortalama SNR skorunu hesaplayarak
    mini-İHA imzalarını saf beyaz/rüzgâr gürültüsünden ayırt eder.
    """

    def __init__(
        self,
        min_freq_hz: float = 80.0,
        max_freq_hz: float = 450.0,
        num_harmonics: int = 3,
        snr_threshold_db: float = 8.0,
    ) -> None:
        if min_freq_hz <= 0.0 or max_freq_hz <= min_freq_hz:
            raise ValueError("Geçerli bir frekans aralığı (0 < min_freq_hz < max_freq_hz) verilmelidir.")
        if num_harmonics < 2:
            raise ValueError("num_harmonics en az 2 olmalıdır.")

        self.min_freq_hz = float(min_freq_hz)
        self.max_freq_hz = float(max_freq_hz)
        self.num_harmonics = int(num_harmonics)
        self.snr_threshold_db = float(snr_threshold_db)

    def detect(self, signal: np.ndarray, sample_rate_hz: float = 8000.0) -> AcousticSignatureResult:
        """Verilen akustik sinyalde mini-İHA rotor harmonik imzasını arar.

        Args:
            signal: 1B zaman-domenli ses sinyali.
            sample_rate_hz: Sinyalin örnekleme frekansı (Hz).

        Returns:
            Tespit durumu, kestirilen temel frekans, harmonik SNR (dB) ve güven skoru.
        """
        x = np.asarray(signal, dtype=np.float64).ravel()
        if x.size < 32 or sample_rate_hz <= 0.0:
            return AcousticSignatureResult(
                detected=False,
                fundamental_hz=0.0,
                harmonic_snr_db=0.0,
                confidence=0.0,
            )

        x = x - float(np.mean(x))
        if float(np.std(x)) < 1e-12:
            return AcousticSignatureResult(
                detected=False,
                fundamental_hz=0.0,
                harmonic_snr_db=0.0,
                confidence=0.0,
            )

        # Hann penceresi ve yüksek frekans çözünürlüğü için 4x sıfır dolgulu FFT
        window = np.hanning(x.size)
        n_fft = max(4096, 1 << int(np.ceil(np.log2(x.size * 4))))
        spectrum = np.fft.rfft(x * window, n=n_fft)
        power = np.abs(spectrum) ** 2
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sample_rate_hz)
        df = freqs[1] - freqs[0]

        # Yerel spektral gürültü tabanı kestirimi (~45 Hz medyan penceresi ile renkli rüzgârı beyazlaştır)
        med_bins = max(31, int(round(45.0 / df)) | 1)
        local_noise = median_filter(power, size=med_bins, mode="reflect") / np.log(2.0)
        global_floor = max(float(np.median(power)) * 1e-4, 1e-20)
        local_noise = np.maximum(local_noise, global_floor)

        # Yerel spektral SNR (dB)
        snr_linear = power / local_noise
        snr_db_spec = 10.0 * np.log10(np.maximum(snr_linear, 1e-3))

        # Tarama bandını Nyquist sınırıyla uyumlu hale getir
        nyquist_cap = (sample_rate_hz * 0.5) / self.num_harmonics - df
        upper_hz = min(self.max_freq_hz, nyquist_cap)
        if upper_hz <= self.min_freq_hz:
            return AcousticSignatureResult(
                detected=False,
                fundamental_hz=0.0,
                harmonic_snr_db=0.0,
                confidence=0.0,
            )

        cand_indices = np.where((freqs >= self.min_freq_hz) & (freqs <= upper_hz))[0]
        if cand_indices.size == 0:
            return AcousticSignatureResult(
                detected=False,
                fundamental_hz=0.0,
                harmonic_snr_db=0.0,
                confidence=0.0,
            )

        # Her aday temel frekans f için [f, 2f, ..., K*f] harmoniklerinin ortalama dB SNR'ı
        # (geometrik ortalama -> alt-harmonik/oktav karışıklığını ve tek-ton yanılgısını bastırır)
        max_idx = power.size - 1
        comb_snr_db = np.zeros(cand_indices.size, dtype=np.float64)
        active_harmonics = np.zeros(cand_indices.size, dtype=np.int32)
        fundamental_snr_db = snr_db_spec[cand_indices]

        for k in range(1, self.num_harmonics + 1):
            h_idx = np.clip(cand_indices * k, 0, max_idx)
            # Küçük frekans sapmalarına karşı ±1 bin içinde en güçlü yerel tepeyi al
            h_left = np.clip(h_idx - 1, 0, max_idx)
            h_right = np.clip(h_idx + 1, 0, max_idx)
            h_snr = np.maximum(snr_db_spec[h_idx], np.maximum(snr_db_spec[h_left], snr_db_spec[h_right]))
            comb_snr_db += h_snr
            active_harmonics += (h_snr >= 6.0).astype(np.int32)

        comb_snr_db /= float(self.num_harmonics)

        # En az 2 belirgin harmoniğe sahip adayları önceliklendir; yoksa en yüksek genel skora bak
        multi_mask = (active_harmonics >= 2) & (fundamental_snr_db >= 5.0)
        if np.any(multi_mask):
            valid_positions = np.where(multi_mask)[0]
            best_pos = int(valid_positions[int(np.argmax(comb_snr_db[valid_positions]))])
            has_harmonic_structure = True
        else:
            best_pos = int(np.argmax(comb_snr_db))
            has_harmonic_structure = False

        best_freq = float(freqs[cand_indices[best_pos]])
        best_snr_db = float(comb_snr_db[best_pos])
        detected = bool(has_harmonic_structure and best_snr_db >= self.snr_threshold_db)

        # Sigmoid tabanlı [0, 1] kalibre güven skoru
        margin_db = best_snr_db - self.snr_threshold_db
        if not has_harmonic_structure:
            margin_db = min(margin_db, -4.0)
        confidence = float(1.0 / (1.0 + np.exp(-0.45 * margin_db)))

        return AcousticSignatureResult(
            detected=detected,
            fundamental_hz=best_freq,
            harmonic_snr_db=best_snr_db,
            confidence=confidence,
        )
