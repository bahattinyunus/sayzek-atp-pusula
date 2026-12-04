"""Örnek 16: Uçta Kestirimci Bakım (PHM) ve Kalan Faydalı Ömür (RUL) Kestirimi.

Kullanım:
    PYTHONPATH=src python examples/16_predictive_maintenance_phm.py
"""

from __future__ import annotations

from pathlib import Path
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Paket kurulmadan doğrudan çalıştırmayı desteklemek için src yolunu ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pusula.predictive_maintenance import (  # noqa: E402
    PropulsionPHMEngine,
    simulate_uav_degradation_profile,
)


def _action_badge(action: str) -> str:
    if action == "NOMINAL":
        return "[bold green]NOMINAL[/bold green]"
    if action == "SCHEDULE_INSPECTION":
        return "[bold yellow]SCHEDULE_INSPECTION[/bold yellow]"
    return "[bold red]RTB_IMMEDIATE[/bold red]"


def run_demo() -> None:
    """80 uçuş döngüsü boyunca sağlık indeksi düşüşü, RUL geri sayımı ve RTB tetiklemesini gösterir."""
    console = Console()

    engine = PropulsionPHMEngine(
        vib_limit_g=4.5,
        temp_limit_c=95.0,
        min_voltage_v=21.0,
    )
    profile = simulate_uav_degradation_profile(cycles=80, seed=42)

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — Uçta Kestirimci Bakım (PHM) & RUL Kestirimi[/bold cyan]\n"
            f"Platform: TakTik-İHA-04 | Döngü Sayısı: {len(profile)} | "
            f"Limitler: Titreşim <= {engine.vib_limit_g}g, "
            f"Sıcaklık <= {engine.temp_limit_c}°C, Voltaj >= {engine.min_voltage_v}V",
            border_style="cyan",
        )
    )

    table = Table(
        title="Uçuş Döngüleri Boyunca Sağlık İndeksi, RUL Geri Sayımı ve Bakım Kararı",
        show_lines=True,
    )
    table.add_column("Döngü", justify="right", style="bold cyan")
    table.add_column("Titreşim (g)", justify="right")
    table.add_column("Sıcaklık (°C)", justify="right")
    table.add_column("Voltaj (V)", justify="right")
    table.add_column("Akım (A)", justify="right")
    table.add_column("Sağlık İndeksi", justify="right")
    table.add_column("Tahmini RUL (Döngü)", justify="right")
    table.add_column("Anormallik Bayrakları", style="red")
    table.add_column("Karar", justify="center")

    first_inspection_cycle: int | None = None
    first_rtb_cycle: int | None = None

    selected_cycles = {1, 10, 20, 30, 40, 50, 60, 65, 70, 75, 78, 80}
    prev_action = "NOMINAL"

    for idx in range(len(profile)):
        sample = profile[idx]
        status = engine.assess(profile[: idx + 1])

        if first_inspection_cycle is None and status.maintenance_action == "SCHEDULE_INSPECTION":
            first_inspection_cycle = sample.cycle
        if first_rtb_cycle is None and status.maintenance_action == "RTB_IMMEDIATE":
            first_rtb_cycle = sample.cycle

        action_changed = status.maintenance_action != prev_action
        prev_action = status.maintenance_action

        if sample.cycle in selected_cycles or action_changed:
            flags_str = ", ".join(status.anomaly_flags) if status.anomaly_flags else "-"
            table.add_row(
                str(sample.cycle),
                f"{sample.vibration_rms_g:.2f}",
                f"{sample.motor_temp_c:.1f}",
                f"{sample.battery_voltage_v:.2f}",
                f"{sample.current_a:.1f}",
                f"{status.health_index:.3f}",
                f"{status.estimated_rul_cycles:.1f}",
                flags_str,
                _action_badge(status.maintenance_action),
            )

    console.print(table)

    final_status = engine.assess(profile)
    console.print(
        Panel.fit(
            f"[bold]Özet Telemetri Kararı:[/bold]\n"
            f"• İlk Planlı Bakım Uyarısı (SCHEDULE_INSPECTION): Döngü [yellow]{first_inspection_cycle}[/yellow]\n"
            f"• Acil Üsse Dönüş Tetiklemesi (RTB_IMMEDIATE): Döngü [red]{first_rtb_cycle}[/red]\n"
            f"• Son Sağlık İndeksi: [bold]{final_status.health_index:.3f}[/bold] | "
            f"Son Kalan RUL: [bold]{final_status.estimated_rul_cycles:.1f}[/bold] döngü | "
            f"Bayraklar: {', '.join(final_status.anomaly_flags) or 'Yok'}",
            border_style="green",
        )
    )


if __name__ == "__main__":
    run_demo()
