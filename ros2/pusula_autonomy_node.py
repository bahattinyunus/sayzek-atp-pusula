"""SAYZEK-ATP-PUSULA — Seviye 3 (Sistem Entegratörü) ROS 2 Otonomi Düğümü.

Bu referans düğüm, EO/IR sensör füzyonu, küçük hedef tespiti, Kalman hedef
takibi, otonom gimbal PID kontrolcüsü ve GPS-Denied IMU+V-SLAM EKF modüllerini
ROS 2 (Humble/Iron) ve PX4/MAVROS konu (topic) kontratına bağlar.

ROS 2 (`rclpy`) kurulu olmayan ortamlarda da sorunsuz içe aktarılabilmesi ve
sözdizimi/mantık doğrulaması yapılabilmesi için yerleşik bir mock (yedek)
çalışma modu içerir.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from pusula.eo_ir_targeting import (
    Detection,
    GimbalPIDController,
    KalmanTargetTracker,
    SmallObjectDetector,
    TrackState,
    fuse_eo_ir,
)
from pusula.swarm_autonomy import GPSDeniedEKF

LOGGER = logging.getLogger("pusula_autonomy_node")

# ---------------------------------------------------------------------------
# ROS 2 (rclpy) Opsiyonel İçe Aktarım ve Mock (Yedek) Katmanı
# ---------------------------------------------------------------------------

try:
    import rclpy
    from rclpy.node import Node as RclpyNode
    from rclpy.qos import (
        DurabilityPolicy,
        HistoryPolicy,
        QoSProfile,
        ReliabilityPolicy,
    )
    from geometry_msgs.msg import TwistStamped, Vector3Stamped
    from sensor_msgs.msg import Image, Imu

    ROS2_AVAILABLE = True
except ImportError:  # pragma: no cover - ROS 2 olmayan ortamlarda güvenli geri dönüş
    ROS2_AVAILABLE = False

    class ReliabilityPolicy:  # type: ignore[no-redef]
        BEST_EFFORT = "BEST_EFFORT"
        RELIABLE = "RELIABLE"

    class DurabilityPolicy:  # type: ignore[no-redef]
        VOLATILE = "VOLATILE"
        TRANSIENT_LOCAL = "TRANSIENT_LOCAL"

    class HistoryPolicy:  # type: ignore[no-redef]
        KEEP_LAST = "KEEP_LAST"

    @dataclass
    class QoSProfile:  # type: ignore[no-redef]
        reliability: str = ReliabilityPolicy.BEST_EFFORT
        durability: str = DurabilityPolicy.VOLATILE
        history: str = HistoryPolicy.KEEP_LAST
        depth: int = 5

    @dataclass
    class _MockStamp:
        sec: int = 0
        nanosec: int = 0

    @dataclass
    class _MockHeader:
        stamp: _MockStamp = field(default_factory=_MockStamp)
        frame_id: str = ""

    @dataclass
    class _MockVector3:
        x: float = 0.0
        y: float = 0.0
        z: float = 0.0

    @dataclass
    class _MockTwist:
        linear: _MockVector3 = field(default_factory=_MockVector3)
        angular: _MockVector3 = field(default_factory=_MockVector3)

    @dataclass
    class Image:  # type: ignore[no-redef]
        header: _MockHeader = field(default_factory=_MockHeader)
        height: int = 0
        width: int = 0
        encoding: str = "mono8"
        step: int = 0
        data: bytes = b""

    @dataclass
    class Imu:  # type: ignore[no-redef]
        header: _MockHeader = field(default_factory=_MockHeader)
        linear_acceleration: _MockVector3 = field(default_factory=_MockVector3)
        angular_velocity: _MockVector3 = field(default_factory=_MockVector3)

    @dataclass
    class TwistStamped:  # type: ignore[no-redef]
        header: _MockHeader = field(default_factory=_MockHeader)
        twist: _MockTwist = field(default_factory=_MockTwist)

    @dataclass
    class Vector3Stamped:  # type: ignore[no-redef]
        header: _MockHeader = field(default_factory=_MockHeader)
        vector: _MockVector3 = field(default_factory=_MockVector3)

    class _MockPublisher:
        def __init__(self, topic: str, msg_type: Any, qos: QoSProfile) -> None:
            self.topic = topic
            self.msg_type = msg_type
            self.qos = qos
            self.published: List[Any] = []

        def publish(self, msg: Any) -> None:
            self.published.append(msg)

    class _MockSubscription:
        def __init__(
            self,
            topic: str,
            msg_type: Any,
            callback: Callable[[Any], None],
            qos: QoSProfile,
        ) -> None:
            self.topic = topic
            self.msg_type = msg_type
            self.callback = callback
            self.qos = qos

    class _MockTimer:
        def __init__(self, period_s: float, callback: Callable[[], None]) -> None:
            self.period_s = period_s
            self.callback = callback
            self.cancelled = False

        def cancel(self) -> None:
            self.cancelled = True

    class _MockClock:
        def now(self) -> Any:
            class _Now:
                def to_msg(self) -> _MockStamp:
                    now_ns = time.time_ns()
                    return _MockStamp(
                        sec=int(now_ns // 1_000_000_000),
                        nanosec=int(now_ns % 1_000_000_000),
                    )

            return _Now()

    class RclpyNode:  # type: ignore[no-redef]
        """rclpy.node.Node için hafif mock taban sınıfı."""

        def __init__(self, node_name: str) -> None:
            self._name = node_name
            self._publishers: Dict[str, _MockPublisher] = {}
            self._subscriptions: Dict[str, _MockSubscription] = {}
            self._timers: List[_MockTimer] = []
            self._clock = _MockClock()

        def get_name(self) -> str:
            return self._name

        def get_logger(self) -> logging.Logger:
            return LOGGER

        def get_clock(self) -> _MockClock:
            return self._clock

        def create_publisher(
            self, msg_type: Any, topic: str, qos_profile: QoSProfile
        ) -> _MockPublisher:
            pub = _MockPublisher(topic, msg_type, qos_profile)
            self._publishers[topic] = pub
            return pub

        def create_subscription(
            self,
            msg_type: Any,
            topic: str,
            callback: Callable[[Any], None],
            qos_profile: QoSProfile,
        ) -> _MockSubscription:
            sub = _MockSubscription(topic, msg_type, callback, qos_profile)
            self._subscriptions[topic] = sub
            return sub

        def create_timer(
            self, timer_period_sec: float, callback: Callable[[], None]
        ) -> _MockTimer:
            timer = _MockTimer(timer_period_sec, callback)
            self._timers.append(timer)
            return timer

        def destroy_node(self) -> None:
            for timer in self._timers:
                timer.cancel()


# ---------------------------------------------------------------------------
# Görüntü Dönüştürme Yardımcısı (cv_bridge Bağımlılığı Olmadan Saf NumPy)
# ---------------------------------------------------------------------------

def image_msg_to_gray_float(msg: Image) -> np.ndarray:
    """ROS 2 `sensor_msgs/Image` mesajını [0, 1] aralığında 2B float32 diziye çevirir."""
    h, w = int(msg.height), int(msg.width)
    if h <= 0 or w <= 0:
        raise ValueError(f"Geçersiz görüntü boyutu: ({h}, {w})")

    encoding = (msg.encoding or "mono8").lower()
    raw = bytes(msg.data)

    if encoding == "mono8":
        arr = np.frombuffer(raw, dtype=np.uint8).reshape((h, w)).astype(np.float32) / 255.0
    elif encoding == "mono16":
        arr = np.frombuffer(raw, dtype=np.uint16).reshape((h, w)).astype(np.float32) / 65535.0
    elif encoding == "32fc1":
        arr = np.frombuffer(raw, dtype=np.float32).reshape((h, w)).copy()
    elif encoding in ("rgb8", "bgr8"):
        rgb = np.frombuffer(raw, dtype=np.uint8).reshape((h, w, 3)).astype(np.float32) / 255.0
        if encoding == "bgr8":
            rgb = rgb[..., ::-1]
        arr = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    else:
        raise ValueError(f"Desteklenmeyen görüntü kodlaması: {msg.encoding}")

    return np.clip(arr, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Ana ROS 2 Otonomi Düğümü
# ---------------------------------------------------------------------------

class PusulaAutonomyNode(RclpyNode):
    """SAYZEK-ATP-PUSULA EO/IR Hedefleme ve GPS-Denied Navigasyon ROS 2 Düğümü.

    Abone Olunan Konular (Subscriptions):
        - `/camera/eo` (`sensor_msgs/msg/Image`): Gündüz Elektro-Optik kamera akışı
        - `/camera/ir` (`sensor_msgs/msg/Image`): Termal Kızılötesi kamera akışı
        - `/imu/data` (`sensor_msgs/msg/Imu`): Platform IMU ivmeölçer/jiroskop verisi

    Yayınlanan Konular (Publishers):
        - `/mavros/setpoint_velocity/cmd_vel` (`geometry_msgs/msg/TwistStamped`):
          PX4 Offboard hız komutu (en az 20 Hz heartbeat akışı)
        - `/pusula/gimbal_cmd` (`geometry_msgs/msg/Vector3Stamped`):
          Gimbal pan/tilt açısal hız komutu (deg/s) ve hedef kilit skoru
    """

    TOPIC_CAMERA_EO = "/camera/eo"
    TOPIC_CAMERA_IR = "/camera/ir"
    TOPIC_IMU_DATA = "/imu/data"
    TOPIC_MAVROS_CMD_VEL = "/mavros/setpoint_velocity/cmd_vel"
    TOPIC_GIMBAL_CMD = "/pusula/gimbal_cmd"

    def __init__(
        self,
        frame_width: int = 128,
        frame_height: int = 128,
        thermal_weight: float = 0.55,
        control_rate_hz: float = 20.0,
        max_ground_speed_mps: float = 8.0,
    ) -> None:
        super().__init__("pusula_autonomy_node")

        self.frame_width = frame_width
        self.frame_height = frame_height
        self.thermal_weight = thermal_weight
        self.control_dt = 1.0 / max(control_rate_hz, 1.0)
        self.max_ground_speed_mps = max_ground_speed_mps

        # Çekirdek PUSULA algoritmaları
        self.detector = SmallObjectDetector(threshold_sigma=4.0, nms_radius=5)
        self.tracker = KalmanTargetTracker(max_distance_px=18.0, max_missed=4)
        self.gimbal_pid = GimbalPIDController(
            frame_width=frame_width,
            frame_height=frame_height,
        )
        self.ekf = GPSDeniedEKF()

        # Çalışma zamanı sensör tamponları ve durum değişkenleri
        self._latest_eo: Optional[np.ndarray] = None
        self._latest_ir: Optional[np.ndarray] = None
        self._last_imu_time_s: Optional[float] = None
        self._last_vision_time_s: Optional[float] = None
        self._active_track: Optional[TrackState] = None
        self._last_target_score: float = 0.0
        self._last_gimbal_cmd: Tuple[float, float] = (0.0, 0.0)

        # Taktik DDS QoS Profilleri
        # Sensörler: Yüksek frekanslı veri akışında eski paket beklemesini önlemek için Best-Effort
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=5,
        )
        # Komutlar: Gimbal ve uçuş kontrolcü komutları için deterministik kuyruk
        command_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10,
        )

        # Abonelikler
        self.sub_eo = self.create_subscription(
            Image, self.TOPIC_CAMERA_EO, self._on_eo_image, sensor_qos
        )
        self.sub_ir = self.create_subscription(
            Image, self.TOPIC_CAMERA_IR, self._on_ir_image, sensor_qos
        )
        self.sub_imu = self.create_subscription(
            Imu, self.TOPIC_IMU_DATA, self._on_imu, sensor_qos
        )

        # Yayıncılar
        self.pub_cmd_vel = self.create_publisher(
            TwistStamped, self.TOPIC_MAVROS_CMD_VEL, command_qos
        )
        self.pub_gimbal = self.create_publisher(
            Vector3Stamped, self.TOPIC_GIMBAL_CMD, command_qos
        )

        # PX4 Offboard modu için düzenli (varsayılan 20 Hz) kontrol/heartbeat zamanlayıcısı
        self.control_timer = self.create_timer(self.control_dt, self._on_control_tick)

        mode_label = "ROS2/rclpy" if ROS2_AVAILABLE else "MOCK (rclpy kurulu değil)"
        self.get_logger().info(
            f"PusulaAutonomyNode başlatıldı [{mode_label}] | "
            f"Kontrol döngüsü: {control_rate_hz:.1f} Hz"
        )

    # ------------------------------------------------------------------
    # Sensör Geri Çağırma (Callback) Fonksiyonları
    # ------------------------------------------------------------------

    def _on_eo_image(self, msg: Image) -> None:
        try:
            self._latest_eo = image_msg_to_gray_float(msg)
        except ValueError as exc:
            self.get_logger().warning(f"EO görüntü hatası: {exc}")
            return
        self._process_eo_ir_pipeline()

    def _on_ir_image(self, msg: Image) -> None:
        try:
            self._latest_ir = image_msg_to_gray_float(msg)
        except ValueError as exc:
            self.get_logger().warning(f"IR görüntü hatası: {exc}")
            return
        self._process_eo_ir_pipeline()

    def _on_imu(self, msg: Imu) -> None:
        now_s = time.monotonic()
        if self._last_imu_time_s is None:
            dt = self.control_dt
        else:
            dt = float(np.clip(now_s - self._last_imu_time_s, 1e-3, 0.25))
        self._last_imu_time_s = now_s

        accel_xy = np.array(
            [msg.linear_acceleration.x, msg.linear_acceleration.y],
            dtype=np.float64,
        )
        self.ekf.predict_imu(accel_xy, dt)

    # ------------------------------------------------------------------
    # EO/IR Füzyon, Hedef Tespiti, Kalman Takip ve Gimbal PID Hattı
    # ------------------------------------------------------------------

    def _process_eo_ir_pipeline(self) -> Optional[Tuple[float, float]]:
        if self._latest_eo is None or self._latest_ir is None:
            return None
        if self._latest_eo.shape != self._latest_ir.shape:
            self.get_logger().warning(
                f"EO {self._latest_eo.shape} ve IR {self._latest_ir.shape} boyutları uyuşmuyor."
            )
            return None

        now_s = time.monotonic()
        dt = (
            self.control_dt
            if self._last_vision_time_s is None
            else float(np.clip(now_s - self._last_vision_time_s, 1e-3, 0.5))
        )
        self._last_vision_time_s = now_s

        # 1. Sensör Füzyonu (EO + IR)
        fused = fuse_eo_ir(
            self._latest_eo,
            self._latest_ir,
            thermal_weight=self.thermal_weight,
        )

        # Çerçeve boyutu değiştiyse gimbal optik merkezini güncelle
        h, w = fused.shape
        if w != self.frame_width or h != self.frame_height:
            self.frame_width, self.frame_height = w, h
            self.gimbal_pid.cx = w / 2.0
            self.gimbal_pid.cy = h / 2.0

        # 2. Küçük ve Uzak Hedef Tespiti
        detections: List[Detection] = self.detector.detect(fused)
        self._last_target_score = detections[0].score if detections else 0.0

        # 3. Çoklu Hedef Kalman Takibi
        tracks = self.tracker.step(detections, dt=dt)
        if not tracks:
            self._active_track = None
            self._last_gimbal_cmd = (0.0, 0.0)
            self._publish_gimbal_cmd(0.0, 0.0, 0.0)
            return self._last_gimbal_cmd

        # En kararlı (en yüksek isabetli) hedefi birincil kilit olarak seç
        primary = max(tracks, key=lambda tr: (tr.hits, -tr.missed))
        self._active_track = primary

        # 4. Otonom Gimbal PID Yönlendirme Komutu
        pan_rate, tilt_rate = self.gimbal_pid.compute_command(
            primary.x, primary.y, dt=dt
        )
        self._last_gimbal_cmd = (pan_rate, tilt_rate)
        self._publish_gimbal_cmd(pan_rate, tilt_rate, self._last_target_score)
        return self._last_gimbal_cmd

    # ------------------------------------------------------------------
    # PX4 Offboard Hız Komutu ve Gimbal Yayını
    # ------------------------------------------------------------------

    def _publish_gimbal_cmd(
        self, pan_rate_deg_s: float, tilt_rate_deg_s: float, target_score: float
    ) -> None:
        msg = Vector3Stamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "gimbal_optical_frame"
        msg.vector.x = float(pan_rate_deg_s)
        msg.vector.y = float(tilt_rate_deg_s)
        msg.vector.z = float(target_score)
        self.pub_gimbal.publish(msg)

    def _on_control_tick(self) -> None:
        """PX4 Offboard modu için kesintisiz (20 Hz) hız komutu yayınlar."""
        cmd = TwistStamped()
        cmd.header.stamp = self.get_clock().now().to_msg()
        cmd.header.frame_id = "base_link"

        if self._active_track is not None:
            # Görüş hattı (LoS) hatasına orantılı takip hızı + EKF hız sönümlemesi
            err_x = (self._active_track.x - self.gimbal_pid.cx) / max(self.gimbal_pid.cx, 1.0)
            err_y = (self._active_track.y - self.gimbal_pid.cy) / max(self.gimbal_pid.cy, 1.0)

            vx_des = float(np.clip(-err_y * self.max_ground_speed_mps, -self.max_ground_speed_mps, self.max_ground_speed_mps))
            vy_des = float(np.clip(-err_x * self.max_ground_speed_mps, -self.max_ground_speed_mps, self.max_ground_speed_mps))
            yaw_rate_rad_s = float(np.deg2rad(self._last_gimbal_cmd[0]))

            cmd.twist.linear.x = vx_des
            cmd.twist.linear.y = vy_des
            cmd.twist.linear.z = 0.0
            cmd.twist.angular.z = yaw_rate_rad_s
        else:
            # Hedef kilidi yoksa EKF kestirilen hızı sönümleyerek güvenli asılı kalma (hover)
            vx_est, vy_est = float(self.ekf.x[2]), float(self.ekf.x[3])
            cmd.twist.linear.x = float(np.clip(-0.25 * vx_est, -1.5, 1.5))
            cmd.twist.linear.y = float(np.clip(-0.25 * vy_est, -1.5, 1.5))
            cmd.twist.linear.z = 0.0
            cmd.twist.angular.z = 0.0

        self.pub_cmd_vel.publish(cmd)

    def update_visual_odometry_pose(self, x_m: float, y_m: float) -> np.ndarray:
        """Harici V-SLAM düğümünden gelen konum ölçümü ile GPS-Denied EKF'yi günceller."""
        return self.ekf.update_visual_odometry(np.array([x_m, y_m], dtype=np.float64))


# ---------------------------------------------------------------------------
# Mock Doğrulama ve Ana Giriş Noktası
# ---------------------------------------------------------------------------

def run_mock_smoke_test() -> Dict[str, Any]:
    """ROS 2 kurulu olmadan düğümün uçtan uca akışını sentetik EO/IR ve IMU verisiyle test eder."""
    node = PusulaAutonomyNode(frame_width=64, frame_height=64)

    # Sentetik EO ve IR kareleri (hedef (44, 22) piksel konumunda sıcak nokta)
    rng = np.random.default_rng(7)
    eo = np.clip(rng.normal(0.35, 0.04, size=(64, 64)), 0.0, 1.0)
    ir = np.clip(rng.normal(0.20, 0.03, size=(64, 64)), 0.0, 1.0)
    eo[21:24, 43:46] = 0.90
    ir[21:24, 43:46] = 0.98

    eo_msg = Image(
        height=64,
        width=64,
        encoding="mono8",
        step=64,
        data=(eo * 255).astype(np.uint8).tobytes(),
    )
    ir_msg = Image(
        height=64,
        width=64,
        encoding="mono8",
        step=64,
        data=(ir * 255).astype(np.uint8).tobytes(),
    )
    imu_msg = Imu()
    imu_msg.linear_acceleration.x = 0.4
    imu_msg.linear_acceleration.y = -0.2

    node._on_imu(imu_msg)
    node._on_eo_image(eo_msg)
    node._on_ir_image(ir_msg)
    node._on_control_tick()

    summary = {
        "ros2_available": ROS2_AVAILABLE,
        "active_track": node._active_track,
        "gimbal_cmd_deg_s": node._last_gimbal_cmd,
        "ekf_state": node.ekf.x.tolist(),
    }
    node.destroy_node()
    return summary


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        description="SAYZEK-ATP-PUSULA ROS 2 EO/IR + GPS-Denied Otonomi Düğümü"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="ROS 2 (rclpy) olmadan sentetik veriyle tek adımlık doğrulama çalıştırır.",
    )
    args, _ = parser.parse_known_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="[%(levelname)s] [%(name)s]: %(message)s",
    )

    if args.mock or not ROS2_AVAILABLE:
        result = run_mock_smoke_test()
        LOGGER.info(
            "Mock doğrulama tamamlandı | track=%s | gimbal=(%.2f, %.2f) deg/s | ekf=%s",
            result["active_track"],
            result["gimbal_cmd_deg_s"][0],
            result["gimbal_cmd_deg_s"][1],
            [round(v, 3) for v in result["ekf_state"]],
        )
        return

    rclpy.init(args=argv)
    node = PusulaAutonomyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
