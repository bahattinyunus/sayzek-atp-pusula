"""Örnek 12: Sentetik Açıklıklı Radar (SAR) Görüntüleme ve Akustik Mini-İHA Rotor Tespiti.

Bu betik:
1. Çarpımsal Gamma benek (speckle) gürültülü ve parlak metalik yansıtıcılı sentetik
   SAR sahnesi üretir; uyarlamalı Lee filtresi ile arka plan varyans düşüşünü ve
   Eşdeğer Bakış Sayısı (ENL) iyileşmesini ölçer.
2. Benek giderilmiş SAR görüntüsü üzerinde 2B CA-CFAR hedef tespiti çalıştırarak
   gömülü hedeflerin geri çağırma (recall) ve konum doğruluğunu raporlar.
3. Pasif akustik sensörden gelen çok harmonikli mini-İHA rotor sinyalleri ile
   yalnızca rüzgâr/beyaz gürültü senaryolarını `AcousticRotorDetector` üzerinden
   ayırt edip `rich` tablolarıyla sunar.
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

from pusula.sar_and_acoustic import (
    AcousticRotorDetector,
    ca_cfar_2d_detect,
    compute_enl,
    generate_drone_acoustic_signal,
    generate_synthetic_sar_scene,
    generate_wind_noise,
    lee_despeckle_filter,
)


def _background_mask(shape: tuple[int, int], targets: list[tuple[float, float]], radius: float = 8.0) -> np.ndarray:
    yy, xx = np.mgrid[0 : shape[0], 0 : shape[1]]
    mask = np.ones(shape, dtype=bool)
    for tx, ty in targets:
        mask &= ((xx - tx) ** 2 + (yy - ty) ** 2) > (radius * radius)
    return mask


def main() -> None:
    console = Console()
    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | SAR Benek Giderme (Lee + CA-CFAR) & Akustik Mini-İHA Tespiti[/bold cyan]",
            expand=False,
        )
    )

    # 1. Sentetik SAR Sahnesi ve Uyarlamalı Lee Filtresi
    sar_raw, gt_targets = generate_synthetic_sar_scene(size=128, num_targets=3, num_looks=4, seed=42)
    sar_clean = lee_despeckle_filter(sar_raw, window_size=5)

    bg_mask = _background_mask(sar_raw.shape, gt_targets, radius=8.0)
    raw_bg_var = float(np.var(sar_raw[bg_mask]))
    clean_bg_var = float(np.var(sar_clean[bg_mask]))
    var_reduction_pct = (1.0 - clean_bg_var / max(raw_bg_var, 1e-12)) * 100.0

    raw_enl = compute_enl(sar_raw)
    clean_enl = compute_enl(sar_clean)
    enl_gain = clean_enl / max(raw_enl, 1e-12)

    raw_peak = max(float(sar_raw[int(ty), int(tx)]) for tx, ty in gt_targets)
    clean_peak = max(float(sar_clean[int(ty), int(tx)]) for tx, ty in gt_targets)

    sar_table = Table(title="SAR Çarpımsal Benek Gürültüsü (Speckle) ve Lee Filtresi Performansı")
    sar_table.add_column("Metrik", style="bold")
    sar_table.add_column("Ham SAR (4-Look)", justify="right", style="yellow")
    sar_table.add_column("Lee Filtreli SAR", justify="right", style="green")
    sar_table.add_column("İyileşme / Not", justify="right", style="cyan")

    sar_table.add_row(
        "Arka Plan Varyansı",
        f"{raw_bg_var:.4f}",
        f"{clean_bg_var:.4f}",
        f"-%{var_reduction_pct:.1f} varyans",
    )
    sar_table.add_row(
        "Eşdeğer Bakış Sayısı (ENL)",
        f"{raw_enl:.2f}",
        f"{clean_enl:.2f}",
        f"{enl_gain:.1f}x artış",
    )
    sar_table.add_row(
        "Tepe Metalik Hedef Yoğunluğu",
        f"{raw_peak:.2f}",
        f"{clean_peak:.2f}",
        f"%{(clean_peak / max(raw_peak, 1e-9)) * 100.0:.1f} koruma",
    )
    console.print(sar_table)

    # 2. 2B CA-CFAR Hedef Tespiti ve Geri Çağırma (Recall)
    detections = ca_cfar_2d_detect(sar_clean, guard_cells=2, ref_cells=5, threshold_factor=3.5)

    cfar_table = Table(title="2B CA-CFAR Hedef Tespiti ve Gerçek Hedef Eşleştirmesi")
    cfar_table.add_column("Hedef #", justify="center", style="bold")
    cfar_table.add_column("Gerçek Konum (x, y)", justify="right")
    cfar_table.add_column("CFAR Tespiti (x, y)", justify="right", style="cyan")
    cfar_table.add_column("Konum Hatası (px)", justify="right")
    cfar_table.add_column("CFAR Skoru", justify="right", style="green")
    cfar_table.add_column("Durum", justify="center")

    matched_count = 0
    for idx, (gx, gy) in enumerate(gt_targets, start=1):
        best_det = None
        best_dist = float("inf")
        for det in detections:
            dist = float(np.hypot(det.x - gx, det.y - gy))
            if dist < best_dist:
                best_dist = dist
                best_det = det

        if best_det is not None and best_dist <= 4.0:
            matched_count += 1
            cfar_table.add_row(
                f"T-{idx}",
                f"({gx:.1f}, {gy:.1f})",
                f"({best_det.x:.1f}, {best_det.y:.1f})",
                f"{best_dist:.2f}",
                f"{best_det.score:.2f}x",
                "[bold green]TESPİT EDİLDİ[/bold green]",
            )
        else:
            cfar_table.add_row(
                f"T-{idx}",
                f"({gx:.1f}, {gy:.1f})",
                "-",
                "-",
                "-",
                "[bold red]KAÇIRILDI[/bold red]",
            )

    recall = matched_count / max(len(gt_targets), 1)
    precision = matched_count / max(len(detections), 1)
    console.print(cfar_table)
    console.print(
        f"[bold]CA-CFAR Özeti:[/bold] Toplam Tespit={len(detections)} | "
        f"Geri Çağırma (Recall)=[green]%{recall * 100:.1f}[/green] | "
        f"Kesinlik (Precision)=[cyan]%{precision * 100:.1f}[/cyan]\n"
    )

    # 3. Akustik Mini-İHA Rotor İmza Tespiti vs. Rüzgâr/Ortam Gürültüsü
    detector = AcousticRotorDetector(min_freq_hz=80.0, max_freq_hz=450.0)
    rng = np.random.default_rng(12)

    acoustic_cases = [
        (
            "Keşif Quadrotor (185 Hz, 6 dB)",
            185.0,
            generate_drone_acoustic_signal(fundamental_hz=185.0, snr_db=6.0, seed=42),
        ),
        (
            "FPV Kamikaze İHA (275 Hz, 3 dB)",
            275.0,
            generate_drone_acoustic_signal(fundamental_hz=275.0, snr_db=3.0, seed=43),
        ),
        (
            "Düşük Devirli Mini-İHA (125 Hz, 0 dB)",
            125.0,
            generate_drone_acoustic_signal(fundamental_hz=125.0, snr_db=0.0, seed=44),
        ),
        (
            "Yalnızca Rüzgâr + Ortam Gürültüsü",
            None,
            generate_wind_noise(sample_rate_hz=8000.0, duration_s=0.5, seed=99),
        ),
        (
            "Saf Beyaz Gürültü",
            None,
            rng.standard_normal(4000).astype(np.float32),
        ),
    ]

    acoustic_table = Table(title="Pasif Akustik Mini-İHA Rotor vs. Rüzgâr/Gürültü Ayrımı [80-450 Hz]")
    acoustic_table.add_column("Senaryo", style="bold")
    acoustic_table.add_column("Gerçek f0", justify="right")
    acoustic_table.add_column("Kestirilen f0", justify="right", style="cyan")
    acoustic_table.add_column("Harmonik SNR", justify="right")
    acoustic_table.add_column("Güven", justify="right")
    acoustic_table.add_column("Karar", justify="center")

    for label, true_f0, sig in acoustic_cases:
        res = detector.detect(sig, sample_rate_hz=8000.0)
        true_str = f"{true_f0:.1f} Hz" if true_f0 is not None else "Yok"
        est_str = f"{res.fundamental_hz:.1f} Hz" if res.detected else "-"
        status = (
            "[bold red]İHA ROTORU[/bold red]"
            if res.detected
            else "[green]TEMİZ / RÜZGÂR[/green]"
        )
        acoustic_table.add_row(
            label,
            true_str,
            est_str,
            f"{res.harmonic_snr_db:.1f} dB",
            f"{res.confidence:.3f}",
            status,
        )

    console.print(acoustic_table)


if __name__ == "__main__":
    main()
