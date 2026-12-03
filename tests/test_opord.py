import pytest

from pusula.opord import (
    MultiFrameTrackingMetrics,
    OPORDGenerator,
    TacticalOPORD,
    evaluate_eoir_tracking_sequence,
)
from pusula.tactical_dss import TacticalWargameEngine, WargameScenario


def test_eoir_multiframe_tracking_metrics_bounds() -> None:
    metrics = evaluate_eoir_tracking_sequence(num_frames=15, seed=42, weather="foggy_night")
    assert isinstance(metrics, MultiFrameTrackingMetrics)
    assert metrics.num_frames == 15
    assert 0.7 < metrics.detection_recall <= 1.0
    assert 0.0 <= metrics.mean_centroid_error_px < 4.5
    assert 0.7 <= metrics.track_continuity_ratio <= 1.0
    assert metrics.dominant_track_id >= 1
    assert metrics.final_gimbal_lock_error_px < metrics.initial_gimbal_lock_error_px
    assert metrics.final_gimbal_lock_error_px < 10.0


def test_eoir_multiframe_tracking_determinism_and_validation() -> None:
    m1 = evaluate_eoir_tracking_sequence(num_frames=12, seed=99)
    m2 = evaluate_eoir_tracking_sequence(num_frames=12, seed=99)
    assert m1 == m2

    with pytest.raises(ValueError):
        evaluate_eoir_tracking_sequence(num_frames=0)
    with pytest.raises(ValueError):
        evaluate_eoir_tracking_sequence(num_frames=5, frame_size=16)


def test_opord_five_paragraph_structure_and_citations() -> None:
    scenario = WargameScenario(
        friendly_uavs=6,
        enemy_radars=2,
        gps_jammed=True,
        visibility="foggy_night",
    )
    tracking = evaluate_eoir_tracking_sequence(num_frames=15, seed=42)
    generator = OPORDGenerator()
    opord = generator.generate(
        scenario=scenario,
        operation_name="HAREKÂT TEST-01",
        opord_id="OPORD-TEST-01",
        tracking_metrics=tracking,
    )

    assert isinstance(opord, TacticalOPORD)
    assert opord.air_gapped is True
    assert opord.opord_id == "OPORD-TEST-01"
    assert opord.operation_name == "HAREKÂT TEST-01"

    # 5 standart Türkçe OPORD paragrafı kontrolü
    paragraphs = opord.paragraphs()
    expected_keys = [
        "1. Durum",
        "2. Vazife",
        "3. İcra",
        "4. İdari ve Lojistik",
        "5. Komuta ve Muhabere",
    ]
    assert list(paragraphs.keys()) == expected_keys
    for heading, body in paragraphs.items():
        assert isinstance(body, str) and len(body.strip()) > 40, f"{heading} boş veya çok kısa"

    # Harp oyunu COA uyumluluğu
    expected_top_coa = TacticalWargameEngine().evaluate_coas(scenario)[0]
    assert opord.selected_coa == expected_top_coa
    assert expected_top_coa.name in opord.vazife

    # Kapalı ağ doktrin RAG atıfları
    assert len(opord.citations) >= 3
    cited_ids = {c.doc_id for c in opord.citations}
    assert "DOC-ROE-05" in cited_ids
    assert all(c.doc_id.startswith("DOC-") and c.relevance_score > 0.0 for c in opord.citations)

    # Human-in-the-Loop ROE doğrulama bayrakları
    assert opord.human_in_the_loop_required() is True
    assert len(opord.roe_flags) >= 2
    assert all(gate.requires_human_approval for gate in opord.roe_flags)
    assert any(gate.doctrine_ref == "DOC-ROE-05" for gate in opord.roe_flags)

    # Takip metriklerinin icra paragrafına ve düz metin çıktısına yansıması
    assert opord.tracking_summary == tracking
    assert "tespit duyarlılığı" in opord.icra.lower()

    text = opord.to_text()
    for heading in expected_keys:
        assert heading.upper() in text
    assert "DOC-ROE-05" in text
    assert "ROE-HITL-01" in text


def test_opord_adapts_to_clear_non_jammed_scenario() -> None:
    scenario = WargameScenario(
        friendly_uavs=4,
        enemy_radars=1,
        gps_jammed=False,
        visibility="clear",
    )
    opord = OPORDGenerator().generate(scenario=scenario)
    assert "GPS sinyali erişilebilir" in opord.durum
    assert "Açık görüş" in opord.durum
    assert opord.tracking_summary is None
    assert opord.human_in_the_loop_required() is True
