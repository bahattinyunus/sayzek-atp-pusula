# 4. Elektro-Optik (EO/IR) İstihbarat ve Hedefleme

Gece, sis, duman ve kamuflaj altında uzak ve küçük hedeflerin (mini-İHA, periskop, zırhlı araç) tespit edilip yüksek hızlı manevralarda takibinin sürdürülmesi kritik bir gereksinimdir.

## Mimari Bileşenler (`src/pusula/eo_ir_targeting.py`)

- **`fuse_eo_ir`:** Gündüz (EO) doku bilgisini ve Termal (IR) sıcaklık belirginliğini uyarlamalı ağırlıklarla tek görüntüde birleştirir.
- **`SmallObjectDetector`:** Yerel arka plan bastırma (CFAR benzeri) ve NMS ile birkaç piksel boyutundaki uzak hedefleri gürültü altından ayıklar.
- **`KalmanTargetTracker`:** Sabit hızlı Kalman tahmini ve Hungarian (`linear_sum_assignment`) veri ilişkilendirmesi ile çoklu hedef takibi yapar.
- **`GimbalPIDController`:** Hedefi kamera optik merkezinde tutmak için Pan/Tilt açısal hız komutları üretir.

## Hızlı Çalıştırma

```bash
python -m pusula eoir
```
