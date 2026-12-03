"""Örnek 09: Katmanlı Anti-İHA (Counter-UAS) Sensör Füzyonu, Tehdit Önceliklendirme ve ROE Denetimi.

Kullanım:
    PYTHONPATH=src python examples/09_counter_uas_defense.py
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

from pusula.counter_uas import (  # noqa: E402
    AirThreatTrack,
    CUASDefenseCoordinator,
    CUASSensorEvidence,
)


def run_demo() -> None:
    """4 farklı yaklaşan hava temasını füzyonlayıp katmanlı C-UAS savunma tablosunu basar."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — Katmanlı Anti-İHA (Counter-UAS) Savunma Koordinatörü[/bold cyan]\n"
            "Bayesçi Log-Odds Çoklu Sensör Füzyonu, TTI Önceliklendirme ve Neuro-Symbolic ROE Denetimi",
            border_style="cyan",
        )
    )

    coordinator = CUASDefenseCoordinator()

    track_descriptions = {
        "TRK-FPV-01": "Yakın Yüksek Hızlı FPV Kamikaze",
        "TRK-SWARM-02": "Mikro-İHA Sürüsü (Dış Katman)",
        "TRK-CIV-03": "Sivil Yasak Bölge Yakını Drone",
        "TRK-DECOY-04": "Uzak Sahte Hedef / Dekoy",
    }

    tracks = [
        AirThreatTrack(
            track_id="TRK-SWARM-02",
            range_m=1650.0,
            closing_speed_mps=24.0,
            altitude_m=110.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.90,
                rf_link_prob=0.88,
                acoustic_prob=0.72,
                eoir_prob=0.85,
                ood_score=0.14,
            ),
            in_civilian_zone=False,
            collateral_risk=0.06,
            human_approved=False,
        ),
        AirThreatTrack(
            track_id="TRK-CIV-03",
            range_m=850.0,
            closing_speed_mps=12.0,
            altitude_m=75.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.84,
                rf_link_prob=0.90,
                acoustic_prob=0.76,
                eoir_prob=0.82,
                ood_score=0.12,
            ),
            in_civilian_zone=True,
            collateral_risk=0.10,
            human_approved=False,
        ),
        AirThreatTrack(
            track_id="TRK-DECOY-04",
            range_m=3400.0,
            closing_speed_mps=14.0,
            altitude_m=280.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.62,
                rf_link_prob=0.18,
                acoustic_prob=0.15,
                eoir_prob=0.22,
                ood_score=0.58,
            ),
            in_civilian_zone=False,
            collateral_risk=0.03,
            human_approved=False,
        ),
        AirThreatTrack(
            track_id="TRK-FPV-01",
            range_m=380.0,
            closing_speed_mps=45.0,
            altitude_m=35.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.92,
                rf_link_prob=0.80,
                acoustic_prob=0.86,
                eoir_prob=0.94,
                ood_score=0.11,
            ),
            in_civilian_zone=False,
            collateral_risk=0.08,
            human_approved=False,
        ),
    ]

    track_map = {t.track_id: t for t in tracks}
    recommendations = coordinator.prioritize_threats(tracks)

    status_styles = {
        "APPROVED": "[bold green]APPROVED[/bold green]",
        "HOLD_FOR_HUMAN": "[bold yellow]HOLD_FOR_HUMAN[/bold yellow]",
        "DENIED": "[bold red]DENIED[/bold red]",
    }

    table = Table(
        title="Önceliklendirilmiş Katmanlı Anti-İHA (C-UAS) Angajman Matrisi",
        show_lines=True,
    )
    table.add_column("Sıra", justify="center", style="bold white")
    table.add_column("Temas ID", style="bold cyan")
    table.add_column("Senaryo", style="white")
    table.add_column("Menzil / Hız", justify="right")
    table.add_column("Sonsal P", justify="right")
    table.add_column("TTI (sn)", justify="right")
    table.add_column("Tehdit Skoru", justify="right")
    table.add_column("Etki Aracı", justify="center")
    table.add_column("ROE Durumu", justify="center")
    table.add_column("İhlaller", justify="center")

    for rank, rec in enumerate(recommendations, start=1):
        trk = track_map[rec.track_id]
        tti_str = "∞" if math.isinf(rec.tti_seconds) else f"{rec.tti_seconds:.1f}"
        table.add_row(
            str(rank),
            rec.track_id,
            track_descriptions.get(rec.track_id, "-"),
            f"{trk.range_m:.0f} m / {trk.closing_speed_mps:.0f} m/s",
            f"{rec.posterior_prob:.3f}",
            tti_str,
            f"{rec.threat_score:.3f}",
            rec.recommended_effector,
            status_styles.get(rec.roe_status, rec.roe_status),
            ", ".join(rec.violated_rules) if rec.violated_rules else "-",
        )

    console.print(table)


if __name__ == "__main__":
    run_demo()
