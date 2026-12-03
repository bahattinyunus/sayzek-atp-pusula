"""Çoklu Ajan Pekiştirmeli Öğrenme (MARL) Tabanlı Kooperatif Sürü Taktik Modülü.

Bu modül, 2B ayrık taktik ızgara (grid) ortamında birden fazla İHA ajanının
radar/SAM tehlike hücrelerinden kaçınarak hedefi kuşatması/hedefe ulaşması için
ortak takım ödülü şekillendirmeli Bağımsız Q-Öğrenme (Independent Q-Learning)
algoritmasını sunar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np


# Ayrık hareket uzayı: (d_row, d_col)
ACTION_DELTAS: Tuple[Tuple[int, int], ...] = (
    (0, 0),   # 0: SABİT KAL
    (-1, 0),  # 1: KUZEY (YUKARI)
    (1, 0),   # 2: GÜNEY (AŞAĞI)
    (0, -1),  # 3: BATI (SOL)
    (0, 1),   # 4: DOĞU (SAĞ)
)
NUM_ACTIONS: int = len(ACTION_DELTAS)


@dataclass(frozen=True)
class MARLTrainingReport:
    """Kooperatif MARL eğitim performans raporu."""

    episodes: int
    initial_avg_reward: float
    final_avg_reward: float
    success_rate: float
    avg_steps_to_target: float
    hazard_hits: int
    final_window_success_rate: float = 0.0
    episode_rewards: Tuple[float, ...] = ()


class TacticalGridEnv:
    """Çoklu İHA ajanları için 2B ayrık taktik ızgara ortamı.

    Ajanlar sabit radar/SAM tehlike hücrelerinden kaçınarak hedef hücreye ulaşmaya
    ve hedefi çevrelemeye çalışır. Takım iş birliği, ortak ödül şekillendirme
    (cooperative team reward shaping) ile teşvik edilir.
    """

    DEFAULT_HAZARDS: Tuple[Tuple[int, int], ...] = (
        (2, 1),
        (2, 2),
        (3, 4),
        (4, 3),
        (5, 5),
        (6, 2),
    )

    def __init__(
        self,
        grid_size: int = 8,
        num_agents: int = 3,
        target: Optional[Tuple[int, int]] = None,
        hazards: Optional[Sequence[Tuple[int, int]]] = None,
        start_positions: Optional[Sequence[Tuple[int, int]]] = None,
        max_steps: int = 40,
    ) -> None:
        if grid_size < 4:
            raise ValueError("grid_size en az 4 olmalıdır.")
        if num_agents < 1:
            raise ValueError("num_agents en az 1 olmalıdır.")
        if max_steps < 1:
            raise ValueError("max_steps en az 1 olmalıdır.")

        self.grid_size = grid_size
        self.num_agents = num_agents
        self.max_steps = max_steps
        self.target: Tuple[int, int] = (
            (grid_size - 1, grid_size - 1) if target is None else tuple(target)
        )

        if hazards is None:
            self.hazards = tuple(
                h for h in self.DEFAULT_HAZARDS if h[0] < grid_size and h[1] < grid_size and h != self.target
            )
        else:
            self.hazards = tuple(tuple(h) for h in hazards)
        self._hazard_set = set(self.hazards)

        if start_positions is None:
            defaults: List[Tuple[int, int]] = []
            for idx in range(num_agents):
                r = idx // 2
                c = idx % 2
                pos = (min(r, grid_size - 1), min(c, grid_size - 1))
                if pos in self._hazard_set or pos == self.target:
                    pos = (0, 0)
                defaults.append(pos)
            self.start_positions: Tuple[Tuple[int, int], ...] = tuple(defaults)
        else:
            if len(start_positions) != num_agents:
                raise ValueError("start_positions uzunluğu num_agents ile eşit olmalıdır.")
            self.start_positions = tuple(tuple(p) for p in start_positions)

        self.positions: List[Tuple[int, int]] = list(self.start_positions)
        self.steps: int = 0

    @property
    def num_states(self) -> int:
        """Tek bir ajanın ayrık durum sayısı."""
        return self.grid_size * self.grid_size

    def pos_to_state(self, pos: Tuple[int, int]) -> int:
        """(satır, sütun) konumunu tekil durum indeksine dönüştürür."""
        return pos[0] * self.grid_size + pos[1]

    def _manhattan(self, a: Tuple[int, int], b: Tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def reset(self) -> Tuple[int, ...]:
        """Ortamı başlangıç durumuna sıfırlar ve ajan durum indekslerini döndürür."""
        self.positions = list(self.start_positions)
        self.steps = 0
        return tuple(self.pos_to_state(p) for p in self.positions)

    def _is_mission_complete(self) -> bool:
        """Tüm ajanların hedefi kuşatması (Manhattan <= 1) ve en az birinin hedefte olması."""
        dists = [self._manhattan(p, self.target) for p in self.positions]
        return all(d <= 1 for d in dists) and any(d == 0 for d in dists)

    def step(
        self,
        actions: Sequence[int],
    ) -> Tuple[Tuple[int, ...], float, List[float], bool, Dict[str, object]]:
        """Tüm ajanların eylemlerini eşzamanlı uygular.

        Returns:
            (next_states, team_reward, agent_local_rewards, done, info)
        """
        if len(actions) != self.num_agents:
            raise ValueError("actions uzunluğu num_agents ile eşit olmalıdır.")

        self.steps += 1
        prev_dists = [self._manhattan(p, self.target) for p in self.positions]
        new_positions: List[Tuple[int, int]] = []
        local_rewards: List[float] = []
        step_hazard_hits = 0

        for idx, action in enumerate(actions):
            if not (0 <= action < NUM_ACTIONS):
                raise ValueError(f"Geçersiz eylem indeksi: {action}")
            dr, dc = ACTION_DELTAS[action]
            cur_r, cur_c = self.positions[idx]
            nxt_r = int(np.clip(cur_r + dr, 0, self.grid_size - 1))
            nxt_c = int(np.clip(cur_c + dc, 0, self.grid_size - 1))
            nxt_pos = (nxt_r, nxt_c)
            new_positions.append(nxt_pos)

            new_dist = self._manhattan(nxt_pos, self.target)
            progress = prev_dists[idx] - new_dist
            r_local = 0.6 * float(progress) - 0.15

            if nxt_pos in self._hazard_set:
                r_local -= 6.0
                step_hazard_hits += 1
            elif new_dist <= 1:
                r_local += 0.5

            local_rewards.append(r_local)

        self.positions = new_positions
        success = self._is_mission_complete()

        # Ortak takım ödülü: bireysel ilerleme ortalaması + tehlike cezası + kuşatma ödülü
        team_reward = float(np.mean(local_rewards))
        if step_hazard_hits > 0:
            team_reward -= 2.0 * step_hazard_hits

        if success:
            unique_surround = len(set(self.positions))
            surround_bonus = 25.0 + 3.0 * float(unique_surround)
            team_reward += surround_bonus

        done = success or (self.steps >= self.max_steps)
        next_states = tuple(self.pos_to_state(p) for p in self.positions)
        info: Dict[str, object] = {
            "success": success,
            "hazard_hits": step_hazard_hits,
            "steps": self.steps,
            "positions": tuple(self.positions),
        }
        return next_states, team_reward, local_rewards, done, info


class CooperativeMARLTrainer:
    """Ortak takım ödülü şekillendirmeli Bağımsız Q-Öğrenme (IQL) eğiticisi."""

    def __init__(
        self,
        env: Optional[TacticalGridEnv] = None,
        alpha: float = 0.25,
        gamma: float = 0.95,
        epsilon_start: float = 1.0,
        epsilon_end: float = 0.05,
        epsilon_decay: float = 0.975,
        team_reward_weight: float = 0.7,
    ) -> None:
        self.env = TacticalGridEnv() if env is None else env
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon_start = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        self.team_reward_weight = team_reward_weight
        self.q_tables: List[np.ndarray] = [
            np.zeros((self.env.num_states, NUM_ACTIONS), dtype=np.float64)
            for _ in range(self.env.num_agents)
        ]

    def _select_action(self, agent_idx: int, state: int, epsilon: float, rng: np.random.Generator) -> int:
        if float(rng.random()) < epsilon:
            return int(rng.integers(0, NUM_ACTIONS))
        q_row = self.q_tables[agent_idx][state]
        max_q = float(np.max(q_row))
        best_actions = np.flatnonzero(np.isclose(q_row, max_q, atol=1e-9))
        return int(rng.choice(best_actions))

    def train(self, episodes: int = 250, seed: int = 42) -> MARLTrainingReport:
        """Sürü ajanlarını kooperatif Q-öğrenme ile eğitir ve performans raporunu döndürür."""
        if episodes < 10:
            raise ValueError("Eğitim için en az 10 bölüm (episode) gereklidir.")

        rng = np.random.default_rng(seed)
        self.q_tables = [
            np.zeros((self.env.num_states, NUM_ACTIONS), dtype=np.float64)
            for _ in range(self.env.num_agents)
        ]

        epsilon = self.epsilon_start
        episode_rewards: List[float] = []
        episode_successes: List[bool] = []
        success_steps: List[int] = []
        total_hazard_hits = 0

        for _ in range(episodes):
            states = self.env.reset()
            ep_team_reward = 0.0
            ep_success = False

            while True:
                actions = [
                    self._select_action(i, states[i], epsilon, rng)
                    for i in range(self.env.num_agents)
                ]
                next_states, team_reward, local_rewards, done, info = self.env.step(actions)
                ep_team_reward += team_reward
                total_hazard_hits += int(info["hazard_hits"])

                # Kooperatif ödül şekillendirme: ortak takım ödülü + yerel kredi ataması
                for i in range(self.env.num_agents):
                    shaped_r = (
                        self.team_reward_weight * team_reward
                        + (1.0 - self.team_reward_weight) * local_rewards[i]
                    )
                    q_cur = self.q_tables[i][states[i], actions[i]]
                    q_next_max = 0.0 if done else float(np.max(self.q_tables[i][next_states[i]]))
                    td_target = shaped_r + self.gamma * q_next_max
                    self.q_tables[i][states[i], actions[i]] = q_cur + self.alpha * (td_target - q_cur)

                states = next_states
                if done:
                    ep_success = bool(info["success"])
                    if ep_success:
                        success_steps.append(int(info["steps"]))
                    break

            episode_rewards.append(ep_team_reward)
            episode_successes.append(ep_success)
            epsilon = max(self.epsilon_end, epsilon * self.epsilon_decay)

        window = max(1, min(30, episodes // 5))
        initial_avg = float(np.mean(episode_rewards[:window]))
        final_avg = float(np.mean(episode_rewards[-window:]))
        overall_success_rate = float(np.mean(episode_successes))
        final_window_success_rate = float(np.mean(episode_successes[-window:]))
        avg_steps = (
            float(np.mean(success_steps)) if success_steps else float(self.env.max_steps)
        )

        return MARLTrainingReport(
            episodes=episodes,
            initial_avg_reward=round(initial_avg, 3),
            final_avg_reward=round(final_avg, 3),
            success_rate=round(overall_success_rate, 4),
            avg_steps_to_target=round(avg_steps, 2),
            hazard_hits=total_hazard_hits,
            final_window_success_rate=round(final_window_success_rate, 4),
            episode_rewards=tuple(round(r, 3) for r in episode_rewards),
        )
