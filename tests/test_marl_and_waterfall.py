"""Kooperatif MARL sürü modülü ve RF Şelale + EP modülü için pytest testleri."""

from __future__ import annotations

import numpy as np
import pytest

from pusula.ew_waterfall import (
    EPPerformanceReport,
    FrequencyAgilityEP,
    WaterfallResult,
    compute_rf_waterfall,
)
from pusula.marl_swarm import (
    CooperativeMARLTrainer,
    MARLTrainingReport,
    TacticalGridEnv,
)


class TestTacticalGridAndMARL:
    def test_env_hazard_penalty_and_reset(self) -> None:
        env = TacticalGridEnv(
            grid_size=6,
            num_agents=2,
            target=(5, 5),
            hazards=((0, 1),),
            start_positions=((0, 0), (1, 0)),
        )
        states = env.reset()
        assert len(states) == 2
        assert env.num_states == 36

        # Ajan 0 doğuya (0, 1) tehlike hücresine hareket eder, Ajan 1 sabit kalır
        next_states, team_reward, local_rewards, done, info = env.step([4, 0])
        assert len(next_states) == 2
        assert info["hazard_hits"] == 1
        assert local_rewards[0] < -4.0
        assert team_reward < 0.0
        assert not done

    def test_marl_training_improves_reward_and_succeeds(self) -> None:
        env = TacticalGridEnv(grid_size=8, num_agents=3, max_steps=40)
        trainer = CooperativeMARLTrainer(env=env)
        report = trainer.train(episodes=250, seed=42)

        assert isinstance(report, MARLTrainingReport)
        assert report.episodes == 250
        assert report.final_avg_reward > report.initial_avg_reward
        assert report.final_window_success_rate >= 0.70
        assert report.success_rate > 0.30
        assert 0.0 < report.avg_steps_to_target <= env.max_steps
        assert report.hazard_hits >= 0

    def test_marl_training_is_deterministic_with_seed(self) -> None:
        r1 = CooperativeMARLTrainer(env=TacticalGridEnv()).train(episodes=120, seed=123)
        r2 = CooperativeMARLTrainer(env=TacticalGridEnv()).train(episodes=120, seed=123)

        assert r1.initial_avg_reward == r2.initial_avg_reward
        assert r1.final_avg_reward == r2.final_avg_reward
        assert r1.success_rate == r2.success_rate
        assert r1.avg_steps_to_target == r2.avg_steps_to_target
        assert r1.hazard_hits == r2.hazard_hits


class TestRFWaterfallAndEP:
    def test_waterfall_dimensions_and_peak_detection(self) -> None:
        fs = 1e6
        num_samples = 4096
        nfft = 256
        hop = 128
        rng = np.random.default_rng(7)
        t = np.arange(num_samples, dtype=np.float64) / fs

        noise = (rng.standard_normal(num_samples) + 1j * rng.standard_normal(num_samples)) / np.sqrt(2.0)
        f1 = -200_000.0
        f2 = 150_000.0
        iq = noise + 9.0 * np.exp(1j * 2.0 * np.pi * f1 * t) + 7.5 * np.exp(1j * 2.0 * np.pi * f2 * t)

        wf = compute_rf_waterfall(iq, sample_rate_hz=fs, nfft=nfft, hop_size=hop)
        expected_frames = 1 + (num_samples - nfft) // hop

        assert isinstance(wf, WaterfallResult)
        assert wf.times_s.shape == (expected_frames,)
        assert wf.freqs_hz.shape == (nfft,)
        assert wf.power_db.shape == (expected_frames, nfft)
        assert 0.0 < wf.jammed_band_ratio < 1.0

        # Enjekte edilen her iki ton da ~2 FFT bin (~8 kHz) toleransla tespit edilmeli
        freq_tol_hz = 2.5 * (fs / nfft)
        assert any(abs(p - f1) <= freq_tol_hz for p in wf.detected_peaks_hz)
        assert any(abs(p - f2) <= freq_tol_hz for p in wf.detected_peaks_hz)

    def test_waterfall_validation_errors(self) -> None:
        short_iq = np.zeros(64, dtype=np.complex64)
        with pytest.raises(ValueError):
            compute_rf_waterfall(short_iq, sample_rate_hz=1e6, nfft=256, hop_size=128)
        with pytest.raises(ValueError):
            compute_rf_waterfall(np.zeros(512, dtype=np.complex64), sample_rate_hz=0.0)

    def test_ep_selects_clean_channel_avoiding_jammers(self) -> None:
        fs = 1e6
        ep = FrequencyAgilityEP(num_channels=8, sample_rate_hz=fs)
        jammed = [1, 3, 6]

        rng = np.random.default_rng(19)
        n = 2048
        t = np.arange(n, dtype=np.float64) / fs
        iq = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2.0)
        for ch in jammed:
            f_c = float(ep.channel_centers_hz[ch])
            iq += 10.0 * np.exp(1j * 2.0 * np.pi * f_c * t)

        wf = compute_rf_waterfall(iq, sample_rate_hz=fs, nfft=256, hop_size=128)
        detected = ep.detect_jammed_channels(wf)
        for ch in jammed:
            assert ch in detected

        chosen = ep.select_channel(wf)
        assert chosen not in jammed

    def test_ep_beats_static_channel_under_jamming(self) -> None:
        ep = FrequencyAgilityEP(num_channels=8, sample_rate_hz=1e6)
        report = ep.evaluate_antijam_survival(
            num_packets=35,
            static_channel=2,
            jammed_channels=[2, 5],
            sweep_jammer=True,
            seed=42,
        )

        assert isinstance(report, EPPerformanceReport)
        assert report.num_packets == 35
        assert report.adaptive_ep_survival_rate > report.static_survival_rate
        assert report.adaptive_ep_survival_rate >= 0.90
        assert report.survival_gain > 0.50
        assert 2 in report.jammed_channels_detected
        assert 5 in report.jammed_channels_detected
