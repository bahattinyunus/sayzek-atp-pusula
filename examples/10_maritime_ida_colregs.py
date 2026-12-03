"""Örnek 10: İDA (İnsansız Deniz Aracı) Otonomisi ve COLREGs Çatışma Önleme Benzetimi.

Kullanım:
    PYTHONPATH=src python examples/10_maritime_ida_colregs.py
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Paket kurulmadan doğrudan çalıştırmayı desteklemek için src yolunu ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pusula.maritime_ida import (  # noqa: E402
    COLREGsAvoidanceController,
    IDASwarmPatrolSimulator,
    VesselState,
    classify_colregs_encounter,
    compute_cpa,
)


def run_demo() -> None:
    """CPA/TCPA analizini, COLREGs sakınma manevralarını ve İDA devriye özetini gösterir."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — İDA (USV) Otonomi & COLREGs Çatışma Önleme[/bold cyan]\n"
            "CPA/TCPA Kinematik Analizi, Kurallar 13/14/15 Sınıflandırması ve Dalga Sürüklenmeli Devriye",
            border_style="cyan",
        )
    )

    # 1. CPA / TCPA ve COLREGs Karşılaşma Analizi Tablosu
    own = VesselState(
        vessel_id="IDA-01",
        x_m=0.0,
        y_m=0.0,
        heading_rad=0.0,
        speed_mps=12.0,
        is_civilian=False,
    )
    controller = COLREGsAvoidanceController(safe_cpa_m=120.0)

    scenarios = [
        (
            "Kural 14: Pruva Pruvaya (Head-On)",
            VesselState("TICARI-14", 600.0, 0.0, math.pi, 10.0, is_civilian=True),
        ),
        (
            "Kural 15: Sancaktan Aykırı Geçiş",
            VesselState("SIVIL-15", 480.0, -400.0, math.pi / 2.0, 10.0, is_civilian=True),
        ),
        (
            "Kural 13: Yetişme (Overtaking)",
            VesselState("BALIKCI-13", 300.0, 0.0, 0.0, 5.0, is_civilian=True),
        ),
        (
            "İskeleden Geçiş (Yol Hakkı İDA'da)",
            VesselState("YAT-17", 480.0, 400.0, -math.pi / 2.0, 10.0, is_civilian=True),
        ),
        (
            "Güvenli Paralel Seyir",
            VesselState("FERIBOT-00", 500.0, -260.0, math.pi, 10.0, is_civilian=True),
        ),
    ]

    cpa_table = Table(
        title="COLREGs CPA / TCPA ve Sancak Sakınma Analizi (Güvenli CPA = 120 m)",
        show_lines=True,
    )
    cpa_table.add_column("Senaryo", style="bold cyan")
    cpa_table.add_column("Hedef", style="white")
    cpa_table.add_column("CPA (m)", justify="right")
    cpa_table.add_column("TCPA (s)", justify="right")
    cpa_table.add_column("COLREGs Sınıfı", justify="center")
    cpa_table.add_column("Dümen Δψ (°)", justify="right")
    cpa_table.add_column("Hedef Sürat (m/s)", justify="right")

    for label, target in scenarios:
        cpa_m, tcpa_s = compute_cpa(own, target)
        enc = classify_colregs_encounter(own, target, safe_cpa_m=120.0)
        delta_rad, tgt_speed = controller.compute_maneuver(own, target)
        enc_style = "green" if enc.value == "SAFE" else "bold yellow"
        cpa_table.add_row(
            label,
            target.vessel_id,
            f"{cpa_m:.1f}",
            f"{tcpa_s:.1f}",
            f"[{enc_style}]{enc.value}[/{enc_style}]",
            f"{math.degrees(delta_rad):+.1f}°",
            f"{tgt_speed:.2f}",
        )

    console.print(cpa_table)

    # 2. Dalga Sürüklenmeli İDA Devriye Görevi Benzetimi
    sim = IDASwarmPatrolSimulator(
        safe_cpa_m=120.0,
        collision_radius_m=50.0,
        sea_state=3,
        seed=42,
    )
    summary = sim.run()

    # İlk birkaç COLREGs sakınma manevra kaydını göster
    maneuver_table = Table(
        title="Devriye Sırasında Kaydedilen COLREGs Sakınma Manevraları (Örnek Kesit)",
        show_lines=True,
    )
    maneuver_table.add_column("Adım", justify="right")
    maneuver_table.add_column("Zaman (s)", justify="right")
    maneuver_table.add_column("Hedef", style="cyan")
    maneuver_table.add_column("Karşılaşma", justify="center")
    maneuver_table.add_column("Öngörülen CPA (m)", justify="right")
    maneuver_table.add_column("TCPA (s)", justify="right")
    maneuver_table.add_column("Sancak Δψ (°)", justify="right")
    maneuver_table.add_column("Sürat (m/s)", justify="right")

    sampled_logs = sim.last_maneuver_log[:6]
    for entry in sampled_logs:
        maneuver_table.add_row(
            str(entry.step),
            f"{entry.time_s:.1f}",
            entry.target_id,
            f"[bold yellow]{entry.encounter.value}[/bold yellow]",
            f"{entry.cpa_m:.1f}",
            f"{entry.tcpa_s:.1f}",
            f"{entry.delta_heading_deg:+.1f}°",
            f"{entry.target_speed_mps:.2f}",
        )

    if sampled_logs:
        console.print(maneuver_table)

    # 3. Görev Özeti Tablosu
    summary_table = Table(title="İDA Deniz Devriye Görevi Özeti (Sea-State 3)", show_lines=True)
    summary_table.add_column("Metrik", style="bold cyan")
    summary_table.add_column("Değer", justify="right")

    goal_str = "[bold green]EVET[/bold green]" if summary.reached_goal else "[bold red]HAYIR[/bold red]"
    safe_str = "[bold green]EVET[/bold green]" if summary.collision_free else "[bold red]HAYIR[/bold red]"

    summary_table.add_row("Toplam Adım Sayısı", str(summary.steps))
    summary_table.add_row("Gerçekleşen Minimum CPA (m)", f"{summary.min_cpa_m:.2f} m")
    summary_table.add_row("COLREGs Sakınma Adımı", str(summary.colregs_maneuvers))
    summary_table.add_row("Hedef Yol Noktalarına Ulaşıldı mı?", goal_str)
    summary_table.add_row("Çatışmasız Tamamlandı mı?", safe_str)

    console.print(summary_table)


if __name__ == "__main__":
    run_demo()
