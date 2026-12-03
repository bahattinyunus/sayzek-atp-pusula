"""3. Sürü Zekası (Swarm Robotics) ve Dağıtık Otonomi Modülü.

Merkeziyetsiz konsensüs tabanlı görev paylaşımı (hata toleranslı / fault-tolerant)
ve GPS-Denied (kör) navigasyon için IMU + Görsel Odometri (V-SLAM) Extended Kalman
Filter (EKF) sensör füzyonu içerir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np


@dataclass
class SwarmAgent:
    """Sürü içerisindeki otonom platform (İHA/İDA/İKA)."""

    agent_id: str
    position: np.ndarray  # [x, y] metre
    battery_pct: float = 100.0
    alive: bool = True
    assigned_tasks: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class MissionTask:
    """Sürüye atanacak taktik görev (keşif, röle, hedef gözetleme vb.)."""

    task_id: str
    position: np.ndarray  # [x, y] metre
    priority: float = 1.0  # Yüksek = daha kritik


class DecentralizedConsensusAllocator:
    """Merkezi sunucu olmadan açık artırma/konsensüs tabanlı dağıtık görev tahsis algoritması.

    Sürüden bir veya daha fazla ajan devre dışı kaldığında (alive=False), kalan ajanlar
    görevleri batarya, mesafe ve öncelik skoruna göre otonom olarak yeniden paylaşır.
    """

    def __init__(self, max_tasks_per_agent: int = 3) -> None:
        self.max_tasks_per_agent = max_tasks_per_agent

    @staticmethod
    def _bid_score(agent: SwarmAgent, task: MissionTask, current_load: int) -> float:
        dist = float(np.linalg.norm(agent.position - task.position))
        battery_factor = max(agent.battery_pct / 100.0, 0.1)
        load_penalty = 1.0 + 0.45 * current_load
        return (task.priority * 100.0 * battery_factor) / ((1.0 + dist / 50.0) * load_penalty)

    def allocate(
        self,
        agents: List[SwarmAgent],
        tasks: List[MissionTask],
    ) -> Dict[str, str]:
        """Aktif ajanlar arasında konsensüs ile görev dağıtımı yapar.

        Returns:
            task_id -> agent_id eşlemesi.
        """
        for ag in agents:
            ag.assigned_tasks.clear()

        active_agents = [ag for ag in agents if ag.alive and ag.battery_pct > 5.0]
        if not active_agents:
            return {}

        # Görevler önceliğe göre yüksekten düşüğe sıralanır
        sorted_tasks = sorted(tasks, key=lambda t: t.priority, reverse=True)
        assignment: Dict[str, str] = {}

        for task in sorted_tasks:
            candidates = [
                ag for ag in active_agents if len(ag.assigned_tasks) < self.max_tasks_per_agent
            ]
            if not candidates:
                break

            winner = max(
                candidates,
                key=lambda ag: self._bid_score(ag, task, len(ag.assigned_tasks)),
            )
            winner.assigned_tasks.append(task.task_id)
            assignment[task.task_id] = winner.agent_id

        return assignment

    def handle_agent_loss(
        self,
        agents: List[SwarmAgent],
        tasks: List[MissionTask],
        lost_agent_id: str,
    ) -> Dict[str, str]:
        """Bir platformun kaybı durumunda sürünün görevleri otonom olarak yeniden dağıtmasını sağlar."""
        for ag in agents:
            if ag.agent_id == lost_agent_id:
                ag.alive = False
                ag.assigned_tasks.clear()
        return self.allocate(agents, tasks)


class GPSDeniedEKF:
    """GPS karıştırması (jamming) altında IMU + Görsel Odometri (V-SLAM) füzyonu yapan 2D EKF.

    Durum vektörü x = [px, py, vx, vy]^T
    """

    def __init__(
        self,
        initial_state: Optional[np.ndarray] = None,
        process_noise_std: float = 0.25,
        vo_measurement_std: float = 0.40,
    ) -> None:
        self.x = (
            np.zeros(4, dtype=np.float64)
            if initial_state is None
            else np.asarray(initial_state, dtype=np.float64).copy()
        )
        self.P = np.eye(4, dtype=np.float64) * 1.0
        self.process_noise_std = process_noise_std
        self.R_vo = np.eye(2, dtype=np.float64) * (vo_measurement_std**2)
        self.H_vo = np.array(
            [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
            ],
            dtype=np.float64,
        )

    def predict_imu(self, accel_xy: np.ndarray, dt: float) -> np.ndarray:
        """IMU ivme ölçümü ile durum kestirimi (dead-reckoning)."""
        a = np.asarray(accel_xy, dtype=np.float64)
        F = np.array(
            [
                [1.0, 0.0, dt, 0.0],
                [0.0, 1.0, 0.0, dt],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
            dtype=np.float64,
        )
        B = np.array(
            [
                [0.5 * dt * dt, 0.0],
                [0.0, 0.5 * dt * dt],
                [dt, 0.0],
                [0.0, dt],
            ],
            dtype=np.float64,
        )
        q = self.process_noise_std**2
        Q = q * np.array(
            [
                [0.25 * dt**4, 0.0, 0.5 * dt**3, 0.0],
                [0.0, 0.25 * dt**4, 0.0, 0.5 * dt**3],
                [0.5 * dt**3, 0.0, dt**2, 0.0],
                [0.0, 0.5 * dt**3, 0.0, dt**2],
            ],
            dtype=np.float64,
        )
        self.x = F @ self.x + B @ a
        self.P = F @ self.P @ F.T + Q
        return self.x.copy()

    def update_visual_odometry(self, vo_position_xy: np.ndarray) -> np.ndarray:
        """V-SLAM / Görsel Odometri konum güncellemesi ile IMU sürüklenmesini düzeltir."""
        z = np.asarray(vo_position_xy, dtype=np.float64)
        y = z - (self.H_vo @ self.x)
        S = self.H_vo @ self.P @ self.H_vo.T + self.R_vo
        K = self.P @ self.H_vo.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        I = np.eye(4, dtype=np.float64)
        self.P = (I - K @ self.H_vo) @ self.P
        return self.x.copy()


def simulate_gps_denied_trajectory(
    steps: int = 80,
    dt: float = 0.2,
    vo_update_interval: int = 4,
    seed: int = 42,
) -> Dict[str, float]:
    """GPS kesintisi altında salt IMU sürüklenmesi ile IMU+V-SLAM EKF hatasını kıyaslar."""
    rng = np.random.default_rng(seed)
    ekf_fused = GPSDeniedEKF()
    ekf_imu_only = GPSDeniedEKF()

    true_pos = np.zeros(2, dtype=np.float64)
    true_vel = np.array([6.0, 2.0], dtype=np.float64)
    ekf_fused.x[2:] = true_vel
    ekf_imu_only.x[2:] = true_vel

    imu_bias = np.array([0.35, -0.28], dtype=np.float64)
    fused_errors: List[float] = []
    imu_only_errors: List[float] = []

    for step in range(steps):
        true_acc = np.array([0.5 * np.sin(step * 0.1), 0.4 * np.cos(step * 0.1)], dtype=np.float64)
        true_pos = true_pos + true_vel * dt + 0.5 * true_acc * (dt**2)
        true_vel = true_vel + true_acc * dt

        noisy_imu = true_acc + imu_bias + rng.normal(0.0, 0.15, size=2)
        ekf_fused.predict_imu(noisy_imu, dt)
        ekf_imu_only.predict_imu(noisy_imu, dt)

        if step % vo_update_interval == 0:
            vo_meas = true_pos + rng.normal(0.0, 0.35, size=2)
            ekf_fused.update_visual_odometry(vo_meas)

        fused_errors.append(float(np.linalg.norm(ekf_fused.x[:2] - true_pos)))
        imu_only_errors.append(float(np.linalg.norm(ekf_imu_only.x[:2] - true_pos)))

    return {
        "imu_only_rmse_m": float(np.sqrt(np.mean(np.square(imu_only_errors)))),
        "fused_vslam_rmse_m": float(np.sqrt(np.mean(np.square(fused_errors)))),
        "imu_only_final_error_m": imu_only_errors[-1],
        "fused_vslam_final_error_m": fused_errors[-1],
    }
