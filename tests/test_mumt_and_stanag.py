"""STANAG 4609 (MISB ST 0601) KLV ve Heterojen MUM-T Koordinasyonu birim testleri."""

from __future__ import annotations

import struct

import numpy as np
import pytest

from pusula.mumt_stanag import (
    TAG_CHECKSUM,
    UAS_DATALINK_LOCAL_SET_KEY,
    AssetDomain,
    HeterogeneousAsset,
    JointMissionTask,
    MISB0601Packet,
    MUMTCoordinator,
    decode_ber_length,
    decode_klv,
    encode_ber_length,
    encode_klv,
    misb_bcc16,
)


class TestSTANAG4609KLV:
    def _sample_packet(self) -> MISB0601Packet:
        return MISB0601Packet(
            timestamp_us=1_735_123_456_789_012,
            sensor_lat_deg=39.92077,
            sensor_lon_deg=32.85411,
            sensor_alt_m=4250.5,
            gimbal_azimuth_deg=214.75,
            gimbal_elevation_deg=-32.4,
            frame_center_lat_deg=39.90512,
            frame_center_lon_deg=32.87123,
            platform_designation="SAYZEK-IHA-01",
        )

    def test_universal_key_header_and_tag1_footer(self) -> None:
        expected_key = bytes.fromhex("060E2B34020B01010E01030101000000")
        assert UAS_DATALINK_LOCAL_SET_KEY == expected_key
        assert len(UAS_DATALINK_LOCAL_SET_KEY) == 16

        raw = encode_klv(self._sample_packet())
        assert raw[:16] == expected_key
        # Son 4 bayt: Tag 1 (0x01), Length 2 (0x02), BCC-16 (2 bayt)
        assert raw[-4] == TAG_CHECKSUM
        assert raw[-3] == 0x02
        (stored_bcc,) = struct.unpack("!H", raw[-2:])
        assert stored_bcc == misb_bcc16(raw[:-2])

    def test_encode_decode_roundtrip_precision(self) -> None:
        pkt = self._sample_packet()
        raw = encode_klv(pkt)
        dec = decode_klv(raw)

        assert dec.timestamp_us == pkt.timestamp_us
        assert dec.platform_designation == pkt.platform_designation
        assert dec.sensor_lat_deg == pytest.approx(pkt.sensor_lat_deg, abs=1e-6)
        assert dec.sensor_lon_deg == pytest.approx(pkt.sensor_lon_deg, abs=1e-6)
        # Tag 15 çözünürlüğü: 19900 / 65535 ~= 0.3037 m -> maks kuantizasyon hatası <= 0.16 m
        assert dec.sensor_alt_m == pytest.approx(pkt.sensor_alt_m, abs=0.20)
        assert dec.gimbal_azimuth_deg == pytest.approx(pkt.gimbal_azimuth_deg, abs=1e-5)
        assert dec.gimbal_elevation_deg == pytest.approx(pkt.gimbal_elevation_deg, abs=1e-5)
        assert dec.frame_center_lat_deg == pytest.approx(pkt.frame_center_lat_deg, abs=1e-6)
        assert dec.frame_center_lon_deg == pytest.approx(pkt.frame_center_lon_deg, abs=1e-6)

    def test_extreme_boundaries_and_ber_long_form(self) -> None:
        # Uzun platform adı ile toplam yük > 127 bayt -> BER uzun biçim (0x81 ...) tetiklenir
        long_name = "SAYZEK-STRATEJIK-IHA-PLATFORMU-" + ("X" * 95)
        pkt = MISB0601Packet(
            timestamp_us=0,
            sensor_lat_deg=-89.999,
            sensor_lon_deg=-179.999,
            sensor_alt_m=-400.0,
            gimbal_azimuth_deg=359.99,
            gimbal_elevation_deg=-179.5,
            frame_center_lat_deg=89.999,
            frame_center_lon_deg=179.999,
            platform_designation=long_name,
        )
        raw = encode_klv(pkt)
        # Uzun biçim BER: ilk uzunluk baytı >= 0x81
        assert raw[16] >= 0x81
        dec = decode_klv(raw)
        assert dec.platform_designation == long_name
        assert dec.sensor_alt_m == pytest.approx(-400.0, abs=0.20)
        assert dec.sensor_lat_deg == pytest.approx(-89.999, abs=1e-6)
        assert dec.frame_center_lon_deg == pytest.approx(179.999, abs=1e-6)

    def test_ber_length_roundtrip(self) -> None:
        for length in (0, 1, 69, 127, 128, 255, 256, 4096, 70000):
            encoded = encode_ber_length(length)
            decoded, next_offset = decode_ber_length(encoded, 0)
            assert decoded == length
            assert next_offset == len(encoded)

    def test_single_bit_corruption_detected_everywhere(self) -> None:
        raw = encode_klv(self._sample_packet())
        for idx in range(len(raw)):
            corrupted = bytearray(raw)
            corrupted[idx] ^= 0x04
            with pytest.raises(ValueError):
                decode_klv(bytes(corrupted))

    def test_corrupted_universal_key_rejected_even_with_valid_checksum(self) -> None:
        raw = bytearray(encode_klv(self._sample_packet()))
        raw[0] = 0xFF
        new_bcc = misb_bcc16(bytes(raw[:-2]))
        raw[-2:] = struct.pack("!H", new_bcc)
        with pytest.raises(ValueError, match="Evrensel Anahtarı"):
            decode_klv(bytes(raw))

    def test_truncated_or_trailing_bytes_rejected(self) -> None:
        raw = encode_klv(self._sample_packet())
        with pytest.raises(ValueError):
            decode_klv(raw[:-1])
        with pytest.raises(ValueError):
            decode_klv(raw + b"\x00")
        with pytest.raises(ValueError):
            decode_klv(b"\x06\x0E")

    def test_out_of_range_fields_raise_value_error(self) -> None:
        base = self._sample_packet()
        with pytest.raises(ValueError):
            encode_klv(MISB0601Packet(**{**base.__dict__, "sensor_lat_deg": 95.0}))
        with pytest.raises(ValueError):
            encode_klv(MISB0601Packet(**{**base.__dict__, "sensor_lon_deg": -185.0}))
        with pytest.raises(ValueError):
            encode_klv(MISB0601Packet(**{**base.__dict__, "sensor_alt_m": 25000.0}))
        with pytest.raises(ValueError):
            encode_klv(MISB0601Packet(**{**base.__dict__, "gimbal_azimuth_deg": 361.0}))
        with pytest.raises(ValueError):
            encode_klv(MISB0601Packet(**{**base.__dict__, "gimbal_elevation_deg": -190.0}))


class TestMUMTCoordinator:
    def _build_joint_force(self) -> tuple[list[HeterogeneousAsset], list[JointMissionTask]]:
        assets = [
            HeterogeneousAsset(
                asset_id="UAV-1",
                domain=AssetDomain.UAV_AIR,
                position=np.array([1000.0, 2000.0]),
                capabilities=("air_recon", "ew_escort"),
                endurance_pct=90.0,
            ),
            HeterogeneousAsset(
                asset_id="UAV-2",
                domain=AssetDomain.UAV_AIR,
                position=np.array([2500.0, 2200.0]),
                capabilities=("air_recon", "ew_escort"),
                endurance_pct=80.0,
            ),
            HeterogeneousAsset(
                asset_id="USV-1",
                domain=AssetDomain.USV_MARITIME,
                position=np.array([400.0, 300.0]),
                capabilities=("maritime_intercept",),
                endurance_pct=85.0,
            ),
            HeterogeneousAsset(
                asset_id="USV-2",
                domain=AssetDomain.USV_MARITIME,
                position=np.array([900.0, 500.0]),
                capabilities=("maritime_intercept", "ew_escort"),
                endurance_pct=75.0,
            ),
            HeterogeneousAsset(
                asset_id="UGV-1",
                domain=AssetDomain.UGV_GROUND,
                position=np.array([3000.0, 800.0]),
                capabilities=("ground_relay",),
                endurance_pct=92.0,
            ),
            HeterogeneousAsset(
                asset_id="C2-LEAD",
                domain=AssetDomain.MANNED_C2,
                position=np.array([2000.0, 3000.0]),
                capabilities=("battle_management", "ew_escort"),
                endurance_pct=95.0,
            ),
        ]
        tasks = [
            JointMissionTask("T-C2", "battle_management", np.array([2050.0, 2950.0]), priority=4.0),
            JointMissionTask("T-MAR", "maritime_intercept", np.array([450.0, 320.0]), priority=3.5),
            JointMissionTask("T-AIR", "air_recon", np.array([1050.0, 2050.0]), priority=3.0),
            JointMissionTask("T-GND", "ground_relay", np.array([3050.0, 820.0]), priority=2.5),
            JointMissionTask("T-EW", "ew_escort", np.array([1100.0, 1900.0]), priority=2.8),
        ]
        return assets, tasks

    def test_capability_matched_allocation(self) -> None:
        assets, tasks = self._build_joint_force()
        coord = MUMTCoordinator(max_tasks_per_asset=3)
        alloc = coord.allocate(assets, tasks)

        asset_by_id = {a.asset_id: a for a in assets}
        assert set(alloc.keys()) == {t.task_id for t in tasks}

        for task in tasks:
            assigned_asset = asset_by_id[alloc[task.task_id]]
            assert task.required_capability in assigned_asset.capabilities

        # Her görev beklenen en yakın / yüksek dayanımlı alana gitmeli
        assert alloc["T-C2"] == "C2-LEAD"
        assert alloc["T-MAR"] == "USV-1"
        assert alloc["T-AIR"] == "UAV-1"
        assert alloc["T-GND"] == "UGV-1"

    def test_distance_and_endurance_preferences(self) -> None:
        coord = MUMTCoordinator(distance_scale_m=1000.0)
        task = JointMissionTask("T1", "air_recon", np.array([0.0, 0.0]), priority=2.0)

        # Eşit dayanım -> daha yakın olan kazanır
        near = HeterogeneousAsset("NEAR", AssetDomain.UAV_AIR, np.array([100.0, 0.0]), ("air_recon",), 80.0)
        far = HeterogeneousAsset("FAR", AssetDomain.UAV_AIR, np.array([4000.0, 0.0]), ("air_recon",), 80.0)
        assert coord.allocate([near, far], [task])["T1"] == "NEAR"

        # Eşit mesafe -> daha yüksek dayanımlı olan kazanır
        low_end = HeterogeneousAsset("LOW", AssetDomain.UAV_AIR, np.array([500.0, 0.0]), ("air_recon",), 25.0)
        high_end = HeterogeneousAsset("HIGH", AssetDomain.UAV_AIR, np.array([500.0, 0.0]), ("air_recon",), 90.0)
        assert coord.allocate([low_end, high_end], [task])["T1"] == "HIGH"

        # Kritik düşük dayanımlı (<= %5) platform dışlanır
        exhausted = HeterogeneousAsset("DRY", AssetDomain.UAV_AIR, np.array([0.0, 0.0]), ("air_recon",), 4.0)
        assert coord.allocate([exhausted], [task]) == {}

    def test_reallocate_on_failure_recovers_tasks(self) -> None:
        assets, tasks = self._build_joint_force()
        coord = MUMTCoordinator(max_tasks_per_asset=3)

        initial = coord.allocate(assets, tasks)
        assert initial["T-AIR"] == "UAV-1"
        assert initial["T-MAR"] == "USV-1"

        # UAV-1 kaybı -> T-AIR hayatta kalan UAV-2'ye devredilmeli
        after_uav_loss = coord.reallocate_on_failure(assets, tasks, "UAV-1")
        asset_by_id = {a.asset_id: a for a in assets}
        assert asset_by_id["UAV-1"].alive is False
        assert "UAV-1" not in after_uav_loss.values()
        assert after_uav_loss["T-AIR"] == "UAV-2"
        assert coord.unassigned_tasks(tasks, after_uav_loss) == []

        # USV-1 kaybı -> T-MAR hayatta kalan USV-2'ye devredilmeli
        after_usv_loss = coord.reallocate_on_failure(assets, tasks, "USV-1")
        assert asset_by_id["USV-1"].alive is False
        assert after_usv_loss["T-MAR"] == "USV-2"
        assert coord.unassigned_tasks(tasks, after_usv_loss) == []

        # Tek kara rölesi UGV-1 kaybedilirse T-GND atanamamalı (yetenek ihlali olmamalı)
        after_ugv_loss = coord.reallocate_on_failure(assets, tasks, "UGV-1")
        assert "T-GND" not in after_ugv_loss
        unassigned = coord.unassigned_tasks(tasks, after_ugv_loss)
        assert [t.task_id for t in unassigned] == ["T-GND"]
