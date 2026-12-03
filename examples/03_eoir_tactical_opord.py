"""Örnek 03: Çok Kareli EO/IR Hedef Takibi ve Kapalı Ağ (Air-Gapped) Türkçe Taktik OPORD.

Bu betik:
1. Çok kareli EO/IR sensör füzyonu, küçük hedef tespiti, Kalman takibi ve
   gimbal PID kilitleme performansını değerlendirir.
2. Harp oyunu (COA) ve kapalı ağ doktrin RAG atıflarını birleştirerek
   5 paragraflı Türkçe Harekât Emri (OPORD) ve Human-in-the-Loop ROE
   doğrulama bayraklarını üretip `rich` ile raporlar.
"""

from __future__ import annotations

from pathlib import Path
import sys

# Paket editable olarak kurulmamışsa src/ dizinini otomatik ekle
_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if _SRC_DIR.exists() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pusula.opord import OPORDGenerator, evaluate_eoir_tracking_sequence
from pusula.tactical_dss import WargameScenario


def main() -> None:
    console = Console()

    # 1. Çok Kareli EO/IR Takip Değerlendirmesi
    console.print(
        Panel(
            "[bold cyan]SAYZEK-ATP-PUSULA | Çok Kareli EO/IR Takip & Taktik OPORD Üretimi[/bold cyan]",
            expand=False,
        )
    )
    metrics = evaluate_eoir_tracking_sequence(num_frames=15, seed=42, weather="foggy_night")

    track_table = Table(title="Çok Kareli EO/IR Tespit, Takip ve Gimbal Kilitleme Raporu")
    track_table.add_column("Metrik", style="bold")
    track_table.add_column("Değer", justify="right", style="cyan")
    track_table.add_column("Açıklama")

    track_table.add_row(
        "Simüle Edilen Kare",
        f"{metrics.num_frames}",
        "Sisli gece (foggy_night) sentetik EO + IR dizisi",
    )
    track_table.add_row(
        "Tespit Duyarlılığı (Recall)",
        f"%{metrics.detection_recall * 100:.1f} ({metrics.detected_frames}/{metrics.num_frames})",
        "Küçük hedef CFAR/kontrast tespit başarımı",
    )
    track_table.add_row(
        "Ortalama Merkez Hatası",
        f"{metrics.mean_centroid_error_px:.2f} px",
        "Kalman takip merkezi ile yer-gerçeği arasındaki hata",
    )
    track_table.add_row(
        "İz Sürekliliği Oranı",
        f"%{metrics.track_continuity_ratio * 100:.1f} (İz #{metrics.dominant_track_id})",
        "ID sıçraması olmadan baskın iz koruma oranı",
    )
    track_table.add_row(
        "Başlangıç Gimbal Hatası",
        f"{metrics.initial_gimbal_lock_error_px:.2f} px",
        "İlk karede optik merkez (reticle) ile hedef mesafesi",
    )
    track_table.add_row(
        "Nihai Gimbal Kilitleme Hatası",
        f"[green]{metrics.final_gimbal_lock_error_px:.2f} px[/green]",
        f"PID sonrası kalan sapma (Son komut: Pan={metrics.last_gimbal_command_deg_s[0]:.2f}°/s, "
        f"Tilt={metrics.last_gimbal_command_deg_s[1]:.2f}°/s)",
    )
    console.print(track_table)

    # 2. Kapalı Ağ 5 Paragraflı Türkçe Taktik OPORD Üretimi
    scenario = WargameScenario(
        friendly_uavs=6,
        enemy_radars=2,
        gps_jammed=True,
        visibility="foggy_night",
    )
    generator = OPORDGenerator()
    opord = generator.generate(
        scenario=scenario,
        operation_name="HAREKÂT PUSULA-03",
        opord_id="OPORD-2026-003",
        tracking_metrics=metrics,
    )

    console.print(
        Panel(
            f"[bold yellow]{opord.opord_id} — {opord.operation_name}[/bold yellow]\n"
            f"Gizlilik / Ağ Modu: [bold]{opord.classification}[/bold]\n"
            f"Seçilen Hareket Tarzı: [green]{opord.selected_coa.name}[/green] "
            f"(Başarı: %{opord.selected_coa.success_probability * 100:.1f}, "
            f"Beklenen Kayıp: %{opord.selected_coa.expected_attrition * 100:.1f})",
            title="Kapalı Ağ (Air-Gapped) Taktik Harekât Emri",
        )
    )

    for heading, body in opord.paragraphs().items():
        console.print(Panel(body, title=f"[bold cyan]{heading}[/bold cyan]", border_style="blue"))

    # Doktrin Atıfları Tablosu
    cit_table = Table(title="Kapalı Ağ Doktrin RAG Atıfları")
    cit_table.add_column("Doktrin ID", style="bold magenta")
    cit_table.add_column("Alan")
    cit_table.add_column("Başlık")
    cit_table.add_column("BM25 Skoru", justify="right")
    for cit in opord.citations:
        cit_table.add_row(cit.doc_id, cit.domain, cit.title, f"{cit.relevance_score:.3f}")
    console.print(cit_table)

    # Human-in-the-Loop ROE Doğrulama Tablosu
    roe_table = Table(title="Angajman Kuralları (ROE) & Human-in-the-Loop Doğrulama Kapıları")
    roe_table.add_column("Kapı ID", style="bold red")
    roe_table.add_column("Kapsam")
    roe_table.add_column("İnsan Onayı")
    roe_table.add_column("Durum")
    roe_table.add_column("Doktrin Ref.")
    for gate in opord.roe_flags:
        roe_table.add_row(
            gate.gate_id,
            gate.action_scope,
            "[bold yellow]ZORUNLU[/bold yellow]" if gate.requires_human_approval else "Otomatik",
            gate.verification_status,
            gate.doctrine_ref,
        )
    console.print(roe_table)


if __name__ == "__main__":
    main()
