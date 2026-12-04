"""Örnek 17: DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme.

Kullanım:
    PYTHONPATH=src python examples/17_federated_edge_byzantine.py
"""

from __future__ import annotations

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

from pusula.federated_edge import (  # noqa: E402
    ByzantineResilientFedAvg,
    ClientUpdate,
    simulate_tactical_federated_learning,
)


def run_demo() -> None:
    """Byzantine saldırısı altında FedAvg vs. Trimmed-Mean ve INT8 tasarrufunu gösterir."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme[/bold cyan]\n"
            "Kesintili/Sınırlı (DIL) Taktik Hatlarda INT8 Yukarı Bağlantı ve Zehirleme Saldırısı Savunması",
            border_style="cyan",
        )
    )

    # 1. Çok Turlu Byzantine Saldırısı Simülasyonu (7 düğüm, 1 Byzantine, 256 boyutlu başlık katmanı)
    sim = simulate_tactical_federated_learning(
        num_nodes=7,
        byzantine_nodes=1,
        rounds=10,
        dim=256,
        seed=42,
    )

    round_table = Table(
        title="1. Byzantine Saldırısı Altında Tur Bazlı FedAvg vs. Trimmed-Mean (INT8 Uplink)",
        show_lines=True,
    )
    round_table.add_column("Tur", justify="right", style="bold cyan")
    round_table.add_column("Katılımcı", justify="right")
    round_table.add_column("FedAvg RMSE", justify="right", style="red")
    round_table.add_column("Trimmed-Mean RMSE", justify="right", style="green")
    round_table.add_column("Aykırı (Byzantine)", justify="right", style="yellow")
    round_table.add_column("FP32 (Bayt)", justify="right")
    round_table.add_column("INT8 (Bayt)", justify="right")
    round_table.add_column("BW Tasarrufu", justify="right", style="bold green")

    for r_fa, r_tm in zip(sim["fedavg_reports"], sim["trimmed_reports"]):
        round_table.add_row(
            str(r_tm.round_idx),
            str(r_tm.participating_nodes),
            f"{r_fa.mean_param_error:.4f}",
            f"{r_tm.mean_param_error:.4f}",
            str(r_tm.byzantine_outliers_flagged),
            f"{r_tm.comm_bytes_fp32:,}",
            f"{r_tm.comm_bytes_int8:,}",
            f"%{r_tm.bandwidth_savings_pct:.2f}",
        )

    console.print(round_table)

    # 2. DIL Bağlantı Kalitesi Filtrelemesi ve Yöntem Karşılaştırması
    rng = np.random.default_rng(7)
    true_w = np.linspace(-1.0, 1.0, 512, dtype=np.float32)
    dil_updates = [
        ClientUpdate("IHA-01", true_w + rng.normal(0.0, 0.02, 512).astype(np.float32), 120, link_quality=0.92),
        ClientUpdate("IHA-02", true_w + rng.normal(0.0, 0.02, 512).astype(np.float32), 110, link_quality=0.81),
        ClientUpdate("IDA-01", true_w + rng.normal(0.0, 0.02, 512).astype(np.float32), 95, link_quality=0.68),
        ClientUpdate("IKA-01", true_w + rng.normal(0.0, 0.02, 512).astype(np.float32), 105, link_quality=0.74),
        ClientUpdate("IKA-02-LOWLINK", true_w + 50.0, 100, link_quality=0.12),  # DIL eşik altı -> elenir
        ClientUpdate("BYZANTINE-01", true_w + 25.0, 150, link_quality=0.95),  # Kötücül düğüm
    ]

    agg = ByzantineResilientFedAvg(trim_ratio=0.2, min_link_quality=0.25)
    method_table = Table(
        title="2. DIL Bağlantı Filtrelemesi (min_link=0.25) ve Toplama Yöntemi Karşılaştırması (dim=512)",
        show_lines=True,
    )
    method_table.add_column("Yöntem", style="bold cyan")
    method_table.add_column("Niceleme")
    method_table.add_column("Aktif / Toplam", justify="right")
    method_table.add_column("Aykırı Tespit", justify="right")
    method_table.add_column("RMSE Hata", justify="right")
    method_table.add_column("İletilen Veri", justify="right")

    for method, quant in [
        ("fedavg", False),
        ("fedavg", True),
        ("trimmed_mean", True),
        ("median", True),
    ]:
        w_out, active_cnt, flagged, comm_b = agg.aggregate(
            dil_updates, method=method, quantize_uplink=quant  # type: ignore[arg-type]
        )
        rmse = float(np.sqrt(np.mean((w_out - true_w) ** 2)))
        err_style = "green" if rmse < 0.1 else "red"
        method_table.add_row(
            method,
            "INT8" if quant else "FP32",
            f"{active_cnt} / {len(dil_updates)}",
            str(flagged),
            f"[{err_style}]{rmse:.4f}[/{err_style}]",
            f"{comm_b:,} B",
        )

    console.print(method_table)

    console.print(
        Panel.fit(
            f"[bold green]Özet Sonuçlar:[/bold green]\n"
            f"• FedAvg Son Hata (RMSE): [red]{sim['fedavg_final_error']:.4f}[/red]\n"
            f"• Trimmed-Mean Son Hata (RMSE): [green]{sim['trimmed_mean_final_error']:.4f}[/green] "
            f"([bold]{sim['error_reduction_ratio']:.1f}x[/bold] daha düşük hata)\n"
            f"• Toplam Bant Genişliği Tasarrufu (INT8 vs FP32): "
            f"[bold green]%{sim['bandwidth_savings_pct']:.2f}[/bold green] "
            f"({sim['total_comm_bytes_int8']:,} B / {sim['total_comm_bytes_fp32']:,} B)",
            border_style="green",
        )
    )


if __name__ == "__main__":
    run_demo()
