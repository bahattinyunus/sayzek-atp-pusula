import numpy as np
import pytest

from pusula.event_vision import (
    Event,
    EventCameraSimulator,
    EventMotionDetector,
)
from pusula.terrain_nav import (
    TRNLocalizationResult,
    TerrainRelativeNavigator,
    generate_synthetic_dem,
    simulate_trn_mission,
)


def test_event_dataclass_and_polarity_validation() -> None:
    ev_pos = Event(x=10, y=20, t_us=500, polarity=1)
    ev_neg = Event(x=11, y=21, t_us=550, polarity=-1)
    assert ev_pos.polarity == 1
    assert ev_neg.polarity == -1

    with pytest.raises(ValueError):
        Event(x=10, y=20, t_us=500, polarity=0)


def test_event_camera_stream_generation_and_ordering() -> None:
    sim = EventCameraSimulator(width=128, height=128, seed=11)
    events = sim.simulate_moving_target(
        start_pos=(20.0, 30.0),
        velocity_px_s=(750.0, 250.0),
        duration_us=40_000,
        dt_us=250,
        noise_rate_hz=1_500.0,
    )
    assert len(events) > 100
    # Zaman damgaları monoton artan olmalıdır
    timestamps = [ev.t_us for ev in events]
    assert timestamps == sorted(timestamps)
    # Hem ON (+1) hem OFF (-1) polarite olayları üretilmelidir
    polarities = {ev.polarity for ev in events}
    assert polarities == {-1, 1}
    # Tüm olaylar sensör sınırları içinde kalmalıdır
    assert all(0 <= ev.x < 128 and 0 <= ev.y < 128 for ev in events)


def test_event_motion_detector_high_speed_centroid_velocity_and_latency() -> None:
    start_pos = (24.0, 40.0)
    true_vx, true_vy = 850.0, 360.0
    duration_us = 50_000

    sim = EventCameraSimulator(width=128, height=128, seed=42)
    events = sim.simulate_moving_target(
        start_pos=start_pos,
        velocity_px_s=(true_vx, true_vy),
        duration_us=duration_us,
        dt_us=200,
        target_radius_px=3.0,
        noise_rate_hz=2_500.0,
    )

    detector = EventMotionDetector(width=128, height=128, window_us=6_000, tau_us=2_500.0)
    eval_t_us = 45_000
    est = detector.estimate(events, current_t_us=eval_t_us)

    true_x, true_y = sim.true_position_at(start_pos, (true_vx, true_vy), eval_t_us)
    centroid_err = float(np.hypot(est.cx - true_x, est.cy - true_y))

    assert est.detected is True
    assert centroid_err < 2.5
    assert abs(est.vx_px_s - true_vx) / true_vx < 0.15
    assert abs(est.vy_px_s - true_vy) / true_vy < 0.20
    assert est.event_rate_hz > 1_000.0
    assert est.effective_latency_ms < 1.0

    # Zaman yüzeyi ve polarite haritası şekil/değer kontrolü
    ts_map, pol_map = detector.build_time_surface(events, current_t_us=eval_t_us)
    assert ts_map.shape == (128, 128)
    assert pol_map.shape == (128, 128)
    assert float(np.max(ts_map)) <= 1.0 and float(np.max(ts_map)) > 0.5


def test_event_detector_suppresses_isolated_noise() -> None:
    rng = np.random.default_rng(99)
    # Yalnızca seyrek rastgele arka plan gürültüsü
    noise_events = [
        Event(
            x=int(rng.integers(0, 128)),
            y=int(rng.integers(0, 128)),
            t_us=int(t),
            polarity=int(rng.choice([-1, 1])),
        )
        for t in range(0, 5_000, 400)
    ]
    detector = EventMotionDetector(width=128, height=128, window_us=5_000)
    est = detector.estimate(noise_events, current_t_us=5_000)
    assert est.detected is False


def test_synthetic_dem_determinism_and_smoothness() -> None:
    dem1 = generate_synthetic_dem(size=128, seed=42)
    dem2 = generate_synthetic_dem(size=128, seed=42)
    dem3 = generate_synthetic_dem(size=128, seed=43)

    assert dem1.shape == (128, 128)
    assert np.array_equal(dem1, dem2)
    assert not np.array_equal(dem1, dem3)
    assert float(np.min(dem1)) >= 149.0
    assert float(np.max(dem1)) <= 851.0
    # Komşu piksel gradyanları gerçekçi pürüzsüz arazi yapısında olmalıdır
    grad_y, grad_x = np.gradient(dem1)
    assert float(np.std(grad_x)) > 1.0
    assert float(np.std(grad_y)) > 1.0


def test_trn_localization_accuracy_under_noise_and_baro_bias() -> None:
    dem = generate_synthetic_dem(size=128, seed=42)
    nav = TerrainRelativeNavigator(
        reference_dem=dem,
        meters_per_pixel=1.0,
        patch_size=21,
        search_radius_px=18,
    )

    res = nav.localize(
        true_x=64.3,
        true_y=58.7,
        prior_x=73.0,  # ~11 m INS sürüklenmesi
        prior_y=51.0,
        noise_std_m=3.0,
        bias_m=25.0,  # Barometrik irtifa sapması
        scale_factor=1.15,  # Sensör kazanç farkı
        seed=7,
    )

    assert isinstance(res, TRNLocalizationResult)
    assert res.error_m < 2.0
    assert res.ncc_confidence > 0.90


def test_trn_mission_multi_waypoint_accuracy() -> None:
    results = simulate_trn_mission(
        dem_size=128,
        num_waypoints=8,
        ins_drift_px=9.0,
        noise_std_m=3.0,
        seed=42,
    )
    assert len(results) == 8
    assert all(r.error_m < 2.0 for r in results)
    assert all(r.ncc_confidence > 0.90 for r in results)
