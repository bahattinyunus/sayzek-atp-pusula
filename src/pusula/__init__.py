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
from pusula.benchmarks import (
    ParetoPoint,
    QuantizationSweepEntry,
    compute_swap_c_pareto_frontier,
    export_benchmark_json,
    quantization_sensitivity_sweep,
)
from pusula.mission_sim import (
    EWEvent,
    JammingZone,
    MissionSummary,
    SwarmMissionSimulator,
)
from pusula.opord import (
    DoctrineCitation,
    MultiFrameTrackingMetrics,
    OPORDGenerator,
    ROEGate,
    TacticalOPORD,
    evaluate_eoir_tracking_sequence,
)
from pusula.telemetry import (
    LinkBudgetResult,
    TelemetryFrame,
    compute_tactical_link_budget,
    crc16_ccitt,
)
from pusula.marl_swarm import (
    CooperativeMARLTrainer,
    MARLTrainingReport,
    TacticalGridEnv,
)
from pusula.ew_waterfall import (
    EPPerformanceReport,
    FrequencyAgilityEP,
    WaterfallResult,
    compute_rf_waterfall,
)
from pusula.dataset_pipeline import (
    DatasetStats,
    SyntheticDatasetBuilder,
)
from pusula.vision_metrics import (
    DetectionEvalReport,
    compute_iou_xywh,
    evaluate_detections,
)
from pusula.maturity_assessment import (
    CompetencyProfile,
    MaturityAssessor,
    MaturityReport,
    assess_profile,
)
from pusula.event_vision import (
    Event,
    EventCameraSimulator,
    EventMotionDetector,
    EventMotionEstimate,
)
from pusula.terrain_nav import (
    TRNLocalizationResult,
    TerrainRelativeNavigator,
    generate_synthetic_dem,
    simulate_trn_mission,
)
from pusula.isac_sim import (
    ISACConfig,
    ISACResult,
    OFDMISACSimulator,
)
from pusula.roe_verifier import (
    AssuranceVerdict,
    NeuroSymbolicROEVerifier,
    ProposedAction,
    ROEPolicy,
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
    "ParetoPoint",
    "QuantizationSweepEntry",
    "compute_swap_c_pareto_frontier",
    "quantization_sensitivity_sweep",
    "export_benchmark_json",
    "JammingZone",
    "EWEvent",
    "MissionSummary",
    "SwarmMissionSimulator",
    "MultiFrameTrackingMetrics",
    "evaluate_eoir_tracking_sequence",
    "ROEGate",
    "DoctrineCitation",
    "TacticalOPORD",
    "OPORDGenerator",
    "crc16_ccitt",
    "TelemetryFrame",
    "LinkBudgetResult",
    "compute_tactical_link_budget",
    "TacticalGridEnv",
    "CooperativeMARLTrainer",
    "MARLTrainingReport",
    "WaterfallResult",
    "compute_rf_waterfall",
    "FrequencyAgilityEP",
    "EPPerformanceReport",
    "DatasetStats",
    "SyntheticDatasetBuilder",
    "compute_iou_xywh",
    "DetectionEvalReport",
    "evaluate_detections",
    "CompetencyProfile",
    "MaturityReport",
    "MaturityAssessor",
    "assess_profile",
    "Event",
    "EventMotionEstimate",
    "EventCameraSimulator",
    "EventMotionDetector",
    "TRNLocalizationResult",
    "generate_synthetic_dem",
    "TerrainRelativeNavigator",
    "simulate_trn_mission",
    "ISACConfig",
    "ISACResult",
    "OFDMISACSimulator",
    "ProposedAction",
    "AssuranceVerdict",
    "ROEPolicy",
    "NeuroSymbolicROEVerifier",
]
