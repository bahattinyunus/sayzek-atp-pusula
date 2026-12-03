"""Örnek 13: STANAG 4609 (MISB ST 0601) KLV Metadata ve Heterojen MUM-T Koordinasyonu.

Kullanım:
    PYTHONPATH=src python examples/13_mumt_and_stanag_klv.py
"""

from __future__ import annotations

from pathlib import Path
import struct
import sys

import numpy as np
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Paket kurulmadan doğrudan çalıştırmayı desteklemek için src yolunu ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pusula.mumt_stanag import (  # noqa: E402
    UAS_DATALINK_LOCAL_SET_KEY,
    AssetDomain,
    HeterogeneousAsset,
    JointMissionTask,
    MISB0601Packet,
    MUMTCoordinator,
    decode_klv,
    encode_klv,
)


def _domain_badge(domain: AssetDomain) -> str:
    badges = {
        AssetDomain.UAV_AIR: "[cyan]HAVA (İHA)[/cyan]",
        AssetDomain.USV_MARITIME: "[blue]DENİZ (İDA)[/blue]",
        AssetDomain.UGV_GROUND: "[yellow]KARA (İKA)[/yellow]",
        AssetDomain.MANNED_C2: "[magenta]İNSANLI C2[/magenta]",
    }
    return badges.get(domain, domain.value)


def run_demo() -> None:
    """STANAG 4609 KLV ikili doğrulamasını ve 6 unsurlu MUM-T harekâtını gösterir."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — STANAG 4609 (MISB ST 0601) KLV & Heterojen MUM-T[/bold cyan]\n"
            "NATO UAS Datalink Local Set İkili Kodlama/Doğrulama ve Çok Alanlı Sürü Görev Paylaşımı",
            border_style="cyan",
        )
    )

    # ------------------------------------------------------------------
    # 1. STANAG 4609 / MISB ST 0601 KLV Kodlama, Çözme ve Tahrifat Testi
    # ------------------------------------------------------------------
    packet = MISB0601Packet(
        timestamp_us=1_735_123_456_789_000,
        sensor_lat_deg=36.854210,
        sensor_lon_deg=28.267450,
        sensor_alt_m=4250.0,
        gimbal_azimuth_deg=214.75,
        gimbal_elevation_deg=-32.40,
        frame_center_lat_deg=36.841020,
        frame_center_lon_deg=28.251840,
        platform_designation="SAYZEK-IHA-01",
    )

    raw_klv = encode_klv(packet)
    decoded = decode_klv(raw_klv)
    (bcc_val,) = struct.unpack("!H", raw_klv[-2:])

    # 1-bit RF tahrifat (tamper) testi
    tampered = bytearray(raw_klv)
    tampered[24] ^= 0x10
    try:
        decode_klv(bytes(tampered))
        tamper_status = "[bold red]HATA: Tahrifat yakalanamadı[/bold red]"
    except ValueError as exc:
        tamper_status = f"[bold green]YAKALANDI[/bold green] ({exc})"

    klv_table = Table(
        title=f"1. STANAG 4609 / MISB ST 0601 KLV Paket Doğrulaması ({len(raw_klv)} Bayt)",
        show_lines=True,
    )
    klv_table.add_column("Alan / Kontrol", style="bold cyan")
    klv_table.add_column("Kaynak Değer", style="white")
    klv_table.add_column("Çözülen Değer / Sonuç", style="green")

    klv_table.add_row(
        "Evrensel Anahtar (16B)",
        UAS_DATALINK_LOCAL_SET_KEY.hex(" ").upper(),
        "[bold green]EŞLEŞTİ (UAS Datalink Local Set)[/bold green]",
    )
    klv_table.add_row(
        "Tag 10 — Platform",
        packet.platform_designation,
        decoded.platform_designation,
    )
    klv_table.add_row(
        "Tag 2 — Zaman Damgası (µs)",
        str(packet.timestamp_us),
        str(decoded.timestamp_us),
    )
    klv_table.add_row(
        "Tag 13/14 — Sensör Konumu",
        f"{packet.sensor_lat_deg:.6f}°, {packet.sensor_lon_deg:.6f}°",
        f"{decoded.sensor_lat_deg:.6f}°, {decoded.sensor_lon_deg:.6f}° "
        f"(Δlat={abs(packet.sensor_lat_deg - decoded.sensor_lat_deg):.2e}°)",
    )
    klv_table.add_row(
        "Tag 15 — Sensör İrtifası",
        f"{packet.sensor_alt_m:.2f} m",
        f"{decoded.sensor_alt_m:.2f} m "
        f"(Δ={abs(packet.sensor_alt_m - decoded.sensor_alt_m):.2f} m)",
    )
    klv_table.add_row(
        "Tag 18/19 — Gimbal Az/El",
        f"Az={packet.gimbal_azimuth_deg:.3f}°, El={packet.gimbal_elevation_deg:.3f}°",
        f"Az={decoded.gimbal_azimuth_deg:.3f}°, El={decoded.gimbal_elevation_deg:.3f}°",
    )
    klv_table.add_row(
        "Tag 23/24 — Çerçeve Merkezi",
        f"{packet.frame_center_lat_deg:.6f}°, {packet.frame_center_lon_deg:.6f}°",
        f"{decoded.frame_center_lat_deg:.6f}°, {decoded.frame_center_lon_deg:.6f}°",
    )
    klv_table.add_row(
        "Tag 1 — BCC-16 Sağlama",
        f"0x{bcc_val:04X}",
        "[bold green]DOĞRULANDI[/bold green]",
    )
    klv_table.add_row(
        "Tahrifat / Bit Hatası Testi",
        "Bayt[24] ^= 0x10",
        tamper_status,
    )
    console.print(klv_table)

    # ------------------------------------------------------------------
    # 2. 6 Unsurlu Heterojen MUM-T Müşterek Harekâtı ve Kayıp Kurtarma
    # ------------------------------------------------------------------
    assets = [
        HeterogeneousAsset(
            asset_id="KIZILELMA-01",
            domain=AssetDomain.UAV_AIR,
            position=np.array([1200.0, 2400.0]),
            capabilities=("air_recon", "ew_escort"),
            endurance_pct=90.0,
        ),
        HeterogeneousAsset(
            asset_id="TB3-ISR-02",
            domain=AssetDomain.UAV_AIR,
            position=np.array([1800.0, 2100.0]),
            capabilities=("air_recon", "ew_escort"),
            endurance_pct=78.0,
        ),
        HeterogeneousAsset(
            asset_id="ULAQ-IDA-01",
            domain=AssetDomain.USV_MARITIME,
            position=np.array([600.0, 400.0]),
            capabilities=("maritime_intercept", "surface_patrol"),
            endurance_pct=85.0,
        ),
        HeterogeneousAsset(
            asset_id="MARLIN-IDA-02",
            domain=AssetDomain.USV_MARITIME,
            position=np.array([950.0, 520.0]),
            capabilities=("maritime_intercept", "ew_escort"),
            endurance_pct=74.0,
        ),
        HeterogeneousAsset(
            asset_id="BARKAN-IKA-01",
            domain=AssetDomain.UGV_GROUND,
            position=np.array([2500.0, 900.0]),
            capabilities=("ground_relay", "perimeter_recon"),
            endurance_pct=92.0,
        ),
        HeterogeneousAsset(
            asset_id="KAAN-C2-LEAD",
            domain=AssetDomain.MANNED_C2,
            position=np.array([2000.0, 3200.0]),
            capabilities=("battle_management", "ew_escort", "air_recon"),
            endurance_pct=95.0,
        ),
    ]

    tasks = [
        JointMissionTask(
            task_id="G-C2-01",
            required_capability="battle_management",
            position=np.array([2100.0, 3000.0]),
            priority=4.0,
        ),
        JointMissionTask(
            task_id="G-DENIZ-02",
            required_capability="maritime_intercept",
            position=np.array([680.0, 450.0]),
            priority=3.5,
        ),
        JointMissionTask(
            task_id="G-EH-03",
            required_capability="ew_escort",
            position=np.array([1350.0, 2300.0]),
            priority=3.2,
        ),
        JointMissionTask(
            task_id="G-HAVA-04",
            required_capability="air_recon",
            position=np.array([1250.0, 2500.0]),
            priority=3.0,
        ),
        JointMissionTask(
            task_id="G-KARA-05",
            required_capability="ground_relay",
            position=np.array([2600.0, 880.0]),
            priority=2.6,
        ),
    ]

    coordinator = MUMTCoordinator(max_tasks_per_asset=3, distance_scale_m=1000.0)
    asset_map = {a.asset_id: a for a in assets}

    initial_alloc = coordinator.allocate(assets, tasks)

    init_table = Table(
        title="2. Heterojen MUM-T İlk Görev Tahsisi (6 Unsur — Hava/Deniz/Kara/İnsanlı C2)",
        show_lines=True,
    )
    init_table.add_column("Görev ID", style="bold cyan")
    init_table.add_column("Gerekli Yetenek")
    init_table.add_column("Öncelik", justify="right")
    init_table.add_column("Atanan Platform", style="bold green")
    init_table.add_column("Alan")
    init_table.add_column("Mesafe (m)", justify="right")
    init_table.add_column("Dayanım", justify="right")

    for task in tasks:
        assigned_id = initial_alloc.get(task.task_id)
        if assigned_id:
            ag = asset_map[assigned_id]
            dist = float(np.linalg.norm(ag.position - task.position))
            init_table.add_row(
                task.task_id,
                task.required_capability,
                f"{task.priority:.1f}",
                ag.asset_id,
                _domain_badge(ag.domain),
                f"{dist:.1f}",
                f"%{ag.endurance_pct:.0f}",
            )
        else:
            init_table.add_row(
                task.task_id,
                task.required_capability,
                f"{task.priority:.1f}",
                "[bold red]ATANAMADI[/bold red]",
                "-",
                "-",
                "-",
            )
    console.print(init_table)

    # Platform kaybı simülasyonu: KIZILELMA-01 ve ULAQ-IDA-01 devre dışı
    failed_id = "KIZILELMA-01"
    recovered_alloc = coordinator.reallocate_on_failure(assets, tasks, failed_id)

    rec_table = Table(
        title=f"3. Platform Kaybı Sonrası Otonom Yeniden Tahsis ({failed_id} DEVRE DIŞI)",
        show_lines=True,
    )
    rec_table.add_column("Görev ID", style="bold cyan")
    rec_table.add_column("Gerekli Yetenek")
    rec_table.add_column("Önceki Platform")
    rec_table.add_column("Yeni Platform", style="bold green")
    rec_table.add_column("Durum")

    for task in tasks:
        prev_id = initial_alloc.get(task.task_id, "-")
        new_id = recovered_alloc.get(task.task_id)
        if new_id is None:
            rec_table.add_row(
                task.task_id,
                task.required_capability,
                prev_id,
                "[bold red]ATANAMADI[/bold red]",
                "[red]Yetenek Açığı[/red]",
            )
        elif new_id != prev_id:
            rec_table.add_row(
                task.task_id,
                task.required_capability,
                f"[red strike]{prev_id}[/red strike]",
                f"{new_id} ({_domain_badge(asset_map[new_id].domain)})",
                "[bold yellow]DEVREDİLDİ[/bold yellow]",
            )
        else:
            rec_table.add_row(
                task.task_id,
                task.required_capability,
                prev_id,
                f"{new_id} ({_domain_badge(asset_map[new_id].domain)})",
                "[green]KORUNDU[/green]",
            )
    console.print(rec_table)


if __name__ == "__main__":
    run_demo()
