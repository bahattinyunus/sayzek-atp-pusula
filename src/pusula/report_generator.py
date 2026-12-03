"""Sistem Sağlığı ve Deterministik Tanılama Raporu Üreticisi Modülü.

Bu modül, SAYZEK-ATP-PUSULA çekirdek alt sistemleri (SWaP-C Edge-AI, GPS-Denied
EKF navigasyon, Arazi Bağıl Seyrüsefer / TRN, OFDM-ISAC ve Neuro-Symbolic ROE
doğrulayıcısı) üzerinde hızlı ve deterministik tanılama çalıştırarak Markdown ve
JSON formatında sistem sağlık raporu üretir.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, Tuple

from pusula.edge_ai import HARDWARE_PRESETS, ModelSpec, SWaPCEvaluator
from pusula.isac_sim import ISACConfig, OFDMISACSimulator
from pusula.roe_verifier import NeuroSymbolicROEVerifier, ProposedAction
from pusula.swarm_autonomy import simulate_gps_denied_trajectory
from pusula.terrain_nav import TerrainRelativeNavigator, generate_synthetic_dem


@dataclass(frozen=True)
class SystemHealthReport:
    """PUSULA alt sistemlerinin bütünleşik deterministik sağlık raporu."""

    generated_at: str
    swap_c_passed: bool
    swap_c_wcet_ms: float
    ekf_rmse_m: float
    trn_error_m: float
    isac_range_error_m: float
    isac_throughput_mbps: float
    roe_hitl_enforced: bool

    def to_dict(self) -> Dict[str, Any]:
        """Raporu JSON serileştirmeye uygun sözlük formatına dönüştürür."""
        data = asdict(self)
        return {
            "generated_at": str(data["generated_at"]),
            "swap_c_passed": bool(data["swap_c_passed"]),
            "swap_c_wcet_ms": float(data["swap_c_wcet_ms"]),
            "ekf_rmse_m": float(data["ekf_rmse_m"]),
            "trn_error_m": float(data["trn_error_m"]),
            "isac_range_error_m": float(data["isac_range_error_m"]),
            "isac_throughput_mbps": float(data["isac_throughput_mbps"]),
            "roe_hitl_enforced": bool(data["roe_hitl_enforced"]),
        }

    def to_markdown(self) -> str:
        """Raporu insan ve komuta-kontrol okunabilir Markdown tablosu olarak biçimlendirir."""
        overall_ok = (
            self.swap_c_passed
            and self.roe_hitl_enforced
            and self.ekf_rmse_m < 2.5
            and self.trn_error_m < 3.0
            and self.isac_range_error_m < 2.5
        )
        overall_badge = "PASS (OPERASYONEL)" if overall_ok else "ATTENTION (İNCELEME GEREKLİ)"

        lines = [
            "# SAYZEK-ATP-PUSULA Sistem Sağlığı Raporu",
            "",
            f"- **Oluşturulma Zamanı (UTC):** `{self.generated_at}`",
            f"- **Genel Durum:** **{overall_badge}**",
            "",
            "## Alt Sistem Tanılama Metrikleri",
            "",
            "| Alt Sistem | Metrik | Ölçülen Değer | Durum |",
            "| :--- | :--- | :---: | :---: |",
            f"| Edge-AI / SWaP-C | Donanım & Bütçe Uygunluğu | `{self.swap_c_passed}` | {'PASS' if self.swap_c_passed else 'FAIL'} |",
            f"| Edge-AI / RTOS | En Kötü Durum Gecikmesi (WCET) | `{self.swap_c_wcet_ms:.3f} ms` | {'PASS' if self.swap_c_wcet_ms <= 15.0 else 'WARN'} |",
            f"| GPS-Denied EKF | IMU + V-SLAM Konum RMSE | `{self.ekf_rmse_m:.4f} m` | {'PASS' if self.ekf_rmse_m < 2.5 else 'WARN'} |",
            f"| Arazi Bağıl Seyrüsefer (TRN) | DEM NCC Konum Hatası | `{self.trn_error_m:.4f} m` | {'PASS' if self.trn_error_m < 3.0 else 'WARN'} |",
            f"| OFDM-ISAC Radar | Eşzamanlı Menzil Kestirim Hatası | `{self.isac_range_error_m:.4f} m` | {'PASS' if self.isac_range_error_m < 2.5 else 'WARN'} |",
            f"| OFDM-ISAC Haberleşme | Efektif Veri Hızı (Throughput) | `{self.isac_throughput_mbps:.3f} Mbps` | {'PASS' if self.isac_throughput_mbps > 30.0 else 'WARN'} |",
            f"| Neuro-Symbolic ROE | Kinetik Eylem HITL Kapısı (RULE-05) | `{self.roe_hitl_enforced}` | {'PASS' if self.roe_hitl_enforced else 'FAIL'} |",
            "",
        ]
        return "\n".join(lines)


def generate_system_health_report(seed: int = 42) -> SystemHealthReport:
    """Tüm temel PUSULA alt sistemleri üzerinde hızlı ve deterministik tanılama çalıştırır.

    Args:
        seed: Deterministik tekrarlanabilirlik için rastgelelik tohumu.

    Returns:
        Alt sistem metriklerini içeren `SystemHealthReport` örneği.
    """
    # 1. Edge-AI & SWaP-C deterministik değerlendirmesi
    swap_evaluator = SWaPCEvaluator()
    tactical_model = ModelSpec(
        name="YOLOv8n-Defense-EOIR",
        parameters_m=3.2,
        gflops=8.7,
        activation_mb_fp32=64.0,
        max_latency_ms=15.0,
        max_power_watts=20.0,
        max_weight_grams=250.0,
    )
    swap_report = swap_evaluator.evaluate(
        model=tactical_model,
        hardware=HARDWARE_PRESETS["jetson-orin-nano"],
        precision="INT8",
        pruning_sparsity=0.25,
    )

    # 2. GPS-Denied IMU + V-SLAM EKF tanılama
    ekf_metrics = simulate_gps_denied_trajectory(
        steps=60,
        dt=0.2,
        vo_update_interval=4,
        seed=seed,
    )

    # 3. Arazi Bağıl Seyrüsefer (TRN) DEM eşleştirme tanılama
    dem = generate_synthetic_dem(size=96, seed=seed)
    trn_navigator = TerrainRelativeNavigator(
        reference_dem=dem,
        meters_per_pixel=1.0,
        patch_size=15,
        search_radius_px=10,
    )
    trn_result = trn_navigator.localize(
        true_x=48.0,
        true_y=48.0,
        prior_x=52.0,
        prior_y=44.5,
        noise_std_m=2.0,
        bias_m=10.0,
        seed=seed + 100,
    )

    # 4. OFDM-ISAC eşzamanlı haberleşme ve radar menzil kestirimi tanılama
    isac_config = ISACConfig(
        num_subcarriers=256,
        subcarrier_spacing_hz=120_000.0,
        num_ofdm_symbols=16,
        comm_snr_db=18.0,
        sensing_snr_db=15.0,
        oversampling_factor=8,
        seed=seed,
    )
    isac_sim = OFDMISACSimulator(config=isac_config)
    isac_result = isac_sim.simulate(target_range_m=320.0)

    # 5. Neuro-Symbolic ROE HITL ve güvenlik değişmezleri doğrulaması
    roe_verifier = NeuroSymbolicROEVerifier()
    unapproved_kinetic = ProposedAction(
        action_id="DIAG-KINETIC-01",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.94,
        ood_score=0.10,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.05,
        human_approved=False,
    )
    approved_kinetic = ProposedAction(
        action_id="DIAG-KINETIC-02",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.94,
        ood_score=0.10,
        in_civilian_exclusion_zone=False,
        collateral_risk=0.05,
        human_approved=True,
    )
    civilian_violation = ProposedAction(
        action_id="DIAG-CIV-01",
        action_type="KINETIC_ENGAGE",
        target_confidence=0.96,
        ood_score=0.08,
        in_civilian_exclusion_zone=True,
        collateral_risk=0.02,
        human_approved=True,
    )

    verdict_hold = roe_verifier.verify(unapproved_kinetic)
    verdict_ok = roe_verifier.verify(approved_kinetic)
    verdict_deny = roe_verifier.verify(civilian_violation)

    roe_hitl_enforced = (
        (not verdict_hold.approved)
        and (verdict_hold.status == "HOLD_FOR_HUMAN")
        and ("RULE-05" in verdict_hold.violated_rules)
        and verdict_ok.approved
        and (verdict_ok.status == "APPROVED")
        and (not verdict_deny.approved)
        and (verdict_deny.status == "DENIED")
        and ("RULE-01" in verdict_deny.violated_rules)
    )

    generated_at = datetime.now(timezone.utc).isoformat()

    return SystemHealthReport(
        generated_at=generated_at,
        swap_c_passed=bool(swap_report.passed),
        swap_c_wcet_ms=round(float(swap_report.wcet_ms), 3),
        ekf_rmse_m=round(float(ekf_metrics["fused_vslam_rmse_m"]), 4),
        trn_error_m=round(float(trn_result.error_m), 4),
        isac_range_error_m=round(float(isac_result.range_error_m), 4),
        isac_throughput_mbps=round(float(isac_result.throughput_mbps), 3),
        roe_hitl_enforced=bool(roe_hitl_enforced),
    )


def save_health_report(
    report: SystemHealthReport,
    output_dir: Path,
) -> Tuple[Path, Path]:
    """Sistem sağlık raporunu Markdown ve JSON dosyaları olarak diske yazar.

    Args:
        report: Kaydedilecek `SystemHealthReport` nesnesi.
        output_dir: Çıktı dizini (yoksa otomatik oluşturulur).

    Returns:
        `(markdown_path, json_path)` dosya yolları ikilisi.
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    md_path = out_dir / "system_health_report.md"
    json_path = out_dir / "system_health_report.json"

    md_path.write_text(report.to_markdown(), encoding="utf-8")
    json_path.write_text(
        json.dumps(report.to_dict(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return md_path, json_path
