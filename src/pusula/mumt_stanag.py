"""STANAG 4609 (MISB ST 0601) KLV Metadata ve Heterojen MUM-T Sürü Koordinasyonu.

Bu modül, NATO müşterek harekât birlikte çalışabilirliği (interoperability) ve
insanlı-insansız takım çalışması (Manned-Unmanned Teaming / MUM-T) için iki temel
yetenek sunar:

1. **STANAG 4609 / MISB ST 0601 UAS Datalink Local Set (KLV)**:
   - 16 baytlık Evrensel Anahtar (`06 0E 2B 34 02 0B 01 01 0E 01 03 01 01 00 00 00`),
   - ITU-T X.690 BER uzunluk kodlama/çözme (kısa ve uzun biçim),
   - Temel UAS telemetri etiketleri (Tag 2, 10, 13, 14, 15, 18, 19, 23, 24),
   - Tag 1 BCC-16 sağlama toplamı ile veri bütünlüğü ve tahrifat doğrulaması.

2. **Heterojen Çok Alanlı (Multi-Domain) MUM-T Koordinasyonu**:
   - Hava (İHA / UAV), Deniz (İDA / USV), Kara (İKA / UGV) ve İnsanlı Komuta-Kontrol
     (Manned C2) unsurlarının yetenek, mesafe, dayanım (endurance) ve iş yüküne göre
     görevlendirilmesi,
   - Platform kaybı / arıza durumunda otonom görev yeniden tahsisi (`reallocate_on_failure`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import struct
from typing import Dict, List, Mapping, Sequence, Tuple

import numpy as np

# MISB ST 0601 UAS Datalink Local Set 16-bayt Evrensel Anahtar (SMPTE 336M)
UAS_DATALINK_LOCAL_SET_KEY: bytes = bytes.fromhex(
    "060E2B34020B01010E01030101000000"
)

# MISB ST 0601 Etiket Kimlikleri
TAG_CHECKSUM: int = 1
TAG_PRECISION_TIMESTAMP: int = 2
TAG_PLATFORM_DESIGNATION: int = 10
TAG_SENSOR_LATITUDE: int = 13
TAG_SENSOR_LONGITUDE: int = 14
TAG_SENSOR_TRUE_ALTITUDE: int = 15
TAG_SENSOR_REL_AZIMUTH: int = 18
TAG_SENSOR_REL_ELEVATION: int = 19
TAG_FRAME_CENTER_LATITUDE: int = 23
TAG_FRAME_CENTER_LONGITUDE: int = 24

_INT32_MAX: int = 2_147_483_647  # (2^31 - 1)
_INT32_ERROR_SENTINEL: int = -2_147_483_648  # 0x80000000 (MISB geçersiz değer)
_UINT32_MAX: int = 4_294_967_295  # (2^32 - 1)
_UINT16_MAX: int = 65_535  # (2^16 - 1)
_ALT_MIN_M: float = -900.0
_ALT_MAX_M: float = 19_000.0
_ALT_SPAN_M: float = _ALT_MAX_M - _ALT_MIN_M  # 19900.0 m


def misb_bcc16(data: bytes) -> int:
    """MISB ST 0601 Bölüm 8.2 uyumlu 16-bit BCC-16 sağlama toplamını hesaplar.

    Evrensel Anahtarın ilk baytından başlayarak Tag 1'in etiket (`0x01`) ve
    uzunluk (`0x02`) baytları dâhil tüm baytlar 16-bit big-endian kelime
    toplamı (mod 65536) şeklinde toplanır.
    """
    bcc = 0
    for idx, byte in enumerate(data):
        bcc = (bcc + (byte << (8 * ((idx + 1) % 2)))) & 0xFFFF
    return bcc


def encode_ber_length(length: int) -> bytes:
    """ITU-T X.690 / SMPTE 336M BER uzunluk kodlaması (kısa ve uzun biçim)."""
    if length < 0:
        raise ValueError(f"BER uzunluğu negatif olamaz: {length}")
    if length < 0x80:
        return bytes([length])
    byte_count = (length.bit_length() + 7) // 8
    if byte_count > 126:
        raise ValueError(f"BER uzunluğu çok büyük: {length}")
    return bytes([0x80 | byte_count]) + length.to_bytes(byte_count, byteorder="big")


def decode_ber_length(data: bytes, offset: int = 0) -> Tuple[int, int]:
    """BER kodlu uzunluğu çözer ve `(uzunluk, yeni_ofset)` döndürür."""
    if offset >= len(data):
        raise ValueError("BER uzunluk baytı eksik (tampon sonuna ulaşıldı).")
    first = data[offset]
    offset += 1
    if first < 0x80:
        return first, offset
    num_bytes = first & 0x7F
    if num_bytes == 0:
        raise ValueError("Belirsiz (indefinite) BER uzunluğu KLV için geçersizdir.")
    if offset + num_bytes > len(data):
        raise ValueError(
            f"BER uzunluk alanı kesilmiş: beklenen {num_bytes} bayt, "
            f"kalan {len(data) - offset} bayt."
        )
    length = int.from_bytes(data[offset : offset + num_bytes], byteorder="big")
    return length, offset + num_bytes


def _encode_tlv(tag: int, value: bytes) -> bytes:
    if not (0 < tag < 0x80):
        raise ValueError(f"Desteklenmeyen yerel etiket kimliği: {tag}")
    return bytes([tag]) + encode_ber_length(len(value)) + value


def _scale_signed_int32(value: float, max_abs: float, field_name: str) -> bytes:
    if not (-max_abs <= value <= max_abs):
        raise ValueError(
            f"{field_name} [-{max_abs}, +{max_abs}] aralığında olmalıdır: {value}"
        )
    scaled = int(round((value / max_abs) * _INT32_MAX))
    scaled = max(-_INT32_MAX, min(_INT32_MAX, scaled))
    return struct.pack("!i", scaled)


def _unscale_signed_int32(raw: bytes, max_abs: float, field_name: str) -> float:
    if len(raw) != 4:
        raise ValueError(
            f"{field_name} için 4 bayt bekleniyor, alınan: {len(raw)} bayt."
        )
    (scaled,) = struct.unpack("!i", raw)
    if scaled == _INT32_ERROR_SENTINEL:
        raise ValueError(f"{field_name} MISB hata/geçersiz işaretçisi (0x80000000) içeriyor.")
    return (scaled / float(_INT32_MAX)) * max_abs


@dataclass(frozen=True)
class MISB0601Packet:
    """STANAG 4609 / MISB ST 0601 UAS Datalink Local Set telemetri paketi."""

    timestamp_us: int
    sensor_lat_deg: float
    sensor_lon_deg: float
    sensor_alt_m: float
    gimbal_azimuth_deg: float
    gimbal_elevation_deg: float
    frame_center_lat_deg: float
    frame_center_lon_deg: float
    platform_designation: str = "SAYZEK-IHA-01"


def encode_klv(packet: MISB0601Packet) -> bytes:
    """`MISB0601Packet` verisini STANAG 4609 / MISB ST 0601 KLV bayt dizisine kodlar.

    Paket yapısı:
        16-bayt Evrensel Anahtar + BER Toplam Uzunluk +
        TLV Öğeleri (Tag 2, 10, 13, 14, 15, 18, 19, 23, 24) +
        Tag 1 BCC-16 Sağlama Toplamı (4 bayt: `0x01 0x02 <hi> <lo>`).
    """
    if not (0 <= packet.timestamp_us <= 0xFFFFFFFFFFFFFFFF):
        raise ValueError(
            f"timestamp_us 0..2^64-1 aralığında olmalıdır: {packet.timestamp_us}"
        )
    if not (_ALT_MIN_M <= packet.sensor_alt_m <= _ALT_MAX_M):
        raise ValueError(
            f"sensor_alt_m [{_ALT_MIN_M}, {_ALT_MAX_M}] m aralığında olmalıdır: "
            f"{packet.sensor_alt_m}"
        )
    if not (0.0 <= packet.gimbal_azimuth_deg <= 360.0):
        raise ValueError(
            f"gimbal_azimuth_deg [0, 360] derece aralığında olmalıdır: "
            f"{packet.gimbal_azimuth_deg}"
        )

    platform_bytes = packet.platform_designation.encode("utf-8")
    alt_scaled = int(
        round(((packet.sensor_alt_m - _ALT_MIN_M) / _ALT_SPAN_M) * _UINT16_MAX)
    )
    alt_scaled = max(0, min(_UINT16_MAX, alt_scaled))

    az_scaled = int(round((packet.gimbal_azimuth_deg / 360.0) * _UINT32_MAX))
    az_scaled = max(0, min(_UINT32_MAX, az_scaled))

    tlv_items = b"".join(
        [
            _encode_tlv(TAG_PRECISION_TIMESTAMP, struct.pack("!Q", packet.timestamp_us)),
            _encode_tlv(TAG_PLATFORM_DESIGNATION, platform_bytes),
            _encode_tlv(
                TAG_SENSOR_LATITUDE,
                _scale_signed_int32(packet.sensor_lat_deg, 90.0, "sensor_lat_deg"),
            ),
            _encode_tlv(
                TAG_SENSOR_LONGITUDE,
                _scale_signed_int32(packet.sensor_lon_deg, 180.0, "sensor_lon_deg"),
            ),
            _encode_tlv(TAG_SENSOR_TRUE_ALTITUDE, struct.pack("!H", alt_scaled)),
            _encode_tlv(TAG_SENSOR_REL_AZIMUTH, struct.pack("!I", az_scaled)),
            _encode_tlv(
                TAG_SENSOR_REL_ELEVATION,
                _scale_signed_int32(
                    packet.gimbal_elevation_deg, 180.0, "gimbal_elevation_deg"
                ),
            ),
            _encode_tlv(
                TAG_FRAME_CENTER_LATITUDE,
                _scale_signed_int32(
                    packet.frame_center_lat_deg, 90.0, "frame_center_lat_deg"
                ),
            ),
            _encode_tlv(
                TAG_FRAME_CENTER_LONGITUDE,
                _scale_signed_int32(
                    packet.frame_center_lon_deg, 180.0, "frame_center_lon_deg"
                ),
            ),
        ]
    )

    # Tag 1 (Checksum) 4 bayt yer kaplar: 0x01 (tag) + 0x02 (length) + 2-bayt BCC-16
    checksum_header = bytes([TAG_CHECKSUM, 0x02])
    total_value_len = len(tlv_items) + len(checksum_header) + 2

    prefix = (
        UAS_DATALINK_LOCAL_SET_KEY
        + encode_ber_length(total_value_len)
        + tlv_items
        + checksum_header
    )
    checksum = misb_bcc16(prefix)
    return prefix + struct.pack("!H", checksum)


def decode_klv(raw: bytes) -> MISB0601Packet:
    """STANAG 4609 / MISB ST 0601 KLV bayt dizisini doğrular ve `MISB0601Packet` döner.

    Evrensel anahtar uyuşmazlığı, uzunluk hatası, eksik zorunlu etiket veya bozuk
    Tag 1 BCC-16 sağlama toplamı durumunda `ValueError` fırlatır.
    """
    if len(raw) < len(UAS_DATALINK_LOCAL_SET_KEY) + 5:
        raise ValueError(
            f"KLV paketi geçersiz derecede kısa: {len(raw)} bayt."
        )

    if raw[:16] != UAS_DATALINK_LOCAL_SET_KEY:
        raise ValueError(
            "Geçersiz STANAG 4609 / MISB ST 0601 Evrensel Anahtarı: "
            f"{raw[:16].hex(' ').upper()}"
        )

    payload_len, payload_start = decode_ber_length(raw, offset=16)
    expected_total = payload_start + payload_len
    if expected_total != len(raw):
        raise ValueError(
            f"KLV BER uzunluk uyuşmazlığı: beklenen toplam {expected_total} bayt, "
            f"alınan {len(raw)} bayt."
        )

    # TLV öğelerini ayrıştır
    offset = payload_start
    end = expected_total
    tags: Dict[int, bytes] = {}
    last_tag: int | None = None
    checksum_value_offset: int | None = None

    while offset < end:
        tag = raw[offset]
        offset += 1
        item_len, offset = decode_ber_length(raw, offset)
        if offset + item_len > end:
            raise ValueError(
                f"Tag {tag} değeri paket sınırını aşıyor "
                f"(uzunluk={item_len}, kalan={end - offset})."
            )
        val = raw[offset : offset + item_len]
        if tag == TAG_CHECKSUM:
            checksum_value_offset = offset
        tags[tag] = val
        last_tag = tag
        offset += item_len

    # Tag 1 BCC-16 sağlama toplamı zorunlu ve yerel setin son öğesi olmalıdır
    if TAG_CHECKSUM not in tags or last_tag != TAG_CHECKSUM or checksum_value_offset is None:
        raise ValueError("KLV paketinde son öğe olarak Tag 1 (BCC-16 Checksum) bulunamadı.")

    checksum_bytes = tags[TAG_CHECKSUM]
    if len(checksum_bytes) != 2:
        raise ValueError(
            f"Tag 1 (Checksum) 2 bayt olmalıdır, alınan: {len(checksum_bytes)} bayt."
        )

    (received_bcc,) = struct.unpack("!H", checksum_bytes)
    computed_bcc = misb_bcc16(raw[:checksum_value_offset])
    if received_bcc != computed_bcc:
        raise ValueError(
            f"MISB ST 0601 BCC-16 sağlama toplamı hatası: "
            f"alınan=0x{received_bcc:04X}, hesaplanan=0x{computed_bcc:04X}."
        )

    required_tags = (
        TAG_PRECISION_TIMESTAMP,
        TAG_SENSOR_LATITUDE,
        TAG_SENSOR_LONGITUDE,
        TAG_SENSOR_TRUE_ALTITUDE,
        TAG_SENSOR_REL_AZIMUTH,
        TAG_SENSOR_REL_ELEVATION,
        TAG_FRAME_CENTER_LATITUDE,
        TAG_FRAME_CENTER_LONGITUDE,
    )
    missing = [t for t in required_tags if t not in tags]
    if missing:
        raise ValueError(f"KLV paketinde zorunlu etiketler eksik: {missing}")

    ts_bytes = tags[TAG_PRECISION_TIMESTAMP]
    if len(ts_bytes) != 8:
        raise ValueError(f"Tag 2 (Timestamp) 8 bayt olmalıdır, alınan: {len(ts_bytes)}.")
    (timestamp_us,) = struct.unpack("!Q", ts_bytes)

    alt_bytes = tags[TAG_SENSOR_TRUE_ALTITUDE]
    if len(alt_bytes) != 2:
        raise ValueError(f"Tag 15 (Altitude) 2 bayt olmalıdır, alınan: {len(alt_bytes)}.")
    (alt_raw,) = struct.unpack("!H", alt_bytes)
    sensor_alt_m = _ALT_MIN_M + (alt_raw / float(_UINT16_MAX)) * _ALT_SPAN_M

    az_bytes = tags[TAG_SENSOR_REL_AZIMUTH]
    if len(az_bytes) != 4:
        raise ValueError(f"Tag 18 (Azimuth) 4 bayt olmalıdır, alınan: {len(az_bytes)}.")
    (az_raw,) = struct.unpack("!I", az_bytes)
    gimbal_azimuth_deg = (az_raw / float(_UINT32_MAX)) * 360.0

    platform_designation = (
        tags[TAG_PLATFORM_DESIGNATION].decode("utf-8")
        if TAG_PLATFORM_DESIGNATION in tags
        else "SAYZEK-IHA-01"
    )

    return MISB0601Packet(
        timestamp_us=timestamp_us,
        sensor_lat_deg=_unscale_signed_int32(
            tags[TAG_SENSOR_LATITUDE], 90.0, "sensor_lat_deg"
        ),
        sensor_lon_deg=_unscale_signed_int32(
            tags[TAG_SENSOR_LONGITUDE], 180.0, "sensor_lon_deg"
        ),
        sensor_alt_m=sensor_alt_m,
        gimbal_azimuth_deg=gimbal_azimuth_deg,
        gimbal_elevation_deg=_unscale_signed_int32(
            tags[TAG_SENSOR_REL_ELEVATION], 180.0, "gimbal_elevation_deg"
        ),
        frame_center_lat_deg=_unscale_signed_int32(
            tags[TAG_FRAME_CENTER_LATITUDE], 90.0, "frame_center_lat_deg"
        ),
        frame_center_lon_deg=_unscale_signed_int32(
            tags[TAG_FRAME_CENTER_LONGITUDE], 180.0, "frame_center_lon_deg"
        ),
        platform_designation=platform_designation,
    )


class AssetDomain(str, Enum):
    """Müşterek çok alanlı harekât (JADO / MUM-T) platform etki alanı."""

    UAV_AIR = "UAV_AIR"  # İnsansız Hava Aracı (İHA / SİHA)
    USV_MARITIME = "USV_MARITIME"  # İnsansız Deniz Aracı (İDA)
    UGV_GROUND = "UGV_GROUND"  # İnsansız Kara Aracı (İKA)
    MANNED_C2 = "MANNED_C2"  # İnsanlı Komuta-Kontrol / Savaş Uçağı veya Gemi


@dataclass
class HeterogeneousAsset:
    """Heterojen MUM-T sürüsündeki tekil insanlı veya insansız unsur."""

    asset_id: str
    domain: AssetDomain
    position: np.ndarray  # [x, y] veya [x, y, z] metre
    capabilities: Tuple[str, ...]
    endurance_pct: float = 100.0
    alive: bool = True
    assigned_tasks: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.position = np.asarray(self.position, dtype=np.float64)
        self.capabilities = tuple(self.capabilities)


@dataclass(frozen=True)
class JointMissionTask:
    """Çok alanlı müşterek harekât görevi (yetenek gereksinimli)."""

    task_id: str
    required_capability: str
    position: np.ndarray  # [x, y] veya [x, y, z] metre
    priority: float = 1.0  # Yüksek = daha kritik görev

    def __post_init__(self) -> None:
        object.__setattr__(self, "position", np.asarray(self.position, dtype=np.float64))


class MUMTCoordinator:
    """Heterojen MUM-T (İHA + İDA + İKA + İnsanlı C2) görev tahsis koordinatörü.

    Her müşterek görevi, yalnızca gerekli yeteneğe (`required_capability`) sahip
    ve aktif (`alive=True`, yeterli dayanım) platformlar arasından mesafe,
    kalan yakıt/batarya dayanımı (`endurance_pct`) ve mevcut iş yüküne göre
    en uygun unsura atar.
    """

    def __init__(
        self,
        max_tasks_per_asset: int = 3,
        min_endurance_pct: float = 5.0,
        distance_scale_m: float = 1000.0,
    ) -> None:
        if max_tasks_per_asset <= 0:
            raise ValueError(
                f"max_tasks_per_asset pozitif olmalıdır: {max_tasks_per_asset}"
            )
        if distance_scale_m <= 0.0:
            raise ValueError(
                f"distance_scale_m pozitif olmalıdır: {distance_scale_m}"
            )
        self.max_tasks_per_asset = max_tasks_per_asset
        self.min_endurance_pct = min_endurance_pct
        self.distance_scale_m = distance_scale_m

    @staticmethod
    def _distance_m(pos_a: np.ndarray, pos_b: np.ndarray) -> float:
        """İki konum vektörü arasındaki Öklid mesafesini (m) hesaplar."""
        a = np.asarray(pos_a, dtype=np.float64)
        b = np.asarray(pos_b, dtype=np.float64)
        dim = min(a.shape[0], b.shape[0])
        return float(np.linalg.norm(a[:dim] - b[:dim]))

    def bid_score(
        self,
        asset: HeterogeneousAsset,
        task: JointMissionTask,
        current_load: int,
    ) -> float:
        """Bir platformun belirli bir müşterek görev için uygunluk (teklif) skorunu hesaplar."""
        dist = self._distance_m(asset.position, task.position)
        endurance_factor = max(asset.endurance_pct / 100.0, 0.05)
        load_penalty = 1.0 + 0.45 * current_load
        return (task.priority * 100.0 * endurance_factor) / (
            (1.0 + dist / self.distance_scale_m) * load_penalty
        )

    def allocate(
        self,
        assets: Sequence[HeterogeneousAsset],
        tasks: Sequence[JointMissionTask],
    ) -> Dict[str, str]:
        """Yetenek, mesafe ve dayanım uyumlu çok alanlı görev dağıtımı gerçekleştirir.

        Returns:
            `task_id -> asset_id` eşlemesi (uygun platform bulunamayan görevler
            sözlükte yer almaz).
        """
        for asset in assets:
            asset.assigned_tasks.clear()

        active_assets = [
            asset
            for asset in assets
            if asset.alive and asset.endurance_pct > self.min_endurance_pct
        ]
        if not active_assets:
            return {}

        sorted_tasks = sorted(
            tasks,
            key=lambda t: (-t.priority, t.task_id),
        )
        assignment: Dict[str, str] = {}

        for task in sorted_tasks:
            candidates = [
                asset
                for asset in active_assets
                if task.required_capability in asset.capabilities
                and len(asset.assigned_tasks) < self.max_tasks_per_asset
            ]
            if not candidates:
                continue

            winner = max(
                candidates,
                key=lambda asset: (
                    self.bid_score(asset, task, len(asset.assigned_tasks)),
                    asset.endurance_pct,
                    -self._distance_m(asset.position, task.position),
                    asset.asset_id,
                ),
            )
            winner.assigned_tasks.append(task.task_id)
            assignment[task.task_id] = winner.asset_id

        return assignment

    def reallocate_on_failure(
        self,
        assets: Sequence[HeterogeneousAsset],
        tasks: Sequence[JointMissionTask],
        failed_asset_id: str,
    ) -> Dict[str, str]:
        """Bir platformun kaybı / arızası sonrası görevleri hayatta kalan unsurlara yeniden dağıtır."""
        for asset in assets:
            if asset.asset_id == failed_asset_id:
                asset.alive = False
                asset.assigned_tasks.clear()
        return self.allocate(assets, tasks)

    @staticmethod
    def unassigned_tasks(
        tasks: Sequence[JointMissionTask],
        allocation: Mapping[str, str],
    ) -> List[JointMissionTask]:
        """Atanamamış (yetenek veya kapasite açığı olan) görevlerin listesini döndürür."""
        return [task for task in tasks if task.task_id not in allocation]
