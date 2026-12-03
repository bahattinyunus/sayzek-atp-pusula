"""Örnek 04: Taktik Telemetri Çerçeveleme (CRC-16) ve RF Hat Bütçesi Analizi.

Kullanım:
    python examples/04_telemetry_link_budget.py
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

from pusula.telemetry import (  # noqa: E402
    FRAME_SIZE_BYTES,
    TelemetryFrame,
    compute_tactical_link_budget,
    crc16_ccitt,
)


def run_demo() -> None:
    """Telemetri CRC-16 doğrulamasını ve temiz/karıştırmalı hat bütçesini gösterir."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — Taktik Telemetri (CRC-16) ve RF Hat Bütçesi[/bold cyan]\n"
            "Kompakt İkili Çerçeveleme, Bit Hatası Tespiti ve Friis SNR/SINR Karşılaştırması",
            border_style="cyan",
        )
    )

    # 1. Telemetri çerçevesi kodlama ve çözme
    frame = TelemetryFrame(
        sys_id=101,
        seq=4096,
        lat=39.92077,
        lon=32.85411,
        alt_m=2450.5,
        battery_pct=84.25,
        mode=3,
        timestamp_ms=1_735_000_123_456,
    )

    encoded = frame.encode()
    decoded = TelemetryFrame.decode(encoded)
    crc_val = crc16_ccitt(encoded[:-2])

    # 1-bit bozulma simülasyonu
    corrupted = bytearray(encoded)
    corrupted[12] ^= 0x04
    try:
        TelemetryFrame.decode(bytes(corrupted))
        corruption_result = "[red]HATA: Bozulma yakalanamadı[/red]"
    except ValueError as exc:
        corruption_result = f"[bold green]YAKALANDI[/bold green] ({exc})"

    telem_table = Table(
        title=f"Telemetri Çerçeve Doğrulaması ({FRAME_SIZE_BYTES} Bayt)",
        show_lines=True,
    )
    telem_table.add_column("Aşama", style="bold cyan")
    telem_table.add_column("Değer / Durum", style="white")

    telem_table.add_row(
        "Kaynak Çerçeve",
        f"sys_id={frame.sys_id}, seq={frame.seq}, konum=({frame.lat:.5f}, {frame.lon:.5f}), "
        f"irtifa={frame.alt_m:.1f} m, batarya=%{frame.battery_pct:.2f}, mod={frame.mode}",
    )
    telem_table.add_row(
        "Kodlanmış Hex (ilk 16B)",
        f"{encoded[:16].hex(' ').upper()} ... [CRC-16: 0x{crc_val:04X}]",
    )
    telem_table.add_row(
        "Çözülen Çerçeve",
        f"[bold green]DOĞRULANDI[/bold green] — sys_id={decoded.sys_id}, seq={decoded.seq}, "
        f"irtifa={decoded.alt_m:.1f} m, ts={decoded.timestamp_ms}",
    )
    telem_table.add_row("1-Bit Bozulma Testi", corruption_result)

    console.print(telem_table)

    # 2. Temiz ve karıştırma altındaki RF hat bütçesi senaryoları
    scenarios = [
        ("Temiz Hat (Kısa Menzil)", 5.0, 2400.0, 30.0, 6.0, 6.0, None, None),
        ("Temiz Hat (Orta Menzil)", 25.0, 2400.0, 30.0, 6.0, 6.0, None, None),
        ("Uzak Karıştırma (Standoff EW)", 15.0, 2400.0, 30.0, 6.0, 6.0, 24.0, 20.0),
        ("Yakın Karıştırma (Yüksek Güç EW)", 25.0, 2400.0, 30.0, 6.0, 6.0, 45.0, 8.0),
    ]

    link_table = Table(
        title="Taktik RF Hat Bütçesi: Temiz vs. Karıştırmalı (Jamming) Senaryolar",
        show_lines=True,
    )
    link_table.add_column("Senaryo", style="bold cyan")
    link_table.add_column("Menzil (km)", justify="right")
    link_table.add_column("FSPL (dB)", justify="right")
    link_table.add_column("Rx Güç (dBm)", justify="right")
    link_table.add_column("SNR (dB)", justify="right")
    link_table.add_column("SINR (dB)", justify="right")
    link_table.add_column("Marj (dB)", justify="right")
    link_table.add_column("Durum", justify="center")

    status_styles = {
        "ROBUST": "[bold green]ROBUST[/bold green]",
        "DEGRADED": "[bold yellow]DEGRADED[/bold yellow]",
        "LINK_LOST": "[bold red]LINK_LOST[/bold red]",
    }

    for name, dist, freq, ptx, gtx, grx, pj, dj in scenarios:
        res = compute_tactical_link_budget(
            distance_km=dist,
            freq_mhz=freq,
            tx_power_dbm=ptx,
            tx_gain_dbi=gtx,
            rx_gain_dbi=grx,
            jammer_power_dbm=pj,
            jammer_distance_km=dj,
        )
        link_table.add_row(
            name,
            f"{res.distance_km:.1f}",
            f"{res.fspl_db:.2f}",
            f"{res.rx_power_dbm:.2f}",
            f"{res.snr_db:.2f}",
            f"{res.sinr_db:.2f}",
            f"{res.link_margin_db:+.2f}",
            status_styles.get(res.status, res.status),
        )

    console.print(link_table)


if __name__ == "__main__":
    run_demo()
