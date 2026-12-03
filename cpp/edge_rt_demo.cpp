/**
 * SAYZEK-ATP-PUSULA | Seviye 2: Gömülü Yapay Zekâ Mühendisi Referansı
 *
 * Sıfır dinamik bellek tahsisli (zero heap allocation) deterministik INT8
 * simetrik niceleme (quantization) ve matris-vektör çıkarım çekirdeği.
 * RTOS / Linux PREEMPT_RT ortamlarında bellek parçalanmasını ve gecikme
 * dalgalanmasını (jitter) önlemek için sabit boyutlu statik tamponlar kullanır.
 */

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>

namespace sayzek::edge {

template <std::size_t N>
struct QuantizedVector {
    std::array<std::int8_t, N> data{};
    float scale{1.0f};
};

template <std::size_t N>
QuantizedVector<N> quantize_symmetric_int8(const std::array<float, N>& input) noexcept {
    float max_abs = 0.0f;
    for (float v : input) {
        max_abs = std::max(max_abs, std::fabs(v));
    }
    const float scale = (max_abs > 1e-12f) ? (max_abs / 127.0f) : 1.0f;
    const float inv_scale = 1.0f / scale;

    QuantizedVector<N> out{};
    out.scale = scale;
    for (std::size_t i = 0; i < N; ++i) {
        const float scaled = std::round(input[i] * inv_scale);
        const float clamped = std::clamp(scaled, -127.0f, 127.0f);
        out.data[i] = static_cast<std::int8_t>(clamped);
    }
    return out;
}

template <std::size_t N>
float dot_int8_dequant(const QuantizedVector<N>& a, const QuantizedVector<N>& b) noexcept {
    std::int32_t acc = 0;
    for (std::size_t i = 0; i < N; ++i) {
        acc += static_cast<std::int32_t>(a.data[i]) * static_cast<std::int32_t>(b.data[i]);
    }
    return static_cast<float>(acc) * (a.scale * b.scale);
}

}  // namespace sayzek::edge

int main() {
    constexpr std::size_t kDim = 256;
    std::array<float, kDim> weights{};
    std::array<float, kDim> activations{};

    for (std::size_t i = 0; i < kDim; ++i) {
        weights[i] = std::sin(static_cast<float>(i) * 0.13f);
        activations[i] = std::cos(static_cast<float>(i) * 0.07f);
    }

    float fp32_ref = 0.0f;
    for (std::size_t i = 0; i < kDim; ++i) {
        fp32_ref += weights[i] * activations[i];
    }

    const auto q_w = sayzek::edge::quantize_symmetric_int8(weights);
    const auto q_a = sayzek::edge::quantize_symmetric_int8(activations);

    const auto t0 = std::chrono::steady_clock::now();
    const float int8_out = sayzek::edge::dot_int8_dequant(q_w, q_a);
    const auto t1 = std::chrono::steady_clock::now();

    const auto elapsed_ns =
        std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();

    std::cout << "[SAYZEK-EDGE-RT] FP32 Ref: " << fp32_ref
              << " | INT8 Out: " << int8_out
              << " | Abs Error: " << std::fabs(fp32_ref - int8_out)
              << " | Latency: " << elapsed_ns << " ns\n";
    return 0;
}
