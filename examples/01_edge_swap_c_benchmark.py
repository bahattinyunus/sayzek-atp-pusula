"""Örnek 01: Uçta Bilişim (Edge-AI) SWaP-C Pareto Sınırı ve Niceleme Duyarlılık Kıyaslaması.

Kullanım:
    python examples/01_edge_swap_c_benchmark.py
    python examples/01_edge_swap_c_benchmark.py --export results/swap_c_benchmark.json
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
from pathlib import Path
import sys

import numpy as np
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Paket kurulmadan doğrudan çalıştırmayı desteklemek için src yolunu ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pusula.benchmarks import (  # noqa: E402
    compute_swap_c_pareto_frontier,
    export_benchmark_json,
    quantization_sensitivity_sweep,
)
from pusula.edge_ai import HARDWARE_PRESETS, ModelSpec  # noqa: E402


def run_benchmark(export_path: Path | None = None) -> None:
    """SWaP-C Pareto analizi ve niceleme duyarlılık taramasını çalıştırır ve tabloları yazdırır."""
    console = Console()

    model = ModelSpec(
        name="TaktikIHA-EO-Tespit-v1",
        parameters_m=11.2,
        gflops=28.5,
        activation_mb_fp32=64.0,
        max_latency_ms=15.0,
        max_power_watts=65.0,
        max_weight_grams=550.0,
    )

    console.print(
        Panel.fit(
            f"[bold cyan]SAYZEK-ATP-PUSULA — Edge-AI SWaP-C Kıyaslaması[/bold cyan]\n"
            f"Model: [bold]{model.name}[/bold] | Parametre: {model.parameters_m}M | "
            f"GFLOPs: {model.gflops} | Üst Sınır (WCET): {model.max_latency_ms} ms | "
            f"Güç <= {model.max_power_watts} W | Ağırlık <= {model.max_weight_grams} g",
            border_style="cyan",
        )
    )

    hardware_list = list(HARDWARE_PRESETS.values())
    precisions = ("FP32", "FP16", "INT8")
    sparsities = (0.0, 0.3, 0.5)

    frontier = compute_swap_c_pareto_frontier(
        model=model,
        hardware_list=hardware_list,
        precisions=precisions,
        sparsities=sparsities,
    )

    pareto_table = Table(
        title="SWaP-C Pareto Sınırı (Baskın Olmayan Uygun Konfigürasyonlar)",
        show_lines=True,
    )
    pareto_table.add_column("Donanım", style="bold cyan")
    pareto_table.add_column("Hassasiyet", justify="center", style="magenta")
    pareto_table.add_column("Budama", justify="right")
    pareto_table.add_column("WCET (ms)", justify="right", style="green")
    pareto_table.add_column("Enerji (mJ)", justify="right", style="yellow")
    pareto_table.add_column("Toplam Bellek (MB)", justify="right", style="blue")
    pareto_table.add_column("FPS", justify="right")

    for point in frontier:
        pareto_table.add_row(
            point.hardware_name,
            point.precision,
            f"%{int(round(point.pruning_sparsity * 100))}",
            f"{point.wcet_ms:.3f}",
            f"{point.energy_per_inference_mj:.2f}",
            f"{point.total_memory_mb:.2f}",
            f"{point.fps:.1f}",
        )

    console.print(pareto_table)

    rng = np.random.default_rng(42)
    synthetic_weights = rng.normal(loc=0.0, scale=0.35, size=(256, 256)).astype(np.float32)
    sweep_entries = quantization_sensitivity_sweep(synthetic_weights)

    sweep_table = Table(
        title="Niceleme ve Budama Duyarlılık Taraması (256x256 Ağırlık Tensörü)",
        show_lines=True,
    )
    sweep_table.add_column("Konfigürasyon", style="bold cyan")
    sweep_table.add_column("Hassasiyet", justify="center", style="magenta")
    sweep_table.add_column("Ulaşılan Seyreklik", justify="right")
    sweep_table.add_column("SQNR (dB)", justify="right", style="green")
    sweep_table.add_column("MSE", justify="right", style="yellow")
    sweep_table.add_column("Sıkıştırma Oranı", justify="right", style="blue")

    for entry in sweep_entries:
        sweep_table.add_row(
            entry.label,
            entry.precision,
            f"%{entry.achieved_sparsity * 100:.1f}",
            f"{entry.sqnr_db:.2f}",
            f"{entry.mse:.2e}",
            f"{entry.compression_ratio:.2f}x",
        )

    console.print(sweep_table)

    if export_path is not None:
        report = {
            "model": asdict(model),
            "pareto_frontier": frontier,
            "quantization_sensitivity_sweep": sweep_entries,
        }
        saved_path = export_benchmark_json(report, export_path)
        console.print(f"[bold green]Kıyaslama raporu dışa aktarıldı:[/bold green] {saved_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Edge-AI SWaP-C Pareto ve niceleme duyarlılık kıyaslama örneği."
    )
    parser.add_argument(
        "--export",
        type=Path,
        default=None,
        help="İsteğe bağlı JSON çıktı dosya yolu.",
    )
    args = parser.parse_args()
    run_benchmark(export_path=args.export)


if __name__ == "__main__":
    main()
