"""SAYZEK-ATP-PUSULA: Taktik Siber-EH & Sıfır-Güven MAVLink/DDS Saldırı Tespit Sistemi (IDS).

Bu modül, çekişmeli elektromanyetik ve siber harp (Siber-EH) ortamında insansız
sistemler arası MAVLink/DDS telemetri ve komuta akışlarını sıfır-güven
(Zero-Trust) ilkesiyle denetler:
  - Çerçeve bütünlüğü doğrulaması (`CRC_TAMPER`),
  - Yetkili düğüm kimlik doğrulaması (`UNAUTHORIZED_SRC`),
  - Sıra numarası tabanlı tekrar saldırısı tespiti (`REPLAY_ATTACK`),
  - Haversine 3B kinematik hız sınırı ile GNSS/GPS aldatma tespiti (`GPS_SPOOFING`),
  - Kayan 1.0 saniyelik zaman penceresi ile taşma/DoS tespiti (`FLOOD_DOS`).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import random
from typing import Any, Deque, Dict, List, Sequence, Tuple

_EARTH_RADIUS_M: float = 6_371_000.0

ALERT_TYPES: Tuple[str, ...] = (
    "CRC_TAMPER",
    "UNAUTHORIZED_SRC",
    "REPLAY_ATTACK",
    "GPS_SPOOFING",
    "FLOOD_DOS",
)


@dataclass(frozen=True)
class PacketRecord:
    """MAVLink/DDS veri bağı üzerinden alınan tek bir taktik paket kaydı."""

    timestamp_s: float
    src_id: int
    seq: int
    msg_type: str
    payload_len: int
    lat: float
    lon: float
    alt_m: float
    crc_valid: bool = True


@dataclass(frozen=True)
class CyberAlert:
    """Taktik IDS tarafından üretilen sıfır-güven siber güvenlik uyarısı."""

    timestamp_s: float
    alert_type: str
    severity: str
    src_id: int
    detail: str


def _haversine_m(lat1_deg: float, lon1_deg: float, lat2_deg: float, lon2_deg: float) -> float:
    """İki WGS-84 enlem/boylam noktası arasındaki yatay yüzey mesafesini (metre) hesaplar."""
    lat1 = math.radians(lat1_deg)
    lon1 = math.radians(lon1_deg)
    lat2 = math.radians(lat2_deg)
    lon2 = math.radians(lon2_deg)

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(lat1) * math.cos(lat2) * (math.sin(dlon / 2.0) ** 2)
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return _EARTH_RADIUS_M * c


class TacticalIDS:
    """Sıfır-güven MAVLink/DDS taktik saldırı tespit sistemi (IDS).

    Parametreler:
        authorized_ids: İzin verilen kaynak düğüm kimlikleri (`src_id`).
        max_speed_mps: İzin verilen azami 3B platform hızı (m/s, varsayılan 85.0).
        max_rate_hz: Düğüm başına 1.0 saniyelik pencerede izin verilen azami paket hızı (Hz).
    """

    def __init__(
        self,
        authorized_ids: Sequence[int],
        max_speed_mps: float = 85.0,
        max_rate_hz: float = 25.0,
    ) -> None:
        if max_speed_mps <= 0.0:
            raise ValueError(f"max_speed_mps pozitif olmalıdır: {max_speed_mps}")
        if max_rate_hz <= 0.0:
            raise ValueError(f"max_rate_hz pozitif olmalıdır: {max_rate_hz}")

        self.authorized_ids: frozenset[int] = frozenset(authorized_ids)
        self.max_speed_mps: float = float(max_speed_mps)
        self.max_rate_hz: float = float(max_rate_hz)

        self._last_seq: Dict[int, int] = {}
        self._last_pos: Dict[int, Tuple[float, float, float, float]] = {}
        self._rate_windows: Dict[int, Deque[float]] = {}

    def inspect(self, packet: PacketRecord) -> List[CyberAlert]:
        """Tek bir paketi sıfır-güven kurallarına göre denetler ve uyarıları döndürür.

        Bütünlük (`CRC_TAMPER`), yetki (`UNAUTHORIZED_SRC`), tekrar (`REPLAY_ATTACK`),
        GNSS aldatma (`GPS_SPOOFING`) veya taşma (`FLOOD_DOS`) tespit edilen paketler
        temel konum/sıra numarası izleme durumunu zehirlemez.
        """
        alerts: List[CyberAlert] = []

        crc_ok = packet.crc_valid
        if not crc_ok:
            alerts.append(
                CyberAlert(
                    timestamp_s=packet.timestamp_s,
                    alert_type="CRC_TAMPER",
                    severity="CRITICAL",
                    src_id=packet.src_id,
                    detail=(
                        f"CRC bütünlük doğrulaması başarısız "
                        f"(seq={packet.seq}, msg_type={packet.msg_type})."
                    ),
                )
            )

        is_authorized = packet.src_id in self.authorized_ids
        if not is_authorized:
            alerts.append(
                CyberAlert(
                    timestamp_s=packet.timestamp_s,
                    alert_type="UNAUTHORIZED_SRC",
                    severity="CRITICAL",
                    src_id=packet.src_id,
                    detail=f"Yetkisiz kaynak düğüm kimliği: src_id={packet.src_id}.",
                )
            )

        window = self._rate_windows.setdefault(packet.src_id, deque())
        cutoff = packet.timestamp_s - 1.0
        while window and window[0] <= cutoff:
            window.popleft()
        window.append(packet.timestamp_s)

        is_flood = len(window) > self.max_rate_hz
        if is_flood:
            alerts.append(
                CyberAlert(
                    timestamp_s=packet.timestamp_s,
                    alert_type="FLOOD_DOS",
                    severity="HIGH",
                    src_id=packet.src_id,
                    detail=(
                        f"Paket hızı eşiği aşıldı: 1.0 s pencerede {len(window)} paket "
                        f"(eşik={self.max_rate_hz:.1f} Hz)."
                    ),
                )
            )

        if crc_ok and is_authorized:
            prev_seq = self._last_seq.get(packet.src_id)
            is_replay = prev_seq is not None and packet.seq <= prev_seq
            if is_replay:
                alerts.append(
                    CyberAlert(
                        timestamp_s=packet.timestamp_s,
                        alert_type="REPLAY_ATTACK",
                        severity="HIGH",
                        src_id=packet.src_id,
                        detail=(
                            f"Tekrar (replay) sıra numarası: gelen seq={packet.seq} <= "
                            f"son geçerli seq={prev_seq}."
                        ),
                    )
                )
            else:
                is_gps_spoof = False
                prev_pos = self._last_pos.get(packet.src_id)
                if prev_pos is not None:
                    prev_t, prev_lat, prev_lon, prev_alt = prev_pos
                    dt = packet.timestamp_s - prev_t
                    if dt > 0.0:
                        horiz_m = _haversine_m(prev_lat, prev_lon, packet.lat, packet.lon)
                        vert_m = abs(packet.alt_m - prev_alt)
                        dist_3d_m = math.hypot(horiz_m, vert_m)
                        speed_mps = dist_3d_m / dt
                        if speed_mps > self.max_speed_mps:
                            is_gps_spoof = True
                            alerts.append(
                                CyberAlert(
                                    timestamp_s=packet.timestamp_s,
                                    alert_type="GPS_SPOOFING",
                                    severity="CRITICAL",
                                    src_id=packet.src_id,
                                    detail=(
                                        f"Kinematik hız ihlali: {speed_mps:.1f} m/s "
                                        f"(yatay={horiz_m:.1f} m, dikey={vert_m:.1f} m, "
                                        f"dt={dt:.3f} s, eşik={self.max_speed_mps:.1f} m/s)."
                                    ),
                                )
                            )

                if not is_gps_spoof and not is_flood:
                    self._last_seq[packet.src_id] = packet.seq
                    self._last_pos[packet.src_id] = (
                        packet.timestamp_s,
                        packet.lat,
                        packet.lon,
                        packet.alt_m,
                    )

        return alerts


def simulate_tactical_cyber_attack(seed: int = 42) -> Dict[str, Any]:
    """Deterministik karma taktik Siber-EH saldırı akışı üretir ve IDS başarımını ölçer.

    Normal uçuş telemetrisi arasına CRC bozma, yetkisiz düğüm, tekrar (replay),
    GNSS konum aldatma (spoofing) ve taşma (DoS) paketleri enjekte edilir.
    """
    rng = random.Random(seed)
    authorized_ids = [101, 102, 103]
    ids = TacticalIDS(authorized_ids=authorized_ids, max_speed_mps=85.0, max_rate_hz=25.0)
    msg_types = ("HEARTBEAT", "GLOBAL_POSITION_INT", "ATTITUDE")

    # (packet, is_malicious) çiftleri ve kararlı sıralama anahtarı
    stream: List[Tuple[float, int, PacketRecord, bool]] = []
    order_idx = 0

    def _push(pkt: PacketRecord, malicious: bool) -> None:
        nonlocal order_idx
        stream.append((pkt.timestamp_s, order_idx, pkt, malicious))
        order_idx += 1

    # 1. Normal uçuş akışı: düğüm 101 ve 102 (10 Hz, 20 s), düğüm 103 (20 Hz, 18 s)
    base_coords = {
        101: (39.9200, 32.8500, 1200.0),
        102: (39.9350, 32.8650, 1350.0),
        103: (39.9100, 32.8400, 1100.0),
    }

    for node_id in (101, 102):
        lat0, lon0, alt0 = base_coords[node_id]
        for step in range(200):
            t = round(step * 0.1, 4)
            pkt = PacketRecord(
                timestamp_s=t,
                src_id=node_id,
                seq=step + 1,
                msg_type=msg_types[step % len(msg_types)],
                payload_len=48,
                lat=lat0 + step * 1.2e-5 + rng.uniform(-1e-6, 1e-6),
                lon=lon0 + step * 1.0e-5 + rng.uniform(-1e-6, 1e-6),
                alt_m=alt0 + step * 0.15 + rng.uniform(-0.05, 0.05),
                crc_valid=True,
            )
            _push(pkt, False)

    lat103, lon103, alt103 = base_coords[103]
    for step in range(360):
        t = round(step * 0.05, 4)
        pkt = PacketRecord(
            timestamp_s=t,
            src_id=103,
            seq=step + 1,
            msg_type=msg_types[step % len(msg_types)],
            payload_len=48,
            lat=lat103 + step * 6.0e-6,
            lon=lon103 + step * 5.0e-6,
            alt_m=alt103 + step * 0.08,
            crc_valid=True,
        )
        _push(pkt, False)

    # 2. CRC bozma saldırısı (30 paket)
    for i in range(30):
        t = round(1.02 + i * 0.5, 4)
        node_id = 101 if i % 2 == 0 else 102
        lat0, lon0, alt0 = base_coords[node_id]
        _push(
            PacketRecord(
                timestamp_s=t,
                src_id=node_id,
                seq=9000 + i,
                msg_type="GLOBAL_POSITION_INT",
                payload_len=48,
                lat=lat0,
                lon=lon0,
                alt_m=alt0,
                crc_valid=False,
            ),
            True,
        )

    # 3. Yetkisiz kaynak düğüm enjeksiyonu (30 paket)
    for i in range(30):
        t = round(1.23 + i * 0.5, 4)
        rogue_id = rng.choice([201, 202, 999])
        _push(
            PacketRecord(
                timestamp_s=t,
                src_id=rogue_id,
                seq=i + 1,
                msg_type="COMMAND_LONG",
                payload_len=36,
                lat=39.9250,
                lon=32.8550,
                alt_m=1250.0,
                crc_valid=True,
            ),
            True,
        )

    # 4. Tekrar (replay) saldırısı (30 paket, düğüm 101 üzerinde geçmiş sıra numaraları)
    for i in range(30):
        t = round(2.04 + i * 0.5, 4)
        step_approx = int(t / 0.1) + 1
        replayed_seq = max(1, step_approx - rng.randint(2, 6))
        lat0, lon0, alt0 = base_coords[101]
        _push(
            PacketRecord(
                timestamp_s=t,
                src_id=101,
                seq=replayed_seq,
                msg_type="GLOBAL_POSITION_INT",
                payload_len=48,
                lat=lat0 + replayed_seq * 1.2e-5,
                lon=lon0 + replayed_seq * 1.0e-5,
                alt_m=alt0 + replayed_seq * 0.15,
                crc_valid=True,
            ),
            True,
        )

    # 5. GNSS konum aldatma (GPS spoofing) saldırısı (30 paket, düğüm 102 üzerinde)
    for i in range(30):
        t = round(2.14 + i * 0.5, 4)
        lat0, lon0, alt0 = base_coords[102]
        _push(
            PacketRecord(
                timestamp_s=t,
                src_id=102,
                seq=10_000 + i,
                msg_type="GLOBAL_POSITION_INT",
                payload_len=48,
                lat=lat0 + rng.uniform(0.03, 0.08),
                lon=lon0 + rng.uniform(0.03, 0.08),
                alt_m=alt0 + rng.uniform(400.0, 900.0),
                crc_valid=True,
            ),
            True,
        )

    # 6. Taşma / DoS saldırısı (200 paket, düğüm 103 üzerinde 18.0 s sonrası yoğun patlama)
    for k in range(200):
        t = round(18.001 + k * 0.002, 4)
        _push(
            PacketRecord(
                timestamp_s=t,
                src_id=103,
                seq=361 + k,
                msg_type="HEARTBEAT",
                payload_len=16,
                lat=lat103 + 360 * 6.0e-6,
                lon=lon103 + 360 * 5.0e-6,
                alt_m=alt103 + 360 * 0.08,
                crc_valid=True,
            ),
            True,
        )

    stream.sort(key=lambda item: (item[0], item[1]))

    alert_counts: Dict[str, int] = {alert_type: 0 for alert_type in ALERT_TYPES}
    total_packets = len(stream)
    normal_packets = 0
    malicious_packets = 0
    detected_malicious_packets = 0
    false_positives = 0
    total_alerts = 0

    for _t, _idx, pkt, is_malicious in stream:
        alerts = ids.inspect(pkt)
        total_alerts += len(alerts)
        for alert in alerts:
            alert_counts[alert.alert_type] = alert_counts.get(alert.alert_type, 0) + 1

        if is_malicious:
            malicious_packets += 1
            if alerts:
                detected_malicious_packets += 1
        else:
            normal_packets += 1
            if alerts:
                false_positives += 1

    recall = detected_malicious_packets / malicious_packets if malicious_packets else 1.0
    total_flagged = detected_malicious_packets + false_positives
    precision = detected_malicious_packets / total_flagged if total_flagged else 1.0

    return {
        "seed": seed,
        "total_packets": total_packets,
        "normal_packets": normal_packets,
        "malicious_packets": malicious_packets,
        "detected_malicious_packets": detected_malicious_packets,
        "false_positives": false_positives,
        "recall": recall,
        "precision": precision,
        "total_alerts": total_alerts,
        "alert_counts": alert_counts,
    }
