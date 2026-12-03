/**
 * SAYZEK-ATP-PUSULA | Gerçek Zamanlı (Real-Time) Sıfır Tahsisli Yardımcı Kütüphane
 *
 * Header-only C++17 bileşenleri:
 *  - RingBuffer<T, Capacity>: Sabit kapasiteli, lock-free SPSC dairesel tampon.
 *  - KalmanTracker2D: Deterministik, sıfır dinamik bellek tahsisli 2B sabit-hızlı
 *    Kalman takip filtresi.
 */

#pragma once

#include <array>
#include <atomic>
#include <cstddef>

namespace sayzek::rt {

/**
 * Sabit kapasiteli, sıfır dinamik bellek tahsisli (zero heap allocation)
 * tek-üretici / tek-tüketici (SPSC) lock-free dairesel tampon.
 */
template <typename T, std::size_t Capacity>
class RingBuffer {
    static_assert(Capacity > 0, "RingBuffer capacity must be greater than zero");

public:
    static constexpr std::size_t kCapacity = Capacity;

    RingBuffer() noexcept = default;

    bool push(const T& item) noexcept {
        const std::size_t head = head_.load(std::memory_order_relaxed);
        const std::size_t next_head = increment(head);
        if (next_head == tail_.load(std::memory_order_acquire)) {
            return false;
        }
        buffer_[head] = item;
        head_.store(next_head, std::memory_order_release);
        return true;
    }

    bool pop(T& out) noexcept {
        const std::size_t tail = tail_.load(std::memory_order_relaxed);
        if (tail == head_.load(std::memory_order_acquire)) {
            return false;
        }
        out = buffer_[tail];
        tail_.store(increment(tail), std::memory_order_release);
        return true;
    }

    std::size_t size() const noexcept {
        const std::size_t head = head_.load(std::memory_order_acquire);
        const std::size_t tail = tail_.load(std::memory_order_acquire);
        return (head >= tail) ? (head - tail) : (kBufferSize - tail + head);
    }

    bool empty() const noexcept {
        return head_.load(std::memory_order_acquire) ==
               tail_.load(std::memory_order_acquire);
    }

    bool full() const noexcept {
        return increment(head_.load(std::memory_order_acquire)) ==
               tail_.load(std::memory_order_acquire);
    }

    constexpr std::size_t capacity() const noexcept {
        return kCapacity;
    }

    void clear() noexcept {
        tail_.store(head_.load(std::memory_order_acquire), std::memory_order_release);
    }

private:
    static constexpr std::size_t kBufferSize = Capacity + 1;

    static constexpr std::size_t increment(std::size_t idx) noexcept {
        return (idx + 1 == kBufferSize) ? 0 : (idx + 1);
    }

    std::array<T, kBufferSize> buffer_{};
    std::atomic<std::size_t> head_{0};
    std::atomic<std::size_t> tail_{0};
};

struct State2D {
    double x{0.0};
    double y{0.0};
    double vx{0.0};
    double vy{0.0};
};

/**
 * Hafif, deterministik 2B sabit-hızlı (constant-velocity) Kalman takip filtresi.
 * X ve Y eksenleri izotropik gürültü varsayımı altında ayrıştırılmış 2x2
 * kovaryans matrisleri ile güncellenir; dinamik bellek tahsisi yapmaz.
 */
class KalmanTracker2D {
public:
    explicit KalmanTracker2D(double x0 = 0.0,
                             double y0 = 0.0,
                             double vx0 = 0.0,
                             double vy0 = 0.0,
                             double process_noise = 0.1,
                             double measurement_noise = 1.0) noexcept
        : state_{x0, y0, vx0, vy0},
          process_noise_(process_noise > 0.0 ? process_noise : 1e-6),
          measurement_noise_(measurement_noise > 0.0 ? measurement_noise : 1e-6) {}

    void predict(double dt) noexcept {
        if (dt <= 0.0) {
            return;
        }

        state_.x += state_.vx * dt;
        state_.y += state_.vy * dt;

        const double dt2 = dt * dt;
        const double dt3 = dt2 * dt;
        const double dt4 = dt2 * dt2;

        const double q00 = process_noise_ * 0.25 * dt4;
        const double q01 = process_noise_ * 0.5 * dt3;
        const double q11 = process_noise_ * dt2;

        predict_axis(px00_, px01_, px11_, dt, dt2, q00, q01, q11);
        predict_axis(py00_, py01_, py11_, dt, dt2, q00, q01, q11);
    }

    void update(double mx, double my) noexcept {
        update_axis(state_.x, state_.vx, px00_, px01_, px11_, mx);
        update_axis(state_.y, state_.vy, py00_, py01_, py11_, my);
    }

    double x() const noexcept { return state_.x; }
    double y() const noexcept { return state_.y; }
    double vx() const noexcept { return state_.vx; }
    double vy() const noexcept { return state_.vy; }
    State2D state() const noexcept { return state_; }

private:
    static void predict_axis(double& p00,
                             double& p01,
                             double& p11,
                             double dt,
                             double dt2,
                             double q00,
                             double q01,
                             double q11) noexcept {
        const double next_p00 = p00 + 2.0 * dt * p01 + dt2 * p11 + q00;
        const double next_p01 = p01 + dt * p11 + q01;
        const double next_p11 = p11 + q11;
        p00 = next_p00;
        p01 = next_p01;
        p11 = next_p11;
    }

    void update_axis(double& pos,
                     double& vel,
                     double& p00,
                     double& p01,
                     double& p11,
                     double measurement) const noexcept {
        const double innovation = measurement - pos;
        const double s = p00 + measurement_noise_;
        const double inv_s = 1.0 / s;

        const double k0 = p00 * inv_s;
        const double k1 = p01 * inv_s;

        pos += k0 * innovation;
        vel += k1 * innovation;

        const double prev_p00 = p00;
        const double prev_p01 = p01;

        p00 = (1.0 - k0) * prev_p00;
        p01 = (1.0 - k0) * prev_p01;
        p11 = p11 - k1 * prev_p01;
    }

    State2D state_{};
    double process_noise_{0.1};
    double measurement_noise_{1.0};

    // X ekseni 2x2 simetrik hata kovaryans matrisi
    double px00_{10.0};
    double px01_{0.0};
    double px11_{10.0};

    // Y ekseni 2x2 simetrik hata kovaryans matrisi
    double py00_{10.0};
    double py01_{0.0};
    double py11_{10.0};
};

}  // namespace sayzek::rt
