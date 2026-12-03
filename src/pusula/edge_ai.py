"""1. Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu Modülü.

Bu modül, savunma platformları (İHA, İDA, İKA) için SWaP-C (Size, Weight, Power, Cost)
kısıtları altında derin öğrenme modellerinin niceleme (INT8/FP16), budama (pruning)
ve RTOS determinizm (WCET/jitter) analizlerini gerçekleştirir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Literal, Tuple
import numpy as np


Precision = Literal["FP32", "FP16", "INT8"]


@dataclass(frozen=True)
class HardwareProfile:
    """Gömülü savunma donanımı SWaP-C ve hesaplama profili."""

    name: str
    tops_fp32: float
    tops_fp16: float
    tops_int8: float
    memory_mb: float
    power_watts: float
    weight_grams: float
    volume_cm3: float
    unit_cost_usd: float
    rtos_jitter_ms: float = 0.5


HARDWARE_PRESETS: Dict[str, HardwareProfile] = {
    "jetson-orin-nano": HardwareProfile(
        name="NVIDIA Jetson Orin Nano (15W)",
        tops_fp32=2.5,
        tops_fp16=20.0,
        tops_int8=40.0,
        memory_mb=8192.0,
        power_watts=15.0,
        weight_grams=175.0,
        volume_cm3=145.0,
        unit_cost_usd=499.0,
        rtos_jitter_ms=1.2,
    ),
    "jetson-agx-orin": HardwareProfile(
        name="NVIDIA Jetson AGX Orin (60W)",
        tops_fp32=17.0,
        tops_fp16=138.0,
        tops_int8=275.0,
        memory_mb=65536.0,
        power_watts=60.0,
        weight_grams=510.0,
        volume_cm3=480.0,
        unit_cost_usd=1999.0,
        rtos_jitter_ms=0.8,
    ),
    "raspberry-pi-5": HardwareProfile(
        name="Raspberry Pi 5 (CPU Edge)",
        tops_fp32=0.18,
        tops_fp16=0.35,
        tops_int8=0.70,
        memory_mb=8192.0,
        power_watts=12.0,
        weight_grams=46.0,
        volume_cm3=75.0,
        unit_cost_usd=80.0,
        rtos_jitter_ms=2.5,
    ),
    "tactical-npu-rtos": HardwareProfile(
        name="Tactical Edge NPU + PREEMPT_RT",
        tops_fp32=1.5,
        tops_fp16=12.0,
        tops_int8=26.0,
        memory_mb=4096.0,
        power_watts=8.0,
        weight_grams=95.0,
        volume_cm3=88.0,
        unit_cost_usd=350.0,
        rtos_jitter_ms=0.15,
    ),
}


@dataclass(frozen=True)
class ModelSpec:
    """Yapay zekâ modeli hesaplama ve görev gereksinimleri."""

    name: str
    parameters_m: float  # Milyon parametre
    gflops: float  # Çıkarım başına GFLOPs
    activation_mb_fp32: float  # FP32 aktivasyon belleği (MB)
    max_latency_ms: float  # Deterministik üst sınır (deadline)
    max_power_watts: float = 25.0
    max_weight_grams: float = 300.0


@dataclass(frozen=True)
class QuantizationMetrics:
    """Niceleme (quantization) kalite ve sıkıştırma metrikleri."""

    precision: Precision
    compression_ratio: float
    mse: float
    sqnr_db: float
    scale: float
    zero_point: int


@dataclass
class SWaPCReport:
    """Bir model + donanım + hassasiyet kombinasyonu için SWaP-C uygunluk raporu."""

    model_name: str
    hardware_name: str
    precision: Precision
    pruning_sparsity: float
    weights_mb: float
    total_memory_mb: float
    estimated_latency_ms: float
    wcet_ms: float
    fps: float
    energy_per_inference_mj: float
    fits_memory: bool
    meets_deadline: bool
    meets_power: bool
    meets_weight: bool
    recommendations: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return (
            self.fits_memory
            and self.meets_deadline
            and self.meets_power
            and self.meets_weight
        )


def quantize_tensor_int8(
    tensor: np.ndarray, symmetric: bool = True
) -> Tuple[np.ndarray, np.ndarray, QuantizationMetrics]:
    """FP32 tensörü INT8 formatına niceler ve geri-niceleme (dequantize) hatasını ölçer.

    Args:
        tensor: Girdi FP32 ağırlık veya aktivasyon tensörü.
        symmetric: True ise simetrik [-127, 127], False ise asimetrik [-128, 127].

    Returns:
        (quantized_int8, dequantized_fp32, QuantizationMetrics)
    """
    arr = np.asarray(tensor, dtype=np.float32)
    if arr.size == 0:
        raise ValueError("Tensör boş olamaz.")

    if symmetric:
        max_abs = float(np.max(np.abs(arr)))
        scale = max_abs / 127.0 if max_abs > 1e-12 else 1.0
        zero_point = 0
        q = np.clip(np.round(arr / scale), -127, 127).astype(np.int8)
    else:
        min_val = float(np.min(arr))
        max_val = float(np.max(arr))
        scale = (max_val - min_val) / 255.0 if (max_val - min_val) > 1e-12 else 1.0
        zero_point = int(np.clip(np.round(-128.0 - min_val / scale), -128, 127))
        q = np.clip(np.round(arr / scale) + zero_point, -128, 127).astype(np.int8)

    deq = (q.astype(np.float32) - zero_point) * scale
    mse = float(np.mean((arr - deq) ** 2))
    signal_power = float(np.mean(arr**2))
    sqnr_db = 10.0 * np.log10(signal_power / max(mse, 1e-12)) if signal_power > 0 else 99.0

    metrics = QuantizationMetrics(
        precision="INT8",
        compression_ratio=4.0,
        mse=mse,
        sqnr_db=float(sqnr_db),
        scale=scale,
        zero_point=zero_point,
    )
    return q, deq, metrics


def quantize_tensor_fp16(
    tensor: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, QuantizationMetrics]:
    """FP32 tensörü FP16 formatına niceler ve SQNR/MSE metriklerini hesaplar."""
    arr = np.asarray(tensor, dtype=np.float32)
    if arr.size == 0:
        raise ValueError("Tensör boş olamaz.")

    q16 = arr.astype(np.float16)
    deq = q16.astype(np.float32)
    mse = float(np.mean((arr - deq) ** 2))
    signal_power = float(np.mean(arr**2))
    sqnr_db = 10.0 * np.log10(signal_power / max(mse, 1e-12)) if signal_power > 0 else 99.0

    metrics = QuantizationMetrics(
        precision="FP16",
        compression_ratio=2.0,
        mse=mse,
        sqnr_db=float(sqnr_db),
        scale=1.0,
        zero_point=0,
    )
    return q16, deq, metrics


def magnitude_prune(tensor: np.ndarray, sparsity: float) -> Tuple[np.ndarray, float]:
    """Büyüklük tabanlı (magnitude-based) ağırlık budaması uygular.

    Args:
        tensor: Ağırlık tensörü.
        sparsity: [0.0, 0.99] aralığında hedeflenen seyreklik oranı.

    Returns:
        (pruned_tensor, achieved_sparsity)
    """
    if not (0.0 <= sparsity < 1.0):
        raise ValueError("Sparsity 0.0 ile 1.0 arasında olmalıdır.")

    arr = np.asarray(tensor, dtype=np.float32).copy()
    if sparsity == 0.0:
        return arr, 0.0

    threshold = float(np.quantile(np.abs(arr), sparsity))
    mask = np.abs(arr) >= threshold
    pruned = arr * mask
    achieved = float(np.mean(pruned == 0.0))
    return pruned, achieved


class SWaPCEvaluator:
    """Savunma platformları için SWaP-C ve RTOS determinizm değerlendiricisi."""

    BYTES_PER_PARAM: Dict[Precision, float] = {
        "FP32": 4.0,
        "FP16": 2.0,
        "INT8": 1.0,
    }

    def __init__(self, utilization_efficiency: float = 0.55) -> None:
        self.utilization_efficiency = utilization_efficiency

    def evaluate(
        self,
        model: ModelSpec,
        hardware: HardwareProfile,
        precision: Precision = "INT8",
        pruning_sparsity: float = 0.0,
    ) -> SWaPCReport:
        """Modelin hedef donanımda SWaP-C ve gerçek zamanlı kısıtları sağlayıp sağlamadığını analiz eder."""
        if not (0.0 <= pruning_sparsity < 0.95):
            raise ValueError("pruning_sparsity [0.0, 0.95) aralığında olmalıdır.")

        bytes_per_param = self.BYTES_PER_PARAM[precision]
        effective_params_m = model.parameters_m * (1.0 - pruning_sparsity * 0.7)
        weights_mb = (effective_params_m * 1e6 * bytes_per_param) / (1024.0**2)

        act_scale = bytes_per_param / 4.0
        runtime_overhead_mb = 96.0  # TensorRT / ONNX Runtime motor + bellek havuzu
        total_memory_mb = weights_mb + (model.activation_mb_fp32 * act_scale) + runtime_overhead_mb

        if precision == "FP32":
            peak_tops = hardware.tops_fp32
        elif precision == "FP16":
            peak_tops = hardware.tops_fp16
        else:
            peak_tops = hardware.tops_int8

        effective_gflops = model.gflops * (1.0 - pruning_sparsity * 0.5)
        effective_tflops = max(peak_tops * self.utilization_efficiency, 1e-6)
        # 1 TOPS = 1000 GFLOP/s -> latency(ms) = (gflops / (tflops * 1000)) * 1000 = gflops / tflops
        compute_latency_ms = effective_gflops / effective_tflops
        memory_transfer_overhead_ms = 0.4 + (weights_mb / 2500.0)
        estimated_latency_ms = compute_latency_ms + memory_transfer_overhead_ms
        wcet_ms = estimated_latency_ms * 1.15 + hardware.rtos_jitter_ms

        fps = 1000.0 / max(estimated_latency_ms, 1e-6)
        energy_per_inference_mj = hardware.power_watts * estimated_latency_ms

        fits_memory = total_memory_mb <= hardware.memory_mb * 0.80
        meets_deadline = wcet_ms <= model.max_latency_ms
        meets_power = hardware.power_watts <= model.max_power_watts
        meets_weight = hardware.weight_grams <= model.max_weight_grams

        recommendations: List[str] = []
        if not meets_deadline:
            if precision != "INT8":
                recommendations.append("Gecikmeyi düşürmek için INT8 PTQ/QAT niceleme uygulayın.")
            if pruning_sparsity < 0.3:
                recommendations.append("Yapısal budama (structured pruning >= %30) veya bilgi damıtma değerlendirin.")
            if hardware.rtos_jitter_ms > 1.0:
                recommendations.append("Deterministik WCET için Linux PREEMPT_RT veya RTOS çekirdeğine geçin.")
        if not fits_memory:
            recommendations.append("Bellek bütçesi aşıldı: daha küçük omurga (backbone) veya INT8 ağırlık sıkıştırması kullanın.")
        if not meets_power:
            recommendations.append("Güç bütçesi aşıldı: düşük TDP'li NPU/Orin Nano sınıfı donanıma yönelin.")
        if not meets_weight:
            recommendations.append("Ağırlık bütçesi aşıldı: taşıyıcı kart (carrier board) ve soğutucu optimizasyonu yapın.")
        if not recommendations:
            recommendations.append("Tüm SWaP-C ve deterministik gecikme kriterleri karşılandı.")

        return SWaPCReport(
            model_name=model.name,
            hardware_name=hardware.name,
            precision=precision,
            pruning_sparsity=pruning_sparsity,
            weights_mb=round(weights_mb, 2),
            total_memory_mb=round(total_memory_mb, 2),
            estimated_latency_ms=round(estimated_latency_ms, 3),
            wcet_ms=round(wcet_ms, 3),
            fps=round(fps, 1),
            energy_per_inference_mj=round(energy_per_inference_mj, 2),
            fits_memory=fits_memory,
            meets_deadline=meets_deadline,
            meets_power=meets_power,
            meets_weight=meets_weight,
            recommendations=recommendations,
        )


def simulate_rtos_jitter(
    nominal_latency_ms: float,
    jitter_std_ms: float,
    deadline_ms: float,
    iterations: int = 500,
    seed: int = 42,
) -> Dict[str, float]:
    """RTOS çıkarım döngüsünde gecikme dağılımı (p50, p99, WCET, deadline kaçırma oranı) simülasyonu."""
    rng = np.random.default_rng(seed)
    # Log-normal kuyruk + Gaussian jitter modeli
    samples = nominal_latency_ms + np.abs(rng.normal(0.0, jitter_std_ms, size=iterations))
    misses = float(np.mean(samples > deadline_ms))
    return {
        "p50_ms": float(np.percentile(samples, 50)),
        "p99_ms": float(np.percentile(samples, 99)),
        "wcet_ms": float(np.max(samples)),
        "deadline_miss_rate": misses,
    }
