import numpy as np

from pusula.eo_ir_targeting import (
    Detection,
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


def test_eoir_fusion_detection_tracking_and_gimbal() -> None:
    gen = SyntheticBattlefieldGenerator(width=128, height=128, seed=7)
    scene = gen.generate_scene(scene_id="test_night", num_targets=3, weather="foggy_night")
    coco = scene.to_coco_dict()
    assert coco["scene_id"] == "test_night"
    assert len(coco["annotations"]) == 3

    fused = fuse_eo_ir(scene.eo_frame, scene.ir_frame)
    assert fused.shape == (128, 128)
    assert float(np.min(fused)) >= 0.0 and float(np.max(fused)) <= 1.0

    detector = SmallObjectDetector(threshold_sigma=3.8)
    dets = detector.detect(fused)
    assert len(dets) >= 2

    tracker = KalmanTargetTracker()
    t1 = tracker.step([Detection(40.0, 50.0, 6.0)], dt=1.0)
    t2 = tracker.step([Detection(44.0, 52.0, 6.2)], dt=1.0)
    assert len(t1) == 1 and len(t2) == 1
    assert t2[0].track_id == t1[0].track_id
    assert t2[0].hits == 2

    gimbal = GimbalPIDController(frame_width=128, frame_height=128)
    pan, tilt = gimbal.compute_command(target_x=100.0, target_y=30.0)
    assert pan > 0.0  # hedef sağda -> pozitif pan
    assert tilt < 0.0  # hedef yukarıda -> negatif tilt


def test_air_gapped_doctrine_rag_and_wargame() -> None:
    rag = AirGappedDoctrineRAG()
    hits = rag.query("GPS karıştırmasında V-SLAM sürü seyrüseferi", top_k=2)
    assert len(hits) == 2
    assert hits[0][0].doc_id == "DOC-SWARM-03"

    engine = TacticalWargameEngine()
    coas = engine.evaluate_coas(
        WargameScenario(friendly_uavs=6, enemy_radars=2, gps_jammed=True, visibility="foggy_night")
    )
    assert len(coas) == 3
    assert "COA-1" in coas[0].name
