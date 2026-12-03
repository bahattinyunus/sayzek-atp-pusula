# 1. Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu

Savunma platformlarında (İHA, İDA, İKA) yapay zekâ modelleri bulut bağlantısına güvenemez. **SWaP-C (Size, Weight, Power, Cost)** kısıtları altında deterministik gerçek zamanlı (RTOS) çalışma zorunludur.

## Temel Mühendislik İlkeleri

1. **Niceleme (Quantization):** FP32 modellerin INT8 (4x sıkıştırma) veya FP16 (2x sıkıştırma) formatlarına dönüştürülmesi. Simetrik INT8 nicelemede SQNR > 30 dB hedeflenir.
2. **Budama (Pruning) ve Damıtma:** Yapısal budama ile FLOPs ve bellek bant genişliği daraltılır.
3. **Sıfır Dinamik Bellek Tahsisi (Zero-Allocation):** RTOS / Linux `PREEMPT_RT` ortamında çıkarım döngüsü içinde `malloc`/`new` çağrısı yapılmaz (`cpp/edge_rt_demo.cpp` referansına bakınız).
4. **WCET (Worst-Case Execution Time):** Ortalama gecikme değil, p99 ve WCET değeri görev son tarihini (deadline) karşılamalıdır.

## Hızlı Çalıştırma

```bash
python -m pusula swap-c
```
