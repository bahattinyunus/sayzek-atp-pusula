import numpy as np
import pytest

from pusula.eo_ir_targeting import Detection
from pusula.sar_and_acoustic import (
    AcousticRotorDetector,
    AcousticSignatureResult,
    ca_cfar_2d_detect,
    compute_enl,
    generate_drone_acoustic_signal,
    generate_synthetic_sar_scene,
    generate_wind_noise,
    lee_despeckle_filter,
)


def _background_mask(shape: tuple[int, int], targets: list[tuple[float, float]], radius: float = 8.0) -> np.ndarray:
    yy, xx = np.mgrid[0 : shape[0], 0 : shape[1]]
    mask = np.ones(shape, dtype=bool)
    for tx, ty in targets:
        mask &= ((xx - tx) ** 2 + (yy - ty) ** 2) > (radius * radius)
    return mask


def test_synthetic_sar_scene_properties() -> None:
    sar_img, targets = generate_synthetic_sar_scene(size=128, num_targets=3, num_looks=4, seed=42)
    assert sar_img.shape == (128, 128)
    assert sar_img.dtype == np.float32
    assert float(np.min(sar_img)) >= 0.0
    assert len(targets) == 3

    bg_mask = _background_mask(sar_img.shape, targets)
    bg_mean = float(np.mean(sar_img[bg_mask]))
    assert 0.8 <= bg_mean <= 1.2

    # 4-look Gamma benek gürültüsünün ham ENL değeri yaklaşık 4 civarında olmalıdır
    raw_enl = compute_enl(sar_img)
    assert 2.5 <= raw_enl <= 6.0

    # Gömülü metalik hedefler arka plandan belirgin şekilde parlak olmalıdır
    for tx, ty in targets:
        patch = sar_img[int(ty) - 2 : int(ty) + 3, int(tx) - 2 : int(tx) + 3]
        assert float(np.max(patch)) > 5.0 * bg_mean


def test_lee_despeckle_reduces_variance_and_preserves_targets() -> None:
    sar_raw, targets = generate_synthetic_sar_scene(size=128, num_targets=3, num_looks=4, seed=42)
    sar_clean = lee_despeckle_filter(sar_raw, window_size=5)

    assert sar_clean.shape == sar_raw.shape
    assert sar_clean.dtype == np.float32
    assert np.all(np.isfinite(sar_clean))

    bg_mask = _background_mask(sar_raw.shape, targets)
    raw_var = float(np.var(sar_raw[bg_mask]))
    clean_var = float(np.var(sar_clean[bg_mask]))

    # Lee filtresi arka plan benek varyansını dramatik biçimde azaltmalı ve ENL'yi yükseltmelidir
    assert clean_var < 0.30 * raw_var
    assert compute_enl(sar_clean) > 3.0 * compute_enl(sar_raw)

    # Parlak metalik nokta hedefler arka plana kıyasla yüksek kontrastla korunmalıdır
    bg_mean = float(np.mean(sar_clean[bg_mask]))
    for tx, ty in targets:
        raw_peak = float(np.max(sar_raw[int(ty) - 2 : int(ty) + 3, int(tx) - 2 : int(tx) + 3]))
        clean_peak = float(np.max(sar_clean[int(ty) - 2 : int(ty) + 3, int(tx) - 2 : int(tx) + 3]))
        assert clean_peak > 6.0 * bg_mean
        assert clean_peak >= 0.65 * raw_peak


def test_ca_cfar_2d_detects_embedded_bright_targets() -> None:
    sar_raw, targets = generate_synthetic_sar_scene(size=128, num_targets=3, num_looks=4, seed=42)
    sar_clean = lee_despeckle_filter(sar_raw, window_size=5)

    dets = ca_cfar_2d_detect(sar_clean, guard_cells=2, ref_cells=5, threshold_factor=3.5)
    assert len(dets) >= len(targets)
    assert all(isinstance(d, Detection) for d in dets)
    # Skorlar azalan sırada olmalıdır
    assert all(dets[i].score >= dets[i + 1].score for i in range(len(dets) - 1))

    # Gömülü her metalik hedef 3 piksel tolerans içinde tespit edilmelidir
    for gx, gy in targets:
        min_dist = min(float(np.hypot(d.x - gx, d.y - gy)) for d in dets)
        assert min_dist <= 3.0

    # Hedef içermeyen benek giderilmiş sahnede yanlış alarm olmamalıdır
    clutter_only, empty_targets = generate_synthetic_sar_scene(size=128, num_targets=0, num_looks=4, seed=99)
    assert empty_targets == []
    clutter_clean = lee_despeckle_filter(clutter_only, window_size=5)
    false_alarms = ca_cfar_2d_detect(clutter_clean, guard_cells=2, ref_cells=5, threshold_factor=3.5)
    assert len(false_alarms) == 0


@pytest.mark.parametrize(
    ("true_hz", "snr_db", "seed"),
    [
        (110.0, 6.0, 10),
        (185.0, 6.0, 42),
        (260.0, 3.0, 77),
        (390.0, 0.0, 105),
    ],
)
def test_acoustic_detector_recovers_drone_fundamental(true_hz: float, snr_db: float, seed: int) -> None:
    signal = generate_drone_acoustic_signal(
        fundamental_hz=true_hz,
        sample_rate_hz=8000.0,
        duration_s=0.5,
        snr_db=snr_db,
        seed=seed,
    )
    detector = AcousticRotorDetector(min_freq_hz=80.0, max_freq_hz=450.0)
    res = detector.detect(signal, sample_rate_hz=8000.0)

    assert isinstance(res, AcousticSignatureResult)
    assert res.detected is True
    assert abs(res.fundamental_hz - true_hz) <= 5.0
    assert res.harmonic_snr_db >= detector.snr_threshold_db
    assert 0.5 <= res.confidence <= 1.0


def test_acoustic_detector_rejects_wind_white_noise_and_silence() -> None:
    detector = AcousticRotorDetector(min_freq_hz=80.0, max_freq_hz=450.0)

    # Farklı tohumlarla rüzgâr + ortam gürültüsü reddedilmelidir
    for seed in (1, 17, 42, 99, 2025):
        wind = generate_wind_noise(sample_rate_hz=8000.0, duration_s=0.5, seed=seed)
        res_wind = detector.detect(wind, sample_rate_hz=8000.0)
        assert res_wind.detected is False
        assert res_wind.confidence < 0.5

    # Saf beyaz Gauss gürültüsü reddedilmelidir
    for seed in (5, 23, 88):
        rng = np.random.default_rng(seed)
        white = rng.standard_normal(4000).astype(np.float32)
        res_white = detector.detect(white, sample_rate_hz=8000.0)
        assert res_white.detected is False
        assert res_white.confidence < 0.5

    # Tek harmoniksiz saf sinüs tonu (ör. şebeke uğultusu) rotor olarak sınıflandırılmamalıdır
    t = np.arange(4000, dtype=np.float64) / 8000.0
    single_tone = (np.sin(2.0 * np.pi * 150.0 * t) + 0.25 * np.random.default_rng(7).standard_normal(4000)).astype(
        np.float32
    )
    res_tone = detector.detect(single_tone, sample_rate_hz=8000.0)
    assert res_tone.detected is False

    # Sessiz / sıfır sinyal güvenle reddedilmelidir
    res_zero = detector.detect(np.zeros(4000, dtype=np.float32), sample_rate_hz=8000.0)
    assert res_zero.detected is False
    assert res_zero.fundamental_hz == 0.0
    assert res_zero.confidence == 0.0


def test_input_validation_errors() -> None:
    with pytest.raises(ValueError):
        generate_synthetic_sar_scene(size=10)
    with pytest.raises(ValueError):
        generate_synthetic_sar_scene(num_looks=0)

    sar_img, _ = generate_synthetic_sar_scene(size=64, num_targets=1, seed=1)
    with pytest.raises(ValueError):
        lee_despeckle_filter(sar_img, window_size=4)
    with pytest.raises(ValueError):
        ca_cfar_2d_detect(sar_img, guard_cells=2, ref_cells=0)
    with pytest.raises(ValueError):
        generate_drone_acoustic_signal(fundamental_hz=2000.0, sample_rate_hz=8000.0)
