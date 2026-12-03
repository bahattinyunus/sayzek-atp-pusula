"""Sistem Sağlığı Raporu Üreticisi (`pusula.report_generator`) birim testleri."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path

from pusula.report_generator import (
    SystemHealthReport,
    generate_system_health_report,
    save_health_report,
)


def test_generate_system_health_report_sanity() -> None:
    """Tüm alt sistem tanılama metriklerinin sağlıklı ve makul aralıklarda olduğunu doğrular."""
    report = generate_system_health_report(seed=42)

    assert isinstance(report, SystemHealthReport)
    # ISO-8601 UTC zaman damgası geçerli olmalıdır
    parsed_dt = datetime.fromisoformat(report.generated_at)
    assert parsed_dt.tzinfo is not None

    assert report.swap_c_passed is True
    assert 0.0 < report.swap_c_wcet_ms < 15.0
    assert 0.0 <= report.ekf_rmse_m < 2.0
    assert 0.0 <= report.trn_error_m < 2.0
    assert 0.0 <= report.isac_range_error_m < 2.0
    assert report.isac_throughput_mbps > 30.0
    assert report.roe_hitl_enforced is True


def test_report_to_dict_and_to_markdown() -> None:
    """`to_dict()` ve `to_markdown()` çıktılarının beklenen anahtar ve bölümleri içerdiğini doğrular."""
    report = generate_system_health_report(seed=42)

    payload = report.to_dict()
    expected_keys = {
        "generated_at",
        "swap_c_passed",
        "swap_c_wcet_ms",
        "ekf_rmse_m",
        "trn_error_m",
        "isac_range_error_m",
        "isac_throughput_mbps",
        "roe_hitl_enforced",
    }
    assert set(payload.keys()) == expected_keys
    # JSON serileştirilebilirlik doğrulaması
    serialized = json.dumps(payload)
    assert json.loads(serialized) == payload

    markdown = report.to_markdown()
    assert "# SAYZEK-ATP-PUSULA Sistem Sağlığı Raporu" in markdown
    assert report.generated_at in markdown
    assert "Edge-AI / SWaP-C" in markdown
    assert "GPS-Denied EKF" in markdown
    assert "Arazi Bağıl Seyrüsefer (TRN)" in markdown
    assert "OFDM-ISAC" in markdown
    assert "Neuro-Symbolic ROE" in markdown
    assert "PASS" in markdown


def test_save_health_report_exports_markdown_and_json(tmp_path: Path) -> None:
    """`save_health_report` fonksiyonunun `.md` ve `.json` dosyalarını eksiksiz yazdığını doğrular."""
    report = generate_system_health_report(seed=7)
    target_dir = tmp_path / "diagnostics"

    md_path, json_path = save_health_report(report, target_dir)

    assert md_path == target_dir / "system_health_report.md"
    assert json_path == target_dir / "system_health_report.json"
    assert md_path.is_file()
    assert json_path.is_file()

    md_content = md_path.read_text(encoding="utf-8")
    assert md_content == report.to_markdown()

    json_data = json.loads(json_path.read_text(encoding="utf-8"))
    assert json_data == report.to_dict()


def test_generate_system_health_report_determinism() -> None:
    """Aynı seed ile çalıştırılan tanılamanın birebir aynı sayısal/mantıksal metrikleri ürettiğini doğrular."""
    r1 = generate_system_health_report(seed=123)
    r2 = generate_system_health_report(seed=123)

    assert r1.swap_c_passed == r2.swap_c_passed
    assert r1.swap_c_wcet_ms == r2.swap_c_wcet_ms
    assert r1.ekf_rmse_m == r2.ekf_rmse_m
    assert r1.trn_error_m == r2.trn_error_m
    assert r1.isac_range_error_m == r2.isac_range_error_m
    assert r1.isac_throughput_mbps == r2.isac_throughput_mbps
    assert r1.roe_hitl_enforced == r2.roe_hitl_enforced

    # Farklı seed de sağlıklı biçimde çalışmalıdır
    r3 = generate_system_health_report(seed=999)
    assert r3.swap_c_passed is True
    assert r3.roe_hitl_enforced is True
    assert r3.ekf_rmse_m >= 0.0
    assert r3.trn_error_m >= 0.0
