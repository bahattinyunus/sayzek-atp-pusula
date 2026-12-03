# 6. ROS 2, MAVLink ve Docker ile Uç Platforma (Edge) Dağıtım

Bu rehber, **SAYZEK-ATP-PUSULA** geliştirici olgunluk modelindeki **Seviye 3 (Sistem Entegratörü)** geçişini kapsar: Python/C++ ile geliştirilen yapay zekâ ve sensör füzyonu algoritmalarının **ROS 2 (Humble/Iron)** ağına bağlanması, **PX4/MAVLink** uçuş kontrolcüsüne güvenli komut aktarımı ve **Docker** ile deterministik uç platform dağıtımı.

---

## 🧭 Seviye 3 Entegrasyon Mimarisi

```mermaid
flowchart LR
    subgraph SENSORS["Platform Sensörleri"]
        EO["/camera/eo\n(Image - Best-Effort)"]
        IR["/camera/ir\n(Image - Best-Effort)"]
        IMU["/imu/data\n(Imu - Best-Effort)"]
    end

    subgraph NODE["pusula_autonomy_node (ROS 2 / DDS)"]
        FUSE["fuse_eo_ir +\nSmallObjectDetector"]
        TRK["KalmanTargetTracker +\nGimbalPIDController"]
        EKF["GPSDeniedEKF\n(IMU + V-SLAM)"]
    end

    subgraph ACTUATORS["Uçuş Kontrol ve Faydalı Yük"]
        MAVROS["MAVROS / PX4\n/mavros/setpoint_velocity/cmd_vel\n(20 Hz Offboard Heartbeat)"]
        GIMBAL["EO/IR Gimbal\n/pusula/gimbal_cmd"]
    end

    EO --> FUSE
    IR --> FUSE
    FUSE --> TRK
    TRK --> GIMBAL
    TRK --> MAVROS
    IMU --> EKF --> MAVROS
```

Referans uygulama: [`ros2/pusula_autonomy_node.py`](../ros2/pusula_autonomy_node.py)

---

## 📡 ROS 2 DDS QoS Profilleri: Taktik RF Bağlantılarında `Best-Effort` vs `Reliable`

ROS 2, veri dağıtım katmanı olarak **DDS (Data Distribution Service)** (CycloneDDS / Fast DDS) kullanır. Savunma sahasında radyo frekans (RF) bağlantıları yüksek gecikme, karıştırma (jamming) ve paket kaybına maruz kalır. Yanlış QoS seçimi kontrol döngüsünü kilitleyebilir.

### Karar Matrisi

| Veri Kanalı | Önerilen Reliability | Durability | History / Depth | Taktik Gerekçe |
| :--- | :--- | :--- | :--- | :--- |
| **Kamera (`/camera/eo`, `/camera/ir`)** | `BEST_EFFORT` | `VOLATILE` | `KEEP_LAST(5)` | Kaybolan eski görüntü karesinin yeniden iletilmesi (retransmission) güncel kareyi geciktirir; en taze kare her zaman önceliklidir. |
| **Yüksek Hızlı IMU (`/imu/data`)** | `BEST_EFFORT` | `VOLATILE` | `KEEP_LAST(5)` | 100–400 Hz IMU akışında TCP benzeri tekrar deneme (NACK/ACK) kuyruk birikmesine ve EKF faz gecikmesine yol açar. |
| **Gimbal ve Offboard Komutları** | `RELIABLE` *(yerel IPC)* / `BEST_EFFORT` *(RF link)* | `VOLATILE` | `KEEP_LAST(10)` | Platform içi (Jetson ↔ Pixhawk) yerel bağlantıda `RELIABLE` güvenlidir; yer istasyonu üzerinden RF ile gönderiliyorsa `BEST_EFFORT` + yüksek frekans tercih edilmelidir. |
| **Sürü Görev / Konsensüs Durumu** | `RELIABLE` | `TRANSIENT_LOCAL` | `KEEP_LAST(1)` | Ağa sonradan katılan veya RF kesintisinden dönen unsurun son görev tablosunu eksiksiz alması gerekir. |

> [!TIP]
> **Taktik RF Kuralı:** Sürekli güncellenen durum/sensör verisinde (`Image`, `Imu`, `Odometry`) `BEST_EFFORT` kullanarak "eski veriyi kurtarmaya çalışırken yeni veriyi kaçırma" (head-of-line blocking) riskini ortadan kaldırın. Yalnızca ayrık (event-driven) kritik komutlarda (görev iptali, angajman izni, geofence güncellemesi) `RELIABLE` + `Deadline` kullanın.

---

## ✈️ PX4 / MAVLink Offboard Heartbeat ve Failsafe Yönetimi

PX4 uçuş kontrolcüsü, harici bir görev bilgisayarından (ör. NVIDIA Jetson) gelen otonom hız veya konum komutlarını kabul etmek için **OFFBOARD** modunu kullanır.

### Kritik Mühendislik Kuralları

1. **Minimum > 2 Hz, Önerilen ≥ 20 Hz Setpoint Akışı:**
   PX4, `COM_OF_LOSS_T` (varsayılan 0.5–1.0 sn) süresi içinde geçerli bir MAVLink setpoint mesajı (`SET_POSITION_TARGET_LOCAL_NED`) almazsa otomatik olarak OFFBOARD modundan çıkar ve failsafe (RTL / Land / Loiter) devreye girer. `PusulaAutonomyNode`, bu nedenle sensör karelerinden bağımsız bir **20 Hz zamanlayıcı** (`_on_control_tick`) ile `/mavros/setpoint_velocity/cmd_vel` yayınlar.
2. **Mod Geçişi Öncesi Ön Akış (Pre-Stream):**
   PX4, OFFBOARD moduna geçmeden önce en az 1–2 saniye boyunca kesintisiz setpoint akışı görmek ister. Görev başlatma sekansında önce düğüm başlatılmalı, ardından `MAV_CMD_DO_SET_MODE` ile OFFBOARD etkinleştirilmelidir.
3. **GPS-Denied (Kör) Uçuşta EKF2 Entegrasyonu:**
   Uydu karıştırması altında `GPSDeniedEKF` çıktısı, MAVROS üzerinden `/mavros/vision_pose/pose` (`VISION_POSITION_ESTIMATE`) konusuna beslenerek PX4'ün dahili EKF2 filtresinde `EKF2_EV_CTRL` parametresi ile görsel seyrüsefer kaynağı olarak kullanılabilir.
4. **Hedef Kaybı (Target Loss) Davranışı:**
   EO/IR hattında hedef izi kaybolduğunda (`_active_track is None`), düğüm kontrolsüz sürüklenmeyi önlemek için EKF hız kestirimine ters yönde sönümleme uygulayarak platformu güvenli asılı kalma (hover) durumuna çeker.

---

## 🐳 Docker ile Uç Platforma (Edge) Dağıtım

Depo kök dizinindeki [`Dockerfile`](../Dockerfile), iki aşamalı (multi-stage) üretim imajı oluşturur:
- **Aşama 1 (`cpp-builder`):** CMake + g++ ile sıfır dinamik bellek tahsisli C++17 RTOS çıkarım çekirdeğini (`cpp/edge_rt_demo`) `-O3` optimizasyonu ile derler ve sembolleri temizler (`strip`).
- **Aşama 2 (`runtime`):** Hafif `python:3.12-slim` tabanı üzerine `sayzek-atp-pusula` paketini ve derlenmiş `/usr/local/bin/edge_rt_demo` ikilisini yerleştirir, root olmayan `pusula` kullanıcısı ile çalıştırır.

### İmajı Derleme ve Çalıştırma

```bash
# 1. Üretim imajını derle
docker build -t sayzek-atp-pusula:latest .

# 2. Varsayılan giriş noktası: tüm 5 odak alanı demosunu uçtan uca çalıştır
docker run --rm sayzek-atp-pusula:latest

# 3. Belirli bir modülü çalıştır (ör. EO/IR veya SWaP-C)
docker run --rm sayzek-atp-pusula:latest eoir
docker run --rm sayzek-atp-pusula:latest swap-c

# 4. Derlenmiş C++17 RTOS çıkarım çekirdeğini doğrudan çalıştır
docker run --rm --entrypoint /usr/local/bin/edge_rt_demo sayzek-atp-pusula:latest

# 5. ROS 2 otonomi düğümünü mock modda doğrula
docker run --rm --entrypoint python sayzek-atp-pusula:latest /app/ros2/pusula_autonomy_node.py --mock
```

### Saha / NVIDIA Jetson Dağıtım İpuçları

Gerçek bir uç platformda (ör. Jetson Orin + Linux `PREEMPT_RT`) ROS 2 DDS keşfi ve deterministik gecikme için:

```bash
docker run --rm \
  --network host \
  --ipc host \
  --ulimit rtprio=99 \
  --ulimit memlock=-1 \
  -e ROS_DOMAIN_ID=42 \
  -e RMW_IMPLEMENTATION=rmw_cyclonedds_cpp \
  sayzek-atp-pusula:latest
```

- `--network host` ve `--ipc host`: DDS multicast keşfi ve sıfır kopyalı (zero-copy) paylaşımlı bellek aktarımı için gereklidir.
- `--ulimit rtprio=99` ve `--ulimit memlock=-1`: Gerçek zamanlı iş parçacığı önceliği ve bellek kilitleme (`mlockall`) ile sayfa hatası (page fault) kaynaklı gecikme sıçramalarını engeller.
