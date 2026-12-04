import numpy as np
import pytest

from pusula.federated_edge import (
    ByzantineResilientFedAvg,
    ClientUpdate,
    FederatedRoundReport,
    simulate_tactical_federated_learning,
)


def test_trimmed_mean_and_median_resist_byzantine_poisoning() -> None:
    rng = np.random.default_rng(101)
    dim = 64
    true_w = rng.normal(0.0, 1.0, size=dim).astype(np.float32)

    updates = [
        ClientUpdate(
            node_id=f"HONEST-{i}",
            weights=(true_w + rng.normal(0.0, 0.02, size=dim)).astype(np.float32),
            num_samples=100,
            link_quality=0.9,
        )
        for i in range(6)
    ]
    updates.append(
        ClientUpdate(
            node_id="BYZANTINE-1",
            weights=(true_w + 30.0).astype(np.float32),
            num_samples=120,
            link_quality=0.95,
        )
    )

    agg = ByzantineResilientFedAvg(trim_ratio=0.2, min_link_quality=0.25)

    w_fedavg, count_fa, outliers_fa, _ = agg.aggregate(
        updates, method="fedavg", quantize_uplink=True
    )
    w_trimmed, count_tm, outliers_tm, _ = agg.aggregate(
        updates, method="trimmed_mean", quantize_uplink=True
    )
    w_median, count_md, outliers_md, _ = agg.aggregate(
        updates, method="median", quantize_uplink=True
    )

    assert count_fa == count_tm == count_md == 7
    assert outliers_fa == outliers_tm == outliers_md == 1

    fedavg_err = float(np.sqrt(np.mean((w_fedavg - true_w) ** 2)))
    trimmed_err = float(np.sqrt(np.mean((w_trimmed - true_w) ** 2)))
    median_err = float(np.sqrt(np.mean((w_median - true_w) ** 2)))

    assert trimmed_err < fedavg_err * 0.25
    assert median_err < fedavg_err * 0.25


def test_int8_uplink_saves_approx_75_percent_bandwidth() -> None:
    rng = np.random.default_rng(7)
    dim = 1024
    updates = [
        ClientUpdate(
            node_id=f"NODE-{i}",
            weights=rng.normal(0.0, 0.5, size=dim).astype(np.float32),
            num_samples=80,
            link_quality=0.85,
        )
        for i in range(5)
    ]

    agg = ByzantineResilientFedAvg(trim_ratio=0.2, min_link_quality=0.25)
    _, _, _, bytes_fp32 = agg.aggregate(updates, method="trimmed_mean", quantize_uplink=False)
    _, _, _, bytes_int8 = agg.aggregate(updates, method="trimmed_mean", quantize_uplink=True)

    assert bytes_fp32 == 5 * dim * 4
    assert bytes_int8 == 5 * (dim * 1 + 8)
    savings_pct = 100.0 * (1.0 - bytes_int8 / bytes_fp32)
    assert 73.0 <= savings_pct <= 76.0


def test_low_link_quality_nodes_are_skipped() -> None:
    base = np.ones(16, dtype=np.float32)
    updates = [
        ClientUpdate("GOOD-1", base, num_samples=50, link_quality=0.80),
        ClientUpdate("GOOD-2", base * 1.02, num_samples=50, link_quality=0.30),
        ClientUpdate("GOOD-3", base * 0.98, num_samples=50, link_quality=0.25),
        ClientUpdate("DROPPED-1", base + 500.0, num_samples=200, link_quality=0.24),
        ClientUpdate("DROPPED-2", base - 500.0, num_samples=200, link_quality=0.05),
    ]

    agg = ByzantineResilientFedAvg(trim_ratio=0.2, min_link_quality=0.25)
    w_agg, participating, outliers, _ = agg.aggregate(
        updates, method="trimmed_mean", quantize_uplink=True
    )

    assert participating == 3
    assert outliers == 0
    assert float(np.sqrt(np.mean((w_agg - base) ** 2))) < 0.05


def test_all_nodes_below_link_quality_raises() -> None:
    agg = ByzantineResilientFedAvg(min_link_quality=0.5)
    updates = [ClientUpdate("LOW", np.ones(8, dtype=np.float32), 10, link_quality=0.2)]
    with pytest.raises(ValueError):
        agg.aggregate(updates)


def test_seeded_simulation_deterministic_and_beats_fedavg() -> None:
    res1 = simulate_tactical_federated_learning(
        num_nodes=7, byzantine_nodes=1, rounds=10, dim=32, seed=42
    )
    res2 = simulate_tactical_federated_learning(
        num_nodes=7, byzantine_nodes=1, rounds=10, dim=32, seed=42
    )

    assert res1["fedavg_final_error"] == res2["fedavg_final_error"]
    assert res1["trimmed_mean_final_error"] == res2["trimmed_mean_final_error"]
    assert res1["trimmed_reports"] == res2["trimmed_reports"]

    assert isinstance(res1["trimmed_reports"][0], FederatedRoundReport)
    assert len(res1["trimmed_reports"]) == 10
    assert res1["trimmed_mean_final_error"] < res1["fedavg_final_error"] * 0.25
    assert res1["total_outliers_flagged"] == 10
    assert res1["bandwidth_savings_pct"] > 65.0
