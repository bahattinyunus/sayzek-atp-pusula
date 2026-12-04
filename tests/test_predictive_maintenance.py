"""Uçta Kestirimci Bakım (PHM) ve RUL kestirimi modülü birim testleri."""

from __future__ import annotations

import pytest

from pusula.predictive_maintenance import (
    PHMStatus,
    PlatformTelemetrySample,
    PropulsionPHMEngine,
    simulate_uav_degradation_profile,
)


def test_empty_history_raises_value_error() -> None:
    """Boş telemetri geçmişi ValueError fırlatmalıdır."""
    engine = PropulsionPHMEngine()
    with pytest.raises(ValueError):
        engine.assess([])


def test_nominal_telemetry_returns_nominal_and_high_health() -> None:
    """Nominal çalışma koşullarında yüksek sağlık indeksi ve NOMINAL aksiyonu üretilmelidir."""
    engine = PropulsionPHMEngine()
    history = [
        PlatformTelemetrySample(
            cycle=i + 1,
            vibration_rms_g=0.50 + 0.005 * i,
            motor_temp_c=45.0 + 0.1 * i,
            battery_voltage_v=25.0 - 0.005 * i,
            current_a=18.0,
        )
        for i in range(10)
    ]

    status = engine.assess(history)
    assert isinstance(status, PHMStatus)
    assert status.maintenance_action == "NOMINAL"
    assert status.health_index > 0.80
    assert status.anomaly_flags == []
    assert status.estimated_rul_cycles > 25.0


def test_degraded_faulty_telemetry_triggers_rtb_with_exact_flags() -> None:
    """Kritik eşikleri aşan telemetri tam eşleşen anormallik bayrakları ile RTB_IMMEDIATE üretmelidir."""
    engine = PropulsionPHMEngine(
        vib_limit_g=4.5,
        temp_limit_c=95.0,
        min_voltage_v=21.0,
    )
    history = [
        PlatformTelemetrySample(
            cycle=1,
            vibration_rms_g=0.6,
            motor_temp_c=48.0,
            battery_voltage_v=24.8,
            current_a=18.5,
        ),
        PlatformTelemetrySample(
            cycle=2,
            vibration_rms_g=5.1,
            motor_temp_c=99.5,
            battery_voltage_v=20.2,
            current_a=31.0,
        ),
    ]

    status = engine.assess(history)
    assert status.maintenance_action == "RTB_IMMEDIATE"
    assert status.health_index < 0.35
    assert status.anomaly_flags == [
        "HIGH_VIBRATION",
        "OVER_TEMPERATURE",
        "VOLTAGE_SAG",
    ]


def test_single_limit_exceeded_triggers_rtb_and_exact_flag() -> None:
    """Tek bir kritik limit aşımında dahi ilgili bayrak ile RTB_IMMEDIATE tetiklenmelidir."""
    engine = PropulsionPHMEngine()
    history = [
        PlatformTelemetrySample(
            cycle=1,
            vibration_rms_g=0.6,
            motor_temp_c=50.0,
            battery_voltage_v=24.6,
            current_a=19.0,
        ),
        PlatformTelemetrySample(
            cycle=2,
            vibration_rms_g=4.8,
            motor_temp_c=55.0,
            battery_voltage_v=24.4,
            current_a=20.0,
        ),
    ]

    status = engine.assess(history)
    assert status.maintenance_action == "RTB_IMMEDIATE"
    assert status.anomaly_flags == ["HIGH_VIBRATION"]


def test_rul_decreases_monotonically_as_degradation_worsens() -> None:
    """Bozunma ilerledikçe tahmini RUL monoton olarak azalmalıdır."""
    engine = PropulsionPHMEngine()
    profile = simulate_uav_degradation_profile(cycles=80, seed=42)

    checkpoints = [20, 35, 50, 62, 72, 80]
    ruls = [engine.assess(profile[:cp]).estimated_rul_cycles for cp in checkpoints]

    for earlier, later in zip(ruls, ruls[1:]):
        assert later < earlier or (later == 0.0 and earlier == 0.0)

    # Son durumda RTB_IMMEDIATE beklenir
    final_status = engine.assess(profile)
    assert final_status.maintenance_action == "RTB_IMMEDIATE"
    assert len(final_status.anomaly_flags) >= 1


def test_simulation_profile_properties() -> None:
    """Simülasyon profili beklenen uzunlukta ve zamanla bozunan değerler üretmelidir."""
    profile = simulate_uav_degradation_profile(cycles=50, seed=7)
    assert len(profile) == 50
    assert profile[0].cycle == 1
    assert profile[-1].cycle == 50
    assert profile[-1].vibration_rms_g > profile[0].vibration_rms_g
    assert profile[-1].motor_temp_c > profile[0].motor_temp_c
    assert profile[-1].battery_voltage_v < profile[0].battery_voltage_v
