"""SAYZEK-ATP-PUSULA Komut Satırı Arayüzü (CLI)."""

from __future__ import annotations

import argparse
from typing import List, Optional
import numpy as np
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pusula.edge_ai import (
    HARDWARE_PRESETS,
    ModelSpec,
    SWaPCEvaluator,
    quantize_tensor_int8,
    simulate_rtos_jitter,
)
from pusula.cognitive_ew import (
    BlindSpectrumAnalyzer,
    CognitiveJammerAgent,
    FHSSPredictor,
    SignalModulation,
    SyntheticRFGenerator,
    simulate_ew_engagement_reward,
)
from pusula.swarm_autonomy import (
    DecentralizedConsensusAllocator,
    MissionTask,
    SwarmAgent,
    simulate_gps_denied_trajectory,
)
from pusula.eo_ir_targeting import (
    GimbalPIDController,
    KalmanTargetTracker,
    SmallObjectDetector,
    fuse_eo_ir,
)
from pusula.tactical_dss import (
    AirGappedDoctrineRAG,
    SyntheticBattlefieldGenerator,
    TacticalWargameEngine,
    WargameScenario,
)
from pusula.telemetry import TelemetryFrame, compute_tactical_link_budget
from pusula.marl_swarm import CooperativeMARLTrainer, TacticalGridEnv
from pusula.maturity_assessment import CompetencyProfile, assess_profile
from pusula.event_vision import EventCameraSimulator, EventMotionDetector
from pusula.terrain_nav import TerrainRelativeNavigator, generate_synthetic_dem
from pusula.isac_sim import OFDMISACSimulator
from pusula.roe_verifier import NeuroSymbolicROEVerifier, ProposedAction
from pusula.report_generator import generate_system_health_report
from pusula.dashboard_exporter import export_tactical_dashboard
from pusula.cyber_ew_ids import simulate_tactical_cyber_attack
from pusula.path_planning import RadarThreatDome, ThreatAwareAStarPlanner, compute_radar_visibility_map
from pusula.predictive_maintenance import PropulsionPHMEngine, simulate_uav_degradation_profile
from pusula.federated_edge import simulate_tactical_federated_learning


console = Console()


def run_swap_c_demo() -> None:
    console.print(Panel("[bold cyan]1. Uçta Bilişim (Edge-AI) & SWaP-C Optimizasyonu[/bold cyan]"))
    model = ModelSpec(
        name="Tactical-YOLO-Tiny-EOIR",
        parameters_m=7.2,
        gflops=14.8,
        activation_mb_fp32=64.0,
        max_latency_ms=15.0,
        max_power_watts=20.0,
        max_weight_grams=250.0,
    )
    evaluator = SWaPCEvaluator()
    table = Table(title=f"SWaP-C Karşılaştırması: {model.name}")
    table.add_column("Donanım")
    table.add_column("Hassasiyet")
    table.add_column("Bellek (MB)", justify="right")
    table.add_column("WCET (ms)", justify="right")
    table.add_column("FPS", justify="right")
    table.add_column("Durum")

    for hw_key in ("jetson-orin-nano", "tactical-npu-rtos", "raspberry-pi-5"):
        hw = HARDWARE_PRESETS[hw_key]
        for prec in ("FP32", "INT8"):
            rep = evaluator.evaluate(model, hw, precision=prec, pruning_sparsity=0.3 if prec == "INT8" else 0.0)
            status = "[green]UYGUN[/green]" if rep.passed else "[red]SINIR AŞIMI[/red]"
            table.add_row(
                hw.name,
                prec,
                f"{rep.total_memory_mb:.1f}",
                f"{rep.wcet_ms:.2f}",
                f"{rep.fps:.1f}",
                status,
            )
    console.print(table)

    rng = np.random.default_rng(42)
    weights = rng.normal(0.0, 0.5, size=(64, 64)).astype(np.float32)
    _, _, q_metrics = quantize_tensor_int8(weights, symmetric=True)
    rtos = simulate_rtos_jitter(nominal_latency_ms=4.2, jitter_std_ms=0.25, deadline_ms=10.0)
    console.print(
        f"INT8 Niceleme -> Sıkıştırma: [bold]{q_metrics.compression_ratio}x[/bold], "
        f"SQNR: [bold]{q_metrics.sqnr_db:.2f} dB[/bold] | "
        f"RTOS p99: [bold]{rtos['p99_ms']:.2f} ms[/bold], WCET: [bold]{rtos['wcet_ms']:.2f} ms[/bold]"
    )


def run_ew_demo() -> None:
    console.print(Panel("[bold cyan]2. Bilişsel Elektronik Harp (Cognitive EW)[/bold cyan]"))
    gen = SyntheticRFGenerator(seed=42)
    analyzer = BlindSpectrumAnalyzer()
    agent = CognitiveJammerAgent()
    rng = np.random.default_rng(42)

    table = Table(title="Kör RF Spektrum Analizi & RL Karşı Tedbir")
    table.add_column("Gerçek Sinyal")
    table.add_column("Tahmin")
    table.add_column("PAPR (dB)", justify="right")
    table.add_column("Bilinmeyen?")
    table.add_column("Öğrenilen En İyi Taktik")

    for mod in (
        SignalModulation.PULSE_RADAR,
        SignalModulation.LFM_CHIRP,
        SignalModulation.FHSS,
        SignalModulation.UNKNOWN_UNKNOWN,
    ):
        iq = gen.generate(mod, snr_db=16.0)
        res = analyzer.analyze(iq)
        for _ in range(40):
            tactic = agent.select_tactic(res.predicted_modulation)
            reward = simulate_ew_engagement_reward(res.predicted_modulation, tactic, rng)
            agent.update(res.predicted_modulation, tactic, reward)
        best = agent.best_known_tactic(res.predicted_modulation)
        table.add_row(
            mod.value,
            res.predicted_modulation.value,
            f"{res.papr_db:.2f}",
            "[red]EVET[/red]" if res.is_unknown_threat else "Hayır",
            f"[green]{best.value}[/green]",
        )
    console.print(table)

    fhss = FHSSPredictor(num_channels=8)
    pattern = [1, 5, 2, 7, 1, 5, 2, 7, 1, 5, 2, 7]
    fhss.fit(pattern)
    nxt, prob = fhss.predict_next(5)
    console.print(f"FHSS Atlama Tahmini -> Kanal 5 sonrası beklenen kanal: [bold]{nxt}[/bold] (p={prob:.2f})")


def run_swarm_demo() -> None:
    console.print(Panel("[bold cyan]3. Sürü Zekası & GPS-Denied Navigasyon[/bold cyan]"))
    agents = [
        SwarmAgent("IHA-1", np.array([0.0, 0.0]), battery_pct=92.0),
        SwarmAgent("IHA-2", np.array([120.0, 40.0]), battery_pct=85.0),
        SwarmAgent("IHA-3", np.array([60.0, 140.0]), battery_pct=78.0),
    ]
    tasks = [
        MissionTask("KESIF-A", np.array([20.0, 30.0]), priority=3.0),
        MissionTask("ROLE-B", np.array([110.0, 60.0]), priority=2.5),
        MissionTask("GOZETLEME-C", np.array([75.0, 130.0]), priority=2.0),
    ]
    allocator = DecentralizedConsensusAllocator()
    initial = allocator.allocate(agents, tasks)
    after_loss = allocator.handle_agent_loss(agents, tasks, lost_agent_id="IHA-1")
    console.print(f"Başlangıç Konsensüs Dağılımı : {initial}")
    console.print(f"IHA-1 Kaybı Sonrası Otonom Devir: [yellow]{after_loss}[/yellow]")

    nav = simulate_gps_denied_trajectory(steps=80, seed=42)
    console.print(
        f"GPS-Denied Seyrüsefer -> Salt IMU RMSE: [red]{nav['imu_only_rmse_m']:.2f} m[/red] | "
        f"IMU + V-SLAM EKF RMSE: [green]{nav['fused_vslam_rmse_m']:.2f} m[/green]"
    )


def run_eoir_demo() -> None:
    console.print(Panel("[bold cyan]4. Elektro-Optik (EO/IR) Füzyon, Tespit ve Takip[/bold cyan]"))
    gen = SyntheticBattlefieldGenerator(width=128, height=128, seed=7)
    scene = gen.generate_scene(scene_id="gece_sis_01", num_targets=3, weather="foggy_night")
    fused = fuse_eo_ir(scene.eo_frame, scene.ir_frame)
    detector = SmallObjectDetector(threshold_sigma=4.0)
    dets = detector.detect(fused)

    tracker = KalmanTargetTracker()
    tracks = tracker.step(dets, dt=0.033)
    gimbal = GimbalPIDController(frame_width=128, frame_height=128)
    console.print(
        f"Sahne: [bold]{scene.scene_id}[/bold] ({scene.weather}) | "
        f"Gerçek Hedef: {len(scene.annotations)} | Tespit Edilen: [green]{len(dets)}[/green] | "
        f"Aktif İz: {len(tracks)}"
    )
    if tracks:
        pan, tilt = gimbal.compute_command(tracks[0].x, tracks[0].y)
        console.print(
            f"Hedef #{tracks[0].track_id} ({tracks[0].x:.1f}, {tracks[0].y:.1f}) -> "
            f"Otonom Gimbal Komutu: Pan={pan:.2f}°/s, Tilt={tilt:.2f}°/s"
        )


def run_tactical_demo(query: str = "GPS karıştırmasında sürü seyrüseferi nasıl yapılır?") -> None:
    console.print(Panel("[bold cyan]5. Kapalı Ağ (Air-Gapped) Doktrin RAG & Harp Oyunu[/bold cyan]"))
    rag = AirGappedDoctrineRAG()
    hits = rag.query(query, top_k=2)
    console.print(f"[bold]Sorgu:[/bold] {query}")
    for entry, score in hits:
        console.print(f"  - [{entry.doc_id}] [bold]{entry.title}[/bold] (Skor: {score:.3f})")

    wargame = TacticalWargameEngine()
    scenario = WargameScenario(friendly_uavs=6, enemy_radars=2, gps_jammed=True, visibility="foggy_night")
    coas = wargame.evaluate_coas(scenario)
    best = coas[0]
    console.print(
        f"[green]Önerilen Hareket Tarzı:[/green] {best.name} "
        f"(Başarı: %{best.success_probability * 100:.1f}, Beklenen Kayıp: %{best.expected_attrition * 100:.1f})"
    )


def run_telemetry_demo() -> None:
    console.print(Panel("[bold cyan]6. Taktik Telemetri (CRC-16) & RF Bağlantı Bütçesi[/bold cyan]"))
    frame = TelemetryFrame(
        sys_id=7,
        seq=42,
        lat=39.9208,
        lon=32.8541,
        alt_m=1450.0,
        battery_pct=84.5,
        mode=2,
        timestamp_ms=1796293600000,
    )
    raw = frame.encode()
    decoded = TelemetryFrame.decode(raw)
    clean = compute_tactical_link_budget(
        distance_km=25.0, freq_mhz=2400.0, tx_power_dbm=33.0, tx_gain_dbi=8.0, rx_gain_dbi=10.0
    )
    jammed = compute_tactical_link_budget(
        distance_km=25.0,
        freq_mhz=2400.0,
        tx_power_dbm=33.0,
        tx_gain_dbi=8.0,
        rx_gain_dbi=10.0,
        jammer_power_dbm=43.0,
        jammer_distance_km=12.0,
    )
    console.print(
        f"CRC-16 Telemetri Çerçevesi ({len(raw)} bayt) -> SysID={decoded.sys_id}, "
        f"İrtifa={decoded.alt_m:.1f} m, Batarya=%{decoded.battery_pct:.1f}"
    )
    console.print(
        f"Temiz Kanal SNR: [green]{clean.snr_db:.1f} dB ({clean.status})[/green] | "
        f"Karıştırmalı Kanal SINR: [yellow]{jammed.sinr_db:.1f} dB ({jammed.status})[/yellow]"
    )


def run_marl_demo() -> None:
    console.print(Panel("[bold cyan]7. Çoklu-Ajan Pekiştirmeli Öğrenme (MARL) Sürü Eğitimi[/bold cyan]"))
    env = TacticalGridEnv(grid_size=6, num_agents=2)
    trainer = CooperativeMARLTrainer(env)
    rep = trainer.train(episodes=120, seed=42)
    console.print(
        f"MARL ({rep.episodes} bölüm) -> İlk Ödül: {rep.initial_avg_reward:.2f} → "
        f"Son Ödül: [green]{rep.final_avg_reward:.2f}[/green] | "
        f"Başarı Oranı: [bold]%{rep.success_rate * 100:.1f}[/bold]"
    )


def run_assess_demo() -> None:
    console.print(Panel("[bold cyan]8. SAYZEK Geliştirici Olgunluk Değerlendirmesi[/bold cyan]"))
    sample = CompetencyProfile(
        edge_swap_c=78,
        cpp_rtos=62,
        cognitive_ew=55,
        swarm_vslam=70,
        eo_ir_targeting=80,
        air_gapped_c2=68,
    )
    report = assess_profile(sample)
    console.print(
        f"Genel Skor: [bold cyan]{report.overall_score:.1f}/100[/bold cyan] | "
        f"Seviye: [bold green]Seviye {report.level} — {report.role_title}[/bold green]"
    )
    console.print(f"Öncelikli Gelişim Modülleri: {', '.join(report.recommended_modules)}")


def run_vision_2035_demo() -> None:
    console.print(Panel("[bold cyan]9. Vizyon 2026–2035: Event-Vision, TRN, ISAC & Neuro-Symbolic ROE[/bold cyan]"))
    ev_sim = EventCameraSimulator(width=128, height=128, seed=42)
    events = ev_sim.simulate_moving_target(
        start_pos=(22.0, 38.0),
        velocity_px_s=(900.0, 420.0),
        duration_us=30_000,
        dt_us=200,
    )
    ev_det = EventMotionDetector(width=128, height=128, window_us=6_000, tau_us=2_500.0)
    snaps = ev_det.process_stream(events, step_us=10_000)
    if snaps:
        _, est = snaps[-1]
        console.print(
            f"Olay Tabanlı Kamera (DVS) -> Merkez: ({est.cx:.1f}, {est.cy:.1f}), "
            f"Etkin Gecikme: [green]{est.effective_latency_ms:.3f} ms[/green]"
        )

    dem = generate_synthetic_dem(size=128, seed=42)
    trn = TerrainRelativeNavigator(dem)
    loc = trn.localize(true_x=64.0, true_y=64.0, seed=42)
    console.print(
        f"GPS-Denied TRN -> Konum Hatası: [green]{loc.error_m:.2f} m[/green] "
        f"(NCC Güven: {loc.ncc_confidence:.4f})"
    )

    isac = OFDMISACSimulator()
    isac_res = isac.simulate(target_range_m=145.0, comm_snr_db=20.0, sensing_snr_db=18.0)
    console.print(
        f"ISAC OFDM -> Hız: [cyan]{isac_res.throughput_mbps:.1f} Mbps[/cyan] (BER={isac_res.ber:.4f}) | "
        f"Eşzamanlı Radar Menzili: {isac_res.estimated_range_m:.2f} m (Hata: {isac_res.range_error_m:.2f} m)"
    )

    verifier = NeuroSymbolicROEVerifier()
    verdict = verifier.verify(
        ProposedAction(
            action_id="ACT-2035",
            action_type="KINETIC_ENGAGE",
            target_confidence=0.94,
            ood_score=0.12,
            in_civilian_exclusion_zone=False,
            collateral_risk=0.05,
            human_approved=False,
        )
    )
    console.print(
        f"Neuro-Symbolic ROE -> Durum: [yellow]{verdict.status}[/yellow] "
        f"(Kurallar: {', '.join(verdict.violated_rules) or 'Yok'})"
    )


def run_health_report_demo() -> None:
    console.print(Panel("[bold cyan]10. Otomatik Sistem Sağlık & Mühendislik Raporu[/bold cyan]"))
    rep = generate_system_health_report(seed=42)
    console.print(
        f"SWaP-C: [{'green' if rep.swap_c_passed else 'red'}]{rep.swap_c_wcet_ms:.2f} ms[/] | "
        f"EKF RMSE: [green]{rep.ekf_rmse_m:.2f} m[/green] | "
        f"TRN Hata: [green]{rep.trn_error_m:.2f} m[/green] | "
        f"ISAC: [cyan]{rep.isac_throughput_mbps:.1f} Mbps / {rep.isac_range_error_m:.2f} m[/cyan] | "
        f"ROE HITL: [bold green]{'AKTİF' if rep.roe_hitl_enforced else 'HATA'}[/bold green]"
    )


def run_cyber_demo() -> None:
    console.print(Panel("[bold cyan]11. Taktik Siber-EH & Sıfır-Güven MAVLink/DDS IDS[/bold cyan]"))
    res = simulate_tactical_cyber_attack(seed=42)
    console.print(
        f"Paketler: {res['total_packets']} (Zararlı: {res['malicious_packets']}) | "
        f"Recall: [green]%{res['recall'] * 100:.2f}[/green], Precision: [green]%{res['precision'] * 100:.2f}[/green] | "
        f"Uyarılar: {res['alert_counts']}"
    )


def run_route_demo() -> None:
    console.print(Panel("[bold cyan]12. 3B Tehdit Farkındalıklı Rota Planlama & Radar LOS Maskeleme[/bold cyan]"))
    dem = generate_synthetic_dem(size=64, seed=42)
    radar_xy = (32, 32)
    vis = compute_radar_visibility_map(dem, radar_xy=radar_xy, max_range_cells=32.0)
    threats = [RadarThreatDome(x=32, y=32, radius_cells=22.0, lethal_weight=10.0)]
    planner = ThreatAwareAStarPlanner(dem, cell_size_m=25.0)
    naive = planner.plan((6, 6), (57, 57), threats=threats, radar_visibility=vis, threat_penalty=0.0)
    safe = planner.plan((6, 6), (57, 57), threats=threats, radar_visibility=vis, threat_penalty=12.0)
    console.print(
        f"Naif Rota -> Mesafe: {naive.total_distance_m:.1f} m, Maruziyet: [red]{naive.threat_exposure:.2f}[/red], "
        f"Maskeli: %{naive.terrain_masked_ratio * 100:.1f}"
    )
    console.print(
        f"Düşük Görünürlüklü Rota -> Mesafe: {safe.total_distance_m:.1f} m, Maruziyet: [green]{safe.threat_exposure:.2f}[/green], "
        f"Maskeli: [green]%{safe.terrain_masked_ratio * 100:.1f}[/green]"
    )


def run_phm_demo() -> None:
    console.print(Panel("[bold cyan]13. Uçta Kestirimci Bakım (PHM) & RUL Kestirimi[/bold cyan]"))
    samples = simulate_uav_degradation_profile(cycles=80, seed=42)
    engine = PropulsionPHMEngine()
    early = engine.assess(samples[:20])
    mid = engine.assess(samples[:45])
    late = engine.assess(samples)
    console.print(
        f"Döngü 20: HI={early.health_index:.2f} RUL={early.estimated_rul_cycles:.1f} ([green]{early.maintenance_action}[/green]) | "
        f"Döngü 45: HI={mid.health_index:.2f} RUL={mid.estimated_rul_cycles:.1f} ([yellow]{mid.maintenance_action}[/yellow]) | "
        f"Döngü 80: HI={late.health_index:.2f} RUL={late.estimated_rul_cycles:.1f} ([red]{late.maintenance_action}[/red])"
    )


def run_fedavg_demo() -> None:
    console.print(Panel("[bold cyan]14. DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme[/bold cyan]"))
    res = simulate_tactical_federated_learning(num_nodes=7, byzantine_nodes=1, rounds=10, dim=64, seed=42)
    console.print(
        f"FedAvg Hata: [red]{res['fedavg_final_error']:.4f}[/red] vs. "
        f"Trimmed-Mean Hata: [green]{res['trimmed_mean_final_error']:.4f}[/green] "
        f"([bold]{res['error_reduction_ratio']:.1f}x[/bold] iyileşme) | "
        f"INT8 Bant Tasarrufu: [cyan]%{res['bandwidth_savings_pct']:.2f}[/cyan]"
    )


def run_roadmap_view() -> None:
    table = Table(title="SAYZEK-ATP-PUSULA Geliştirici Olgunluk Modeli")
    table.add_column("Seviye", style="bold cyan")
    table.add_column("Rol")
    table.add_column("Temel Yetkinlikler")
    table.add_row("Seviye 1", "Araştırmacı", "Python, PyTorch/TF, veri seti eğitimi, doğruluk optimizasyonu")
    table.add_row("Seviye 2", "Gömülü YZ Mühendisi", "ONNX/TensorRT, INT8/FP16 niceleme, C++17, Jetson/NPU bellek & WCET")
    table.add_row("Seviye 3", "Sistem Entegratörü", "ROS 2, MAVLink/PX4, EO/IR + Gimbal + Uçuş Kontrolcü kapalı döngü")
    table.add_row("Seviye 4", "Sistem Mimarı", "Merkeziyetsiz sürü, bilişsel EH, hata toleranslı otonom sistem mimarisi")
    console.print(table)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pusula",
        description="SAYZEK-ATP-PUSULA: Savunma Sanayii Yapay Zekâ Doktrini & Referans Simülatör CLI",
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("demo", help="Tüm odak alanları demolarını uçtan uca çalıştırır")
    sub.add_parser("swap-c", help="Edge-AI SWaP-C ve INT8 niceleme analizini çalıştırır")
    sub.add_parser("ew", help="Bilişsel Elektronik Harp spektrum ve RL demosunu çalıştırır")
    sub.add_parser("swarm", help="Sürü konsensüs ve GPS-Denied EKF demosunu çalıştırır")
    sub.add_parser("eoir", help="EO/IR füzyon, küçük hedef tespiti ve gimbal PID demosunu çalıştırır")
    tactical_p = sub.add_parser("tactical", help="Kapalı ağ doktrin RAG ve harp oyunu COA demosunu çalıştırır")
    tactical_p.add_argument("--query", default="GPS karıştırmasında sürü seyrüseferi nasıl yapılır?")
    sub.add_parser("telemetry", help="CRC-16 taktik telemetri ve RF bağlantı bütçesi demosunu çalıştırır")
    sub.add_parser("marl", help="Çoklu-ajan işbirlikçi MARL sürü eğitim demosunu çalıştırır")
    sub.add_parser("assess", help="Örnek profil için SAYZEK olgunluk değerlendirmesini çalıştırır")
    sub.add_parser("vision2035", help="Event-Vision, TRN, ISAC ve Neuro-Symbolic ROE demosunu çalıştırır")
    sub.add_parser("health", help="Tüm alt sistemlerin mühendislik sağlık raporunu üretir")
    sub.add_parser("cyber", help="Taktik Siber-EH MAVLink/DDS IDS demosunu çalıştırır")
    sub.add_parser("route", help="3B tehdit farkındalıklı A* ve radar LOS maskeleme demosunu çalıştırır")
    sub.add_parser("phm", help="Uçta kestirimci bakım (PHM) ve RUL kestirim demosunu çalıştırır")
    sub.add_parser("fedavg", help="Byzantine dayanıklı INT8 federe öğrenme demosunu çalıştırır")
    dash_p = sub.add_parser("dashboard", help="Kapalı ağ (Air-Gapped) HTML5 taktik komuta paneli üretir")
    dash_p.add_argument("--output", default="dashboard/tactical_dashboard.html")
    sub.add_parser("roadmap", help="Geliştirici Olgunluk Modeli (Seviye 1-4) tablosunu gösterir")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "swap-c":
        run_swap_c_demo()
    elif args.command == "ew":
        run_ew_demo()
    elif args.command == "swarm":
        run_swarm_demo()
    elif args.command == "eoir":
        run_eoir_demo()
    elif args.command == "tactical":
        run_tactical_demo(args.query)
    elif args.command == "telemetry":
        run_telemetry_demo()
    elif args.command == "marl":
        run_marl_demo()
    elif args.command == "assess":
        run_assess_demo()
    elif args.command == "vision2035":
        run_vision_2035_demo()
    elif args.command == "health":
        run_health_report_demo()
    elif args.command == "cyber":
        run_cyber_demo()
    elif args.command == "route":
        run_route_demo()
    elif args.command == "phm":
        run_phm_demo()
    elif args.command == "fedavg":
        run_fedavg_demo()
    elif args.command == "dashboard":
        out = export_tactical_dashboard(args.output)
        console.print(f"[green]Air-Gapped HTML5 Taktik Komuta Paneli oluşturuldu:[/green] {out}")
    elif args.command == "roadmap":
        run_roadmap_view()
    else:
        run_swap_c_demo()
        run_ew_demo()
        run_swarm_demo()
        run_eoir_demo()
        run_tactical_demo()
        run_telemetry_demo()
        run_marl_demo()
        run_assess_demo()
        run_vision_2035_demo()
        run_health_report_demo()
        run_cyber_demo()
        run_route_demo()
        run_phm_demo()
        run_fedavg_demo()
        run_roadmap_view()
    return 0
