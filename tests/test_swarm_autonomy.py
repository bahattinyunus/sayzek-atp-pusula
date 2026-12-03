import numpy as np

from pusula.swarm_autonomy import (
    DecentralizedConsensusAllocator,
    MissionTask,
    SwarmAgent,
    simulate_gps_denied_trajectory,
)


def test_swarm_consensus_reallocates_on_agent_loss() -> None:
    agents = [
        SwarmAgent("U1", np.array([0.0, 0.0]), battery_pct=95.0),
        SwarmAgent("U2", np.array([100.0, 0.0]), battery_pct=90.0),
        SwarmAgent("U3", np.array([50.0, 100.0]), battery_pct=85.0),
    ]
    tasks = [
        MissionTask("T1", np.array([5.0, 5.0]), priority=3.0),
        MissionTask("T2", np.array([95.0, 5.0]), priority=2.0),
        MissionTask("T3", np.array([50.0, 95.0]), priority=1.0),
    ]
    alloc = DecentralizedConsensusAllocator(max_tasks_per_agent=3)
    initial = alloc.allocate(agents, tasks)
    assert set(initial.keys()) == {"T1", "T2", "T3"}

    reallocated = alloc.handle_agent_loss(agents, tasks, lost_agent_id="U1")
    assert set(reallocated.keys()) == {"T1", "T2", "T3"}
    assert "U1" not in reallocated.values()


def test_gps_denied_ekf_reduces_imu_drift() -> None:
    res = simulate_gps_denied_trajectory(steps=80, seed=42)
    assert res["fused_vslam_rmse_m"] < res["imu_only_rmse_m"] * 0.25
    assert res["fused_vslam_final_error_m"] < 2.0
