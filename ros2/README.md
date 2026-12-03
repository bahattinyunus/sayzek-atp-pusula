# 🤖 ROS 2 (Humble / Iron) + PX4 MAVROS Entegrasyonu

Bu dizin, **SAYZEK-ATP-PUSULA** olgunluk modelindeki **Seviye 3 (Sistem Entegratörü)** katmanı için referans ROS 2 otonomi düğümünü (`pusula_autonomy`) barındırır.

`pusula_autonomy_node.py`, çekirdek `pusula` algoritmalarını (`fuse_eo_ir`, `SmallObjectDetector`, `KalmanTargetTracker`, `GimbalPIDController` ve `GPSDeniedEKF`) doğrudan ROS 2 DDS ağına ve PX4/MAVROS uçuş kontrolcüsü arayüzüne bağlar.

---

## 📋 Konu (Topic) Kontratı

| Yön | Topic Adı | Mesaj Tipi | DDS QoS Profili | Frekans / Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| **Giriş (Sub)** | `/camera/eo` | `sensor_msgs/msg/Image` | `BEST_EFFORT`, `VOLATILE`, `KEEP_LAST(5)` | Gündüz EO kamera akışı (`mono8`/`rgb8`/`bgr8`) |
| **Giriş (Sub)** | `/camera/ir` | `sensor_msgs/msg/Image` | `BEST_EFFORT`, `VOLATILE`, `KEEP_LAST(5)` | Termal IR kamera akışı (`mono8`/`mono16`/`32FC1`) |
| **Giriş (Sub)** | `/imu/data` | `sensor_msgs/msg/Imu` | `BEST_EFFORT`, `VOLATILE`, `KEEP_LAST(5)` | GPS-Denied EKF öngörü adımı için IMU ivme verisi |
| **Çıkış (Pub)** | `/mavros/setpoint_velocity/cmd_vel` | `geometry_msgs/msg/TwistStamped` | `RELIABLE`, `VOLATILE`, `KEEP_LAST(10)` | PX4 Offboard hız komutu (varsayılan **20 Hz** heartbeat) |
| **Çıkış (Pub)** | `/pusula/gimbal_cmd` | `geometry_msgs/msg/Vector3Stamped` | `RELIABLE`, `VOLATILE`, `KEEP_LAST(10)` | `x`: pan (deg/s), `y`: tilt (deg/s), `z`: hedef skoru |

---

## ⚙️ Kurulum ve Çalıştırma

### 1. Ön Gereksinimler (Ubuntu 22.04 + ROS 2 Humble veya Ubuntu 24.04 + ROS 2 Iron)

```bash
# ROS 2 ortamını yükleyin (Humble veya Iron)
source /opt/ros/humble/setup.bash

# MAVROS ve gerekli ROS 2 mesaj paketleri
sudo apt update && sudo apt install -y \
  ros-$ROS_DISTRO-mavros \
  ros-$ROS_DISTRO-mavros-extras \
  ros-$ROS_DISTRO-sensor-msgs \
  ros-$ROS_DISTRO-geometry-msgs

# Çekirdek PUSULA Python paketini kurun
pip install -e .
```

### 2. Düğümü Çalıştırma

**Canlı ROS 2 + PX4/MAVROS ortamında:**

```bash
# 1. Terminal: MAVROS köprüsünü PX4 SITL veya Pixhawk seri portu ile başlatın
ros2 launch mavros px4.launch fcu_url:="udp://:14540@127.0.0.1:14557"

# 2. Terminal: PUSULA otonomi düğümünü çalıştırın
python3 ros2/pusula_autonomy_node.py
```

**ROS 2 kurulu olmayan geliştirme ortamında (Mock / Yedek Mod):**

`rclpy` bulunmadığında düğüm otomatik olarak hafif mock katmanına geçer; sentetik EO/IR ve IMU verisiyle uçtan uca akışı doğrulayabilirsiniz:

```bash
python3 ros2/pusula_autonomy_node.py --mock
```

---

## 📚 İleri Okuma

Taktik RF linkleri için DDS QoS seçimi, PX4 Offboard heartbeat zamanlaması ve Docker tabanlı uç dağıtım detayları için bkz:
- [06. ROS 2, MAVLink ve Docker Uç Dağıtım Rehberi](../docs/06-ros2-mavlink-deployment.md)
