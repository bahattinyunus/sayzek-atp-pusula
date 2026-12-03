"""Örnek 11: Hasmane Dayanıklılık (Adversarial Robustness) ve Dağılım-Dışı (OOD) Güvenlik.

Bu betik:
1. Sentetik EO/IR füzyon karesine yüksek kontrastlı hasmane yama (adversarial patch)
   saldırısı uygular ve hızlı uzamsal medyan sanitizasyonu ile hedef tespitinin
   geri kazanımını `AdversarialImpactReport` üzerinden raporlar.
2. Normal (dağılım-içi) sensör öznitelik vektörleriyle eğitilen `MahalanobisOODDetector`
   üzerinde normal ve aldatılmış (spoofed/OOD) vektörlerin Mahalanobis mesafesi,
   kalibre OOD skoru ve alarm durumlarını `rich` tablolarıyla gösterir.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np

# Paket editable olarak kurulmamışsa src/ dizinini otomatik ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pusula.adversarial_defense import (
    MahalanobisOODDetector,
    evaluate_adversarial_patch_defense,
)
from pusula.eo_ir_targeting import SmallObjectDetector, fuse_eo_ir
from pusula.tactical_dss import SyntheticBattlefieldGenerator


def main() -> None:
    console = Console()
    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | Hasmane Yama Savunması & Mahalanobis OOD Güvenliği[/bold cyan]",
            expand=False,
        )
    )

    # 1. EO/IR Hasmane Yama Saldırısı ve Sanitizasyon Geri Kazanımı
    gen = SyntheticBattlefieldGenerator(width=128, height=128, seed=11)
    scene = gen.generate_scene(scene_id="adv_night_01", num_targets=3, weather="foggy_night")
    fused = fuse_eo_ir(scene.eo_frame, scene.ir_frame)

    detector = SmallObjectDetector(threshold_sigma=3.8)
    report = evaluate_adversarial_patch_defense(
        clean_frame=fused,
        patch_xy=(8, 8),
        patch_size=24,
        intensity=0.98,
        sanitize_size=3,
        detector=detector,
    )

    patch_table = Table(title="EO/IR Hasmane Yama Saldırısı ve Uzamsal Medyan Savunma Raporu")
    patch_table.add_column("Metrik", style="bold")
    patch_table.add_column("Değer", justify="right", style="cyan")
    patch_table.add_column("Açıklama")

    patch_table.add_row(
        "Temiz Kare Tespitleri",
        f"{report.clean_detections}",
        "Saldırı öncesi CFAR/kontrast küçük hedef tespit sayısı",
    )
    patch_table.add_row(
        "Saldırı Altında Eşleşen Tespit",
        f"[red]{report.attacked_detections}[/red]",
        "24x24 yüksek kontrastlı hasmane yama sonrası korunan gerçek hedef",
    )
    patch_table.add_row(
        "Savunma Sonrası Geri Kazanılan",
        f"[green]{report.defended_detections}[/green]",
        "3x3 uzamsal medyan sanitizasyonu sonrası geri kazanılan hedef",
    )
    patch_table.add_row(
        "Bastırma Oranı (Suppression)",
        f"[yellow]%{report.suppression_rate * 100:.1f}[/yellow]",
        "Hasmane yamanın gerçek hedefleri körleştirme oranı",
    )
    patch_table.add_row(
        "Savunma Geri Kazanım Oranı",
        f"[bold green]%{report.defense_recovery_rate * 100:.1f}[/bold green]",
        "Sanitizasyon sonrası temiz tespitlerin kurtarılma oranı",
    )
    console.print(patch_table)

    # 2. Mahalanobis OOD Sensör Aldatma Tespiti
    rng = np.random.default_rng(42)
    # 6 boyutlu normal sensör öznitelik vektörleri:
    # [EO_kontrast, IR_sıcaklık, RF_SNR, IMU_ivme, Baro_sapma, GNSS_artık]
    base_mean = np.array([0.42, 0.55, 18.0, 0.12, 0.05, 0.80], dtype=np.float64)
    cov_scale = np.array([0.05, 0.06, 1.50, 0.04, 0.02, 0.20], dtype=np.float64)
    normal_train = rng.normal(loc=base_mean, scale=cov_scale, size=(400, 6))

    ood_detector = MahalanobisOODDetector(reg_eps=1e-4, threshold_percentile=99.0)
    ood_detector.fit(normal_train)

    test_cases = [
        ("Normal Görev Akışı #1", base_mean + rng.normal(0.0, cov_scale * 0.6)),
        ("Normal Görev Akışı #2", base_mean + rng.normal(0.0, cov_scale * 0.9)),
        ("Hafif Sensör Gürültüsü", base_mean + np.array([0.06, -0.05, -1.2, 0.03, 0.01, 0.15])),
        ("GNSS Sahteciliği (Spoofing)", base_mean + np.array([0.02, 0.01, 0.5, 0.02, 0.01, 3.80])),
        ("EO/IR + RF Eşzamanlı Aldatma", base_mean + np.array([0.52, 0.44, -14.0, 0.45, 0.18, 2.90])),
    ]

    ood_table = Table(
        title=f"Mahalanobis OOD Sensör Güvenlik Analizi (Kalibre Eşik: {ood_detector.threshold_:.2f})"
    )
    ood_table.add_column("Senaryo", style="bold")
    ood_table.add_column("Mahalanobis Mesafesi", justify="right")
    ood_table.add_column("OOD Skoru [0,1]", justify="right")
    ood_table.add_column("Durum", justify="center")

    for label, vec in test_cases:
        dist = ood_detector.mahalanobis_distance(vec)
        score = ood_detector.ood_score(vec)
        flagged = ood_detector.is_ood(vec)
        status = "[bold red]OOD / ALDATMA[/bold red]" if flagged else "[green]NORMAL (ID)[/green]"
        ood_table.add_row(label, f"{dist:.2f}", f"{score:.4f}", status)

    console.print(ood_table)


if __name__ == "__main__":
    main()
