"""Kapalı Ağ (Air-Gapped) HTML5 Taktik Komuta Paneli Üreteci Birim Testleri."""

from __future__ import annotations

import json
from pathlib import Path
import re

from pusula.dashboard_exporter import (
    build_dashboard_payload,
    export_tactical_dashboard,
    render_tactical_dashboard_html,
)


def test_build_dashboard_payload_structure_and_types() -> None:
    """build_dashboard_payload beklenen anahtarları, tipleri ve canlı simülasyon sonuçlarını döndürmelidir."""
    payload = build_dashboard_payload(seed=42)

    assert set(payload.keys()) == {
        "meta",
        "system_health",
        "swap_c_pareto",
        "gps_denied_navigation",
        "cuas_threats",
    }

    # Meta doğrulaması
    meta = payload["meta"]
    assert meta["title"] == "SAYZEK-ATP-PUSULA | Air-Gapped C2 Tactical Telemetry"
    assert isinstance(meta["generated_at"], str) and len(meta["generated_at"]) > 10
    assert meta["seed"] == 42
    assert meta["air_gapped_mode"] is True
    assert meta["overall_status"] in {"OPERATIONAL", "ATTENTION"}

    # Sistem sağlığı doğrulaması
    health = payload["system_health"]
    assert isinstance(health["swap_c_passed"], bool)
    assert isinstance(health["swap_c_wcet_ms"], float) and health["swap_c_wcet_ms"] > 0.0
    assert isinstance(health["ekf_rmse_m"], float) and health["ekf_rmse_m"] >= 0.0
    assert isinstance(health["trn_error_m"], float) and health["trn_error_m"] >= 0.0
    assert isinstance(health["isac_range_error_m"], float) and health["isac_range_error_m"] >= 0.0
    assert isinstance(health["isac_throughput_mbps"], float) and health["isac_throughput_mbps"] > 0.0
    assert health["roe_hitl_enforced"] is True

    # SWaP-C Pareto doğrulaması
    pareto = payload["swap_c_pareto"]
    assert isinstance(pareto, list) and len(pareto) >= 1
    first_pt = pareto[0]
    for key in (
        "model_name",
        "hardware_name",
        "precision",
        "pruning_sparsity",
        "wcet_ms",
        "energy_per_inference_mj",
        "total_memory_mb",
        "fps",
    ):
        assert key in first_pt

    # GPS-Denied EKF doğrulaması (V-SLAM füzyonu salt IMU'dan anlamlı şekilde iyi olmalı)
    gps = payload["gps_denied_navigation"]
    assert gps["fused_vslam_rmse_m"] < gps["imu_only_rmse_m"]
    assert gps["drift_reduction_pct"] > 50.0

    # Katmanlı C-UAS tehdit listesi doğrulaması
    threats = payload["cuas_threats"]
    assert isinstance(threats, list) and len(threats) == 5
    roe_statuses = {t["roe_status"] for t in threats}
    assert {"APPROVED", "HOLD_FOR_HUMAN", "DENIED"}.issubset(roe_statuses)
    # Tehdit skoruna göre azalan sıralama korunmalı
    scores = [t["threat_score"] for t in threats]
    assert scores == sorted(scores, reverse=True)

    # Tüm yük saf JSON olarak serileştirilebilmeli
    dumped = json.dumps(payload, ensure_ascii=False)
    assert len(dumped) > 200


def test_build_dashboard_payload_is_deterministic() -> None:
    """Aynı tohum ile çağrıldığında simülasyon metrikleri deterministik olarak eşleşmelidir."""
    p1 = build_dashboard_payload(seed=123)
    p2 = build_dashboard_payload(seed=123)

    assert p1["swap_c_pareto"] == p2["swap_c_pareto"]
    assert p1["gps_denied_navigation"] == p2["gps_denied_navigation"]
    assert p1["cuas_threats"] == p2["cuas_threats"]
    for metric in (
        "swap_c_passed",
        "swap_c_wcet_ms",
        "ekf_rmse_m",
        "trn_error_m",
        "isac_range_error_m",
        "isac_throughput_mbps",
        "roe_hitl_enforced",
    ):
        assert p1["system_health"][metric] == p2["system_health"][metric]


def test_render_tactical_dashboard_html_air_gapped_and_complete() -> None:
    """Üretilen HTML tamamen kapalı ağ (sıfır CDN/HTTP URL) olmalı ve tüm taktik bileşenleri içermelidir."""
    payload = build_dashboard_payload(seed=42)
    html_doc = render_tactical_dashboard_html(payload)

    # Geçerli HTML5 iskeleti ve başlık
    assert html_doc.lstrip().startswith("<!DOCTYPE html>")
    assert "<html" in html_doc and "</html>" in html_doc
    assert "SAYZEK-ATP-PUSULA | Air-Gapped C2 Tactical Telemetry" in html_doc
    assert "<style>" in html_doc and "</style>" in html_doc
    assert "<script>" in html_doc and "</script>" in html_doc

    # KESİN KAPALI AĞ (AIR-GAPPED) GARANTİSİ:
    # Harici CDN, <script src=...>, <link ...>, veya herhangi bir http(s):// bağlantısı yasak!
    assert "http://" not in html_doc.lower()
    assert "https://" not in html_doc.lower()
    assert not re.search(r"<script\b[^>]*\bsrc\s*=", html_doc, flags=re.IGNORECASE)
    assert not re.search(r"<link\b", html_doc, flags=re.IGNORECASE)
    assert not re.search(r"@import\b", html_doc, flags=re.IGNORECASE)

    # KPI Kartları
    for kpi_label in (
        "SWaP-C RTOS WCET",
        "GPS-Denied EKF RMSE",
        "Terrain Relative Nav (TRN)",
        "OFDM-ISAC Link &amp; Radar",
        "Neuro-Symbolic ROE HITL",
    ):
        assert kpi_label in html_doc

    # Satır içi SVG grafikler (Polar C-UAS Radar, SWaP-C Pareto, GPS-Denied EKF)
    assert html_doc.count("<svg ") >= 3
    assert "Counter-UAS Polar Threat Radar" in html_doc
    assert "SWaP-C Pareto Frontier Chart" in html_doc
    assert "GPS-Denied EKF Drift Comparison" in html_doc

    # SWaP-C Pareto tablosu ve C-UAS izleri
    assert 'id="pareto-table"' in html_doc
    assert "UAV-ALPHA-01" in html_doc
    assert "HOLD_FOR_HUMAN" in html_doc

    # Gömülü JSON telemetri anlık görüntüsü geçiş (toggle) mekanizması
    assert 'id="toggle-json-btn"' in html_doc
    assert 'id="json-snapshot-pre"' in html_doc
    match = re.search(
        r'<script id="pusula-telemetry-data" type="application/json">(.*?)</script>',
        html_doc,
        flags=re.DOTALL,
    )
    assert match is not None
    embedded = json.loads(match.group(1))
    assert embedded["meta"]["air_gapped_mode"] is True
    assert embedded["system_health"]["roe_hitl_enforced"] is True


def test_render_tactical_dashboard_html_escapes_unsafe_strings_and_handles_empty_lists() -> None:
    """Özel HTML/script karakterleri güvenli kaçırılmalı ve boş listelerle çökmeden üretilmelidir."""
    custom_payload = {
        "meta": {
            "title": "Test </script><img src=x onerror=alert(1)>",
            "generated_at": "2026-01-01T00:00:00+00:00",
            "seed": 7,
            "air_gapped_mode": True,
            "overall_status": "ATTENTION",
        },
        "system_health": {
            "swap_c_passed": False,
            "swap_c_wcet_ms": 18.5,
            "ekf_rmse_m": 1.2,
            "trn_error_m": 1.5,
            "isac_range_error_m": 0.8,
            "isac_throughput_mbps": 42.0,
            "roe_hitl_enforced": True,
        },
        "swap_c_pareto": [],
        "gps_denied_navigation": {
            "imu_only_rmse_m": 10.0,
            "fused_vslam_rmse_m": 0.5,
            "imu_only_final_error_m": 18.0,
            "fused_vslam_final_error_m": 0.6,
            "drift_reduction_pct": 95.0,
        },
        "cuas_threats": [],
    }
    html_doc = render_tactical_dashboard_html(custom_payload)
    assert "<img src=x onerror=alert(1)>" not in html_doc
    assert "&lt;/script&gt;" in html_doc
    assert "No feasible SWaP-C Pareto points available" in html_doc


def test_export_tactical_dashboard_writes_utf8_file(tmp_path: Path) -> None:
    """export_tactical_dashboard üst dizinleri oluşturmalı ve geçerli UTF-8 HTML dosyası yazmalıdır."""
    target = tmp_path / "artifacts" / "c2_panel" / "tactical_dashboard.html"
    written_path = export_tactical_dashboard(output_path=target, seed=42)

    assert written_path == target
    assert written_path.exists()
    assert written_path.is_file()

    content = written_path.read_text(encoding="utf-8")
    assert content.lstrip().startswith("<!DOCTYPE html>")
    assert "SAYZEK-ATP-PUSULA | Air-Gapped C2 Tactical Telemetry" in content
    assert "http://" not in content.lower()
    assert "https://" not in content.lower()
    assert written_path.stat().st_size > 8_000
