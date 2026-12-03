"""Taktik telemetri (CRC-16 çerçeveleme) ve RF hat bütçesi birim testleri."""

from __future__ import annotations

import math

import pytest

from pusula.telemetry import (
    FRAME_SIZE_BYTES,
    LinkBudgetResult,
    TelemetryFrame,
    compute_tactical_link_budget,
    crc16_ccitt,
)


class TestCRC16CCITT:
    def test_standard_check_vector(self) -> None:
        # CRC-16/CCITT-FALSE standart test vektörü: "123456789" -> 0x29B1
        assert crc16_ccitt(b"123456789") == 0x29B1

    def test_empty_input_returns_init(self) -> None:
        assert crc16_ccitt(b"") == 0xFFFF

    def test_single_bit_change_changes_crc(self) -> None:
        base = b"SAYZEK-PUSULA-TELEMETRY"
        mutated = bytearray(base)
        mutated[5] ^= 0x01
        assert crc16_ccitt(base) != crc16_ccitt(bytes(mutated))


class TestTelemetryFrame:
    def _sample_frame(self) -> TelemetryFrame:
        return TelemetryFrame(
            sys_id=42,
            seq=1024,
            lat=39.92077,
            lon=32.85411,
            alt_m=1850.25,
            battery_pct=91.5,
            mode=2,
            timestamp_ms=1_735_000_000_123,
        )

    def test_encode_decode_roundtrip(self) -> None:
        frame = self._sample_frame()
        raw = frame.encode()
        assert len(raw) == FRAME_SIZE_BYTES

        decoded = TelemetryFrame.decode(raw)
        assert decoded.sys_id == frame.sys_id
        assert decoded.seq == frame.seq
        assert decoded.lat == pytest.approx(frame.lat, rel=1e-12)
        assert decoded.lon == pytest.approx(frame.lon, rel=1e-12)
        assert decoded.alt_m == pytest.approx(frame.alt_m, rel=1e-6)
        assert decoded.battery_pct == pytest.approx(frame.battery_pct, rel=1e-6)
        assert decoded.mode == frame.mode
        assert decoded.timestamp_ms == frame.timestamp_ms

    def test_bit_flip_corruption_detected_everywhere(self) -> None:
        raw = self._sample_frame().encode()
        for byte_idx in range(len(raw)):
            corrupted = bytearray(raw)
            corrupted[byte_idx] ^= 0x08
            with pytest.raises(ValueError):
                TelemetryFrame.decode(bytes(corrupted))

    def test_bad_header_magic_raises(self) -> None:
        raw = bytearray(self._sample_frame().encode())
        raw[0] = 0x00
        raw[1] = 0x00
        # CRC'yi yeniden hesaplasak bile geçersiz başlık reddedilmeli
        new_crc = crc16_ccitt(bytes(raw[:-2]))
        raw[-2] = (new_crc >> 8) & 0xFF
        raw[-1] = new_crc & 0xFF
        with pytest.raises(ValueError, match="başlığı"):
            TelemetryFrame.decode(bytes(raw))

    def test_bad_version_raises(self) -> None:
        raw = bytearray(self._sample_frame().encode())
        raw[2] = 99
        new_crc = crc16_ccitt(bytes(raw[:-2]))
        raw[-2] = (new_crc >> 8) & 0xFF
        raw[-1] = new_crc & 0xFF
        with pytest.raises(ValueError, match="sürümü"):
            TelemetryFrame.decode(bytes(raw))

    def test_invalid_length_raises(self) -> None:
        raw = self._sample_frame().encode()
        with pytest.raises(ValueError, match="uzunluğu"):
            TelemetryFrame.decode(raw[:-1])
        with pytest.raises(ValueError, match="uzunluğu"):
            TelemetryFrame.decode(raw + b"\x00")


class TestTacticalLinkBudget:
    def test_clean_link_budget_physics(self) -> None:
        res = compute_tactical_link_budget(
            distance_km=10.0,
            freq_mhz=2400.0,
            tx_power_dbm=30.0,
            tx_gain_dbi=6.0,
            rx_gain_dbi=6.0,
        )
        assert isinstance(res, LinkBudgetResult)

        expected_fspl = 20.0 * math.log10(10.0) + 20.0 * math.log10(2400.0) + 32.44
        expected_rx = 30.0 + 6.0 + 6.0 - expected_fspl
        expected_noise = -174.0 + 10.0 * math.log10(1_000_000.0) + 5.0
        expected_snr = expected_rx - expected_noise

        assert res.fspl_db == pytest.approx(expected_fspl, abs=1e-6)
        assert res.rx_power_dbm == pytest.approx(expected_rx, abs=1e-6)
        assert res.noise_floor_dbm == pytest.approx(expected_noise, abs=1e-6)
        assert res.snr_db == pytest.approx(expected_snr, abs=1e-6)
        assert res.jammer_rx_power_dbm is None
        assert res.sinr_db == pytest.approx(res.snr_db, abs=1e-9)
        assert res.link_margin_db == pytest.approx(expected_snr - 10.0, abs=1e-6)
        assert res.status == "ROBUST"

    def test_jamming_degrades_sinr_and_breaks_link(self) -> None:
        clean = compute_tactical_link_budget(
            distance_km=20.0,
            freq_mhz=2400.0,
            tx_power_dbm=30.0,
            tx_gain_dbi=6.0,
            rx_gain_dbi=6.0,
        )
        jammed = compute_tactical_link_budget(
            distance_km=20.0,
            freq_mhz=2400.0,
            tx_power_dbm=30.0,
            tx_gain_dbi=6.0,
            rx_gain_dbi=6.0,
            jammer_power_dbm=45.0,
            jammer_distance_km=5.0,
        )
        assert jammed.jammer_rx_power_dbm is not None
        assert jammed.snr_db == pytest.approx(clean.snr_db, abs=1e-9)
        assert jammed.sinr_db < clean.sinr_db
        assert jammed.link_margin_db < 0.0
        assert jammed.status == "LINK_LOST"

    def test_degraded_link_status(self) -> None:
        # Marjı 0..10 dB aralığına getirecek şekilde karıştırıcı ayarla
        res = compute_tactical_link_budget(
            distance_km=10.0,
            freq_mhz=2400.0,
            tx_power_dbm=30.0,
            tx_gain_dbi=6.0,
            rx_gain_dbi=6.0,
            jammer_power_dbm=20.0,
            jammer_distance_km=10.0,
            required_snr_db=10.0,
        )
        # tx_eirp=36 dBm, jammer_eirp=20 dBm -> SINR ~ 16 dB -> marj ~ 6 dB (DEGRADED)
        assert 0.0 <= res.link_margin_db < 10.0
        assert res.status == "DEGRADED"

    def test_invalid_arguments_raise(self) -> None:
        with pytest.raises(ValueError):
            compute_tactical_link_budget(0.0, 2400.0, 30.0, 6.0, 6.0)
        with pytest.raises(ValueError):
            compute_tactical_link_budget(10.0, -100.0, 30.0, 6.0, 6.0)
        with pytest.raises(ValueError):
            compute_tactical_link_budget(
                10.0, 2400.0, 30.0, 6.0, 6.0, jammer_power_dbm=40.0
            )
        with pytest.raises(ValueError):
            compute_tactical_link_budget(
                10.0,
                2400.0,
                30.0,
                6.0,
                6.0,
                jammer_power_dbm=40.0,
                jammer_distance_km=-2.0,
            )
