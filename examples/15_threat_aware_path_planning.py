"""Örnek 15: 3B Tehdit Farkındalıklı Rota Planlama & DEM Radar Görüş Hattı (LOS) Maskeleme.

Kullanım:
    PYTHONPATH=src python examples/15_threat_aware_path_planning.py
"""

from __future__ import annotations

from pathlib import Path
import sys

# Paket editable olarak kurulmamışsa src/ dizinini otomatik ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import numpy as np
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pusula.path_planning import (  # noqa: E402
    RadarThreatDome,
    ThreatAwareAStarPlanner,
    compute_radar_visibility_map,
)
from pusula.terrain_nav import generate_synthetic_dem  # noqa: E402


def main() -> None:
    """Sentetik DEM üzerinde radar LOS maskelemesi ile naif vs. düşük görünürlüklü rotayı kıyaslar."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — 3B Tehdit Farkındalıklı Rota Planlama & DEM Radar Maskeleme[/bold cyan]\n"
            "Sayısal Yükseklik Modeli (DEM) Görüş Hattı (LOS) Analizi ve 8-Komşuluklu A* Optimizasyonu",
            border_style="cyan",
        )
    )

    # 1. Sentetik DEM (64x64, seed=42) ve Radar Tehdit Kubbeleri
    dem = generate_synthetic_dem(size=64, seed=42)
    cell_size_m = 25.0

    radar_sites = [(26, 32), (38, 28)]
    threats = [
        RadarThreatDome(x=26, y=32, radius_cells=20.0, lethal_weight=8.0),
        RadarThreatDome(x=38, y=28, radius_cells=16.0, lethal_weight=7.0),
    ]

    # İki radarın birleşik görüş hattı (LOS) görünürlük haritası
    vis_1 = compute_radar_visibility_map(
        dem=dem,
        radar_xy=radar_sites[0],
        radar_height_m=15.0,
        flight_agl_m=35.0,
        max_range_cells=48.0,
    )
    vis_2 = compute_radar_visibility_map(
        dem=dem,
        radar_xy=radar_sites[1],
        radar_height_m=15.0,
        flight_agl_m=35.0,
        max_range_cells=42.0,
    )
    combined_visibility = vis_1 | vis_2

    masked_pct = 100.0 * float(np.mean(~combined_visibility))
    console.print(
        f"[bold]DEM Boyutu:[/bold] {dem.shape[0]}x{dem.shape[1]} ({cell_size_m:.0f} m/hücre) | "
        f"[bold]Yükseklik Aralığı:[/bold] {float(np.min(dem)):.1f} m – {float(np.max(dem)):.1f} m | "
        f"[bold]Arazi Maskeli Kör Alan:[/bold] [green]{masked_pct:.1f}%[/green]\n"
    )

    # 2. Naif (threat_penalty=0.0) vs. Tehdit Farkındalıklı (threat_penalty=12.0) Rota Planlama
    start = (8, 54)
    goal = (54, 10)
    planner = ThreatAwareAStarPlanner(dem=dem, cell_size_m=cell_size_m)

    naive_res = planner.plan(
        start=start,
        goal=goal,
        threats=threats,
        radar_visibility=combined_visibility,
        threat_penalty=0.0,
        climb_penalty=0.05,
    )
    stealth_res = planner.plan(
        start=start,
        goal=goal,
        threats=threats,
        radar_visibility=combined_visibility,
        threat_penalty=12.0,
        climb_penalty=0.05,
    )

    # 3. Karşılaştırma Tablosu
    table = Table(
        title="Rota Planlama Karşılaştırması: Naif En Kısa Yol vs. Tehdit Farkındalıklı Düşük Görünürlüklü Rota",
        show_lines=True,
    )
    table.add_column("Planlama Modu", style="bold cyan")
    table.add_column("Rota Bulundu", justify="center")
    table.add_column("Adım Sayısı", justify="right")
    table.add_column("Toplam Mesafe", justify="right")
    table.add_column("Tehdit Maruziyeti", justify="right")
    table.add_column("Arazi Maskeleme Oranı", justify="right")

    table.add_row(
        "Naif Rota (threat_penalty=0.0)",
        "[green]EVET[/green]" if naive_res.found else "[red]HAYIR[/red]",
        str(len(naive_res.path)),
        f"{naive_res.total_distance_m:.1f} m",
        f"[bold red]{naive_res.threat_exposure:.2f}[/bold red]",
        f"{naive_res.terrain_masked_ratio * 100.0:.1f}%",
    )
    table.add_row(
        "Tehdit Farkındalıklı (threat_penalty=12.0)",
        "[green]EVET[/green]" if stealth_res.found else "[red]HAYIR[/red]",
        str(len(stealth_res.path)),
        f"{stealth_res.total_distance_m:.1f} m",
        f"[bold green]{stealth_res.threat_exposure:.2f}[/bold green]",
        f"[bold green]{stealth_res.terrain_masked_ratio * 100.0:.1f}%[/bold green]",
    )
    console.print(table)

    # 4. Özet Kazanç Paneli
    dist_overhead_pct = (
        100.0
        * (stealth_res.total_distance_m - naive_res.total_distance_m)
        / max(naive_res.total_distance_m, 1e-9)
    )
    exposure_reduction_pct = (
        100.0
        * (naive_res.threat_exposure - stealth_res.threat_exposure)
        / max(naive_res.threat_exposure, 1e-9)
    )
    console.print(
        Panel(
            f"[bold]Başlangıç:[/bold] {start} -> [bold]Hedef:[/bold] {goal}\n"
            f"[bold]Mesafe Artışı:[/bold] +{dist_overhead_pct:.1f}% "
            f"({stealth_res.total_distance_m - naive_res.total_distance_m:.1f} m ek sapma)\n"
            f"[bold]Tehdit Maruziyeti Azalması:[/bold] [bold green]-{exposure_reduction_pct:.1f}%[/bold green] "
            f"({naive_res.threat_exposure:.2f} -> {stealth_res.threat_exposure:.2f})\n"
            f"[bold]Maskeli Seyir Kazanımı:[/bold] "
            f"{naive_res.terrain_masked_ratio * 100.0:.1f}% -> "
            f"[bold green]{stealth_res.terrain_masked_ratio * 100.0:.1f}%[/bold green]",
            title="Harekât Etkinliği Özeti",
            border_style="green",
        )
    )


if __name__ == "__main__":
    main()
