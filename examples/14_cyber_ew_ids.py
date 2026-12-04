"""Örnek 14: Taktik Siber-EH & Sıfır-Güven MAVLink/DDS Saldırı Tespit Sistemi (IDS).

Kullanım:
    python examples/14_cyber_ew_ids.py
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

from pusula.cyber_ew_ids import (  # noqa: E402
    ALERT_TYPES,
    simulate_tactical_cyber_attack,
)


def run_demo() -> None:
    """Karma Siber-EH saldırı akışını çalıştırır ve IDS başarım tablolarını gösterir."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — Taktik Siber-EH & Sıfır-Güven IDS[/bold cyan]\n"
            "MAVLink/DDS Bütünlük, Yetki, Tekrar (Replay), GNSS Aldatma ve DoS Taşma Tespiti",
            border_style="cyan",
        )
    )

    report = simulate_tactical_cyber_attack(seed=42)

    summary_table = Table(
        title=f"Taktik Veri Bağı Saldırı Akışı Özeti (seed={report['seed']})",
        show_lines=True,
    )
    summary_table.add_column("Metrik", style="bold cyan")
    summary_table.add_column("Değer", justify="right", style="white")

    summary_table.add_row("Toplam İncelenen Paket", f"{report['total_packets']}")
    summary_table.add_row("Temiz (Normal) Uçuş Paketi", f"{report['normal_packets']}")
    summary_table.add_row("Kötücül (Enjekte) Paket", f"{report['malicious_packets']}")
    summary_table.add_row(
        "Tespit Edilen Kötücül Paket",
        f"[bold green]{report['detected_malicious_packets']}[/bold green]",
    )
    summary_table.add_row(
        "Yanlış Pozitif (False Positive)",
        f"[bold green]{report['false_positives']}[/bold green]"
        if report["false_positives"] == 0
        else f"[bold yellow]{report['false_positives']}[/bold yellow]",
    )
    summary_table.add_row("Üretilen Toplam Uyarı", f"{report['total_alerts']}")
    summary_table.add_row(
        "Saldırı Tespit Duyarlılığı (Recall)",
        f"[bold green]%{report['recall'] * 100.0:.2f}[/bold green]",
    )
    summary_table.add_row(
        "Kesinlik (Precision)",
        f"[bold green]%{report['precision'] * 100.0:.2f}[/bold green]",
    )

    console.print(summary_table)

    alert_descriptions = {
        "CRC_TAMPER": ("CRITICAL", "CRC / çerçeve bütünlüğü bozulmuş paket"),
        "UNAUTHORIZED_SRC": ("CRITICAL", "Sıfır-güven beyaz listesi dışı düğüm"),
        "REPLAY_ATTACK": ("HIGH", "Geçmiş veya yinelenen sıra numarası (seq)"),
        "GPS_SPOOFING": ("CRITICAL", "Haversine 3B kinematik hız sınırı ihlali"),
        "FLOOD_DOS": ("HIGH", "1.0 s kayan pencerede paket hızı taşması"),
    }

    alert_table = Table(
        title="Siber-EH Uyarı Türü Dağılımı",
        show_lines=True,
    )
    alert_table.add_column("Uyarı Türü", style="bold cyan")
    alert_table.add_column("Şiddet", justify="center")
    alert_table.add_column("Tespit Sayısı", justify="right")
    alert_table.add_column("Pay (%)", justify="right")
    alert_table.add_column("Açıklama", style="white")

    total_alerts = max(1, int(report["total_alerts"]))
    alert_counts = report["alert_counts"]

    for alert_type in ALERT_TYPES:
        severity, desc = alert_descriptions[alert_type]
        count = int(alert_counts.get(alert_type, 0))
        share_pct = (count / total_alerts) * 100.0
        sev_badge = (
            f"[bold red]{severity}[/bold red]"
            if severity == "CRITICAL"
            else f"[bold yellow]{severity}[/bold yellow]"
        )
        alert_table.add_row(
            alert_type,
            sev_badge,
            f"{count}",
            f"%{share_pct:.1f}",
            desc,
        )

    console.print(alert_table)


if __name__ == "__main__":
    run_demo()
