"""Taktik Siber-EH & Sıfır-Güven MAVLink/DDS Saldırı Tespit Sistemi (IDS) testleri."""

from __future__ import annotations

import pytest

from pusula.cyber_ew_ids import (
    ALERT_TYPES,
    CyberAlert,
    PacketRecord,
    TacticalIDS,
    simulate_tactical_cyber_attack,
)


def _make_packet(
    timestamp_s: float = 0.0,
    src_id: int = 101,
    seq: int = 1,
    msg_type: str = "GLOBAL_POSITION_INT",
    payload_len: int = 48,
    lat: float = 39.9200,
    lon: float = 32.8500,
    alt_m: float = 1200.0,
    crc_valid: bool = True,
) -> PacketRecord:
    return PacketRecord(
        timestamp_s=timestamp_s,
        src_id=src_id,
        seq=seq,
        msg_type=msg_type,
        payload_len=payload_len,
        lat=lat,
        lon=lon,
        alt_m=alt_m,
        crc_valid=crc_valid,
    )


class TestTacticalIDS:
    def test_clean_stream_produces_zero_alerts(self) -> None:
        ids = TacticalIDS(authorized_ids=[101, 102], max_speed_mps=85.0, max_rate_hz=25.0)
        for step in range(40):
            t = step * 0.1  # 10 Hz
            pkt = _make_packet(
                timestamp_s=t,
                src_id=101,
                seq=step + 1,
                lat=39.9200 + step * 1.5e-5,  # ~16.7 m/s
                lon=32.8500 + step * 1.0e-5,
                alt_m=1200.0 + step * 0.2,
            )
            alerts = ids.inspect(pkt)
            assert alerts == []

    def test_crc_tamper_detection_and_no_baseline_poisoning(self) -> None:
        ids = TacticalIDS(authorized_ids=[101])
        assert ids.inspect(_make_packet(timestamp_s=0.0, seq=1)) == []

        tampered = _make_packet(
            timestamp_s=0.1,
            src_id=101,
            seq=9999,
            lat=41.0,
            lon=29.0,
            alt_m=5000.0,
            crc_valid=False,
        )
        alerts = ids.inspect(tampered)
        assert len(alerts) == 1
        assert isinstance(alerts[0], CyberAlert)
        assert alerts[0].alert_type == "CRC_TAMPER"

        # Bozuk paket seq/konum tabanını bozmamalı
        next_clean = _make_packet(
            timestamp_s=0.2,
            src_id=101,
            seq=2,
            lat=39.92001,
            lon=32.85001,
            alt_m=1200.5,
        )
        assert ids.inspect(next_clean) == []

    def test_unauthorized_src_detection(self) -> None:
        ids = TacticalIDS(authorized_ids=[101, 102])
        rogue = _make_packet(timestamp_s=0.5, src_id=999, seq=1)
        alerts = ids.inspect(rogue)
        assert [a.alert_type for a in alerts] == ["UNAUTHORIZED_SRC"]

    def test_replay_attack_detection_and_no_baseline_poisoning(self) -> None:
        ids = TacticalIDS(authorized_ids=[101])
        assert ids.inspect(_make_packet(timestamp_s=0.0, seq=10, lat=39.9200)) == []
        assert ids.inspect(_make_packet(timestamp_s=0.5, seq=11, lat=39.92005)) == []

        # Aynı veya daha eski seq ile tekrar saldırısı
        replay_equal = _make_packet(timestamp_s=0.6, seq=11, lat=39.9100)
        alerts_equal = ids.inspect(replay_equal)
        assert [a.alert_type for a in alerts_equal] == ["REPLAY_ATTACK"]

        replay_older = _make_packet(timestamp_s=0.7, seq=9, lat=39.9100)
        alerts_older = ids.inspect(replay_older)
        assert [a.alert_type for a in alerts_older] == ["REPLAY_ATTACK"]

        # Tekrar saldırısı konum tabanını bozmamalı
        next_valid = _make_packet(timestamp_s=1.0, seq=12, lat=39.92010)
        assert ids.inspect(next_valid) == []

    def test_gps_spoofing_detection_and_no_baseline_poisoning(self) -> None:
        ids = TacticalIDS(authorized_ids=[101], max_speed_mps=85.0)
        assert ids.inspect(_make_packet(timestamp_s=0.0, seq=1, lat=39.9200, alt_m=1200.0)) == []

        # 0.1 s içinde ~5.5 km sıçrama (> 50,000 m/s)
        spoofed = _make_packet(
            timestamp_s=0.1,
            src_id=101,
            seq=500,
            lat=39.9700,
            lon=32.8500,
            alt_m=1200.0,
        )
        alerts = ids.inspect(spoofed)
        assert [a.alert_type for a in alerts] == ["GPS_SPOOFING"]

        # Aldatılmış paket ne konumu ne de seq'i bozmamalı
        real_next = _make_packet(
            timestamp_s=0.2,
            src_id=101,
            seq=2,
            lat=39.92002,
            lon=32.85000,
            alt_m=1201.0,
        )
        assert ids.inspect(real_next) == []

    def test_gps_spoofing_vertical_jump_triggers(self) -> None:
        ids = TacticalIDS(authorized_ids=[101], max_speed_mps=85.0)
        assert ids.inspect(_make_packet(timestamp_s=0.0, seq=1, alt_m=1000.0)) == []
        # 1.0 s içinde 200 m dikey sıçrama -> 200 m/s > 85 m/s
        vertical_jump = _make_packet(timestamp_s=1.0, seq=2, alt_m=1200.0)
        alerts = ids.inspect(vertical_jump)
        assert [a.alert_type for a in alerts] == ["GPS_SPOOFING"]

    def test_flood_dos_detection_in_sliding_window(self) -> None:
        ids = TacticalIDS(authorized_ids=[101], max_rate_hz=10.0)
        flood_alerts = []
        # 0.4 s içinde 15 paket (~37.5 Hz > 10 Hz)
        for i in range(15):
            pkt = _make_packet(timestamp_s=i * 0.025, src_id=101, seq=i + 1)
            flood_alerts.extend(ids.inspect(pkt))

        assert len(flood_alerts) == 5
        assert all(a.alert_type == "FLOOD_DOS" for a in flood_alerts)

        # 1.1 s sonra pencere temizlenmiş olmalı ve normal paket uyarı üretmemeli
        assert ids.inspect(_make_packet(timestamp_s=1.5, src_id=101, seq=100)) == []

    def test_invalid_thresholds_raise(self) -> None:
        with pytest.raises(ValueError):
            TacticalIDS(authorized_ids=[101], max_speed_mps=0.0)
        with pytest.raises(ValueError):
            TacticalIDS(authorized_ids=[101], max_rate_hz=-5.0)


class TestSimulateTacticalCyberAttack:
    def test_simulation_recall_and_all_alert_types(self) -> None:
        result = simulate_tactical_cyber_attack(seed=42)

        assert result["total_packets"] > 0
        assert result["malicious_packets"] > 0
        assert result["detected_malicious_packets"] <= result["malicious_packets"]
        assert result["recall"] >= 0.95
        assert result["false_positives"] == 0

        for alert_type in ALERT_TYPES:
            assert result["alert_counts"][alert_type] > 0

    def test_simulation_is_deterministic(self) -> None:
        run_a = simulate_tactical_cyber_attack(seed=42)
        run_b = simulate_tactical_cyber_attack(seed=42)
        assert run_a == run_b
