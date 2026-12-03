import numpy as np
import pytest

from pusula.edge_ai import (
    HARDWARE_PRESETS,
    ModelSpec,
    SWaPCEvaluator,
    magnitude_prune,
    quantize_tensor_fp16,
    quantize_tensor_int8,
    simulate_rtos_jitter,
)


def test_int8_quantization_quality_and_compression() -> None:
    rng = np.random.default_rng(123)
    w = rng.normal(0.0, 1.0, size=(128, 128)).astype(np.float32)
    q, deq, metrics = quantize_tensor_int8(w, symmetric=True)
    assert q.dtype == np.int8
    assert deq.shape == w.shape
    assert metrics.compression_ratio == 4.0
    assert metrics.sqnr_db > 30.0


def test_fp16_quantization_and_pruning() -> None:
    rng = np.random.default_rng(7)
    w = rng.normal(0.0, 0.5, size=(64, 64)).astype(np.float32)
    q16, _, m16 = quantize_tensor_fp16(w)
    assert q16.dtype == np.float16
    assert m16.sqnr_db > 55.0

    pruned, achieved = magnitude_prune(w, sparsity=0.5)
    assert pruned.shape == w.shape
    assert 0.45 <= achieved <= 0.55


def test_swap_c_evaluator_int8_beats_fp32_latency() -> None:
    model = ModelSpec(
        name="MiniUAV-Detector",
        parameters_m=6.0,
        gflops=12.0,
        activation_mb_fp32=48.0,
        max_latency_ms=15.0,
        max_power_watts=20.0,
        max_weight_grams=250.0,
    )
    hw = HARDWARE_PRESETS["jetson-orin-nano"]
    ev = SWaPCEvaluator()
    rep_fp32 = ev.evaluate(model, hw, precision="FP32")
    rep_int8 = ev.evaluate(model, hw, precision="INT8", pruning_sparsity=0.3)

    assert rep_int8.wcet_ms < rep_fp32.wcet_ms
    assert rep_int8.total_memory_mb < rep_fp32.total_memory_mb
    assert rep_int8.passed is True


def test_rtos_jitter_simulation() -> None:
    stats = simulate_rtos_jitter(nominal_latency_ms=4.0, jitter_std_ms=0.2, deadline_ms=10.0, iterations=300)
    assert stats["p50_ms"] <= stats["p99_ms"] <= stats["wcet_ms"]
    assert stats["deadline_miss_rate"] == pytest.approx(0.0, abs=1e-6)
