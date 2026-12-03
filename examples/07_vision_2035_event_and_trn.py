"""Örnek 07: 2035 Vizyonu — Olay Tabanlı (Neuromorphic) Kamera & GPS-Denied TRN Seyrüseferi.

Bu betik:
1. Yüksek hızlı bir mini-İHA hedefi için mikrosaniye çözünürlüklü asenkron DVS
   olay akışı üretir, arka plan gürültüsünü bastırarak zaman yüzeyi üzerinden
   milisaniye altı etkin gecikmeyle konum ve hız kestirimini raporlar.
2. GPS karıştırması ve RF sessizliği (EMCON) altında sentetik DEM haritası üzerinde
   Normalize Çapraz Korelasyon (NCC) tabanlı Arazi Bağıl Seyrüsefer (TRN)
   konumlandırma doğruluğunu `rich` tablolarıyla sunar.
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

from pusula.event_vision import EventCameraSimulator, EventMotionDetector
from pusula.terrain_nav import (
    TerrainRelativeNavigator,
    generate_synthetic_dem,
    simulate_trn_mission,
)


def main() -> None:
    console = Console()

    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | 2035 Vizyonu: Nöromorfik Olay Kamerası & GPS-Denied TRN[/bold cyan]",
            expand=False,
        )
    )

    # 1. Olay Tabanlı (Neuromorphic) Kamera ile Yüksek Hızlı Mini-İHA Tespiti
    start_pos = (22.0, 38.0)
    true_vel = (900.0, 420.0)  # px/s (~30 px/kare @ 30 FPS — klasik kamerada ağır bulanıklık)
    duration_us = 60_000  # 60 ms

    sim = EventCameraSimulator(width=128, height=128, seed=42)
    events = sim.simulate_moving_target(
        start_pos=start_pos,
        velocity_px_s=true_vel,
        duration_us=duration_us,
        dt_us=200,
        target_radius_px=3.0,
        noise_rate_hz=2_500.0,
    )
    detector = EventMotionDetector(width=128, height=128, window_us=6_000, tau_us=2_500.0)
    snapshots = detector.process_stream(events, step_us=10_000)

    ev_table = Table(title="Olay Tabanlı (DVS) Yüksek Hızlı Mini-İHA Kestirim Raporu")
    ev_table.add_column("Zaman (ms)", justify="right", style="bold")
    ev_table.add_column("Gerçek (x, y)", justify="right")
    ev_table.add_column("Kestirim (x, y)", justify="right", style="cyan")
    ev_table.add_column("Konum Hatası", justify="right", style="green")
    ev_table.add_column("Hız (vx, vy) px/s", justify="right")
    ev_table.add_column("Olay Oranı", justify="right", style="magenta")
    ev_table.add_column("Gecikme", justify="right")

    pos_errors = []
    for t_us, est in snapshots:
        tx, ty = sim.true_position_at(start_pos, true_vel, t_us)
        err_px = float(np.hypot(est.cx - tx, est.cy - ty))
        pos_errors.append(err_px)
        ev_table.add_row(
            f"{t_us / 1000.0:5.1f}",
            f"({tx:5.1f}, {ty:5.1f})",
            f"({est.cx:5.1f}, {est.cy:5.1f})",
            f"{err_px:.2f} px",
            f"({est.vx_px_s:6.1f}, {est.vy_px_s:5.1f})",
            f"{est.event_rate_hz / 1000.0:.1f} kHz",
            f"{est.effective_latency_ms:.3f} ms",
        )

    console.print(ev_table)
    console.print(
        f"[bold]Toplam Olay:[/bold] {len(events)} | "
        f"[bold]Gerçek Hız:[/bold] ({true_vel[0]:.0f}, {true_vel[1]:.0f}) px/s | "
        f"[bold]Ortalama Konum Hatası:[/bold] [green]{float(np.mean(pos_errors)):.2f} px[/green]\n"
    )

    # 2. GPS-Denied ve RF-Sessiz Arazi Bağıl Seyrüseferi (TRN)
    dem = generate_synthetic_dem(size=128, seed=42)
    trn_results = simulate_trn_mission(
        dem_size=128,
        num_waypoints=8,
        ins_drift_px=9.0,
        noise_std_m=3.0,
        seed=42,
    )

    trn_table = Table(title="GPS-Denied & RF-Sessiz Arazi Bağıl Seyrüsefer (TRN / NCC) Raporu")
    trn_table.add_column("Nokta", justify="center", style="bold")
    trn_table.add_column("Gerçek (x, y)", justify="right")
    trn_table.add_column("TRN Kestirimi (x, y)", justify="right", style="cyan")
    trn_table.add_column("Konum Hatası", justify="right", style="green")
    trn_table.add_column("NCC Güven Skoru", justify="right", style="yellow")

    for idx, res in enumerate(trn_results, start=1):
        trn_table.add_row(
            f"WP-{idx:02d}",
            f"({res.true_x:5.1f}, {res.true_y:5.1f})",
            f"({res.est_x:5.2f}, {res.est_y:5.2f})",
            f"{res.error_m:.2f} m",
            f"{res.ncc_confidence:.4f}",
        )

    console.print(trn_table)

    mean_err = float(np.mean([r.error_m for r in trn_results]))
    max_err = float(np.max([r.error_m for r in trn_results]))
    min_ncc = float(np.min([r.ncc_confidence for r in trn_results]))
    console.print(
        Panel(
            f"DEM Yükseklik Aralığı: [cyan]{float(np.min(dem)):.1f} m — {float(np.max(dem)):.1f} m[/cyan]\n"
            f"Ortalama TRN Hatası: [green]{mean_err:.2f} m[/green] | "
            f"Maksimum Hata: [green]{max_err:.2f} m[/green] | "
            f"En Düşük NCC Güven: [yellow]{min_ncc:.4f}[/yellow]",
            title="TRN Görev Özeti (GPS Yok / RF Sessiz)",
            expand=False,
        )
    )


if __name__ == "__main__":
    main()
