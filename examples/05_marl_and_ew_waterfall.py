"""SAYZEK-ATP-PUSULA Örnek 05: Kooperatif MARL Sürü Eğitimi & RF Şelale + EP Anti-Jamming.

Bu betik iki ileri seviye savunma yapay zekâ yeteneğini gösterir:
1. 8x8 taktik ızgarada sabit radar/SAM tehlike hücrelerinden kaçınarak hedefi
   kuşatan 3 İHA'nın Bağımsız Q-Öğrenme (IQL) ile kooperatif eğitimi.
2. Çoklu karıştırıcı altındaki IQ akışının STFT RF şelale spektrogramı analizi
   ve Frequency Agility Elektronik Koruma (EP) ile sabit kanala karşı hayatta
   kalma kazancı.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pusula.ew_waterfall import (
    EPPerformanceReport,
    FrequencyAgilityEP,
    WaterfallResult,
    compute_rf_waterfall,
)
from pusula.marl_swarm import CooperativeMARLTrainer, MARLTrainingReport, TacticalGridEnv


def run_example() -> tuple[MARLTrainingReport, WaterfallResult, EPPerformanceReport]:
    """MARL sürü eğitimi ve RF Şelale + EP senaryosunu çalıştırıp Rich tablolarıyla raporlar."""
    console = Console()
    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | Kooperatif MARL Sürü & RF Şelale / EP Anti-Jamming[/bold cyan]\n"
            "Bölüm 1: 8x8 Taktik Izgarada 3 İHA Kooperatif Q-Öğrenme • Bölüm 2: STFT Şelale & Frekans Çevikliği (EP)"
        )
    )

    # 1. Kooperatif MARL Sürü Eğitimi
    env = TacticalGridEnv(grid_size=8, num_agents=3, max_steps=40)
    trainer = CooperativeMARLTrainer(env=env)
    marl_report = trainer.train(episodes=250, seed=42)

    marl_table = Table(title="Kooperatif MARL Sürü Eğitim Raporu (8x8 Taktik Izgara, 3 İHA)")
    marl_table.add_column("Metrik", style="bold cyan")
    marl_table.add_column("Değer", justify="right")

    reward_gain = marl_report.final_avg_reward - marl_report.initial_avg_reward
    marl_table.add_row("Toplam Eğitim Bölümü (Episode)", str(marl_report.episodes))
    marl_table.add_row("Başlangıç Ort. Takım Ödülü", f"{marl_report.initial_avg_reward:.3f}")
    marl_table.add_row("Final Ort. Takım Ödülü", f"[bold green]{marl_report.final_avg_reward:.3f}[/bold green]")
    marl_table.add_row("Öğrenme Ödül Kazancı (Δ)", f"[green]+{reward_gain:.3f}[/green]")
    marl_table.add_row("Genel Başarı Oranı", f"{marl_report.success_rate * 100:.1f}%")
    marl_table.add_row("Son Pencere Başarı Oranı", f"[bold green]{marl_report.final_window_success_rate * 100:.1f}%[/bold green]")
    marl_table.add_row("Hedefe Ort. Adım Sayısı", f"{marl_report.avg_steps_to_target:.2f}")
    marl_table.add_row("Toplam Radar/SAM Tehlike İhlali", str(marl_report.hazard_hits))
    console.print(marl_table)

    # 2. RF Şelale Spektrogramı (Çoklu Ton Karıştırıcı)
    fs = 1e6
    num_samples = 4096
    rng = np.random.default_rng(42)
    t = np.arange(num_samples, dtype=np.float64) / fs
    awgn = (rng.standard_normal(num_samples) + 1j * rng.standard_normal(num_samples)) / np.sqrt(2.0)
    jammer_tones_hz = (-220_000.0, 140_000.0)
    iq = awgn.astype(np.complex128)
    for f_j in jammer_tones_hz:
        iq += 8.0 * np.exp(1j * 2.0 * np.pi * f_j * t)

    wf = compute_rf_waterfall(iq, sample_rate_hz=fs, nfft=256, hop_size=128)

    wf_table = Table(title="STFT RF Şelale Spektrogramı Analiz Özeti")
    wf_table.add_column("Parametre / Tespit", style="bold yellow")
    wf_table.add_column("Değer", justify="right")

    wf_table.add_row("Şelale Matrisi Boyutu (Zaman x Frekans)", f"{wf.power_db.shape[0]} x {wf.power_db.shape[1]}")
    wf_table.add_row("Frekans Aralığı (kHz)", f"{wf.freqs_hz[0] / 1e3:.1f} .. {wf.freqs_hz[-1] / 1e3:.1f}")
    wf_table.add_row("Enjekte Edilen Karıştırıcılar (kHz)", ", ".join(f"{f / 1e3:+.1f}" for f in jammer_tones_hz))
    wf_table.add_row(
        "Tespit Edilen Spektral Tepeler (kHz)",
        ", ".join(f"{f / 1e3:+.1f}" for f in wf.detected_peaks_hz) or "Yok",
    )
    wf_table.add_row("Karıştırılmış Bant Oranı", f"{wf.jammed_band_ratio * 100:.2f}%")
    console.print(wf_table)

    # 3. Elektronik Koruma (EP) Frekans Çevikliği Anti-Jamming Kıyaslaması
    ep = FrequencyAgilityEP(num_channels=8, sample_rate_hz=fs)
    ep_report = ep.evaluate_antijam_survival(
        num_packets=40,
        static_channel=2,
        jammed_channels=[2, 5],
        sweep_jammer=True,
        seed=42,
    )

    ep_table = Table(title="Elektronik Koruma (EP) Frekans Çevikliği vs. Sabit Kanal")
    ep_table.add_column("Metrik", style="bold magenta")
    ep_table.add_column("Değer", justify="right")

    ep_table.add_row("Toplam İletilen Paket", str(ep_report.num_packets))
    ep_table.add_row("Sabit Kanal İndeksi", str(ep_report.static_channel))
    ep_table.add_row("Sabit Kanal Hayatta Kalma Oranı", f"[red]{ep_report.static_survival_rate * 100:.1f}%[/red]")
    ep_table.add_row(
        "Uyarlanabilir EP Hayatta Kalma Oranı",
        f"[bold green]{ep_report.adaptive_ep_survival_rate * 100:.1f}%[/bold green]",
    )
    ep_table.add_row("EP Anti-Jamming Kazancı", f"[bold green]+{ep_report.survival_gain * 100:.1f}%[/bold green]")
    ep_table.add_row("Otonom Kanal Değişim Sayısı", str(ep_report.channel_switches))
    ep_table.add_row(
        "Tespit Edilen Karıştırılmış Kanallar",
        ", ".join(str(c) for c in ep_report.jammed_channels_detected),
    )
    console.print(ep_table)

    return marl_report, wf, ep_report


if __name__ == "__main__":
    run_example()
