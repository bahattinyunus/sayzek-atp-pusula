# 3. Sürü Zekası (Swarm Robotics) ve Dağıtık Otonomi

Tek bir yüksek maliyetli platform yerine, kayıplara dayanıklı ve merkezi sunucuya bağımlı olmayan (decentralized) otonom sürüler asimetrik üstünlük sağlar.

## Mimari Bileşenler (`src/pusula/swarm_autonomy.py`)

- **`DecentralizedConsensusAllocator`:** Açık artırma/konsensüs tabanlı dağıtık görev paylaşımı yapar. Bir unsur devre dışı kaldığında (`handle_agent_loss`), görevler batarya, mesafe ve önceliğe göre kalan unsurlara otonom devredilir.
- **`GPSDeniedEKF`:** GPS karıştırması (jamming) altında IMU ivme ölçer sürüklenmesini (drift), periyodik Görsel Odometri (V-SLAM) konum güncellemeleriyle birleştirerek sınırlar.

## Hızlı Çalıştırma

```bash
python -m pusula swarm
```
