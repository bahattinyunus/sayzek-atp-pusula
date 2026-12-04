import numpy as np
import pytest

from pusula.path_planning import (
    RadarThreatDome,
    RoutePlanResult,
    ThreatAwareAStarPlanner,
    compute_radar_visibility_map,
)
from pusula.terrain_nav import generate_synthetic_dem


def _assert_valid_8_connected_path(
    path: list[tuple[int, int]],
    start: tuple[int, int],
    goal: tuple[int, int],
    width: int,
    height: int,
) -> None:
    assert len(path) >= 1
    assert path[0] == start
    assert path[-1] == goal
    for px, py in path:
        assert 0 <= px < width
        assert 0 <= py < height
    for (x0, y0), (x1, y1) in zip(path[:-1], path[1:]):
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        assert max(dx, dy) == 1


def test_dataclasses_and_validation() -> None:
    dome = RadarThreatDome(x=10, y=12, radius_cells=8.0)
    assert dome.lethal_weight == 8.0

    with pytest.raises(ValueError):
        RadarThreatDome(x=10, y=12, radius_cells=0.0)
    with pytest.raises(ValueError):
        RadarThreatDome(x=10, y=12, radius_cells=5.0, lethal_weight=-1.0)

    flat_dem = np.full((20, 20), 100.0, dtype=np.float64)
    with pytest.raises(ValueError):
        compute_radar_visibility_map(flat_dem, radar_xy=(25, 10))
    with pytest.raises(ValueError):
        ThreatAwareAStarPlanner(flat_dem, cell_size_m=0.0)

    planner = ThreatAwareAStarPlanner(flat_dem, cell_size_m=25.0)
    with pytest.raises(ValueError):
        planner.plan(start=(-1, 0), goal=(10, 10), threats=[])


def test_radar_visibility_ridge_occlusion_and_range() -> None:
    # Düz arazi üzerinde menzil kontrolü
    flat_dem = np.full((41, 41), 100.0, dtype=np.float64)
    vis_flat = compute_radar_visibility_map(
        flat_dem,
        radar_xy=(5, 20),
        radar_height_m=15.0,
        flight_agl_m=35.0,
        max_range_cells=20.0,
    )
    assert vis_flat.dtype == bool
    assert vis_flat.shape == (41, 41)
    assert vis_flat[20, 5] is np.True_
    assert vis_flat[20, 25] is np.True_   # Tam menzil sınırı (20 hücre)
    assert vis_flat[20, 26] is np.False_  # Menzil dışı (21 hücre)

    # Yüksek sırt (ridge) arkasında radar gölge bölgesi (maskelenmiş False alan) oluşmalı
    ridge_dem = np.full((41, 41), 100.0, dtype=np.float64)
    ridge_dem[10:31, 15:18] = 450.0  # x=15..17 boyunca 350 m yüksekliğinde sırt
    vis_ridge = compute_radar_visibility_map(
        ridge_dem,
        radar_xy=(5, 20),
        radar_height_m=15.0,
        flight_agl_m=35.0,
        max_range_cells=35.0,
    )
    # Sırtın önündeki hücre görünür kalmalı
    assert vis_ridge[20, 10] is np.True_
    # Sırtın hemen arkasındaki düşük vadi hücreleri maskelenmiş (False) olmalı
    assert not np.any(vis_ridge[15:26, 20:35])


def test_astar_connected_path_and_start_equals_goal() -> None:
    dem = generate_synthetic_dem(size=32, seed=7)
    planner = ThreatAwareAStarPlanner(dem=dem, cell_size_m=25.0)
    start = (2, 28)
    goal = (28, 3)

    res = planner.plan(start=start, goal=goal, threats=[])
    assert isinstance(res, RoutePlanResult)
    assert res.found is True
    _assert_valid_8_connected_path(res.path, start, goal, width=32, height=32)
    assert res.total_distance_m > 0.0
    assert res.threat_exposure == 0.0
    assert res.terrain_masked_ratio == 0.0

    same_res = planner.plan(start=(5, 5), goal=(5, 5), threats=[])
    assert same_res.found is True
    assert same_res.path == [(5, 5)]
    assert same_res.total_distance_m == 0.0


def test_threat_aware_route_reduces_exposure_vs_naive() -> None:
    dem = generate_synthetic_dem(size=64, seed=42)
    radar_sites = [(26, 32), (38, 28)]
    threats = [
        RadarThreatDome(x=26, y=32, radius_cells=20.0, lethal_weight=8.0),
        RadarThreatDome(x=38, y=28, radius_cells=16.0, lethal_weight=7.0),
    ]
    vis = compute_radar_visibility_map(
        dem, radar_xy=radar_sites[0], max_range_cells=48.0
    ) | compute_radar_visibility_map(
        dem, radar_xy=radar_sites[1], max_range_cells=42.0
    )

    planner = ThreatAwareAStarPlanner(dem=dem, cell_size_m=25.0)
    start = (8, 54)
    goal = (54, 10)

    naive_res = planner.plan(
        start=start,
        goal=goal,
        threats=threats,
        radar_visibility=vis,
        threat_penalty=0.0,
    )
    aware_res = planner.plan(
        start=start,
        goal=goal,
        threats=threats,
        radar_visibility=vis,
        threat_penalty=12.0,
    )

    assert naive_res.found is True
    assert aware_res.found is True
    _assert_valid_8_connected_path(naive_res.path, start, goal, width=64, height=64)
    _assert_valid_8_connected_path(aware_res.path, start, goal, width=64, height=64)
    assert aware_res.threat_exposure < naive_res.threat_exposure
    assert aware_res.terrain_masked_ratio > naive_res.terrain_masked_ratio

    # radar_visibility verilmeden de tehdit kubbesinden kaçınma doğrulanmalı
    no_vis_naive = planner.plan(
        start=start, goal=goal, threats=threats, radar_visibility=None, threat_penalty=0.0
    )
    no_vis_aware = planner.plan(
        start=start, goal=goal, threats=threats, radar_visibility=None, threat_penalty=12.0
    )
    assert no_vis_aware.threat_exposure < no_vis_naive.threat_exposure


def test_terrain_masking_suppresses_radar_dome_exposure() -> None:
    # Sırt arkasındaki vadi koridoru tehdit kubbesi içinde olsa bile radar LOS'a kapalıdır
    dem = np.full((31, 31), 100.0, dtype=np.float64)
    dem[:, 12:15] = 500.0  # Radar ile doğu vadisi arasına dikey sırt
    radar_xy = (6, 15)
    vis = compute_radar_visibility_map(
        dem,
        radar_xy=radar_xy,
        radar_height_m=15.0,
        flight_agl_m=35.0,
        max_range_cells=30.0,
    )
    # Kubbe doğu vadisini de kapsıyor, fakat sırt vadiyi radara karşı maskeliyor
    threats = [RadarThreatDome(x=6, y=15, radius_cells=22.0, lethal_weight=8.0)]
    planner = ThreatAwareAStarPlanner(dem=dem, cell_size_m=25.0)

    # Tamamen sırt arkasındaki koridorda ilerleyen rota
    masked_res = planner.plan(
        start=(20, 4),
        goal=(20, 26),
        threats=threats,
        radar_visibility=vis,
        threat_penalty=12.0,
    )
    # Görünürlük tam açık varsayıldığında aynı koridordaki maruziyet
    full_vis = np.ones_like(vis, dtype=bool)
    exposed_res = planner.plan(
        start=(20, 4),
        goal=(20, 26),
        threats=threats,
        radar_visibility=full_vis,
        threat_penalty=12.0,
    )

    assert masked_res.found is True
    assert masked_res.terrain_masked_ratio == pytest.approx(1.0)
    assert masked_res.threat_exposure == pytest.approx(0.0)
    assert exposed_res.threat_exposure > 0.0
