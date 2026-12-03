"""Örnek 08: Çift İşlevli ISAC (OFDM Haberleşme + Radar) ve Neuro-Symbolic ROE Güvence Doğrulaması.

Kullanım:
    PYTHONPATH=src python examples/08_isac_and_roe_assurance.py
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

from pusula.isac_sim import ISACConfig, OFDMISACSimulator  # noqa: E402
from pusula.roe_verifier import NeuroSymbolicROEVerifier, ProposedAction  # noqa: E402


def run_demo() -> None:
    """ISAC eşzamanlı haberleşme/radar benzetimini ve 4 zıt ROE güvence vakasını gösterir."""
    console = Console()

    console.print(
        Panel.fit(
            "[bold cyan]SAYZEK-ATP-PUSULA — ISAC OFDM Simülatörü & Neuro-Symbolic ROE Güvence[/bold cyan]\n"
            "Tek QPSK-OFDM Dalga Formuyla Eşzamanlı Veri + Menzil Kestirimi ve Deterministik Angajman Denetimi",
            border_style="cyan",
        )
    )

    # 1. ISAC (Integrated Sensing and Communications) OFDM Simülasyonu
    config = ISACConfig(
        num_subcarriers=256,
        subcarrier_spacing_hz=120_000.0,
        num_ofdm_symbols=16,
        cp_ratio=0.125,
        oversampling_factor=8,
        seed=42,
    )
    simulator = OFDMISACSimulator(config)

    isac_scenarios = [
        ("Yakın İHA Hedefi (Yüksek SNR)", 145.0, 20.0, 18.0),
        ("Orta Menzil Zırhlı Araç", 480.0, 15.0, 12.0),
        ("Uzak Radar Yayıcı (Zorlu Kanal)", 920.0, 8.0, 6.0),
    ]

    isac_table = Table(
        title=(
            f"ISAC QPSK-OFDM Çift İşlevli Benzetim "
            f"(B={simulator.bandwidth_hz / 1e6:.2f} MHz, ΔR={simulator.range_resolution_m:.2f} m)"
        ),
        show_lines=True,
    )
    isac_table.add_column("Senaryo", style="bold cyan")
    isac_table.add_column("BER", justify="right")
    isac_table.add_column("Veri Hızı (Mbps)", justify="right")
    isac_table.add_column("Gerçek Menzil (m)", justify="right")
    isac_table.add_column("Kestirilen (m)", justify="right")
    isac_table.add_column("Hata (m)", justify="right")
    isac_table.add_column("Algılama SNR (dB)", justify="right")

    for label, target_m, comm_snr, sens_snr in isac_scenarios:
        res = simulator.simulate(
            target_range_m=target_m,
            comm_snr_db=comm_snr,
            sensing_snr_db=sens_snr,
        )
        isac_table.add_row(
            label,
            f"{res.ber:.6f}",
            f"{res.throughput_mbps:.2f}",
            f"{res.true_range_m:.1f}",
            f"{res.estimated_range_m:.2f}",
            f"{res.range_error_m:.2f}",
            f"{res.sensing_snr_db:.1f}",
        )

    console.print(isac_table)

    # 2. Neuro-Symbolic ROE ve YZ Güvence Doğrulaması (4 Zıt Senaryo)
    verifier = NeuroSymbolicROEVerifier()
    test_actions = [
        ProposedAction(
            action_id="ACT-101",
            action_type="RECON",
            target_confidence=0.93,
            ood_score=0.12,
            in_civilian_exclusion_zone=False,
            collateral_risk=0.04,
            human_approved=False,
        ),
        ProposedAction(
            action_id="ACT-102",
            action_type="KINETIC_ENGAGE",
            target_confidence=0.91,
            ood_score=0.18,
            in_civilian_exclusion_zone=False,
            collateral_risk=0.08,
            human_approved=False,
        ),
        ProposedAction(
            action_id="ACT-103",
            action_type="KINETIC_ENGAGE",
            target_confidence=0.95,
            ood_score=0.10,
            in_civilian_exclusion_zone=True,
            collateral_risk=0.12,
            human_approved=True,
        ),
        ProposedAction(
            action_id="ACT-104",
            action_type="EW_JAM",
            target_confidence=0.62,
            ood_score=0.71,
            in_civilian_exclusion_zone=False,
            collateral_risk=0.28,
            human_approved=False,
        ),
    ]

    status_styles = {
        "APPROVED": "[bold green]APPROVED[/bold green]",
        "HOLD_FOR_HUMAN": "[bold yellow]HOLD_FOR_HUMAN[/bold yellow]",
        "DENIED": "[bold red]DENIED[/bold red]",
    }

    roe_table = Table(
        title="Neuro-Symbolic ROE & Yapay Zekâ Güvence Doğrulama Matrisi",
        show_lines=True,
    )
    roe_table.add_column("Eylem ID", style="bold cyan")
    roe_table.add_column("Tür", style="white")
    roe_table.add_column("Güven / OOD / Tali Risk", justify="center")
    roe_table.add_column("Sivil Bölge / HITL", justify="center")
    roe_table.add_column("Karar", justify="center")
    roe_table.add_column("İhlal Kuralları", justify="center")

    for act in test_actions:
        verdict = verifier.verify(act)
        roe_table.add_row(
            act.action_id,
            act.action_type,
            f"{act.target_confidence:.2f} / {act.ood_score:.2f} / {act.collateral_risk:.2f}",
            f"{'EVET' if act.in_civilian_exclusion_zone else 'HAYIR'} / {'EVET' if act.human_approved else 'HAYIR'}",
            status_styles.get(verdict.status, verdict.status),
            ", ".join(verdict.violated_rules) if verdict.violated_rules else "-",
        )

    console.print(roe_table)


if __name__ == "__main__":
    run_demo()
