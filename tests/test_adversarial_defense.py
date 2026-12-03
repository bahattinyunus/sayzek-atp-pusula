import numpy as np
import pytest

from pusula.adversarial_defense import (
    AdversarialImpactReport,
    MahalanobisOODDetector,
    apply_adversarial_patch,
    evaluate_adversarial_patch_defense,
    median_bilateral_sanitize,
)
from pusula.eo_ir_targeting import SmallObjectDetector, fuse_eo_ir
from pusula.tactical_dss import SyntheticBattlefieldGenerator


def test_apply_adversarial_patch_injection_and_bounds() -> None:
    clean = np.full((64, 64), 0.25, dtype=np.float32)
    clean_copy = clean.copy()

    attacked = apply_adversarial_patch(clean, patch_xy=(10, 12), patch_size=12, intensity=0.95)

    assert attacked.shape == clean.shape
    assert attacked.dtype == np.float32
    assert float(np.min(attacked)) >= 0.0 and float(np.max(attacked)) <= 1.0
    # Giriş karesi değiştirilmemeli
    np.testing.assert_array_equal(clean, clean_copy)

    # Yama bölgesi yüksek kontrastlı dürtüler içermeli
    patch_region = attacked[12:24, 10:22]
    assert float(np.max(patch_region)) == pytest.approx(0.95, abs=1e-5)
    assert float(np.min(patch_region)) == pytest.approx(0.05, abs=1e-5)

    # Yama dışındaki pikseller bozulmamalı
    assert float(np.max(np.abs(attacked[:12, :] - 0.25))) == 0.0
    assert float(np.max(np.abs(attacked[24:, :] - 0.25))) == 0.0

    # Sınır taşması güvenli kırpılmalı
    edge_attacked = apply_adversarial_patch(clean, patch_xy=(58, 58), patch_size=12, intensity=0.9)
    assert edge_attacked.shape == clean.shape
    assert float(np.max(edge_attacked[58:, 58:])) == pytest.approx(0.9, abs=1e-5)

    with pytest.raises(ValueError):
        apply_adversarial_patch(np.zeros((16, 16, 3), dtype=np.float32), (0, 0))
    with pytest.raises(ValueError):
        apply_adversarial_patch(clean, (0, 0), patch_size=0)


def test_median_sanitize_suppresses_patch_and_recovers_targets() -> None:
    # 1. Düz arka planda yama bastırma testi
    bg = np.full((64, 64), 0.22, dtype=np.float32)
    patched = apply_adversarial_patch(bg, patch_xy=(16, 16), patch_size=16, intensity=0.98)
    sanitized = median_bilateral_sanitize(patched, size=3)

    assert sanitized.shape == bg.shape
    assert float(np.max(np.abs(patched - bg))) > 0.70
    assert float(np.max(np.abs(sanitized - bg))) < 1e-5

    # 2. Gerçek sentetik EO/IR sahnesinde hedef koruma ve kurtarma testi
    gen = SyntheticBattlefieldGenerator(width=128, height=128, seed=11)
    scene = gen.generate_scene(scene_id="adv_test", num_targets=3, weather="foggy_night")
    fused = fuse_eo_ir(scene.eo_frame, scene.ir_frame)

    detector = SmallObjectDetector(threshold_sigma=3.8)
    report = evaluate_adversarial_patch_defense(
        clean_frame=fused,
        patch_xy=(8, 8),
        patch_size=24,
        intensity=0.98,
        sanitize_size=3,
        detector=detector,
    )

    assert isinstance(report, AdversarialImpactReport)
    assert report.clean_detections >= 2
    assert report.attacked_detections < report.clean_detections
    assert report.suppression_rate > 0.0
    assert report.defended_detections > report.attacked_detections
    assert report.defense_recovery_rate >= 0.66
    assert 0.0 <= report.suppression_rate <= 1.0
    assert 0.0 <= report.defense_recovery_rate <= 1.0


def test_mahalanobis_ood_detector_separation_and_calibration() -> None:
    rng = np.random.default_rng(123)
    mean = np.array([0.4, 0.6, 15.0, 0.1, 1.0], dtype=np.float64)
    # Korelasyonlu kovaryans matrisi
    a_mat = np.array(
        [
            [0.05, 0.02, 0.0, 0.0, 0.0],
            [0.01, 0.06, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.2, 0.05, 0.0],
            [0.0, 0.0, 0.02, 0.03, 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.15],
        ],
        dtype=np.float64,
    )
    train_x = mean + rng.standard_normal((500, 5)) @ a_mat.T

    ood = MahalanobisOODDetector(reg_eps=1e-4, threshold_percentile=99.0)
    with pytest.raises(RuntimeError):
        ood.mahalanobis_distance(mean)

    ood.fit(train_x)
    assert ood.threshold_ is not None and ood.threshold_ > 0.0

    # Dağılım-içi (in-distribution) örnekler: düşük OOD skoru ve düşük yanlış pozitif oranı
    val_id = mean + rng.standard_normal((100, 5)) @ a_mat.T
    id_scores = [ood.ood_score(v) for v in val_id]
    id_flags = [ood.is_ood(v) for v in val_id]

    assert all(0.0 <= s <= 1.0 for s in id_scores)
    assert float(np.mean(id_scores)) < 0.35
    assert sum(id_flags) <= 5  # <= %5 yanlış pozitif
    assert ood.ood_score(mean) < 0.10
    assert ood.is_ood(mean) is False

    # Uzak / aldatılmış (spoofed / OOD) vektörler: yüksek OOD skoru ve is_ood=True
    spoofed_vectors = [
        mean + np.array([0.8, -0.7, 0.0, 0.0, 0.0]),
        mean + np.array([0.0, 0.0, -12.0, 0.5, 2.5]),
        mean + np.array([1.2, 1.1, 15.0, 0.8, 3.0]),
    ]
    for sv in spoofed_vectors:
        dist = ood.mahalanobis_distance(sv)
        score = ood.ood_score(sv)
        assert dist > ood.threshold_
        assert 0.90 <= score <= 1.0
        assert ood.is_ood(sv) is True

    # Hatalı boyut ve parametre doğrulamaları
    with pytest.raises(ValueError):
        ood.mahalanobis_distance(np.zeros(3))
    with pytest.raises(ValueError):
        MahalanobisOODDetector(reg_eps=0.0)
    with pytest.raises(ValueError):
        MahalanobisOODDetector(threshold_percentile=100.0)
    with pytest.raises(ValueError):
        MahalanobisOODDetector().fit(np.zeros((1, 5)))
