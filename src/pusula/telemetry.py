"""SAYZEK-ATP-PUSULA: Taktik Telemetri Çerçeveleme (CRC-16) ve RF Hat Bütçesi Analizi.

Bu modül, düşük bant genişlikli / çekişmeli RF taktik veri bağları için:
  - CRC-16/CCITT-FALSE bütünlük doğrulaması,
  - Kompakt ikili (binary) telemetri çerçevesi kodlama/çözme (`TelemetryFrame`),
  - Friis serbest uzay yol kaybı (FSPL), termal gürültü tabanı ve karıştırma
    altında SNR/SINR hat bütçesi hesaplaması (`compute_tactical_link_budget`)
sağlar.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import struct

FRAME_MAGIC: bytes = b"\xAA\x55"
FRAME_VERSION: int = 1

# Ağ bayt sırası (big-endian):
# magic(2s), version(B), sys_id(H), seq(I), lat(d), lon(d),
# alt_m(f), battery_pct(f), mode(B), timestamp_ms(Q)
_PAYLOAD_STRUCT = struct.Struct("!2sBHIddffBQ")
_CRC_STRUCT = struct.Struct("!H")
FRAME_SIZE_BYTES: int = _PAYLOAD_STRUCT.size + _CRC_STRUCT.size


def crc16_ccitt(data: bytes, init: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE (polinom 0x1021, başlangıç 0xFFFF) sağlama toplamı hesaplar."""
    crc = init & 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


@dataclass(frozen=True)
class TelemetryFrame:
    """Taktik İHA / insansız platform kompakt ikili telemetri çerçevesi."""

    sys_id: int
    seq: int
    lat: float
    lon: float
    alt_m: float
    battery_pct: float
    mode: int
    timestamp_ms: int

    def encode(self) -> bytes:
        """Çerçeveyi kompakt ikili biçime dönüştürür ve sonuna CRC-16 ekler."""
        if not (0 <= self.sys_id <= 0xFFFF):
            raise ValueError(f"sys_id 0..65535 aralığında olmalıdır: {self.sys_id}")
        if not (0 <= self.seq <= 0xFFFFFFFF):
            raise ValueError(f"seq 0..4294967295 aralığında olmalıdır: {self.seq}")
        if not (0 <= self.mode <= 0xFF):
            raise ValueError(f"mode 0..255 aralığında olmalıdır: {self.mode}")
        if not (0 <= self.timestamp_ms <= 0xFFFFFFFFFFFFFFFF):
            raise ValueError(f"timestamp_ms geçersiz: {self.timestamp_ms}")

        payload = _PAYLOAD_STRUCT.pack(
            FRAME_MAGIC,
            FRAME_VERSION,
            self.sys_id,
            self.seq,
            self.lat,
            self.lon,
            self.alt_m,
            self.battery_pct,
            self.mode,
            self.timestamp_ms,
        )
        crc = crc16_ccitt(payload)
        return payload + _CRC_STRUCT.pack(crc)

    @classmethod
    def decode(cls, raw: bytes) -> TelemetryFrame:
        """İkili çerçeveyi başlık ve CRC-16 doğrulaması yaparak çözer.

        Başlık uyuşmazlığı, uzunluk hatası veya bozuk CRC durumunda `ValueError` fırlatır.
        """
        if len(raw) != FRAME_SIZE_BYTES:
            raise ValueError(
                f"Geçersiz çerçeve uzunluğu: {len(raw)} bayt (beklenen {FRAME_SIZE_BYTES})."
            )

        payload = raw[:-2]
        (received_crc,) = _CRC_STRUCT.unpack(raw[-2:])
        computed_crc = crc16_ccitt(payload)

        if payload[:2] != FRAME_MAGIC:
            raise ValueError(
                f"Geçersiz çerçeve başlığı (magic): {payload[:2]!r} "
                f"(beklenen {FRAME_MAGIC!r})."
            )
        if payload[2] != FRAME_VERSION:
            raise ValueError(
                f"Desteklenmeyen çerçeve sürümü: {payload[2]} (beklenen {FRAME_VERSION})."
            )
        if received_crc != computed_crc:
            raise ValueError(
                f"CRC-16 doğrulama hatası: alınan=0x{received_crc:04X}, "
                f"hesaplanan=0x{computed_crc:04X}."
            )

        (
            _magic,
            _version,
            sys_id,
            seq,
            lat,
            lon,
            alt_m,
            battery_pct,
            mode,
            timestamp_ms,
        ) = _PAYLOAD_STRUCT.unpack(payload)

        return cls(
            sys_id=sys_id,
            seq=seq,
            lat=lat,
            lon=lon,
            alt_m=alt_m,
            battery_pct=battery_pct,
            mode=mode,
            timestamp_ms=timestamp_ms,
        )


@dataclass(frozen=True)
class LinkBudgetResult:
    """Friis RF hat bütçesi ve karıştırma (jamming) analiz sonucu."""

    distance_km: float
    freq_mhz: float
    fspl_db: float
    rx_power_dbm: float
    noise_floor_dbm: float
    snr_db: float
    jammer_rx_power_dbm: float | None
    sinr_db: float
    link_margin_db: float
    status: str


def _fspl_db(distance_km: float, freq_mhz: float) -> float:
    """Friis serbest uzay yol kaybı (dB): 20*log10(d_km) + 20*log10(f_MHz) + 32.44."""
    return 20.0 * math.log10(distance_km) + 20.0 * math.log10(freq_mhz) + 32.44


def compute_tactical_link_budget(
    distance_km: float,
    freq_mhz: float,
    tx_power_dbm: float,
    tx_gain_dbi: float,
    rx_gain_dbi: float,
    jammer_power_dbm: float | None = None,
    jammer_distance_km: float | None = None,
    *,
    bandwidth_hz: float = 1_000_000.0,
    noise_figure_db: float = 5.0,
    required_snr_db: float = 10.0,
    jammer_gain_dbi: float = 0.0,
) -> LinkBudgetResult:
    """Temiz veya karıştırma altındaki taktik RF veri bağı hat bütçesini hesaplar.

    Parametreler:
        distance_km: Verici-alıcı mesafesi (km, > 0).
        freq_mhz: Taşıyıcı frekans (MHz, > 0).
        tx_power_dbm: Verici çıkış gücü (dBm).
        tx_gain_dbi: Verici anten kazancı (dBi).
        rx_gain_dbi: Alıcı anten kazancı (dBi).
        jammer_power_dbm: İsteğe bağlı karıştırıcı çıkış gücü (dBm).
        jammer_distance_km: İsteğe bağlı karıştırıcı-alıcı mesafesi (km, > 0).
        bandwidth_hz: Alıcı bant genişliği (Hz, varsayılan 1 MHz).
        noise_figure_db: Alıcı gürültü katsayısı (dB, varsayılan 5 dB).
        required_snr_db: Minimum demodülasyon SNR/SINR eşiği (dB, varsayılan 10 dB).
        jammer_gain_dbi: Karıştırıcı anten kazancı (dBi, varsayılan 0 dBi).
    """
    if distance_km <= 0.0:
        raise ValueError(f"distance_km pozitif olmalıdır: {distance_km}")
    if freq_mhz <= 0.0:
        raise ValueError(f"freq_mhz pozitif olmalıdır: {freq_mhz}")
    if bandwidth_hz <= 0.0:
        raise ValueError(f"bandwidth_hz pozitif olmalıdır: {bandwidth_hz}")

    if (jammer_power_dbm is None) != (jammer_distance_km is None):
        raise ValueError(
            "jammer_power_dbm ve jammer_distance_km birlikte sağlanmalıdır."
        )
    if jammer_distance_km is not None and jammer_distance_km <= 0.0:
        raise ValueError(
            f"jammer_distance_km pozitif olmalıdır: {jammer_distance_km}"
        )

    fspl = _fspl_db(distance_km, freq_mhz)
    rx_power_dbm = tx_power_dbm + tx_gain_dbi + rx_gain_dbi - fspl
    noise_floor_dbm = -174.0 + 10.0 * math.log10(bandwidth_hz) + noise_figure_db
    snr_db = rx_power_dbm - noise_floor_dbm

    jammer_rx_power_dbm: float | None = None
    if jammer_power_dbm is not None and jammer_distance_km is not None:
        jammer_fspl = _fspl_db(jammer_distance_km, freq_mhz)
        jammer_rx_power_dbm = (
            jammer_power_dbm + jammer_gain_dbi + rx_gain_dbi - jammer_fspl
        )
        noise_mw = 10.0 ** (noise_floor_dbm / 10.0)
        jammer_mw = 10.0 ** (jammer_rx_power_dbm / 10.0)
        interference_plus_noise_dbm = 10.0 * math.log10(noise_mw + jammer_mw)
        sinr_db = rx_power_dbm - interference_plus_noise_dbm
    else:
        sinr_db = snr_db

    link_margin_db = sinr_db - required_snr_db

    if link_margin_db >= 10.0:
        status = "ROBUST"
    elif link_margin_db >= 0.0:
        status = "DEGRADED"
    else:
        status = "LINK_LOST"

    return LinkBudgetResult(
        distance_km=distance_km,
        freq_mhz=freq_mhz,
        fspl_db=fspl,
        rx_power_dbm=rx_power_dbm,
        noise_floor_dbm=noise_floor_dbm,
        snr_db=snr_db,
        jammer_rx_power_dbm=jammer_rx_power_dbm,
        sinr_db=sinr_db,
        link_margin_db=link_margin_db,
        status=status,
    )
