"""Kapalı Ağ (Air-Gapped) Etkileşimli HTML5 Taktik Komuta Paneli Üreteci.

Bu modül, SAYZEK-ATP-PUSULA çekirdek simülasyon alt sistemlerinden
(Sistem Sağlığı, SWaP-C Pareto Sınırı, GPS-Denied EKF ve Katmanlı C-UAS)
canlı deterministik telemetri verisi toplar ve harici CDN veya ağ bağımlılığı
olmaksızın tek dosyalık, karanlık temalı, etkileşimli HTML5 + satır içi
CSS/SVG/JS taktik komuta-kontrol (C2) paneli üretir.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import html
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence, Union

import numpy as np

from pusula.benchmarks import compute_swap_c_pareto_frontier
from pusula.counter_uas import (
    AirThreatTrack,
    CUASDefenseCoordinator,
    CUASSensorEvidence,
)
from pusula.edge_ai import HARDWARE_PRESETS, ModelSpec
from pusula.report_generator import generate_system_health_report
from pusula.swarm_autonomy import simulate_gps_denied_trajectory


def _build_default_cuas_scenario(seed: int) -> List[Dict[str, Any]]:
    """Deterministik çok katmanlı Counter-UAS tehdit senaryosu oluşturur ve değerlendirir."""
    rng = np.random.default_rng(seed + 700)
    coordinator = CUASDefenseCoordinator()

    tracks: Sequence[AirThreatTrack] = [
        AirThreatTrack(
            track_id="UAV-ALPHA-01",
            range_m=420.0,
            closing_speed_mps=34.0,
            altitude_m=85.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.95,
                rf_link_prob=0.91,
                acoustic_prob=0.84,
                eoir_prob=0.93,
                ood_score=0.08,
            ),
            in_civilian_zone=False,
            collateral_risk=0.06,
            human_approved=False,  # RULE-05 HITL kapısı testi (HOLD_FOR_HUMAN)
        ),
        AirThreatTrack(
            track_id="UAV-BRAVO-02",
            range_m=910.0,
            closing_speed_mps=28.0,
            altitude_m=140.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.90,
                rf_link_prob=0.88,
                acoustic_prob=0.72,
                eoir_prob=0.87,
                ood_score=0.11,
            ),
            in_civilian_zone=False,
            collateral_risk=0.05,
            human_approved=False,  # DIRECTED_ENERGY -> EW_JAM (APPROVED)
        ),
        AirThreatTrack(
            track_id="UAV-CHARLIE-03",
            range_m=1850.0,
            closing_speed_mps=22.0,
            altitude_m=240.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.84,
                rf_link_prob=0.86,
                acoustic_prob=0.55,
                eoir_prob=0.80,
                ood_score=0.14,
            ),
            in_civilian_zone=False,
            collateral_risk=0.04,
            human_approved=False,  # RF_JAM -> EW_JAM (APPROVED)
        ),
        AirThreatTrack(
            track_id="UAV-DELTA-04",
            range_m=480.0,
            closing_speed_mps=25.0,
            altitude_m=110.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.92,
                rf_link_prob=0.89,
                acoustic_prob=0.78,
                eoir_prob=0.90,
                ood_score=0.09,
            ),
            in_civilian_zone=True,  # RULE-01 sivil koruma bölgesi (DENIED)
            collateral_risk=0.04,
            human_approved=True,
        ),
        AirThreatTrack(
            track_id="UAV-ECHO-05",
            range_m=2720.0,
            closing_speed_mps=16.0,
            altitude_m=380.0,
            evidence=CUASSensorEvidence(
                radar_prob=0.52,
                rf_link_prob=0.45,
                acoustic_prob=0.30,
                eoir_prob=0.48,
                ood_score=0.18,
            ),
            in_civilian_zone=False,
            collateral_risk=0.02,
            human_approved=False,  # Düşük olasılık -> TRACK_ONLY
        ),
    ]

    track_by_id = {t.track_id: t for t in tracks}
    base_azimuths = [38.0, 128.0, 214.0, 305.0, 342.0]
    azimuth_by_id = {
        t.track_id: round(float((base_azimuths[idx] + rng.uniform(-10.0, 10.0)) % 360.0), 1)
        for idx, t in enumerate(tracks)
    }

    recommendations = coordinator.prioritize_threats(tracks)
    serialized_threats: List[Dict[str, Any]] = []
    for rec in recommendations:
        trk = track_by_id[rec.track_id]
        tti_val = None if math.isinf(rec.tti_seconds) else round(float(rec.tti_seconds), 2)
        serialized_threats.append(
            {
                "track_id": rec.track_id,
                "range_m": round(float(trk.range_m), 1),
                "azimuth_deg": azimuth_by_id[rec.track_id],
                "altitude_m": round(float(trk.altitude_m), 1),
                "closing_speed_mps": round(float(trk.closing_speed_mps), 1),
                "in_civilian_zone": bool(trk.in_civilian_zone),
                "posterior_prob": round(float(rec.posterior_prob), 4),
                "tti_seconds": tti_val,
                "threat_score": round(float(rec.threat_score), 4),
                "recommended_effector": rec.recommended_effector,
                "roe_status": rec.roe_status,
                "violated_rules": list(rec.violated_rules),
            }
        )
    return serialized_threats


def build_dashboard_payload(seed: int = 42) -> Dict[str, Any]:
    """Canlı simülasyon alt sistemlerinden taktik panel telemetri yükü oluşturur.

    Args:
        seed: Deterministik tekrarlanabilirlik için rastgelelik tohumu.

    Returns:
        Sistem sağlığı, SWaP-C Pareto sınırı, GPS-Denied EKF kıyaslaması ve
        Katmanlı C-UAS tehdit tablosunu içeren JSON uyumlu sözlük.
    """
    health_report = generate_system_health_report(seed=seed)
    health_dict = health_report.to_dict()

    pareto_model = ModelSpec(
        name="YOLOv8n-Defense-EOIR",
        parameters_m=3.2,
        gflops=8.7,
        activation_mb_fp32=64.0,
        max_latency_ms=15.0,
        max_power_watts=65.0,
        max_weight_grams=550.0,
    )
    pareto_points = compute_swap_c_pareto_frontier(
        model=pareto_model,
        hardware_list=list(HARDWARE_PRESETS.values()),
        precisions=("FP32", "FP16", "INT8"),
        sparsities=(0.0, 0.3, 0.5),
    )
    pareto_serialized = [
        {
            k: (round(float(v), 4) if isinstance(v, float) else v)
            for k, v in asdict(pt).items()
        }
        for pt in pareto_points
    ]

    gps_denied = simulate_gps_denied_trajectory(
        steps=80,
        dt=0.2,
        vo_update_interval=4,
        seed=seed,
    )
    imu_rmse = float(gps_denied["imu_only_rmse_m"])
    fused_rmse = float(gps_denied["fused_vslam_rmse_m"])
    drift_reduction_pct = (
        round((1.0 - fused_rmse / imu_rmse) * 100.0, 2) if imu_rmse > 0.0 else 0.0
    )
    gps_denied_payload: Dict[str, Any] = {
        "imu_only_rmse_m": round(imu_rmse, 4),
        "fused_vslam_rmse_m": round(fused_rmse, 4),
        "imu_only_final_error_m": round(float(gps_denied["imu_only_final_error_m"]), 4),
        "fused_vslam_final_error_m": round(float(gps_denied["fused_vslam_final_error_m"]), 4),
        "drift_reduction_pct": drift_reduction_pct,
        "steps": 80,
        "dt_s": 0.2,
        "vo_update_interval": 4,
    }

    cuas_threats = _build_default_cuas_scenario(seed=seed)

    overall_operational = (
        bool(health_dict["swap_c_passed"])
        and bool(health_dict["roe_hitl_enforced"])
        and float(health_dict["ekf_rmse_m"]) < 2.5
        and float(health_dict["trn_error_m"]) < 3.0
        and float(health_dict["isac_range_error_m"]) < 2.5
    )

    return {
        "meta": {
            "title": "SAYZEK-ATP-PUSULA | Air-Gapped C2 Tactical Telemetry",
            "generated_at": health_dict.get(
                "generated_at", datetime.now(timezone.utc).isoformat()
            ),
            "seed": int(seed),
            "air_gapped_mode": True,
            "overall_status": "OPERATIONAL" if overall_operational else "ATTENTION",
        },
        "system_health": health_dict,
        "swap_c_pareto": pareto_serialized,
        "gps_denied_navigation": gps_denied_payload,
        "cuas_threats": cuas_threats,
    }


def _roe_color(roe_status: str) -> str:
    """ROE karar durumuna göre yüksek kontrastlı taktik renk kodu döndürür."""
    if roe_status == "APPROVED":
        return "#38d996"
    if roe_status == "HOLD_FOR_HUMAN":
        return "#f5b841"
    return "#ff5c72"


def _render_cuas_radar_svg(threats: Sequence[Dict[str, Any]]) -> str:
    """Katmanlı C-UAS polar tehdit radarını satır içi SVG olarak üretir."""
    cx, cy = 190.0, 190.0
    max_range_m = 3200.0
    max_radius = 152.0

    rings = [
        (500.0, "500m KINETIC", "#ff5c72"),
        (1200.0, "1.2km DEW", "#f5b841"),
        (3000.0, "3.0km RF-JAM", "#38bdf8"),
    ]

    ring_elements: List[str] = []
    for r_m, label, stroke in rings:
        r_px = (r_m / max_range_m) * max_radius
        ring_elements.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_px:.1f}" '
            f'fill="none" stroke="{stroke}" stroke-opacity="0.45" '
            f'stroke-width="1.2" stroke-dasharray="4 4" />'
        )
        ring_elements.append(
            f'<text x="{cx + 4:.1f}" y="{cy - r_px + 12:.1f}" '
            f'fill="{stroke}" font-size="9" font-family="monospace" opacity="0.85">'
            f"{html.escape(label)}</text>"
        )

    blip_elements: List[str] = []
    for idx, threat in enumerate(threats):
        rng_m = min(float(threat.get("range_m", 0.0)), max_range_m)
        az_deg = float(threat.get("azimuth_deg", idx * 72.0))
        rad = math.radians(az_deg - 90.0)
        r_px = (rng_m / max_range_m) * max_radius
        px = cx + r_px * math.cos(rad)
        py = cy + r_px * math.sin(rad)

        status = str(threat.get("roe_status", "DENIED"))
        color = _roe_color(status)
        track_id = html.escape(str(threat.get("track_id", f"TRK-{idx}")))
        score = float(threat.get("threat_score", 0.0))
        effector = html.escape(str(threat.get("recommended_effector", "TRACK_ONLY")))
        blip_r = 5.0 + min(score * 6.0, 5.0)

        blip_elements.append(
            f'<g class="radar-blip" data-track-idx="{idx}" tabindex="0" '
            f'role="button" aria-label="{track_id} {effector} {status}">'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{blip_r + 5:.1f}" '
            f'fill="{color}" fill-opacity="0.18" />'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{blip_r:.1f}" '
            f'fill="{color}" stroke="#08111d" stroke-width="1.5" />'
            f'<text x="{px + 9:.1f}" y="{py + 3:.1f}" fill="#e6f1ff" '
            f'font-size="10" font-family="monospace">{track_id}</text>'
            f"<title>{track_id} | {rng_m:.0f} m | {effector} | ROE: {status}</title>"
            f"</g>"
        )

    return (
        '<svg viewBox="0 0 380 380" class="tactical-svg" role="img" '
        'aria-label="Counter-UAS Polar Threat Radar">'
        "<defs>"
        '<radialGradient id="radarBg" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#0f2538" />'
        '<stop offset="100%" stop-color="#071019" />'
        "</radialGradient>"
        '<linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#38d996" stop-opacity="0.0" />'
        '<stop offset="100%" stop-color="#38d996" stop-opacity="0.28" />'
        "</linearGradient>"
        "</defs>"
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max_radius + 10:.1f}" '
        'fill="url(#radarBg)" stroke="#1e3a52" stroke-width="2" />'
        '<g class="radar-sweep">'
        f'<path d="M {cx:.1f} {cy:.1f} L {cx:.1f} {cy - max_radius:.1f} '
        f'A {max_radius:.1f} {max_radius:.1f} 0 0 1 '
        f'{cx + max_radius * math.sin(math.radians(38)):.1f} '
        f'{cy - max_radius * math.cos(math.radians(38)):.1f} Z" '
        'fill="url(#sweepGrad)" />'
        "</g>"
        f'<line x1="{cx - max_radius:.1f}" y1="{cy:.1f}" x2="{cx + max_radius:.1f}" y2="{cy:.1f}" '
        'stroke="#1d354a" stroke-width="1" />'
        f'<line x1="{cx:.1f}" y1="{cy - max_radius:.1f}" x2="{cx:.1f}" y2="{cy + max_radius:.1f}" '
        'stroke="#1d354a" stroke-width="1" />'
        + "".join(ring_elements)
        + f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="#38bdf8" />'
        + '<text x="184" y="20" fill="#7fa3c4" font-size="10" font-family="monospace">N</text>'
        + '<text x="358" y="194" fill="#7fa3c4" font-size="10" font-family="monospace">E</text>'
        + '<text x="186" y="370" fill="#7fa3c4" font-size="10" font-family="monospace">S</text>'
        + '<text x="12" y="194" fill="#7fa3c4" font-size="10" font-family="monospace">W</text>'
        + "".join(blip_elements)
        + "</svg>"
    )


def _render_pareto_svg(pareto_points: Sequence[Dict[str, Any]]) -> str:
    """SWaP-C Pareto sınırını WCET (ms) - Enerji (mJ) düzleminde SVG scatter grafik olarak çizer."""
    width, height = 460.0, 260.0
    pad_l, pad_r, pad_t, pad_b = 54.0, 24.0, 22.0, 42.0
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    if not pareto_points:
        return (
            '<svg viewBox="0 0 460 260" class="tactical-svg">'
            '<text x="230" y="130" text-anchor="middle" fill="#8ca6bf" font-size="12">'
            "No feasible SWaP-C Pareto points available</text></svg>"
        )

    wcets = [float(p.get("wcet_ms", 0.0)) for p in pareto_points]
    energies = [float(p.get("energy_per_inference_mj", 0.0)) for p in pareto_points]
    max_x = max(wcets) * 1.15 if max(wcets) > 0 else 10.0
    max_y = max(energies) * 1.15 if max(energies) > 0 else 100.0

    prec_colors = {"INT8": "#38d996", "FP16": "#38bdf8", "FP32": "#f5b841"}

    grid_lines: List[str] = []
    for step in range(5):
        frac = step / 4.0
        gx = pad_l + frac * plot_w
        gy = pad_t + (1.0 - frac) * plot_h
        x_val = frac * max_x
        y_val = frac * max_y
        grid_lines.append(
            f'<line x1="{pad_l:.1f}" y1="{gy:.1f}" x2="{width - pad_r:.1f}" y2="{gy:.1f}" '
            'stroke="#182c3f" stroke-width="1" />'
        )
        grid_lines.append(
            f'<text x="{pad_l - 8:.1f}" y="{gy + 3:.1f}" text-anchor="end" '
            'fill="#7fa3c4" font-size="9" font-family="monospace">'
            f"{y_val:.0f}</text>"
        )
        grid_lines.append(
            f'<line x1="{gx:.1f}" y1="{pad_t:.1f}" x2="{gx:.1f}" y2="{height - pad_b:.1f}" '
            'stroke="#182c3f" stroke-width="1" />'
        )
        grid_lines.append(
            f'<text x="{gx:.1f}" y="{height - pad_b + 14:.1f}" text-anchor="middle" '
            'fill="#7fa3c4" font-size="9" font-family="monospace">'
            f"{x_val:.1f}</text>"
        )

    coords: List[str] = []
    dot_elements: List[str] = []
    for pt in pareto_points:
        w = float(pt.get("wcet_ms", 0.0))
        e = float(pt.get("energy_per_inference_mj", 0.0))
        px = pad_l + (w / max_x) * plot_w
        py = pad_t + (1.0 - e / max_y) * plot_h
        coords.append(f"{px:.1f},{py:.1f}")
        prec = str(pt.get("precision", "INT8"))
        color = prec_colors.get(prec, "#38bdf8")
        hw = html.escape(str(pt.get("hardware_name", "HW")))
        sparsity_pct = int(round(float(pt.get("pruning_sparsity", 0.0)) * 100))
        dot_elements.append(
            f'<g class="pareto-point">'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{color}" '
            'stroke="#08111d" stroke-width="1.5" />'
            f"<title>{hw} | {html.escape(prec)} | Prune {sparsity_pct}% | "
            f"WCET {w:.2f} ms | Energy {e:.2f} mJ</title>"
            f"</g>"
        )

    polyline = (
        f'<polyline points="{" ".join(coords)}" fill="none" '
        'stroke="#38bdf8" stroke-width="1.6" stroke-dasharray="3 3" opacity="0.7" />'
        if len(coords) > 1
        else ""
    )

    return (
        f'<svg viewBox="0 0 {int(width)} {int(height)}" class="tactical-svg" role="img" '
        'aria-label="SWaP-C Pareto Frontier Chart">'
        f'<rect x="{pad_l:.1f}" y="{pad_t:.1f}" width="{plot_w:.1f}" height="{plot_h:.1f}" '
        'fill="#071019" stroke="#1e3a52" stroke-width="1" />'
        + "".join(grid_lines)
        + polyline
        + "".join(dot_elements)
        + f'<text x="{pad_l + plot_w / 2:.1f}" y="{height - 8:.1f}" text-anchor="middle" '
        'fill="#a9c4de" font-size="10" font-family="monospace">WCET (ms) — Lower is Better</text>'
        + f'<text x="14" y="{pad_t + plot_h / 2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 14 {pad_t + plot_h / 2:.1f})" '
        'fill="#a9c4de" font-size="10" font-family="monospace">Energy / Inference (mJ)</text>'
        + "</svg>"
    )


def _render_gps_denied_svg(gps_data: Dict[str, Any]) -> str:
    """GPS-Denied salt IMU vs IMU+V-SLAM EKF hata karşılaştırmasını yatay SVG çubuk grafik olarak çizer."""
    imu_rmse = float(gps_data.get("imu_only_rmse_m", 0.0))
    fused_rmse = float(gps_data.get("fused_vslam_rmse_m", 0.0))
    imu_final = float(gps_data.get("imu_only_final_error_m", 0.0))
    fused_final = float(gps_data.get("fused_vslam_final_error_m", 0.0))
    max_val = max(imu_rmse, fused_rmse, imu_final, fused_final, 1.0)

    rows = [
        ("IMU-Only RMSE", imu_rmse, "#ff5c72"),
        ("IMU+V-SLAM EKF RMSE", fused_rmse, "#38d996"),
        ("IMU-Only Final Drift", imu_final, "#f59e0b"),
        ("IMU+V-SLAM Final Error", fused_final, "#38bdf8"),
    ]

    bar_svg: List[str] = []
    bar_x = 165.0
    max_bar_w = 225.0
    for idx, (label, val, color) in enumerate(rows):
        y = 22.0 + idx * 36.0
        w = max((val / max_val) * max_bar_w, 3.0)
        bar_svg.append(
            f'<text x="{bar_x - 10:.1f}" y="{y + 15:.1f}" text-anchor="end" '
            'fill="#c7daec" font-size="11" font-family="monospace">'
            f"{html.escape(label)}</text>"
            f'<rect x="{bar_x:.1f}" y="{y:.1f}" width="{max_bar_w:.1f}" height="20" '
            'rx="4" fill="#0c1b29" stroke="#1b3347" />'
            f'<rect x="{bar_x:.1f}" y="{y:.1f}" width="{w:.1f}" height="20" '
            f'rx="4" fill="{color}" />'
            f'<text x="{bar_x + max_bar_w + 8:.1f}" y="{y + 14:.1f}" '
            'fill="#e6f1ff" font-size="11" font-family="monospace">'
            f"{val:.3f} m</text>"
        )

    return (
        '<svg viewBox="0 0 460 172" class="tactical-svg" role="img" '
        'aria-label="GPS-Denied EKF Drift Comparison">'
        + "".join(bar_svg)
        + "</svg>"
    )


def render_tactical_dashboard_html(payload: Dict[str, Any]) -> str:
    """Telemetri sözlüğünden tamamen bağımsız, sıfır CDN'li karanlık tema HTML5 paneli üretir.

    Args:
        payload: `build_dashboard_payload()` tarafından üretilen telemetri sözlüğü.

    Returns:
        Tek dosya olarak çevrimdışı (air-gapped) çalışabilen eksiksiz HTML5 belgesi.
    """
    meta = payload.get("meta", {})
    health = payload.get("system_health", {})
    pareto = payload.get("swap_c_pareto", [])
    gps_nav = payload.get("gps_denied_navigation", {})
    threats = payload.get("cuas_threats", [])

    title = html.escape(str(meta.get("title", "SAYZEK-ATP-PUSULA | Air-Gapped C2 Tactical Telemetry")))
    generated_at = html.escape(str(meta.get("generated_at", "")))
    seed_str = html.escape(str(meta.get("seed", 42)))
    overall_status = str(meta.get("overall_status", "OPERATIONAL"))
    status_class = "badge-ok" if overall_status == "OPERATIONAL" else "badge-warn"

    swap_passed = bool(health.get("swap_c_passed", False))
    wcet_ms = float(health.get("swap_c_wcet_ms", 0.0))
    ekf_rmse = float(health.get("ekf_rmse_m", 0.0))
    trn_err = float(health.get("trn_error_m", 0.0))
    isac_range_err = float(health.get("isac_range_error_m", 0.0))
    isac_mbps = float(health.get("isac_throughput_mbps", 0.0))
    roe_enforced = bool(health.get("roe_hitl_enforced", False))
    drift_red_pct = float(gps_nav.get("drift_reduction_pct", 0.0))

    radar_svg = _render_cuas_radar_svg(threats)
    pareto_svg = _render_pareto_svg(pareto)
    gps_svg = _render_gps_denied_svg(gps_nav)

    pareto_rows_html: List[str] = []
    for pt in pareto:
        prec = html.escape(str(pt.get("precision", "")))
        pareto_rows_html.append(
            f'<tr data-precision="{prec}">'
            f"<td>{html.escape(str(pt.get('hardware_name', '')))}</td>"
            f'<td><span class="pill pill-{prec.lower()}">{prec}</span></td>'
            f"<td>{int(round(float(pt.get('pruning_sparsity', 0.0)) * 100))}%</td>"
            f"<td>{float(pt.get('wcet_ms', 0.0)):.2f} ms</td>"
            f"<td>{float(pt.get('energy_per_inference_mj', 0.0)):.2f} mJ</td>"
            f"<td>{float(pt.get('total_memory_mb', 0.0)):.2f} MB</td>"
            f"<td>{float(pt.get('fps', 0.0)):.1f}</td>"
            "</tr>"
        )

    threat_rows_html: List[str] = []
    for idx, t in enumerate(threats):
        roe_st = str(t.get("roe_status", "DENIED"))
        roe_cls = (
            "badge-ok"
            if roe_st == "APPROVED"
            else ("badge-warn" if roe_st == "HOLD_FOR_HUMAN" else "badge-danger")
        )
        tti_val = t.get("tti_seconds")
        tti_display = "INF" if tti_val is None else f"{float(tti_val):.1f} s"
        rules = ", ".join(str(r) for r in t.get("violated_rules", [])) or "NONE"
        threat_rows_html.append(
            f'<tr class="threat-row" data-track-idx="{idx}">'
            f"<td><strong>{html.escape(str(t.get('track_id', '')))}</strong></td>"
            f"<td>{float(t.get('range_m', 0.0)):.0f} m</td>"
            f"<td>{tti_display}</td>"
            f"<td>{float(t.get('posterior_prob', 0.0)) * 100:.1f}%</td>"
            f"<td>{float(t.get('threat_score', 0.0)):.3f}</td>"
            f"<td><code>{html.escape(str(t.get('recommended_effector', '')))}</code></td>"
            f'<td><span class="badge {roe_cls}">{html.escape(roe_st)}</span></td>'
            f"<td><code>{html.escape(rules)}</code></td>"
            "</tr>"
        )

    pretty_json = json.dumps(payload, indent=2, ensure_ascii=False)
    safe_json_html = html.escape(pretty_json)
    # Inline script JSON için HTML/script özel karakterlerini JSON Unicode kaçışlarıyla güvenli hale getir
    safe_script_json = (
        json.dumps(payload, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
    :root {{
      --bg-0: #060d14;
      --bg-1: #0c1724;
      --bg-2: #112133;
      --border: #1e3750;
      --text-primary: #e6f1ff;
      --text-muted: #88a6c4;
      --accent-cyan: #38bdf8;
      --accent-green: #38d996;
      --accent-amber: #f5b841;
      --accent-red: #ff5c72;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 20px;
      background: radial-gradient(circle at top, #0d1d2e 0%, var(--bg-0) 65%);
      color: var(--text-primary);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      line-height: 1.45;
    }}
    .container {{
      max-width: 1380px;
      margin: 0 auto;
    }}
    header.topbar {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 16px 20px;
      background: var(--bg-1);
      border: 1px solid var(--border);
      border-radius: 10px;
      margin-bottom: 18px;
    }}
    .brand h1 {{
      margin: 0;
      font-size: 1.25rem;
      letter-spacing: 0.04em;
      color: var(--text-primary);
    }}
    .brand .subtitle {{
      font-size: 0.82rem;
      color: var(--text-muted);
      font-family: monospace;
      margin-top: 4px;
    }}
    .status-strip {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .badge {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.04em;
      font-family: monospace;
    }}
    .badge-ok {{ background: rgba(56, 217, 150, 0.16); color: var(--accent-green); border: 1px solid rgba(56, 217, 150, 0.45); }}
    .badge-warn {{ background: rgba(245, 184, 65, 0.16); color: var(--accent-amber); border: 1px solid rgba(245, 184, 65, 0.45); }}
    .badge-danger {{ background: rgba(255, 92, 114, 0.16); color: var(--accent-red); border: 1px solid rgba(255, 92, 114, 0.45); }}
    .badge-airgap {{ background: rgba(56, 189, 248, 0.14); color: var(--accent-cyan); border: 1px solid rgba(56, 189, 248, 0.4); }}

    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi-card {{
      background: var(--bg-1);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      position: relative;
      overflow: hidden;
    }}
    .kpi-card::before {{
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 3px;
      background: var(--accent-cyan);
    }}
    .kpi-card.ok::before {{ background: var(--accent-green); }}
    .kpi-card.warn::before {{ background: var(--accent-amber); }}
    .kpi-card.danger::before {{ background: var(--accent-red); }}
    .kpi-label {{
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-muted);
    }}
    .kpi-value {{
      font-size: 1.55rem;
      font-weight: 700;
      font-family: monospace;
      margin: 6px 0 4px 0;
    }}
    .kpi-sub {{
      font-size: 0.78rem;
      color: var(--text-muted);
      font-family: monospace;
    }}

    .panel-grid {{
      display: grid;
      grid-template-columns: 1fr 1.25fr;
      gap: 16px;
      margin-bottom: 18px;
    }}
    @media (max-width: 980px) {{
      .panel-grid {{ grid-template-columns: 1fr; }}
    }}
    .panel {{
      background: var(--bg-1);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
    }}
    .panel-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 12px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
    }}
    .panel-header h2 {{
      margin: 0;
      font-size: 1.02rem;
      letter-spacing: 0.03em;
    }}
    .tactical-svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .radar-wrap {{
      max-width: 380px;
      margin: 0 auto 12px auto;
    }}
    .radar-sweep {{
      transform-origin: 190px 190px;
      animation: sweep-rot 7s linear infinite;
    }}
    @keyframes sweep-rot {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    .radar-blip {{
      cursor: pointer;
    }}
    .radar-blip:hover circle {{
      stroke: #ffffff;
      stroke-width: 2;
    }}
    .inspector-box {{
      background: var(--bg-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 12px;
      font-family: monospace;
      font-size: 0.82rem;
      color: var(--text-primary);
      margin-bottom: 12px;
    }}
    .table-wrap {{
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.83rem;
    }}
    th, td {{
      padding: 8px 10px;
      text-align: left;
      border-bottom: 1px solid #162a3e;
      white-space: nowrap;
    }}
    th {{
      color: var(--text-muted);
      font-size: 0.74rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      background: #0a141f;
    }}
    tr.threat-row:hover, tbody tr:hover {{
      background: rgba(56, 189, 248, 0.08);
      cursor: pointer;
    }}
    .pill {{
      display: inline-block;
      padding: 2px 7px;
      border-radius: 4px;
      font-family: monospace;
      font-size: 0.74rem;
      font-weight: 700;
    }}
    .pill-int8 {{ background: rgba(56, 217, 150, 0.16); color: var(--accent-green); }}
    .pill-fp16 {{ background: rgba(56, 189, 248, 0.16); color: var(--accent-cyan); }}
    .pill-fp32 {{ background: rgba(245, 184, 65, 0.16); color: var(--accent-amber); }}

    .btn-group {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }}
    button.btn {{
      background: var(--bg-2);
      color: var(--text-primary);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 6px 12px;
      font-size: 0.78rem;
      font-family: monospace;
      cursor: pointer;
    }}
    button.btn:hover, button.btn.active {{
      border-color: var(--accent-cyan);
      color: var(--accent-cyan);
    }}
    pre.json-snapshot {{
      background: #050a10;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 14px;
      overflow-x: auto;
      max-height: 420px;
      font-size: 0.78rem;
      color: #b7d7f5;
      margin-top: 12px;
    }}
    .hidden {{
      display: none;
    }}
    footer {{
      text-align: center;
      color: var(--text-muted);
      font-size: 0.76rem;
      font-family: monospace;
      margin-top: 18px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
    }}
  </style>
</head>
<body>
  <div class="container">
    <header class="topbar">
      <div class="brand">
        <h1>{title}</h1>
        <div class="subtitle">UTC: {generated_at} | SEED: {seed_str} | ZERO-CDN OFFLINE BUNDLE</div>
      </div>
      <div class="status-strip">
        <span class="badge badge-airgap">AIR-GAPPED READY</span>
        <span class="badge {status_class}">SYSTEM: {html.escape(overall_status)}</span>
      </div>
    </header>

    <section class="kpi-grid" aria-label="Tactical KPI Cards">
      <article class="kpi-card {'ok' if swap_passed else 'danger'}">
        <div class="kpi-label">SWaP-C RTOS WCET</div>
        <div class="kpi-value">{wcet_ms:.3f} ms</div>
        <div class="kpi-sub">Budget Gate: {'PASS' if swap_passed else 'FAIL'} (&le; 15.0 ms)</div>
      </article>

      <article class="kpi-card {'ok' if ekf_rmse < 2.5 else 'warn'}">
        <div class="kpi-label">GPS-Denied EKF RMSE</div>
        <div class="kpi-value">{ekf_rmse:.4f} m</div>
        <div class="kpi-sub">Drift Reduction: {drift_red_pct:.1f}% vs IMU-Only</div>
      </article>

      <article class="kpi-card {'ok' if trn_err < 3.0 else 'warn'}">
        <div class="kpi-label">Terrain Relative Nav (TRN)</div>
        <div class="kpi-value">{trn_err:.4f} m</div>
        <div class="kpi-sub">DEM NCC Matching (&lt; 3.0 m target)</div>
      </article>

      <article class="kpi-card {'ok' if isac_range_err < 2.5 else 'warn'}">
        <div class="kpi-label">OFDM-ISAC Link &amp; Radar</div>
        <div class="kpi-value">{isac_mbps:.2f} Mbps</div>
        <div class="kpi-sub">Range Error: {isac_range_err:.4f} m</div>
      </article>

      <article class="kpi-card {'ok' if roe_enforced else 'danger'}">
        <div class="kpi-label">Neuro-Symbolic ROE HITL</div>
        <div class="kpi-value">{'ENFORCED' if roe_enforced else 'VIOLATION'}</div>
        <div class="kpi-sub">RULE-01 Civilian &amp; RULE-05 HITL Verified</div>
      </article>
    </section>

    <section class="panel-grid">
      <div class="panel">
        <div class="panel-header">
          <h2>Counter-UAS Polar Threat Radar</h2>
          <span class="badge badge-airgap">{len(threats)} ACTIVE TRACKS</span>
        </div>
        <div class="radar-wrap">
          {radar_svg}
        </div>
        <div id="track-inspector" class="inspector-box">
          Select a radar blip or threat row to inspect fused C-UAS telemetry &amp; ROE verdict.
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Track</th>
                <th>Range</th>
                <th>TTI</th>
                <th>P(Threat)</th>
                <th>Score</th>
                <th>Effector</th>
                <th>ROE</th>
                <th>Rules</th>
              </tr>
            </thead>
            <tbody>
              {''.join(threat_rows_html)}
            </tbody>
          </table>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <h2>SWaP-C Pareto Frontier &amp; GPS-Denied EKF</h2>
          <div class="btn-group" role="group" aria-label="Precision Filter">
            <button type="button" class="btn active" data-prec-filter="ALL">ALL</button>
            <button type="button" class="btn" data-prec-filter="INT8">INT8</button>
            <button type="button" class="btn" data-prec-filter="FP16">FP16</button>
            <button type="button" class="btn" data-prec-filter="FP32">FP32</button>
          </div>
        </div>
        {pareto_svg}
        <div class="table-wrap" style="margin-top: 12px; margin-bottom: 16px;">
          <table id="pareto-table">
            <thead>
              <tr>
                <th>Hardware Profile</th>
                <th>Precision</th>
                <th>Prune</th>
                <th>WCET</th>
                <th>Energy</th>
                <th>Memory</th>
                <th>FPS</th>
              </tr>
            </thead>
            <tbody>
              {''.join(pareto_rows_html)}
            </tbody>
          </table>
        </div>

        <div class="panel-header" style="margin-top: 8px;">
          <h2>GPS-Denied IMU vs IMU+V-SLAM EKF Drift</h2>
          <span class="badge badge-ok">-{drift_red_pct:.1f}% DRIFT</span>
        </div>
        {gps_svg}
      </div>
    </section>

    <section class="panel">
      <div class="panel-header">
        <h2>Embedded JSON Telemetry Snapshot</h2>
        <div class="btn-group">
          <button type="button" id="toggle-json-btn" class="btn">Show JSON Snapshot</button>
          <button type="button" id="download-json-btn" class="btn">Download JSON</button>
        </div>
      </div>
      <pre id="json-snapshot-pre" class="json-snapshot hidden">{safe_json_html}</pre>
    </section>

    <footer>
      SAYZEK-ATP-PUSULA Tactical C2 Telemetry Exporter — Fully Self-Contained Air-Gapped HTML5 Artifact
    </footer>
  </div>

  <script id="pusula-telemetry-data" type="application/json">{safe_script_json}</script>
  <script>
    (function () {{
      var dataEl = document.getElementById("pusula-telemetry-data");
      var telemetry = dataEl ? JSON.parse(dataEl.textContent) : {{}};
      var threats = telemetry.cuas_threats || [];
      var inspector = document.getElementById("track-inspector");

      function showTrack(idx) {{
        var t = threats[idx];
        if (!t || !inspector) return;
        var tti = t.tti_seconds === null ? "INF" : t.tti_seconds + " s";
        var rules = (t.violated_rules && t.violated_rules.length) ? t.violated_rules.join(", ") : "NONE";
        inspector.textContent =
          "TRACK " + t.track_id +
          " | Range: " + t.range_m + " m (Az " + t.azimuth_deg + " deg, Alt " + t.altitude_m + " m)" +
          " | TTI: " + tti +
          " | Posterior: " + (t.posterior_prob * 100).toFixed(1) + "%" +
          " | Effector: " + t.recommended_effector +
          " | ROE: " + t.roe_status +
          " | Violated: " + rules;
      }}

      var blips = document.querySelectorAll(".radar-blip, .threat-row");
      for (var i = 0; i < blips.length; i++) {{
        blips[i].addEventListener("click", function () {{
          var idx = parseInt(this.getAttribute("data-track-idx"), 10);
          showTrack(idx);
        }});
      }}
      if (threats.length > 0) {{
        showTrack(0);
      }}

      var filterBtns = document.querySelectorAll("[data-prec-filter]");
      var paretoRows = document.querySelectorAll("#pareto-table tbody tr");
      for (var j = 0; j < filterBtns.length; j++) {{
        filterBtns[j].addEventListener("click", function () {{
          var wanted = this.getAttribute("data-prec-filter");
          for (var k = 0; k < filterBtns.length; k++) {{
            filterBtns[k].classList.remove("active");
          }}
          this.classList.add("active");
          for (var r = 0; r < paretoRows.length; r++) {{
            var rowPrec = paretoRows[r].getAttribute("data-precision");
            paretoRows[r].style.display = (wanted === "ALL" || rowPrec === wanted) ? "" : "none";
          }}
        }});
      }}

      var toggleBtn = document.getElementById("toggle-json-btn");
      var preEl = document.getElementById("json-snapshot-pre");
      if (toggleBtn && preEl) {{
        toggleBtn.addEventListener("click", function () {{
          var isHidden = preEl.classList.toggle("hidden");
          toggleBtn.textContent = isHidden ? "Show JSON Snapshot" : "Hide JSON Snapshot";
        }});
      }}

      var downloadBtn = document.getElementById("download-json-btn");
      if (downloadBtn) {{
        downloadBtn.addEventListener("click", function () {{
          var blob = new Blob([JSON.stringify(telemetry, null, 2)], {{ type: "application/json" }});
          var url = URL.createObjectURL(blob);
          var a = document.createElement("a");
          a.href = url;
          a.download = "pusula_tactical_telemetry.json";
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          URL.revokeObjectURL(url);
        }});
      }}
    }})();
  </script>
</body>
</html>
"""


def export_tactical_dashboard(output_path: Union[str, Path], seed: int = 42) -> Path:
    """Canlı simülasyon verisiyle tek dosyalık kapalı ağ HTML5 panelini diske yazar.

    Args:
        output_path: Hedef HTML dosya yolu (üst dizinler gerekirse oluşturulur).
        seed: Deterministik tekrarlanabilirlik için rastgelelik tohumu.

    Returns:
        Yazılan HTML dosyasının `Path` nesnesi.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_dashboard_payload(seed=seed)
    html_content = render_tactical_dashboard_html(payload)
    path.write_text(html_content, encoding="utf-8")
    return path
