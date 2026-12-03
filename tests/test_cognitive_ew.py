import numpy as np

from pusula.cognitive_ew import (
    BlindSpectrumAnalyzer,
    CognitiveJammerAgent,
    CountermeasureTactic,
    FHSSPredictor,
    SignalModulation,
    SyntheticRFGenerator,
    simulate_ew_engagement_reward,
)


def test_blind_spectrum_analyzer_detects_known_and_unknown() -> None:
    gen = SyntheticRFGenerator(seed=42)
    analyzer = BlindSpectrumAnalyzer()

    pulse_res = analyzer.analyze(gen.generate(SignalModulation.PULSE_RADAR, snr_db=18.0))
    assert pulse_res.predicted_modulation == SignalModulation.PULSE_RADAR

    chirp_res = analyzer.analyze(gen.generate(SignalModulation.LFM_CHIRP, snr_db=18.0))
    assert chirp_res.predicted_modulation == SignalModulation.LFM_CHIRP

    unk_res = analyzer.analyze(gen.generate(SignalModulation.UNKNOWN_UNKNOWN, snr_db=18.0))
    assert unk_res.is_unknown_threat is True


def test_cognitive_jammer_learns_optimal_countermeasure() -> None:
    agent = CognitiveJammerAgent()
    rng = np.random.default_rng(10)
    threat = SignalModulation.PULSE_RADAR

    for _ in range(80):
        tactic = agent.select_tactic(threat)
        reward = simulate_ew_engagement_reward(threat, tactic, rng)
        agent.update(threat, tactic, reward)

    assert agent.best_known_tactic(threat) == CountermeasureTactic.DRFM_DECEPTION


def test_fhss_predictor_learns_repeating_hop_pattern() -> None:
    pred = FHSSPredictor(num_channels=8)
    pred.fit([0, 3, 6, 2, 0, 3, 6, 2, 0, 3, 6, 2])
    nxt, prob = pred.predict_next(3)
    assert nxt == 6
    assert prob > 0.9
