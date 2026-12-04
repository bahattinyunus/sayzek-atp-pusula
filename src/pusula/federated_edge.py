"""DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme Modülü.

Bu modül; Kesintili, Aralıklı ve Sınırlı Bant Genişliğine (DIL - Disrupted,
Intermittent, Limited) sahip taktik savunma ağlarında dağıtık uç düğümlerin
(İHA, İDA, İKA) merkezi sunucuya ham veri göndermeden model güncellemesi
paylaşmasını, bağlantısı zayıf düğümlerin elenmesini, INT8 yukarı bağlantı
(uplink) niceleme ile ~%75 bant genişliği tasarrufunu ve Byzantine zehirleme
saldırılarına karşı koordinat bazlı budanmış ortalama (trimmed mean) ile
medyan tabanlı güvenli toplamayı sağlar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Sequence, Tuple
import numpy as np

from pusula.edge_ai import quantize_tensor_int8

AggregationMethod = Literal["fedavg", "trimmed_mean", "median"]


@dataclass(frozen=True)
class ClientUpdate:
    """Bir taktik uç düğümünün yerel federe öğrenme güncellemesi."""

    node_id: str
    weights: np.ndarray
    num_samples: int
    link_quality: float = 1.0


@dataclass(frozen=True)
class FederatedRoundReport:
    """Tek bir federe öğrenme turuna ait yakınsama, güvenlik ve bant genişliği raporu."""

    round_idx: int
    participating_nodes: int
    mean_param_error: float
    byzantine_outliers_flagged: int
    comm_bytes_fp32: int
    comm_bytes_int8: int
    bandwidth_savings_pct: float


class ByzantineResilientFedAvg:
    """DIL bağlantıları ve Byzantine saldırıları altında dayanıklı federe toplayıcı."""

    # INT8 nicelemede düğüm başına 4B float32 scale + 4B zero_point/meta verisi
    INT8_METADATA_BYTES_PER_NODE: int = 8

    def __init__(
        self,
        trim_ratio: float = 0.2,
        min_link_quality: float = 0.25,
    ) -> None:
        if not (0.0 <= trim_ratio < 0.5):
            raise ValueError("trim_ratio [0.0, 0.5) aralığında olmalıdır.")
        if not (0.0 <= min_link_quality <= 1.0):
            raise ValueError("min_link_quality [0.0, 1.0] aralığında olmalıdır.")
        self.trim_ratio = float(trim_ratio)
        self.min_link_quality = float(min_link_quality)

    def aggregate(
        self,
        updates: Sequence[ClientUpdate],
        method: AggregationMethod = "trimmed_mean",
        quantize_uplink: bool = True,
    ) -> Tuple[np.ndarray, int, int, int]:
        """Uç düğüm güncellemelerini filtreler, isteğe bağlı INT8 sıkıştırır ve toplar.

        Args:
            updates: Uç düğümlerden gelen `ClientUpdate` listesi.
            method: Toplama yöntemi (`"fedavg"`, `"trimmed_mean"` veya `"median"`).
            quantize_uplink: True ise yukarı bağlantı INT8 niceleme ile simüle edilir.

        Returns:
            `(global_weights, participating_count, outliers_flagged, comm_bytes)`
        """
        if not updates:
            raise ValueError("Güncelleme listesi boş olamaz.")
        if method not in ("fedavg", "trimmed_mean", "median"):
            raise ValueError(f"Desteklenmeyen toplama yöntemi: {method}")

        active_updates = [
            u for u in updates if float(u.link_quality) >= self.min_link_quality
        ]
        if not active_updates:
            raise ValueError(
                "min_link_quality eşiğini geçen hiçbir katılımcı düğüm bulunamadı."
            )

        ref_shape = np.asarray(active_updates[0].weights, dtype=np.float32).shape
        if len(ref_shape) == 0 or np.asarray(active_updates[0].weights).size == 0:
            raise ValueError("Ağırlık tensörü boş olamaz.")

        received_tensors: List[np.ndarray] = []
        sample_counts: List[int] = []
        comm_bytes = 0

        for upd in active_updates:
            if upd.num_samples <= 0:
                raise ValueError(
                    f"{upd.node_id} için num_samples pozitif olmalıdır."
                )
            arr = np.asarray(upd.weights, dtype=np.float32)
            if arr.shape != ref_shape:
                raise ValueError(
                    f"Boyut uyuşmazlığı ({upd.node_id}): beklenen {ref_shape}, gelen {arr.shape}."
                )

            if quantize_uplink:
                _, deq, _ = quantize_tensor_int8(arr, symmetric=True)
                received_tensors.append(deq.astype(np.float32))
                comm_bytes += arr.size * 1 + self.INT8_METADATA_BYTES_PER_NODE
            else:
                received_tensors.append(arr)
                comm_bytes += arr.size * 4

            sample_counts.append(int(upd.num_samples))

        stacked = np.stack(received_tensors, axis=0)
        n_nodes = stacked.shape[0]

        # Koordinat bazlı medyan ve L2-MAD tabanlı Byzantine aykırı düğüm tespiti
        coord_median = np.median(stacked, axis=0)
        diffs = (stacked - coord_median).reshape(n_nodes, -1)
        l2_dists = np.linalg.norm(diffs, axis=1)
        mad = float(np.median(l2_dists))
        outlier_threshold = max(3.0 * mad, 1e-6)
        outliers_flagged = int(np.sum(l2_dists > outlier_threshold))

        if method == "fedavg":
            counts_arr = np.asarray(sample_counts, dtype=np.float64)
            weights_norm = counts_arr / np.sum(counts_arr)
            broadcast_shape = (-1,) + (1,) * len(ref_shape)
            global_weights = np.sum(
                stacked.astype(np.float64) * weights_norm.reshape(broadcast_shape),
                axis=0,
            ).astype(np.float32)
        elif method == "median":
            global_weights = coord_median.astype(np.float32)
        else:  # trimmed_mean
            k = int(np.floor(self.trim_ratio * n_nodes))
            if 2 * k >= n_nodes:
                k = max((n_nodes - 1) // 2, 0)
            if k > 0:
                sorted_weights = np.sort(stacked, axis=0)
                global_weights = np.mean(
                    sorted_weights[k : n_nodes - k], axis=0
                ).astype(np.float32)
            else:
                global_weights = np.mean(stacked, axis=0).astype(np.float32)

        return global_weights, n_nodes, outliers_flagged, comm_bytes


def simulate_tactical_federated_learning(
    num_nodes: int = 7,
    byzantine_nodes: int = 1,
    rounds: int = 10,
    dim: int = 32,
    seed: int = 42,
) -> Dict[str, Any]:
    """Byzantine saldırısı altında FedAvg ve Trimmed-Mean yakınsamasını karşılaştırır.

    DIL taktik ağda INT8 yukarı bağlantı sıkıştırması ile bant genişliği tasarrufunu
    ve Byzantine zehirleme saldırısına karşı dayanıklılığı simüle eder.

    Args:
        num_nodes: Toplam taktik uç düğüm sayısı (en az 3).
        byzantine_nodes: Zehirleme saldırısı yapan kötücül düğüm sayısı.
        rounds: Federe öğrenme tur sayısı.
        dim: Model parametre vektörü boyutu.
        seed: Tekrarlanabilirlik için rastgele tohum değeri.

    Returns:
        FedAvg ve Trimmed-Mean tur raporları, son hata metrikleri ve bant genişliği
        tasarruf istatistiklerini içeren sözlük.
    """
    if num_nodes < 3:
        raise ValueError("num_nodes en az 3 olmalıdır.")
    if not (0 <= byzantine_nodes < num_nodes):
        raise ValueError("byzantine_nodes [0, num_nodes) aralığında olmalıdır.")
    if rounds < 1:
        raise ValueError("rounds en az 1 olmalıdır.")
    if dim < 1:
        raise ValueError("dim en az 1 olmalıdır.")

    rng = np.random.default_rng(seed)
    true_weights = rng.normal(0.0, 1.0, size=dim).astype(np.float32)
    w_fedavg = np.zeros(dim, dtype=np.float32)
    w_trimmed = np.zeros(dim, dtype=np.float32)

    honest_count = num_nodes - byzantine_nodes
    adaptive_trim = max(0.2, min(0.45, byzantine_nodes / float(num_nodes)))
    aggregator = ByzantineResilientFedAvg(trim_ratio=adaptive_trim, min_link_quality=0.25)

    local_lr = 0.40
    fedavg_reports: List[FederatedRoundReport] = []
    trimmed_reports: List[FederatedRoundReport] = []

    for round_idx in range(1, rounds + 1):
        honest_noise = rng.normal(0.0, 0.025, size=(honest_count, dim)).astype(np.float32)
        honest_samples = rng.integers(50, 150, size=honest_count)
        honest_links = rng.uniform(0.45, 1.0, size=honest_count)
        byz_samples = rng.integers(90, 160, size=byzantine_nodes)
        byz_links = rng.uniform(0.75, 1.0, size=byzantine_nodes)

        updates_fedavg: List[ClientUpdate] = []
        updates_trimmed: List[ClientUpdate] = []

        for i in range(honest_count):
            local_fa = w_fedavg + local_lr * (true_weights - w_fedavg) + honest_noise[i]
            local_tm = w_trimmed + local_lr * (true_weights - w_trimmed) + honest_noise[i]
            updates_fedavg.append(
                ClientUpdate(
                    node_id=f"TACTICAL-NODE-{i + 1:02d}",
                    weights=local_fa.astype(np.float32),
                    num_samples=int(honest_samples[i]),
                    link_quality=float(honest_links[i]),
                )
            )
            updates_trimmed.append(
                ClientUpdate(
                    node_id=f"TACTICAL-NODE-{i + 1:02d}",
                    weights=local_tm.astype(np.float32),
                    num_samples=int(honest_samples[i]),
                    link_quality=float(honest_links[i]),
                )
            )

        for j in range(byzantine_nodes):
            # Kötücül düğüm küresel modeli saptırmak için yüksek genlikli zehirleme enjekte eder
            poison_shift = 18.0 + 0.5 * float(j)
            poison_fa = (w_fedavg + poison_shift).astype(np.float32)
            poison_tm = (w_trimmed + poison_shift).astype(np.float32)
            node_name = f"BYZANTINE-NODE-{j + 1:02d}"
            updates_fedavg.append(
                ClientUpdate(
                    node_id=node_name,
                    weights=poison_fa,
                    num_samples=int(byz_samples[j]),
                    link_quality=float(byz_links[j]),
                )
            )
            updates_trimmed.append(
                ClientUpdate(
                    node_id=node_name,
                    weights=poison_tm,
                    num_samples=int(byz_samples[j]),
                    link_quality=float(byz_links[j]),
                )
            )

        w_fedavg, part_fa, out_fa, bytes_fa_int8 = aggregator.aggregate(
            updates_fedavg, method="fedavg", quantize_uplink=True
        )
        w_trimmed, part_tm, out_tm, bytes_tm_int8 = aggregator.aggregate(
            updates_trimmed, method="trimmed_mean", quantize_uplink=True
        )

        err_fa = float(np.sqrt(np.mean((w_fedavg - true_weights) ** 2)))
        err_tm = float(np.sqrt(np.mean((w_trimmed - true_weights) ** 2)))

        bytes_fa_fp32 = part_fa * dim * 4
        bytes_tm_fp32 = part_tm * dim * 4
        savings_fa = 100.0 * (1.0 - bytes_fa_int8 / float(max(bytes_fa_fp32, 1)))
        savings_tm = 100.0 * (1.0 - bytes_tm_int8 / float(max(bytes_tm_fp32, 1)))

        fedavg_reports.append(
            FederatedRoundReport(
                round_idx=round_idx,
                participating_nodes=part_fa,
                mean_param_error=err_fa,
                byzantine_outliers_flagged=out_fa,
                comm_bytes_fp32=bytes_fa_fp32,
                comm_bytes_int8=bytes_fa_int8,
                bandwidth_savings_pct=savings_fa,
            )
        )
        trimmed_reports.append(
            FederatedRoundReport(
                round_idx=round_idx,
                participating_nodes=part_tm,
                mean_param_error=err_tm,
                byzantine_outliers_flagged=out_tm,
                comm_bytes_fp32=bytes_tm_fp32,
                comm_bytes_int8=bytes_tm_int8,
                bandwidth_savings_pct=savings_tm,
            )
        )

    total_fp32 = sum(r.comm_bytes_fp32 for r in trimmed_reports)
    total_int8 = sum(r.comm_bytes_int8 for r in trimmed_reports)
    total_savings_pct = 100.0 * (1.0 - total_int8 / float(max(total_fp32, 1)))

    fedavg_final_error = fedavg_reports[-1].mean_param_error
    trimmed_final_error = trimmed_reports[-1].mean_param_error

    return {
        "num_nodes": num_nodes,
        "byzantine_nodes": byzantine_nodes,
        "rounds": rounds,
        "dim": dim,
        "seed": seed,
        "fedavg_final_error": fedavg_final_error,
        "trimmed_mean_final_error": trimmed_final_error,
        "error_reduction_ratio": fedavg_final_error / max(trimmed_final_error, 1e-12),
        "total_comm_bytes_fp32": total_fp32,
        "total_comm_bytes_int8": total_int8,
        "bandwidth_savings_pct": total_savings_pct,
        "total_outliers_flagged": sum(r.byzantine_outliers_flagged for r in trimmed_reports),
        "fedavg_reports": fedavg_reports,
        "trimmed_reports": trimmed_reports,
    }
