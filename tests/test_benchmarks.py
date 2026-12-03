import json
from pathlib import Path

import numpy as np
import pytest

from pusula.benchmarks import (
    ParetoPoint,
    QuantizationSweepEntry,
    compute_swap_c_pareto_frontier,
    export_benchmark_json,
    quantization_sensitivity_sweep,
)
from pusula.edge_ai import (
    HARDWARE_PRESETS,
    HardwareProfile,
    ModelSpec,
    SWaPCEvaluator,
)


def _dominates(a: tuple[float, float, float], b: tuple[float, float, float]) -> bool:
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def _sample_model() -> ModelSpec:
    return ModelSpec(
        name="TestUAV-Detector",
        parameters_m=10.0,
        gflops=24.0,
        activation_mb_fp32=64.0,
        max_latency_ms=15.0,
        max_power_watts=25.0,
        max_weight_grams=250.0,
    )


def test_pareto_frontier_non_dominance_and_completeness() -> None:
    model = _sample_model()
    hardware_list = list(HARDWARE_PRESETS.values())
    precisions = ("FP32", "FP16", "INT8")
    sparsities = (0.0, 0.3, 0.5)

    evaluator = SWaPCEvaluator()
    feasible_reports = [
        evaluator.evaluate(model, hw, precision=p, pruning_sparsity=s)
        for hw in hardware_list
        for p in precisions
        for s in sparsities
    ]
    feasible_reports = [r for r in feasible_reports if r.passed]
    assert len(feasible_reports) > 0

    frontier = compute_swap_c_pareto_frontier(
        model=model,
        hardware_list=hardware_list,
        precisions=precisions,
        sparsities=sparsities,
        evaluator=evaluator,
    )
    assert len(frontier) > 0
    assert all(isinstance(pt, ParetoPoint) for pt in frontier)

    frontier_objs = [
        (pt.wcet_ms, pt.energy_per_inference_mj, pt.total_memory_mb)
        for pt in frontier
    ]
    feasible_objs = [
        (r.wcet_ms, r.energy_per_inference_mj, r.total_memory_mb)
        for r in feasible_reports
    ]

    # Sınır üzerindeki hiçbir nokta başka bir uygun nokta tarafından baskılanmamalıdır
    for f_obj in frontier_objs:
        assert not any(_dominates(other, f_obj) for other in feasible_objs)

    # Sınır dışındaki her uygun nokta en az bir Pareto noktası tarafından baskılanmalıdır
    frontier_set = set(frontier_objs)
    for obj in feasible_objs:
        if obj not in frontier_set:
            assert any(_dominates(f_obj, obj) for f_obj in frontier_objs)

    # Deterministik sıralama kontrolü
    assert frontier_objs == sorted(frontier_objs)


def test_pareto_frontier_captures_tradeoff_between_latency_and_energy() -> None:
    model = ModelSpec(
        name="Tradeoff-Model",
        parameters_m=8.0,
        gflops=20.0,
        activation_mb_fp32=32.0,
        max_latency_ms=20.0,
        max_power_watts=30.0,
        max_weight_grams=300.0,
    )
    fast_power_hungry = HardwareProfile(
        name="Fast-HighPower",
        tops_fp32=4.0,
        tops_fp16=30.0,
        tops_int8=60.0,
        memory_mb=8192.0,
        power_watts=25.0,
        weight_grams=200.0,
        volume_cm3=150.0,
        unit_cost_usd=600.0,
        rtos_jitter_ms=0.2,
    )
    slow_ultra_low_power = HardwareProfile(
        name="Slow-LowPower",
        tops_fp32=1.0,
        tops_fp16=8.0,
        tops_int8=16.0,
        memory_mb=4096.0,
        power_watts=5.0,
        weight_grams=80.0,
        volume_cm3=60.0,
        unit_cost_usd=250.0,
        rtos_jitter_ms=0.2,
    )

    frontier = compute_swap_c_pareto_frontier(
        model=model,
        hardware_list=[fast_power_hungry, slow_ultra_low_power],
        precisions=("INT8",),
        sparsities=(0.0,),
    )
    hw_names = {pt.hardware_name for pt in frontier}
    assert hw_names == {"Fast-HighPower", "Slow-LowPower"}
    assert frontier[0].hardware_name == "Fast-HighPower"
    assert frontier[0].wcet_ms < frontier[1].wcet_ms
    assert frontier[0].energy_per_inference_mj > frontier[1].energy_per_inference_mj


def test_pareto_frontier_empty_when_infeasible() -> None:
    impossible_model = ModelSpec(
        name="Impossible-Model",
        parameters_m=50.0,
        gflops=200.0,
        activation_mb_fp32=256.0,
        max_latency_ms=0.1,
        max_power_watts=1.0,
        max_weight_grams=10.0,
    )
    frontier = compute_swap_c_pareto_frontier(model=impossible_model)
    assert frontier == []


def test_quantization_sensitivity_sweep_ordering() -> None:
    rng = np.random.default_rng(42)
    weights = rng.normal(0.0, 0.5, size=(128, 128)).astype(np.float32)

    sweep = quantization_sensitivity_sweep(weights)
    assert len(sweep) == 6
    assert all(isinstance(entry, QuantizationSweepEntry) for entry in sweep)

    by_label = {entry.label: entry for entry in sweep}
    expected_labels = [
        "FP32",
        "FP16",
        "INT8-symmetric",
        "INT8-asymmetric",
        "INT8+30%-pruning",
        "INT8+50%-pruning",
    ]
    assert [entry.label for entry in sweep] == expected_labels

    # SQNR azalan sıralama: FP32 > FP16 > INT8-sym > INT8+30% > INT8+50%
    assert (
        by_label["FP32"].sqnr_db
        > by_label["FP16"].sqnr_db
        > by_label["INT8-symmetric"].sqnr_db
        > by_label["INT8+30%-pruning"].sqnr_db
        > by_label["INT8+50%-pruning"].sqnr_db
    )
    assert by_label["INT8-asymmetric"].sqnr_db > by_label["INT8+30%-pruning"].sqnr_db

    # MSE artan sıralama: FP32 (0.0) < FP16 < INT8-sym < INT8+30% < INT8+50%
    assert by_label["FP32"].mse == pytest.approx(0.0, abs=1e-12)
    assert (
        by_label["FP32"].mse
        < by_label["FP16"].mse
        < by_label["INT8-symmetric"].mse
        < by_label["INT8+30%-pruning"].mse
        < by_label["INT8+50%-pruning"].mse
    )

    # Sıkıştırma oranı artan sıralama
    assert by_label["FP32"].compression_ratio == pytest.approx(1.0)
    assert by_label["FP16"].compression_ratio == pytest.approx(2.0)
    assert by_label["INT8-symmetric"].compression_ratio == pytest.approx(4.0)
    assert by_label["INT8-asymmetric"].compression_ratio == pytest.approx(4.0)
    assert (
        4.0
        < by_label["INT8+30%-pruning"].compression_ratio
        < by_label["INT8+50%-pruning"].compression_ratio
    )


def test_quantization_sensitivity_asymmetric_beats_symmetric_on_nonnegative_weights() -> None:
    rng = np.random.default_rng(7)
    nonnegative = np.abs(rng.normal(loc=0.0, scale=0.5, size=(128, 128))).astype(np.float32)

    sweep = quantization_sensitivity_sweep(nonnegative)
    by_label = {entry.label: entry for entry in sweep}
    assert by_label["INT8-asymmetric"].sqnr_db > by_label["INT8-symmetric"].sqnr_db
    assert by_label["INT8-asymmetric"].mse < by_label["INT8-symmetric"].mse


def test_quantization_sensitivity_sweep_empty_raises() -> None:
    with pytest.raises(ValueError):
        quantization_sensitivity_sweep(np.array([], dtype=np.float32))


def test_export_benchmark_json(tmp_path: Path) -> None:
    model = _sample_model()
    frontier = compute_swap_c_pareto_frontier(
        model=model,
        precisions=("FP16", "INT8"),
        sparsities=(0.0, 0.3),
    )
    rng = np.random.default_rng(99)
    sweep = quantization_sensitivity_sweep(rng.normal(0.0, 1.0, size=(32, 32)).astype(np.float32))

    report = {
        "baslik": "Uçta Bilişim SWaP-C Kıyaslama Raporu",
        "pareto_frontier": frontier,
        "quantization_sweep": sweep,
        "summary_metric": np.float32(12.5),
        "count": np.int64(len(frontier)),
    }

    output_file = tmp_path / "nested" / "reports" / "swap_c.json"
    written_path = export_benchmark_json(report, output_file)

    assert written_path == output_file
    assert written_path.exists()

    loaded = json.loads(written_path.read_text(encoding="utf-8"))
    assert loaded["baslik"] == "Uçta Bilişim SWaP-C Kıyaslama Raporu"
    assert loaded["count"] == len(frontier)
    assert loaded["summary_metric"] == pytest.approx(12.5)
    assert len(loaded["pareto_frontier"]) == len(frontier)
    assert len(loaded["quantization_sweep"]) == 6
    assert loaded["quantization_sweep"][0]["label"] == "FP32"
