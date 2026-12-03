"""6. Çok Kareli EO/IR Takip Değerlendirmesi ve Kapalı Ağ (Air-Gapped) Taktik OPORD Üretici.

Çoklu kare EO/IR sensör füzyonu, küçük hedef tespiti, Kalman tabanlı takip ve
gimbal PID kilitleme performansını ölçen değerlendirme hattı ile harp oyunu (COA)
ve kapalı ağ doktrin RAG atıflarını birleştirerek 5 paragraflı Türkçe Harekât Emri
(OPORD) üreten karar destek bileşenlerini içerir.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np

from pusula.eo_ir_targeting import (
    GimbalPIDController,
    KalmanTargetTracker,
    SmallObjectDetector,
    fuse_eo_ir,
)
from pusula.tactical_dss import (
    AirGappedDoctrineRAG,
    CourseOfAction,
    TacticalWargameEngine,
    WargameScenario,
)


@dataclass(frozen=True)
class MultiFrameTrackingMetrics:
    """Çok kareli EO/IR hedef tespit, takip ve gimbal kilitleme metrikleri."""

    num_frames: int
    detected_frames: int
    detection_recall: float
    mean_centroid_error_px: float
    track_continuity_ratio: float
    initial_gimbal_lock_error_px: float
    final_gimbal_lock_error_px: float
    dominant_track_id: int
    last_gimbal_command_deg_s: Tuple[float, float]


def evaluate_eoir_tracking_sequence(
    num_frames: int = 15,
    seed: int = 42,
    weather: str = "foggy_night",
    frame_size: int = 128,
) -> MultiFrameTrackingMetrics:
    """Hareketli bir termal/EO hedefi çoklu kare boyunca simüle edip EO/IR hattını değerlendirir.

    Her karede sentetik EO ve IR görüntüleri üretilir, `fuse_eo_ir` ile birleştirilir,
    `SmallObjectDetector` ile tespit edilir, `KalmanTargetTracker` ile takip edilir ve
    `GimbalPIDController` ile kamera optik merkezi hedefe kilitlenir.

    Args:
        num_frames: Simüle edilecek kare sayısı (en az 1).
        seed: Tekrarlanabilirlik için rastgele sayı üreteci tohumu.
        weather: Atmosfer/görüş koşulu (`"foggy_night"` veya `"clear"`).
        frame_size: Kare genişlik ve yüksekliği (piksel).

    Returns:
        Tespit duyarlılığı, merkez hatası, iz sürekliliği ve gimbal kilitleme hatasını
        içeren `MultiFrameTrackingMetrics` nesnesi.
    """
    if num_frames < 1:
        raise ValueError("num_frames en az 1 olmalıdır.")
    if frame_size < 32:
        raise ValueError("frame_size en az 32 piksel olmalıdır.")

    rng = np.random.default_rng(seed)
    detector = SmallObjectDetector(threshold_sigma=3.8, nms_radius=5)
    tracker = KalmanTargetTracker(max_distance_px=18.0, max_missed=4)
    gimbal = GimbalPIDController(
        frame_width=frame_size,
        frame_height=frame_size,
        kp=0.45,
        ki=0.05,
        kd=0.12,
        max_rate_deg_s=45.0,
    )

    cx = frame_size / 2.0
    cy = frame_size / 2.0
    dt = 0.2
    px_per_deg = 1.8
    match_radius_px = 6.0

    # Kamera optik merkezi (dünya koordinatları) ve hareketli hedef başlangıç durumu
    cam_x = cx
    cam_y = cy
    target_world_x = cx + 22.0
    target_world_y = cy - 16.0
    target_vx = 1.4
    target_vy = 0.9

    yy, xx = np.mgrid[0:frame_size, 0:frame_size]
    sigma = 1.8

    detected_frames = 0
    centroid_errors: List[float] = []
    associated_track_ids: List[int] = []
    initial_lock_error = float(np.hypot(target_world_x - cam_x, target_world_y - cam_y))
    final_lock_error = initial_lock_error
    last_cmd: Tuple[float, float] = (0.0, 0.0)

    for frame_idx in range(num_frames):
        # Hedefi hafif manevralı yörünge boyunca ilerlet
        if frame_idx > 0:
            target_world_x += target_vx + 0.15 * np.sin(frame_idx * 0.4)
            target_world_y += target_vy + 0.10 * np.cos(frame_idx * 0.35)

        # Hedefin kamera görüntüsündeki piksel koordinatı
        true_px = float(np.clip(cx + (target_world_x - cam_x), 10.0, frame_size - 10.0))
        true_py = float(np.clip(cy + (target_world_y - cam_y), 10.0, frame_size - 10.0))

        # Sentetik EO ve IR kareleri (sisli gecede EO zayıf, IR termal imza güçlü)
        eo_mean = 0.22 if weather == "foggy_night" else 0.45
        eo_contrast = 0.18 if weather == "foggy_night" else 0.45
        thermal_sig = 0.78

        eo_frame = rng.normal(eo_mean, 0.045, (frame_size, frame_size))
        ir_frame = rng.normal(0.18, 0.032, (frame_size, frame_size))

        blob = np.exp(-((xx - true_px) ** 2 + (yy - true_py) ** 2) / (2.0 * sigma**2))
        eo_frame = np.clip(eo_frame + eo_contrast * blob, 0.0, 1.0).astype(np.float32)
        ir_frame = np.clip(ir_frame + thermal_sig * blob, 0.0, 1.0).astype(np.float32)

        # 1. EO/IR Füzyon
        fused = fuse_eo_ir(eo_frame, ir_frame)

        # 2. Küçük Hedef Tespiti
        detections = detector.detect(fused)
        if detections:
            best_det = min(detections, key=lambda d: np.hypot(d.x - true_px, d.y - true_py))
            det_err = float(np.hypot(best_det.x - true_px, best_det.y - true_py))
            if det_err <= match_radius_px:
                detected_frames += 1

        # 3. Kalman + Hungarian Takip
        tracks = tracker.step(detections, dt=dt)
        active_track = None
        if tracks:
            active_track = min(tracks, key=lambda t: np.hypot(t.x - true_px, t.y - true_py))
            tr_err = float(np.hypot(active_track.x - true_px, active_track.y - true_py))
            centroid_errors.append(tr_err)
            if tr_err <= match_radius_px * 1.5:
                associated_track_ids.append(active_track.track_id)

        # 4. Gimbal PID Yönlendirme ve Kapalı Döngü Kamera Hareketi
        if active_track is not None:
            pan_rate, tilt_rate = gimbal.compute_command(active_track.x, active_track.y, dt=dt)
            last_cmd = (round(pan_rate, 3), round(tilt_rate, 3))
            cam_x += pan_rate * px_per_deg * dt
            cam_y += tilt_rate * px_per_deg * dt

        final_lock_error = float(np.hypot(target_world_x - cam_x, target_world_y - cam_y))

    detection_recall = detected_frames / num_frames
    mean_centroid_error = float(np.mean(centroid_errors)) if centroid_errors else float(frame_size)

    if associated_track_ids:
        dominant_track_id, dominant_count = Counter(associated_track_ids).most_common(1)[0]
        track_continuity = dominant_count / num_frames
    else:
        dominant_track_id = -1
        track_continuity = 0.0

    return MultiFrameTrackingMetrics(
        num_frames=num_frames,
        detected_frames=detected_frames,
        detection_recall=round(detection_recall, 4),
        mean_centroid_error_px=round(mean_centroid_error, 3),
        track_continuity_ratio=round(track_continuity, 4),
        initial_gimbal_lock_error_px=round(initial_lock_error, 3),
        final_gimbal_lock_error_px=round(final_lock_error, 3),
        dominant_track_id=dominant_track_id,
        last_gimbal_command_deg_s=last_cmd,
    )


@dataclass(frozen=True)
class ROEGate:
    """Angajman Kuralları (ROE) için İnsan-Döngüde (Human-in-the-Loop) doğrulama bayrağı."""

    gate_id: str
    action_scope: str
    requires_human_approval: bool = True
    verification_status: str = "KOMUTAN_ONAYI_BEKLENIYOR"
    doctrine_ref: str = "DOC-ROE-05"


@dataclass(frozen=True)
class DoctrineCitation:
    """Kapalı ağ doktrin RAG motorundan alınan kaynak atfı."""

    doc_id: str
    title: str
    domain: str
    relevance_score: float


@dataclass(frozen=True)
class TacticalOPORD:
    """5 paragraflı kapalı ağ (air-gapped) Türkçe Taktik Harekât Emri (OPORD)."""

    opord_id: str
    operation_name: str
    classification: str
    air_gapped: bool
    scenario: WargameScenario
    selected_coa: CourseOfAction
    alternative_coas: List[CourseOfAction]
    durum: str
    vazife: str
    icra: str
    idari_lojistik: str
    komuta_muhabere: str
    citations: List[DoctrineCitation]
    roe_flags: List[ROEGate]
    tracking_summary: Optional[MultiFrameTrackingMetrics] = None

    def paragraphs(self) -> Dict[str, str]:
        """5 standart OPORD paragrafını sıralı sözlük olarak döndürür."""
        return {
            "1. Durum": self.durum,
            "2. Vazife": self.vazife,
            "3. İcra": self.icra,
            "4. İdari ve Lojistik": self.idari_lojistik,
            "5. Komuta ve Muhabere": self.komuta_muhabere,
        }

    def human_in_the_loop_required(self) -> bool:
        """Herhangi bir ROE kapısının insan onayı gerektirip gerektirmediğini döndürür."""
        return any(flag.requires_human_approval for flag in self.roe_flags)

    def to_text(self) -> str:
        """Harekât emrini okunabilir düz metin formatında oluşturur."""
        lines = [
            f"=== {self.opord_id} | {self.operation_name} ===",
            f"Gizlilik / Ağ Modu: {self.classification}",
            f"Seçilen Hareket Tarzı: {self.selected_coa.name}",
            "",
        ]
        for heading, body in self.paragraphs().items():
            lines.append(f"{heading.upper()}")
            lines.append(body)
            lines.append("")

        lines.append("DOKTRİN ATIFLARI (AIR-GAPPED RAG):")
        for cit in self.citations:
            lines.append(f"  - [{cit.doc_id}] {cit.title} ({cit.domain}, skor={cit.relevance_score:.3f})")

        lines.append("")
        lines.append("ANGAJMAN KURALLARI (ROE) & HUMAN-IN-THE-LOOP DOĞRULAMA:")
        for gate in self.roe_flags:
            approval = "ZORUNLU" if gate.requires_human_approval else "OTOMATİK"
            lines.append(
                f"  - [{gate.gate_id}] {gate.action_scope} | İnsan Onayı: {approval} | "
                f"Durum: {gate.verification_status} ({gate.doctrine_ref})"
            )
        return "\n".join(lines)


class OPORDGenerator:
    """Harp oyunu ve kapalı ağ doktrin RAG sonuçlarını 5 paragraflı Türkçe OPORD'a dönüştürür."""

    def __init__(
        self,
        wargame_engine: Optional[TacticalWargameEngine] = None,
        doctrine_rag: Optional[AirGappedDoctrineRAG] = None,
    ) -> None:
        self.wargame_engine = wargame_engine or TacticalWargameEngine()
        self.doctrine_rag = doctrine_rag or AirGappedDoctrineRAG()

    def _build_doctrine_query(self, scenario: WargameScenario) -> str:
        terms = ["kapalı ağ", "angajman kuralları", "ROE", "insan onay"]
        if scenario.gps_jammed:
            terms.append("GPS karıştırmasında V-SLAM sürü seyrüseferi")
        if scenario.visibility == "foggy_night":
            terms.append("gece sis EO/IR füzyon küçük hedef gimbal")
        if scenario.enemy_radars > 0:
            terms.append("bilişsel elektronik harp RF karıştırma")
        terms.append("SWaP-C kenar yapay zeka deterministik")
        return " ".join(terms)

    def generate(
        self,
        scenario: WargameScenario,
        operation_name: str = "HAREKÂT PUSULA-01",
        opord_id: str = "OPORD-2026-001",
        tracking_metrics: Optional[MultiFrameTrackingMetrics] = None,
        top_k_citations: int = 3,
    ) -> TacticalOPORD:
        """Verilen harp oyunu senaryosu için 5 paragraflı kapalı ağ Türkçe OPORD üretir."""
        coas = self.wargame_engine.evaluate_coas(scenario)
        selected_coa = coas[0]
        alternative_coas = coas[1:]

        query = self._build_doctrine_query(scenario)
        raw_hits = self.doctrine_rag.query(query, top_k=max(top_k_citations, 3))

        citations: List[DoctrineCitation] = [
            DoctrineCitation(
                doc_id=entry.doc_id,
                title=entry.title,
                domain=entry.domain,
                relevance_score=score,
            )
            for entry, score in raw_hits
        ]

        # ROE doktrininin (DOC-ROE-05) her harekât emrinde referans verilmesini garanti et
        if not any(c.doc_id == "DOC-ROE-05" for c in citations):
            roe_hits = self.doctrine_rag.query("angajman kuralları ROE insan onay", top_k=1)
            if roe_hits:
                entry, score = roe_hits[0]
                citations.append(
                    DoctrineCitation(
                        doc_id=entry.doc_id,
                        title=entry.title,
                        domain=entry.domain,
                        relevance_score=score,
                    )
                )

        citation_tags = ", ".join(f"[{c.doc_id}]" for c in citations)
        gps_text = "Yoğun GPS karıştırması (GPS-Denied) mevcut" if scenario.gps_jammed else "GPS sinyali erişilebilir"
        vis_text = (
            "Sisli gece (düşük EO görünürlüğü, yüksek termal kontrast)"
            if scenario.visibility == "foggy_night"
            else "Açık görüş koşulları"
        )

        tracking_clause = ""
        if tracking_metrics is not None:
            tracking_clause = (
                f" Çok kareli EO/IR doğrulama sonuçları: tespit duyarlılığı "
                f"%{tracking_metrics.detection_recall * 100:.1f}, ortalama merkez hatası "
                f"{tracking_metrics.mean_centroid_error_px:.2f} px, iz sürekliliği "
                f"%{tracking_metrics.track_continuity_ratio * 100:.1f} ve nihai gimbal kilitleme hatası "
                f"{tracking_metrics.final_gimbal_lock_error_px:.2f} px."
            )

        durum = (
            f"Düşman Durumu: Harekat bölgesinde {scenario.enemy_radars} adet aktif düşman radar/hava savunma "
            f"emisyon kaynağı tespit edilmiştir. "
            f"Dost Birlikler: {scenario.friendly_uavs} adet otonom İHA unsuru görev hazırlığındadır. "
            f"Çevre ve EH Koşulları: {gps_text}; {vis_text}. "
            f"Referans doktrinler: {citation_tags}."
        )

        vazife = (
            f"Görev kuvveti, {operation_name} kapsamında {selected_coa.name} hareket tarzını uygulayarak "
            f"düşman radar tehdidini baskılayacak, EO/IR sensör füzyonu ile kritik hedefleri teşhis/takip "
            f"edecek ve komutanın İnsan-Döngüde (Human-in-the-Loop) onayıyla harekât hedeflerine ulaşacaktır "
            f"(Öngörülen Başarı: %{selected_coa.success_probability * 100:.1f}, "
            f"Beklenen Kayıp: %{selected_coa.expected_attrition * 100:.1f})."
        )

        icra = (
            f"Harekât Konsepti: {selected_coa.rationale} "
            f"Safha-1 (Sızma ve Seyrüsefer): "
            f"{'GPS-Denied ortamda IMU + V-SLAM EKF füzyonu ve merkeziyetsiz sürü konsensüsü ile ilerlenecektir [DOC-SWARM-03].' if scenario.gps_jammed else 'Standart GNSS/INS füzyonu ve sürü formasyonu korunacaktır [DOC-SWARM-03].'} "
            f"Safha-2 (EO/IR Tespit ve Takip): Gündüz/Termal füzyon, küçük hedef tespiti, Kalman takibi ve "
            f"otonom gimbal PID kilitlemesi devrede tutulacaktır [DOC-EOIR-04].{tracking_clause} "
            f"Safha-3 (Bilişsel EH ve Angajman): Bilinmeyen RF emisyonlarına karşı kör spektrum analizi "
            f"uygulanacak [DOC-EW-02]; tüm kinetik veya aktif karıştırma kararları komutan onay kapısından "
            f"geçirilecektir [DOC-ROE-05]."
        )

        idari_lojistik = (
            f"SWaP-C ve Kenar Bilişim: Tüm {scenario.friendly_uavs} İHA platformunda yapay zekâ modelleri "
            f"bulut bağımlılığı olmaksızın INT8/FP16 niceleme ve deterministik WCET sınırları dahilinde "
            f"çalıştırılacaktır [DOC-SWAPC-01]. Batarya rezervi %25'in altına düşen unsurlar konsensüs "
            f"protokolü ile görevlerini komşu unsurlara devrederek üsse dönecektir. "
            f"Öngörülen kayıp eşiği (%{selected_coa.expected_attrition * 100:.1f}) aşılırsa "
            f"yedek hareket tarzına ({alternative_coas[0].name if alternative_coas else 'Pasif Gözetleme'}) "
            f"geçiş değerlendirilecektir."
        )

        komuta_muhabere = (
            "Komuta-Kontrol Mimarisi: Karar destek sistemi tamamen kapalı ağ (air-gapped) modunda çalışır "
            "ve dış internet bağlantısı kullanmaz [DOC-ROE-05]. "
            "Muhabere: Düşük algılanabilirlikli (LPI/LPD) frekans atlamalı taktik veri bağı kullanılacak, "
            "haberleşme kesintisinde sürü yerel konsensüs ile güvenli gözetleme moduna geçecektir. "
            "ROE Yetkilendirme Zinciri: Hedef kilitleme doğrulaması, aktif EH karıştırma ve kinetik "
            "angajman yetkisi yalnızca yetkili komutanın İnsan-Döngüde (HITL) onayı ile aktif olur."
        )

        roe_flags = [
            ROEGate(
                gate_id="ROE-HITL-01",
                action_scope="Kinetik Angajman / Hedef İmha Onayı",
                requires_human_approval=True,
                verification_status="KOMUTAN_ONAYI_BEKLENIYOR",
                doctrine_ref="DOC-ROE-05",
            ),
            ROEGate(
                gate_id="ROE-HITL-02",
                action_scope="Aktif Bilişsel EH Karıştırma Yetkilendirmesi",
                requires_human_approval=True,
                verification_status="KOMUTAN_ONAYI_BEKLENIYOR",
                doctrine_ref="DOC-ROE-05",
            ),
            ROEGate(
                gate_id="ROE-HITL-03",
                action_scope="EO/IR Hedef Teşhis ve Gimbal Kilitleme Doğrulaması",
                requires_human_approval=True,
                verification_status="INSAN_DOGRULAMASI_GEREKLI",
                doctrine_ref="DOC-EOIR-04",
            ),
        ]

        return TacticalOPORD(
            opord_id=opord_id,
            operation_name=operation_name,
            classification="HİZMETE ÖZEL / KAPALI AĞ (AIR-GAPPED)",
            air_gapped=True,
            scenario=scenario,
            selected_coa=selected_coa,
            alternative_coas=alternative_coas,
            durum=durum,
            vazife=vazife,
            icra=icra,
            idari_lojistik=idari_lojistik,
            komuta_muhabere=komuta_muhabere,
            citations=citations,
            roe_flags=roe_flags,
            tracking_summary=tracking_metrics,
        )
