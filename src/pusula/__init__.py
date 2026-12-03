"""SAYZEK-ATP-PUSULA: Savunma Sanayii Yapay Zekâ Doktrini ve Referans Algoritma Kütüphanesi."""

__version__ = "1.0.0"

from pusula.edge_ai import (
    HARDWARE_PRESETS,
    HardwareProfile,
    ModelSpec,
    SWaPCEvaluator,
    SWaPCReport,
    magnitude_prune,
    quantize_tensor_fp16,
    quantize_tensor_int8,
    simulate_rtos_jitter,
)
from pusula.cognitive_ew import (
    BlindSpectrumAnalyzer,
    CognitiveJammerAgent,
    CountermeasureTactic,
    FHSSPredictor,
    SignalModulation,
    SyntheticRFGenerator,
    simulate_ew_engagement_reward,
)
from pusula.swarm_autonomy import (
    DecentralizedConsensusAllocator,
    GPSDeniedEKF,
    MissionTask,
    SwarmAgent,
    simulate_gps_denied_trajectory,
)
from pusula.eo_ir_targeting import (
    Detection,
    GimbalPIDController,
    KalmanTargetTracker,
    SmallObjectDetector,
    TrackState,
    fuse_eo_ir,
)
from pusula.tactical_dss import (
    AirGappedDoctrineRAG,
    CourseOfAction,
    DoctrineEntry,
    SyntheticBattlefieldGenerator,
    SyntheticScene,
    TacticalWargameEngine,
    WargameScenario,
)

__all__ = [
    "__version__",
    "HARDWARE_PRESETS",
    "HardwareProfile",
    "ModelSpec",
    "SWaPCEvaluator",
    "SWaPCReport",
    "quantize_tensor_int8",
    "quantize_tensor_fp16",
    "magnitude_prune",
    "simulate_rtos_jitter",
    "SignalModulation",
    "CountermeasureTactic",
    "SyntheticRFGenerator",
    "BlindSpectrumAnalyzer",
    "CognitiveJammerAgent",
    "FHSSPredictor",
    "simulate_ew_engagement_reward",
    "SwarmAgent",
    "MissionTask",
    "DecentralizedConsensusAllocator",
    "GPSDeniedEKF",
    "simulate_gps_denied_trajectory",
    "Detection",
    "TrackState",
    "fuse_eo_ir",
    "SmallObjectDetector",
    "KalmanTargetTracker",
    "GimbalPIDController",
    "SyntheticBattlefieldGenerator",
    "SyntheticScene",
    "DoctrineEntry",
    "AirGappedDoctrineRAG",
    "WargameScenario",
    "CourseOfAction",
    "TacticalWargameEngine",
]
