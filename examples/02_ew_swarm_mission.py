"""SAYZEK-ATP-PUSULA Örnek 02: Birleşik Bilişsel EH + Sürü Otonomisi Görev Senaryosu.

Bu betik, 4 İHA'dan oluşan bir sürünün iki RF karıştırma (jamming) bölgesi
altında 5 taktik görev noktasını (waypoint) icra etmesini, karıştırma bölgelerinde
otomatik GPS-Denied EKF + bilişsel EH karşı tedbir döngüsünü işletmesini ve
görev ortasında bir İHA kaybında konsensüs ile görev devri yapmasını simüle eder.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import sys
from typing import Dict, List
import numpy as np
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pusula.cognitive_ew import SignalModulation
from pusula.mission_sim import JammingZone, MissionSummary, SwarmMissionSimulator
from pusula.swarm_autonomy import MissionTask, SwarmAgent


def run_example() -> MissionSummary:
    """Tam ölçekli EH + Sürü görev senaryosunu çalıştırır ve özet tabloyu yazdırır."""
    console = Console()
    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | Birleşik Bilişsel EH & Sürü Görev Simülasyonu[/bold cyan]\n"
            "4 İHA • 5 Taktik Görev • 2 RF Karıştırma Bölgesi • Görev Ortası Platform Kaybı"
        )
    )

    agents = [
        SwarmAgent("IHA-1", np.array([0.0, 0.0]), battery_pct=96.0),
        SwarmAgent("IHA-2", np.array([0.0, 80.0]), battery_pct=92.0),
        SwarmAgent("IHA-3", np.array([20.0, 160.0]), battery_pct=88.0),
        SwarmAgent("IHA-4", np.array([40.0, 40.0]), battery_pct=90.0),
    ]

    tasks = [
        MissionTask("KESIF-A", np.array([130.0, 60.0]), priority=3.0),
        MissionTask("ROLE-B", np.array([100.0, 110.0]), priority=2.5),
        MissionTask("GOZETLEME-C", np.array([210.0, 150.0]), priority=2.8),
        MissionTask("EH-TARAMA-D", np.array([165.0, 125.0]), priority=2.2),
        MissionTask("HEDEF-E", np.array([240.0, 70.0]), priority=2.0),
    ]

    jamming_zones = [
        JammingZone(
            center=np.array([90.0, 60.0]),
            radius_m=45.0,
            emitter_type=SignalModulation.PULSE_RADAR,
        ),
        JammingZone(
            center=np.array([180.0, 140.0]),
            radius_m=50.0,
            emitter_type=SignalModulation.LFM_CHIRP,
        ),
    ]

    sim = SwarmMissionSimulator(
        agents=agents,
        tasks=tasks,
        jamming_zones=jamming_zones,
        max_steps=160,
        dt=0.5,
        cruise_speed_mps=15.0,
        waypoint_tolerance_m=6.0,
        vo_update_interval=2,
        max_tasks_per_agent=4,
        loss_schedule={12: "IHA-1"},
        seed=42,
    )

    summary = sim.run()

    # 1. Görev Özet Tablosu
    summary_table = Table(title="Görev Simülasyonu Özet Raporu")
    summary_table.add_column("Metrik", style="bold cyan")
    summary_table.add_column("Değer", justify="right")

    status_str = "[bold green]BAŞARILI[/bold green]" if summary.mission_success else "[bold red]BAŞARISIZ[/bold red]"
    summary_table.add_row("Görev Sonucu", status_str)
    summary_table.add_row("Toplam Simülasyon Adımı", str(summary.total_steps))
    summary_table.add_row(
        "Tamamlanan Görevler", f"{summary.completed_tasks} / {summary.total_tasks}"
    )
    summary_table.add_row("Hayatta Kalan İHA", f"{summary.surviving_agents} / {len(agents)}")
    summary_table.add_row("RF Karıştırma Karşılaşması", str(summary.jamming_encounters))
    summary_table.add_row("GPS-Denied EKF Aktivasyonu", str(summary.ekf_activations))
    summary_table.add_row("Maksimum EKF Konum Hatası (m)", f"{summary.max_ekf_error_m:.3f}")
    summary_table.add_row("Konsensüs Yeniden Tahsis Sayısı", str(summary.consensus_reallocations))
    console.print(summary_table)

    # 2. Bilişsel EH Karşı Tedbir Özeti
    if summary.ew_events:
        grouped_rewards: Dict[SignalModulation, List[float]] = defaultdict(list)
        for ev in summary.ew_events:
            grouped_rewards[ev.predicted_modulation].append(ev.reward)

        ew_table = Table(title="Bilişsel Elektronik Harp (EW) Etkileşim Özeti")
        ew_table.add_column("Tespit Edilen Tehdit", style="bold yellow")
        ew_table.add_column("Etkileşim Sayısı", justify="right")
        ew_table.add_column("Ortalama Etkinlik", justify="right")
        ew_table.add_column("Öğrenilen En İyi Taktik", style="green")

        for mod, rewards in grouped_rewards.items():
            best_tactic = sim.jammer_agent.best_known_tactic(mod)
            avg_reward = float(np.mean(rewards))
            ew_table.add_row(
                mod.value,
                str(len(rewards)),
                f"{avg_reward:.3f}",
                best_tactic.value,
            )
        console.print(ew_table)

    return summary


if __name__ == "__main__":
    run_example()
