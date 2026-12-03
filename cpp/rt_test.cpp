/**
 * SAYZEK-ATP-PUSULA | Gerçek Zamanlı C++17 Birim Testleri
 *
 * RingBuffer sarmalama (wrap-around) ve KalmanTracker2D yakınsama doğrulaması.
 */

#include "pusula_rt.hpp"

#include <cassert>
#include <cmath>
#include <iostream>

namespace {

void check(bool condition) {
    assert(condition);
    (void)condition;
}

void test_ring_buffer_wraparound() {
    sayzek::rt::RingBuffer<int, 4> rb;

    check(rb.empty());
    check(!rb.full());
    check(rb.size() == 0);
    check(rb.capacity() == 4);

    // Tamponu tamamen doldur
    check(rb.push(10));
    check(rb.push(20));
    check(rb.push(30));
    check(rb.push(40));
    check(rb.full());
    check(!rb.empty());
    check(rb.size() == 4);

    // Dolu tampona yazma reddedilmeli
    check(!rb.push(50));

    // İlk 2 öğeyi çıkar
    int val = 0;
    check(rb.pop(val) && val == 10);
    check(rb.pop(val) && val == 20);
    check(rb.size() == 2);
    check(!rb.full());

    // Sarmalama (wrap-around) tetikleyecek şekilde 2 yeni öğe ekle
    check(rb.push(50));
    check(rb.push(60));
    check(rb.full());
    check(rb.size() == 4);
    check(!rb.push(70));

    // FIFO sırasını doğrula
    check(rb.pop(val) && val == 30);
    check(rb.pop(val) && val == 40);
    check(rb.pop(val) && val == 50);
    check(rb.pop(val) && val == 60);
    check(rb.empty());
    check(rb.size() == 0);
    check(!rb.pop(val));

    // Çoklu sarmalama döngüsü stres testi
    for (int i = 0; i < 100; ++i) {
        check(rb.push(i));
        check(rb.push(i + 1000));
        check(rb.size() == 2);

        int a = -1;
        int b = -1;
        check(rb.pop(a) && a == i);
        check(rb.pop(b) && b == i + 1000);
        check(rb.empty());
    }
}

void test_kalman_tracker_2d_convergence() {
    constexpr double kDt = 0.1;
    constexpr double kTrueVx = 15.0;
    constexpr double kTrueVy = -8.0;

    double true_x = 100.0;
    double true_y = 50.0;

    // Kasıtlı başlangıç konum/hız hatası ile başlat
    sayzek::rt::KalmanTracker2D tracker(92.0, 58.0, 0.0, 0.0, 0.05, 0.25);

    for (int step = 1; step <= 100; ++step) {
        true_x += kTrueVx * kDt;
        true_y += kTrueVy * kDt;

        // Deterministik küçük sensör gürültüsü
        const double noise_x = 0.15 * std::sin(static_cast<double>(step) * 0.7);
        const double noise_y = 0.15 * std::cos(static_cast<double>(step) * 0.5);

        tracker.predict(kDt);
        tracker.update(true_x + noise_x, true_y + noise_y);
    }

    const auto est = tracker.state();
    const double pos_err = std::hypot(est.x - true_x, est.y - true_y);
    const double vel_err = std::hypot(est.vx - kTrueVx, est.vy - kTrueVy);

    check(pos_err < 0.5);
    check(vel_err < 0.5);
}

}  // namespace

int main() {
    test_ring_buffer_wraparound();
    test_kalman_tracker_2d_convergence();

    std::cout << "[PASS] pusula_rt tests: RingBuffer wrap-around & "
                 "KalmanTracker2D convergence verified.\n";
    return 0;
}
