"""Uçta Bilişim (Edge-AI) SWaP-C Pareto ve Niceleme Duyarlılık Kıyaslama Modülü.

Bu modül, savunma platformlarına yönelik gömülü donanım profilleri, hassasiyet
seviyeleri (FP32/FP16/INT8) ve ağırlık budama (pruning) oranları üzerinde
SWaP-C Pareto sınırını (frontier) çıkarır, niceleme duyarlılık taraması yapar
ve kıyaslama raporlarını JSON formatında dışa aktarır.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union
import numpy as np

from pusula.edge_ai import (
    HARDWARE_PRESETS,
    HardwareProfile,
    ModelSpec,
    Precision,
    SWaPCEvaluator,
    SWaPCReport,
    magnitude_prune,
    quantize_tensor_fp16,
    quantize_tensor_int8,
)


@dataclass(frozen=True)
class ParetoPoint:
    """SWaP-C Pareto sınırı üzerindeki baskın olmayan (non-dominated) konfigürasyon."""

    model_name: str
    hardware_name: str
    precision: Precision
    pruning_sparsity: float
    wcet_ms: float
    energy_per_inference_mj: float
    total_memory_mb: float
    estimated_latency_ms: float
    fps: float
    weights_mb: float


@dataclass(frozen=True)
class QuantizationSweepEntry:
    """Niceleme ve budama duyarlılık taraması tekil sonuç kaydı."""

    label: str
    precision: Precision
    symmetric: Optional[bool]
    pruning_sparsity: float
    achieved_sparsity: float
    sqnr_db: float
    mse: float
    compression_ratio: float


def _dominates(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> bool:
    """Minimizasyon hedefleri için `a` noktasının `b` noktasını baskılayıp baskılamadığını döndürür."""
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def _to_pareto_point(report: SWaPCReport) -> ParetoPoint:
    """SWaPCReport nesnesini ParetoPoint kaydına dönüştürür."""
    return ParetoPoint(
        model_name=report.model_name,
        hardware_name=report.hardware_name,
        precision=report.precision,
        pruning_sparsity=report.pruning_sparsity,
        wcet_ms=report.wcet_ms,
        energy_per_inference_mj=report.energy_per_inference_mj,
        total_memory_mb=report.total_memory_mb,
        estimated_latency_ms=report.estimated_latency_ms,
        fps=report.fps,
        weights_mb=report.weights_mb,
    )


def compute_swap_c_pareto_frontier(
    model: ModelSpec,
    hardware_list: Optional[Sequence[HardwareProfile]] = None,
    precisions: Sequence[Precision] = ("FP32", "FP16", "INT8"),
    sparsities: Sequence[float] = (0.0, 0.3, 0.5),
    evaluator: Optional[SWaPCEvaluator] = None,
) -> List[ParetoPoint]:
    """Verilen tasarım uzayında uygun (feasible) SWaP-C Pareto sınırını hesaplar.

    Tüm `(donanım, hassasiyet, budama_oranı)` kombinasyonları `SWaPCEvaluator`
    ile değerlendirilir; tüm SWaP-C kısıtlarını sağlayan (`passed=True`)
    konfigürasyonlar arasından `(wcet_ms, energy_per_inference_mj, total_memory_mb)`
    üçlüsünü eşzamanlı minimize eden baskın olmayan (non-dominated) küme döndürülür.

    Args:
        model: Değerlendirilecek yapay zekâ model spesifikasyonu.
        hardware_list: Aday donanım profilleri. `None` ise `HARDWARE_PRESETS` kullanılır.
        precisions: Değerlendirilecek sayısal hassasiyet seviyeleri.
        sparsities: Değerlendirilecek budama seyreklik oranları `[0.0, 0.95)`.
        evaluator: Özel `SWaPCEvaluator` örneği. `None` ise varsayılan oluşturulur.

    Returns:
        `(wcet_ms, energy_per_inference_mj, total_memory_mb)` sırasına göre sıralanmış
        `ParetoPoint` listesi.
    """
    hw_candidates = list(hardware_list) if hardware_list is not None else list(HARDWARE_PRESETS.values())
    ev = evaluator if evaluator is not None else SWaPCEvaluator()

    feasible: List[ParetoPoint] = []
    for hw in hw_candidates:
        for precision in precisions:
            for sparsity in sparsities:
                report = ev.evaluate(
                    model=model,
                    hardware=hw,
                    precision=precision,
                    pruning_sparsity=sparsity,
                )
                if report.passed:
                    feasible.append(_to_pareto_point(report))

    objectives = [
        (pt.wcet_ms, pt.energy_per_inference_mj, pt.total_memory_mb)
        for pt in feasible
    ]

    frontier: List[ParetoPoint] = []
    for idx, candidate in enumerate(feasible):
        cand_obj = objectives[idx]
        dominated = any(
            _dominates(other_obj, cand_obj)
            for other_idx, other_obj in enumerate(objectives)
            if other_idx != idx
        )
        if not dominated:
            frontier.append(candidate)

    frontier.sort(key=lambda p: (p.wcet_ms, p.energy_per_inference_mj, p.total_memory_mb))
    return frontier


def _compute_sqnr_db(original: np.ndarray, reconstructed: np.ndarray) -> Tuple[float, float]:
    """Orijinal ve yeniden oluşturulmuş tensör arasındaki MSE ve SQNR (dB) değerlerini hesaplar."""
    mse = float(np.mean((original - reconstructed) ** 2))
    signal_power = float(np.mean(original**2))
    sqnr_db = float(10.0 * np.log10(signal_power / max(mse, 1e-12))) if signal_power > 0.0 else 99.0
    return mse, sqnr_db


def quantization_sensitivity_sweep(weights: np.ndarray) -> List[QuantizationSweepEntry]:
    """Ağırlık tensörü üzerinde niceleme ve budama duyarlılık taraması gerçekleştirir.

    FP32 referansı, FP16, INT8-simetrik, INT8-asimetrik ve INT8 + %30/%50 büyüklük
    tabanlı budama konfigürasyonlarının SQNR (dB), MSE ve sıkıştırma oranlarını
    karşılaştırır.

    Args:
        weights: FP32 ağırlık tensörü.

    Returns:
        Her konfigürasyon için `QuantizationSweepEntry` listesi.
    """
    arr = np.asarray(weights, dtype=np.float32)
    if arr.size == 0:
        raise ValueError("Ağırlık tensörü boş olamaz.")

    results: List[QuantizationSweepEntry] = []

    # 1. FP32 Referans
    fp32_mse, fp32_sqnr = _compute_sqnr_db(arr, arr)
    results.append(
        QuantizationSweepEntry(
            label="FP32",
            precision="FP32",
            symmetric=None,
            pruning_sparsity=0.0,
            achieved_sparsity=float(np.mean(arr == 0.0)),
            sqnr_db=fp32_sqnr,
            mse=fp32_mse,
            compression_ratio=1.0,
        )
    )

    # 2. FP16
    _, _, fp16_metrics = quantize_tensor_fp16(arr)
    results.append(
        QuantizationSweepEntry(
            label="FP16",
            precision="FP16",
            symmetric=None,
            pruning_sparsity=0.0,
            achieved_sparsity=float(np.mean(arr == 0.0)),
            sqnr_db=fp16_metrics.sqnr_db,
            mse=fp16_metrics.mse,
            compression_ratio=fp16_metrics.compression_ratio,
        )
    )

    # 3. INT8-simetrik
    _, _, int8_sym_metrics = quantize_tensor_int8(arr, symmetric=True)
    results.append(
        QuantizationSweepEntry(
            label="INT8-symmetric",
            precision="INT8",
            symmetric=True,
            pruning_sparsity=0.0,
            achieved_sparsity=float(np.mean(arr == 0.0)),
            sqnr_db=int8_sym_metrics.sqnr_db,
            mse=int8_sym_metrics.mse,
            compression_ratio=int8_sym_metrics.compression_ratio,
        )
    )

    # 4. INT8-asimetrik
    _, _, int8_asym_metrics = quantize_tensor_int8(arr, symmetric=False)
    results.append(
        QuantizationSweepEntry(
            label="INT8-asymmetric",
            precision="INT8",
            symmetric=False,
            pruning_sparsity=0.0,
            achieved_sparsity=float(np.mean(arr == 0.0)),
            sqnr_db=int8_asym_metrics.sqnr_db,
            mse=int8_asym_metrics.mse,
            compression_ratio=int8_asym_metrics.compression_ratio,
        )
    )

    # 5-6. INT8 + %30 ve %50 budama
    for sparsity in (0.3, 0.5):
        pruned, achieved = magnitude_prune(arr, sparsity=sparsity)
        _, deq, _ = quantize_tensor_int8(pruned, symmetric=True)
        mse, sqnr_db = _compute_sqnr_db(arr, deq)
        effective_compression = round(4.0 / max(1.0 - achieved, 1e-6), 3)
        pct = int(round(sparsity * 100))
        results.append(
            QuantizationSweepEntry(
                label=f"INT8+{pct}%-pruning",
                precision="INT8",
                symmetric=True,
                pruning_sparsity=sparsity,
                achieved_sparsity=achieved,
                sqnr_db=sqnr_db,
                mse=mse,
                compression_ratio=effective_compression,
            )
        )

    return results


def _json_default(obj: Any) -> Any:
    """Dataclass ve NumPy tiplerini JSON uyumlu Python tiplerine dönüştürür."""
    if is_dataclass(obj) and not isinstance(obj, type):
        return asdict(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, Path):
        return str(obj)
    raise TypeError(f"JSON serileştirilemeyen tip: {type(obj).__name__}")


def export_benchmark_json(
    report_dict: Mapping[str, Any],
    output_path: Union[str, Path],
) -> Path:
    """Kıyaslama rapor sözlüğünü UTF-8 JSON dosyası olarak dışa aktarır.

    Args:
        report_dict: Dışa aktarılacak rapor verisi (dataclass ve NumPy tipleri desteklenir).
        output_path: Hedef JSON dosya yolu. Üst dizinler yoksa otomatik oluşturulur.

    Returns:
        Yazılan JSON dosyasının `Path` nesnesi.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(
        dict(report_dict),
        indent=2,
        ensure_ascii=False,
        default=_json_default,
    )
    path.write_text(serialized, encoding="utf-8")
    return path
