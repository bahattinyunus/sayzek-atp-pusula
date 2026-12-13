# 🧭 SAYZEK-ATP-PUSULA: Savunma Sanayii Yapay Zekâ Doktrini, Referans Algoritmalar ve Sistem Mimarisi Rehberi

<p align="center">
  <img src="assets/banner.jpg" alt="SAYZEK-ATP-PUSULA Hero Banner" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT" />
  <img src="https://img.shields.io/badge/Status-Active-success.svg" alt="Status: Active" />
  <img src="https://img.shields.io/badge/Domain-Defense_AI_%26_Edge-blue.svg" alt="Domain: Defense AI & Edge" />
  <img src="https://img.shields.io/badge/Ecosystem-SAYZEK_ATP-red.svg" alt="Ecosystem: SAYZEK ATP" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/C%2B%2B-17_RTOS-00599C.svg" alt="C++17 RTOS" />
  <img src="https://img.shields.io/badge/Rust-Safe_Core-DEA584.svg" alt="Rust Safe Core" />
  <img src="https://img.shields.io/badge/ROS_2-Humble%2FIron-22314E.svg" alt="ROS 2 Humble/Iron" />
  <img src="https://img.shields.io/badge/Docker-Edge_Ready-2496ED.svg" alt="Docker Ready" />
  <img src="https://img.shields.io/badge/Tests-223_Passing-10B981.svg" alt="223 Passing Tests" />
  <img src="https://img.shields.io/badge/Release-v1.5.0-00E5FF.svg" alt="Release v1.5.0" />
</p>

Bu depo, Savunma Sanayii Başkanlığı (SSB) ve YÖK işbirliği ile yürütülen **SAYZEK (Savunma Sanayii Yapay Zekâ Yetenek Kümelenmesi) Akademik Tez Programı (ATP)** vizyonunu temel alan, ancak ekosisteme dahil olsun veya olmasın tüm mühendislere, akademisyenlere ve sistem mimarlarına yön göstermek için hazırlanmış **açık kaynaklı bir doktrin, 2026–2035 teknoloji pusulası ve uçtan uca çalıştırılabilir savunma YZ mühendislik platformudur**.

> **Özet Rakamlarla SAYZEK-ATP-PUSULA v1.5.0:** `25` Python modülü (`24` savunma/otonomi modülü + `cli.py`) • `17` uçtan uca çalıştırılabilir senaryo (`examples/01`–`17`) • `C++17` sıfır-tahsisli RTOS + `Rust (#![forbid(unsafe_code)])` güvenlik-kritik çekirdek • `ROS 2 Humble/Iron + PX4 MAVLink` referans düğümü • Sıfır-CDN **Air-Gapped HTML5 Komuta Paneli** • `18` kapsamlı Türkçe teknik doküman (`docs/`) & `25` somut SAYZEK-ATP tez konusu • `85+` terimlik sözlük • `17` görsel banner & infografik • `223` otomatik birim ve entegrasyon testi.

---

## 📑 İçindekiler (Table of Contents)

1. [🎯 Vizyon: Sivil YZ vs. Muharebe Sahası YZ](#-vizyon-neden-buradayız)
2. [🚀 Stratejik Odak Alanları (1–5)](#-stratejik-odak-alanları-ve-araştırma-konuları)
   - [1. Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu](#1-uçta-bilişim-edge-ai-ve-swap-c-optimizasyonu)
   - [2. Bilişsel Elektronik Harp (Cognitive EW), STFT Şelale & Telemetri](#2-bilişsel-elektronik-harp-cognitive-electronic-warfare)
   - [3. Sürü Zekası (Swarm Robotics), MARL & GPS-Denied V-SLAM](#3-sürü-zekası-swarm-robotics-ve-dağıtık-otonomi)
   - [4. Elektro-Optik (EO/IR) Füzyon, Küçük Hedef Takibi & Sentetik Veri Hattı](#4-elektro-optik-eoir-istihbarat-ve-hedefleme)
   - [5. Kapalı Ağ (Air-Gapped) Taktik Karar Destek, Harp Oyunları & OPORD](#5-sentetik-veri-üretimi-ve-taktik-karar-destek-harp-oyunları)
3. [🔭 Vizyon 2026–2035: Event-Vision, TRN, ISAC & Neuro-Symbolic ROE](#-vizyon-20262035-ve-yeni-nesil-referans-modüller)
4. [🛡️ Katmanlı Anti-İHA (Counter-UAS), Denizde İDA (COLREGs) & Hasmane Dayanıklılık](#-katmanlı-anti-iha-counter-uas-denizde-otonom-ida-colregs--hasmane-dayanıklılık)
5. [🔐 Taktik Siber-EH (IDS) & Byzantine Dayanıklı Federe Öğrenme](#-taktik-siber-eh-ids-ve-byzantine-dayanıklı-federe-öğrenme)
6. [🗺️ 3B Tehdit Farkındalıklı Rota Planlama & Uçta Kestirimci Bakım (PHM/RUL)](#-3b-tehdit-farkındalıklı-rota-planlama-ve-uçta-kestirimci-bakım-phmrul)
7. [🏗️ Çoklu-Alan Sistem Mimarisi ve Tam Modül Kataloğu](#-depo-mimarisi-ve-tam-modül-kataloğu)
8. [⚡ C++17 RTOS, Rust Güvenlik Çekirdeği & Air-Gapped HTML5 Pano](#-c17-rtos-rust-güvenlik-çekirdeği-ve-air-gapped-html5-pano)
9. [🤖 ROS 2 (Humble/Iron), PX4 MAVLink ve Docker Uç Dağıtımı](#-ros-2-mavlink-ve-docker-uç-dağıtımı)
10. [🔧 SWaP-C Gömülü Donanım & SDR Laboratuvar Özeti](#-swap-c-gömülü-donanım-ve-sdr-laboratuvar-özeti)
11. [💻 Hızlı Başlangıç, CLI, API Örnekleri ve 17 Senaryo Galerisi](#-hızlı-başlangıç-cli-api-örnekleri-ve-17-senaryo-galerisi)
12. [🛠️ Geliştirici Olgunluk Modeli (Seviye 1 → Seviye 4) & 90 Günlük Sprint](#-geliştirici-olgunluk-modeli-roadmap)
13. [🎓 SAYZEK-ATP Tez Kataloğu, Standartlar & Teknik Kütüphane](#-sayzek-atp-tez-kataloğu-standartlar-ve-teknik-kütüphane)
14. [📊 Doğrulanmış Referans Mühendislik Metrikleri](#-referans-mühendislik-metrikleri)
15. [❓ Sıkça Sorulan Sorular (SSS) & Etik İlkeler](#-sıkça-sorulan-sorular-ve-etik-ilkeler)
16. [🤝 Katkıda Bulunma (Contributing)](#-katkıda-bulunma-contributing)

---

## 🎯 Vizyon: Neden Buradayız?

Sivil dünyada yapay zekâ devasa veri merkezlerinde, sınırsız enerji ve yüksek işlem gücüyle çalışır. Hata yaptığında sayfayı yenilersiniz.

**Savunma sanayiinde ise kurallar farklıdır:**
Yapay zekâ modellerimiz; bulut bağlantısının koptuğu, GPS'in karıştırıldığı (**jamming**), batarya kapasitesinin kısıtlı olduğu ve saniyenin onda biri kadar bir gecikmenin (**latency**) platformun kaybına yol açabileceği **Muharebe Sahasında (Battlefield)** çalışmak zorundadır.

| Boyut | Sivil Yapay Zekâ | Savunma Sanayii / Muharebe Sahası YZ |
| :--- | :--- | :--- |
| **Hesaplama Ortamı** | Bulut GPU kümeleri, sınırsız güç | **SWaP-C** kısıtlı Jetson / NPU / FPGA (2.5W–60W) |
| **Gecikme (Latency)** | Ortalama gecikme (p50) yeterlidir | **Deterministik WCET / p99** görev son tarihi zorunludur |
| **Bağlantı & Ağ** | Yüksek bant genişlikli internet | **Air-Gapped (kapalı ağ)**, karıştırılmış RF, paket kaybı (DIL) |
| **Seyrüsefer** | Kesintisiz GNSS / GPS | **GPS-Denied** ortamlarda IMU + V-SLAM + TRN + Radar LOS |
| **Veri & Tehditler** | Durağan, etiketli büyük veri setleri | **Unknown-Unknown** RF, Siber-EH spoofing, Byzantine zehirleme |
| **Güvenlik & Etik** | Sayfa yenileme / yeniden deneme | **DO-178C / MIL-STD**, OOD kalkanı, **Human-in-the-Loop ROE** |

Bu pusula, *"Python'da model eğittim"* seviyesinden çıkıp, *"Modelimi INT8 ile sıkıştırdım, C++17 ve `#![forbid(unsafe_code)]` Rust çekirdeklerle donanıma gömdüm, ROS 2 / MAVLink ağına bağladım, Siber-EH/OOD/ROE güvenlik kapısından geçirdim ve hata toleranslı otonom sürü mimarisi kurdum"* seviyesine geçmek isteyen mühendisler için hem teorik doktrin hem de **doğrulanmış kod tabanı** sunar.

---

## 🚀 Stratejik Odak Alanları ve Araştırma Konuları

<p align="center">
  <img src="assets/banner_edge_ew.jpg" alt="Edge-AI SWaP-C ve Bilişsel Elektronik Harp" width="100%" />
</p>

### 1. Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu
Platformların (İHA, İDA, İKA) karar mekanizmaları dışarıya bağımlı olamaz. Algoritmalar, platformun üzerindeki kısıtlı donanımda deterministik olarak çalışmalıdır. *SWaP-C (Size, Weight, Power and Cost)* savunma sanayiinin anayasasıdır.

* **Derin Donanım Optimizasyonu:** Modellerin TensorRT, ONNX Runtime veya OpenVINO ile NVIDIA Jetson (Orin/Xavier), Hailo-8 ve FPGA/NPU kartlara uyarlanması.
* **Model Sıkıştırma (Compression):** Simetrik/asimetrik INT8 ve FP16 niceleme (*quantization*), büyüklük tabanlı budama (*pruning*) ve SQNR/MSE kalite takibi (`edge_ai.py`).
* **Pareto Cephesi & RTOS Determinizmi:** `WCET`, enerji/çıkarım (`mJ`) ve bellek bütçesini eşzamanlı optimize eden Pareto analizi (`benchmarks.py`); Linux `PREEMPT_RT` / VxWorks / QNX için **sıfır heap tahsisli C++17 çekirdekler**.

### 2. Bilişsel Elektronik Harp (Cognitive Electronic Warfare)
Modern sahada yazılım tanımlı radarlar (AESA/SDR) daha önce hiç görülmemiş (**unknown-unknown**) frekans ve modülasyonlarda sinyal yayabilir.

* **Kör Spektrum Analizi & STFT Şelale (Waterfall):** IQ akışlarının FFT/STFT, spektral entropi, PAPR ve medyan/MAD adaptif eşiğiyle anlık sınıflandırılması ve bilinmeyen tehditlerin işaretlenmesi (`cognitive_ew.py`, `ew_waterfall.py`).
* **Otonom Karşı Tedbir & Elektronik Koruma (EP):** UCB1 Pekiştirmeli Öğrenme ile saniyeler içinde `DRFM_DECEPTION`, `SPOT_JAMMING`, `SWEEP_JAMMING` veya `BARRAGE_NOISE` seçimi; `FrequencyAgilityEP` ile karıştırma altında paket hayatta kalma oranını `%0 → %100` bandına taşıma.
* **FHSS Atlama Tahmini & Taktik Telemetri:** Geçiş matrisi tabanlı FHSS kanal öngörüsü, `CRC-16/CCITT` korumalı 44 baytlık telemetri çerçeveleme ve karıştırma altında Friis / SINR bağlantı bütçesi (`telemetry.py`).

---

<p align="center">
  <img src="assets/banner_swarm_eoir.jpg" alt="Sürü Otonomisi ve EO/IR Hedefleme" width="100%" />
</p>

### 3. Sürü Zekası (Swarm Robotics) ve Dağıtık Otonomi
Tek bir yüksek maliyetli platform yerine, kayıplara dayanıklı ve merkezi sunucuya bağımlı olmayan (**decentralized**) otonom sürüler asimetrik üstünlük sağlar.

* **Merkeziyetsiz Konsensüs ve Hata Toleransı:** Sürüdeki bir İHA düştüğünde görevlerin (keşif, röle, gözetleme) kalan unsurlara otonom devri (`swarm_autonomy.py`, `mission_sim.py`).
* **GPS-Denied (Kör) Navigasyon:** RF karıştırma bölgesine (`JammingZone`) girildiğinde otomatik **IMU + V-SLAM EKF** geçişiyle sürüklenmeyi `27.17 m → 1.15 m` bandına düşürme.
* **Çoklu-Ajan Pekiştirmeli Öğrenme (MARL):** İşbirlikçi ödül paylaşımıyla ajanların radar/SAM tehdit hücrelerinden kaçınarak hedefi ortaklaşa çevrelemesi (`marl_swarm.py`).

### 4. Elektro-Optik (EO/IR) İstihbarat ve Hedefleme
Gece, sis, kum fırtınası ve kamuflaj altında uzak ve küçük hedeflerin (mini-İHA, periskop, zırhlı araç) tespit edilip yüksek hızlı manevralarda takibinin sürdürülmesi gerekir.

* **Çoklu Spektral Sensör Füzyonu & SAR/Akustik İstihbarat:** Termal (IR) ve Gündüz (EO) füzyonu (`eo_ir_targeting.py`) yanında, sentetik Gamma benekli SAR görüntülerinde **Lee despeckling + 2B CA-CFAR** ve RF-sessiz ortamlarda **akustik rotor harmoniği** tespiti (`sar_and_acoustic.py`).
* **Küçük Hedef Tespiti, Takip & Otonom Gimbal:** CFAR yerel arka plan bastırma, Kalman + Hungarian (`linear_sum_assignment`) çoklu hedef takibi ve Pan/Tilt PID gimbal kontrolcüsü.
* **Çoklu-Hava Sentetik Veri Seti & Metrik Paketi:** `clear`, `foggy_night`, `sandstorm`, `thermal_clutter` koşullarında COCO + `.npz` veri seti üretimi (`dataset_pipeline.py`) ve `IoU`, `Precision/Recall`, `F1`, `AP@0.5`, `FAR` değerlendirme motoru (`vision_metrics.py`).

---

<p align="center">
  <img src="assets/banner_tactical_c2.jpg" alt="Kapalı Ağ Taktik Komuta Kontrol ve Harp Oyunları" width="100%" />
</p>

### 5. Sentetik Veri Üretimi ve Taktik Karar Destek (Harp Oyunları)
Taktik karar destek sistemleri dış internete tamamen kapalı (**air-gapped**) ağlarda, halüsinasyon riskinden arındırılmış ve angajman kurallarına (ROE) bağlı olarak çalışmalıdır.

* **Kapalı Ağ (Air-Gapped) Doktrin RAG & STANAG 4609:** Sıfır ağ bağımlılığıyla çalışan BM25 doktrin arama motoru (`tactical_dss.py`), MISB ST 0601 ikili KLV üstveri çerçeveleme ve heterojen **MUM-T (İHA + İDA + İKA + İnsanlı C2)** görev koordinasyonu (`mumt_stanag.py`).
* **Harp Oyunu COA & Otomatik 5 Paragraflı OPORD:** Durum, Vazife, İcra, İdari/Lojistik ve Komuta-Muhabere bölümlerini doktrin atıfları (`DOC-*`) ve zorunlu **Human-in-the-Loop** ROE onay kapılarıyla üreten karar destek hattı (`opord.py`).

---

## 🔭 Vizyon 2026–2035 ve Yeni Nesil Referans Modüller

<p align="center">
  <img src="assets/banner_vision_2035.svg" alt="SAYZEK-ATP-PUSULA Vision 2026-2035" width="100%" />
</p>

2026–2035 muharebe sahası *"daha büyük model"* değil, **Watt Başına Karar Hızı (`Decisions / Watt / Gram`)**, **RF-sessiz seyrüsefer**, **tek dalga formunda haberleşme+radar (ISAC)** ve **doğrulanabilir güvenlik (Neuro-Symbolic Assurance)** yarışıdır. Depoda bu ufkun 4 çalıştırılabilir referans modülü yer alır:

| Yeni Nesil Teknoloji | Modül | Öne Çıkan Mühendislik Yeteneği |
| :--- | :--- | :--- |
| **Nöromorfik Olay Kamerası (DVS)** | [`event_vision.py`](src/pusula/event_vision.py) | Mikrosaniye asenkron olay akışı, zaman-yüzeyi, `0.015 ms` etkin gecikmeli hızlı mini-İHA kestirimi |
| **Arazi Bağıl Seyrüseferi (TRN)** | [`terrain_nav.py`](src/pusula/terrain_nav.py) | GPS-Denied & EMCON (RF-sessiz) ortamda sentetik DEM + NCC konumlandırma (`0.03–0.08 m` hata) |
| **ISAC (OFDM Haberleşme + Radar)** | [`isac_sim.py`](src/pusula/isac_sim.py) | Tek QPSK-OFDM dalga formunda eşzamanlı `54.6 Mbps` veri (`BER=0`) + `0.16 m` hatalı radar menzili |
| **Neuro-Symbolic ROE Doğrulayıcı** | [`roe_verifier.py`](src/pusula/roe_verifier.py) | `RULE-01..05` ile sivil bölge, OOD, güven, tali hasar ve zorunlu HITL onayı deterministik denetimi |

---

## 🛡️ Katmanlı Anti-İHA (Counter-UAS), Denizde Otonom İDA (COLREGs) & Hasmane Dayanıklılık

<p align="center">
  <img src="assets/banner_counter_uas.jpg" alt="Counter-UAS & Layered Air Defense" width="100%" />
</p>

- **Katmanlı Anti-İHA Savunması ([`counter_uas.py`](src/pusula/counter_uas.py)):** Radar RCS, RF kontrol linki, akustik rotor harmoniği ve EO/IR olasılıklarını **Bayesian log-odds** ile birleştirir; TTI (çarpma süresi) bazlı tehdit sıralaması yapar, menzile göre efektör (`RF_JAM`, `DIRECTED_ENERGY`, `KINETIC_INTERCEPT`, `TRACK_ONLY`) seçer ve her angajmanı `NeuroSymbolicROEVerifier` kapısından geçirir.

<p align="center">
  <img src="assets/banner_maritime_ida.jpg" alt="Maritime USV (IDA) Autonomy & COLREGs" width="100%" />
</p>

- **Denizde Otonom İDA Sürüleri & COLREGs ([`maritime_ida.py`](src/pusula/maritime_ida.py)):** İnsansız Deniz Araçları (İDA) için CPA/TCPA kinematik hesabı, uluslararası **COLREGs Kurallar 13/14/15** (yetişme, pruva-pruvaya, sancaktan aykırı geçiş) kaçınma kontrolcüsü ve Douglas deniz durumu akıntı/dalga sapması altında çarpışmasız devriye simülatörü.

<p align="center">
  <img src="assets/banner_adversarial_ood.svg" alt="Adversarial Robustness & OOD Shield" width="100%" />
</p>

- **Hasmane Dayanıklılık & Mahalanobis OOD Güvenlik Duvarı ([`adversarial_defense.py`](src/pusula/adversarial_defense.py)):** EO/IR görüntülerine enjekte edilen hasmane yama/aldatma saldırılarına karşı uzamsal medyan temizleme (`3x3`) ve çok boyutlu sensör gömüleri üzerinde **Mahalanobis OOD** anomali skoru (`ood_score` ∈ `[0, 1]`) üretimi.
- **Otomatik Sistem Sağlık Raporu ([`report_generator.py`](src/pusula/report_generator.py)):** Tek komutla (`python -m pusula health`) SWaP-C, EKF, TRN, ISAC ve ROE alt sistemlerini test edip Markdown + JSON rapor üretir.

---

## 🔐 Taktik Siber-EH (IDS) ve Byzantine Dayanıklı Federe Öğrenme

<p align="center">
  <img src="assets/banner_cyber_fedavg.svg" alt="Cyber-EW IDS & Byzantine Federated AI" width="100%" />
</p>

Modern otonom platformların yalnızca fiziksel/RF katmanında değil, **veri bağı (MAVLink/DDS) ve dağıtık model güncelleme** katmanında da sıfır-güven korumasına ihtiyacı vardır:

- **Taktik Siber-EH & Sıfır-Güven IDS ([`cyber_ew_ids.py`](src/pusula/cyber_ew_ids.py)):** Her telemetri/komuta paketini gerçek zamanlı denetleyerek `CRC_TAMPER`, `UNAUTHORIZED_SRC`, `REPLAY_ATTACK`, Haversine 3B kinematik hız aşımı (`GPS_SPOOFING`) ve 1.0 saniyelik kayan pencere taşma (`FLOOD_DOS`) saldırılarını yakalar; zehirlenmeyen durum takibiyle `1080` paketlik karma akışta **%98.12 recall / %100.00 precision (0 yanlış pozitif)** sunar.
- **Byzantine Dayanıklı INT8 Federe Öğrenme ([`federated_edge.py`](src/pusula/federated_edge.py)):** Kesintili ve sınırlı bant genişliğine (DIL) sahip taktik ağlarda düşük kaliteli bağlantıları (`min_link_quality`) eler, `quantize_tensor_int8` ile yukarı bağlantı trafiğini **`~%71.88–74.22`** oranında sıkıştırır ve kötücül zehirleme düğümlerine karşı koordinat bazlı budanmış ortalama (`trimmed_mean`) / medyan ile standart `FedAvg`'ye göre **`369x–448x`** daha düşük parametre hatası elde eder.

```bash
python -m pusula cyber
python -m pusula fedavg
python examples/14_cyber_ew_ids.py
python examples/17_federated_edge_byzantine.py
```

---

## 🗺️ 3B Tehdit Farkındalıklı Rota Planlama ve Uçta Kestirimci Bakım (PHM/RUL)

<p align="center">
  <img src="assets/banner_route_phm.svg" alt="3D Threat-Aware Routing & Edge PHM" width="100%" />
</p>

- **3B Tehdit Farkındalıklı A\* & DEM Radar LOS Maskeleme ([`path_planning.py`](src/pusula/path_planning.py)):** Sayısal Yükseklik Modeli (DEM) üzerinde 3B görüş hattı (Line-of-Sight) ışın taraması (`compute_radar_visibility_map`) ile tepe ve sırtların arkasında kalan radar kör bölgelerini hesaplar. `ThreatAwareAStarPlanner`, mesafe + radar maruziyeti + tırmanma maliyetini birlikte en aza indirerek naif rotada `230.47` olan radar maruziyetini **`0.00`** düzeyine indirir (`%77.9` arazi maskelemesi).
- **Uçta Kestirimci Bakım — PHM & RUL ([`predictive_maintenance.py`](src/pusula/predictive_maintenance.py)):** Tahrik titreşimi (`RMS g`), motor sıcaklığı (`°C`), batarya gerilimi (`V`) ve akım (`A`) telemetrisi üzerinden `[0, 1]` sağlık indeksi (`Health Index`) ve doğrusal bozunma eğimiyle **Kalan Faydalı Ömür (RUL)** hesaplar; eşik aşımlarında `HIGH_VIBRATION`, `OVER_TEMPERATURE`, `VOLTAGE_SAG` bayraklarıyla `NOMINAL → SCHEDULE_INSPECTION → RTB_IMMEDIATE` kararını üretir.

```bash
python -m pusula route
python -m pusula phm
python examples/15_threat_aware_path_planning.py
python examples/16_predictive_maintenance_phm.py
```

---

## 🏗️ Depo Mimarisi ve Tam Modül Kataloğu

<p align="center">
  <img src="assets/architecture_infographic.jpg" alt="SAYZEK-ATP-PUSULA Çoklu-Alan Sistem Mimarisi" width="95%" />
</p>

```mermaid
flowchart LR
    subgraph SENSORS["Sensör & Veri Bağı Katmanı (Uç Platform)"]
        EO["Gündüz EO / DVS"]
        IR["Termal LWIR/MWIR"]
        SAR["SAR + Akustik Rotor"]
        SDR["SDR / RF IQ + ISAC"]
        IMU["IMU + V-SLAM + DEM + PHM"]
    end

    subgraph EDGE["Edge-AI, C++17/Rust & Güvenlik"]
        SWAPC["SWaP-C Pareto, INT8 & PHM"]
        FUSION["EO/IR + SAR/CA-CFAR + Bayesian C-UAS"]
        WF["STFT Şelale + Bilişsel EH/EP"]
        NAV["EKF + TRN + 3B LOS A* + COLREGs"]
        SHIELD["Cyber-IDS + Mahalanobis OOD + Byzantine FedAvg"]
    end

    subgraph AUTONOMY["Sürü, ROS 2 & Air-Gapped C2"]
        SWARM["Konsensüs, MARL & Heterojen MUM-T"]
        ROS2["ROS 2 / PX4 MAVLink + STANAG 4609 KLV"]
        C2["Air-Gapped RAG + OPORD + ROE + HTML5 Pano"]
    end

    EO & IR & SAR --> FUSION --> SHIELD --> ROS2
    SDR --> WF --> SWARM
    IMU --> NAV --> SWARM
    SWAPC -.-> EDGE
    SWARM --> ROS2 --> C2
```

<details>
<summary><b>📂 Tam Dizin Ağacı ve 25 Python + C++17 + Rust Çekirdek Bileşen Listesini Genişlet</b></summary>

```text
sayzek-atp-pusula/
├── assets/                             # 17 koyu-tema banner & infografik (10 Nano Banana JPG + 7 SVG)
├── src/pusula/                         # 25 çekirdek Python modülü (24 alan modülü + cli.py)
│   ├── edge_ai.py                      # SWaP-C, INT8/FP16 niceleme, budama, RTOS WCET
│   ├── benchmarks.py                   # SWaP-C Pareto cephesi & niceleme hassasiyet taraması
│   ├── predictive_maintenance.py       # Uçta kestirimci bakım (PHM), Health Index & RUL tahmini
│   ├── cognitive_ew.py                 # Sentetik IQ RF, kör spektrum, UCB1 RL, FHSS tahmini
│   ├── ew_waterfall.py                 # STFT zaman-frekans şelale & Frekans Çevikliği EP
│   ├── telemetry.py                    # CRC-16/CCITT 44-bayt telemetri & Friis/SINR bütçesi
│   ├── cyber_ew_ids.py                 # Sıfır-güven MAVLink/DDS IDS (CRC, Replay, Spoof, DoS)
│   ├── swarm_autonomy.py               # Merkeziyetsiz konsensüs & GPS-Denied IMU+V-SLAM EKF
│   ├── mission_sim.py                  # Karıştırma bölgesi + EKF geçişi + İHA kayıp simülatörü
│   ├── marl_swarm.py                   # İşbirlikçi Çoklu-Ajan Q-Learning (MARL) sürü eğitimi
│   ├── path_planning.py                # 3B DEM radar LOS maskeleme & tehdit farkındalıklı A*
│   ├── federated_edge.py               # DIL ağlarda Byzantine dayanıklı INT8 FedAvg / Trimmed-Mean
│   ├── eo_ir_targeting.py              # EO/IR füzyon, CFAR küçük hedef, Kalman & Gimbal PID
│   ├── sar_and_acoustic.py             # SAR Lee filtresi, 2D CA-CFAR & akustik mini-İHA rotor tespiti
│   ├── dataset_pipeline.py             # Çoklu-hava sentetik EO/IR COCO + .npz veri seti hattı
│   ├── vision_metrics.py               # IoU, Precision/Recall, F1, AP@0.5 ve FAR değerlendirme
│   ├── tactical_dss.py                 # Sentetik sahne, Air-Gapped BM25 RAG & Harp Oyunu COA
│   ├── opord.py                        # Çoklu-kare EO/IR takip & 5 paragraflı Türkçe OPORD
│   ├── mumt_stanag.py                  # STANAG 4609 (MISB ST 0601) KLV & heterojen MUM-T koordinasyonu
│   ├── maturity_assessment.py          # 6 eksenli SAYZEK Olgunluk Değerlendirme (Seviye 1→4)
│   ├── event_vision.py                 # Nöromorfik olay kamerası (DVS) & mikrosaniye hareket kestirimi
│   ├── terrain_nav.py                  # GPS-Denied & EMCON Arazi Bağıl Seyrüseferi (DEM + NCC)
│   ├── isac_sim.py                     # Tek dalga formunda OFDM haberleşme + radar (ISAC)
│   ├── roe_verifier.py                 # Neuro-Symbolic ROE & HITL güvence doğrulayıcısı
│   ├── counter_uas.py                  # Katmanlı Anti-İHA Bayesian sensör füzyonu & efektör seçimi
│   ├── maritime_ida.py                 # İDA (USV) CPA/TCPA, COLREGs Kurallar 13/14/15 & devriye
│   ├── adversarial_defense.py          # EO/IR hasmane yama temizleme & Mahalanobis OOD dedektörü
│   ├── report_generator.py             # Otomatik Markdown/JSON sistem sağlık raporu üreteci
│   ├── dashboard_exporter.py           # Sıfır-CDN Air-Gapped HTML5 taktik komuta paneli üreteci
│   └── cli.py                          # Birleşik etkileşimli terminal arayüzü (`pusula`)
├── examples/                           # 17 çalıştırılabilir uçtan uca mühendislik senaryosu (01–17)
├── cpp/                                # Seviye 2: Sıfır dinamik bellekli C++17 RTOS + CTest
├── rust/                               # Güvenlik-kritik `#![forbid(unsafe_code)]` Rust CRC-16 + ROE crate
├── ros2/                               # Seviye 3: ROS 2 Humble/Iron + PX4 MAVLink düğümü (`--mock`)
├── dashboard/                          # Çevrimdışı Air-Gapped HTML5 taktik komuta paneli çıktısı
├── docs/                               # 18 derin Türkçe doktrin, standart, donanım, mülakat & tez rehberi
├── tests/                              # 223 otomatik pytest birim & entegrasyon testi
├── SECURITY.md                         # Çift dilli Güvenlik & Sorumlu Savunma YZ Politikası
├── CHANGELOG.md                        # Sürüm geçmişi (v1.0.0 → v1.5.0)
├── Dockerfile                          # Python 3.12 + C++17 çok aşamalı uç dağıtım konteyneri
└── .github/workflows/ci.yml            # Python (3.10–3.12) + C++17 CTest + Rust Cargo CI hattı
```

</details>

---

## ⚡ C++17 RTOS, Rust Güvenlik Çekirdeği ve Air-Gapped HTML5 Pano

<p align="center">
  <img src="assets/banner_cpp_rtos.svg" alt="C++17 RTOS & Zero-Allocation Engine" width="100%" />
</p>

Seviye 2 (Gömülü YZ Mühendisi) ve DAL-A/B güvenlik kritik modüller için depo iki farklı düşük seviye referans sunar:

1. **Sıfır Dinamik Bellekli C++17 RTOS Çekirdeği ([`cpp/`](cpp/)):**
   - [`cpp/edge_rt_demo.cpp`](cpp/edge_rt_demo.cpp): Sıfır heap tahsisli (`std::array`) INT8 simetrik niceleme ve nanosaniye ölçekli nokta çarpım çıkarımı.
   - [`cpp/include/pusula_rt.hpp`](cpp/include/pusula_rt.hpp): Header-only `sayzek::rt::RingBuffer<T, Capacity>` (SPSC lock-free) ve `sayzek::rt::KalmanTracker2D`.
   - [`cpp/rt_test.cpp`](cpp/rt_test.cpp): CTest ile CI üzerinde otomatik derlenip doğrulanan birim test paketi.
2. **Güvenlik-Kritik Rust Crate ([`rust/`](rust/)):**
   - [`rust/src/lib.rs`](rust/src/lib.rs): `#![forbid(unsafe_code)]`, sıfır harici bağımlılık, sıfır panic garantisiyle Python `telemetry.py` ve `roe_verifier.py` ile bit-uyumlu `crc16_ccitt` + `RULE-01..05` ROE doğrulayıcı.
3. **Sıfır-CDN Air-Gapped HTML5 Taktik Komuta Paneli ([`dashboard/tactical_dashboard.html`](dashboard/tactical_dashboard.html)):**
   - Dış ağ/CDN bağlantısı gerektirmeyen tek dosyalı koyu-tema HTML5/SVG komuta paneli (Polar Counter-UAS radarı, SWaP-C Pareto grafiği, GPS-Denied EKF grafiği ve çevrimdışı JSON indirici).

```bash
# C++17 RTOS derleme & CTest
cmake -S cpp -B cpp/build && cmake --build cpp/build && ctest --test-dir cpp/build --output-on-failure

# Rust güvenlik-kritik çekirdek testleri
cargo test --manifest-path rust/Cargo.toml && cargo run --manifest-path rust/Cargo.toml

# Air-Gapped HTML5 Taktik Pano üretimi
python -m pusula dashboard --output dashboard/tactical_dashboard.html
```

---

## 🤖 ROS 2, MAVLink ve Docker Uç Dağıtımı

<p align="center">
  <img src="assets/banner_ros2_docker.jpg" alt="ROS 2 Humble, PX4 MAVLink & Docker Edge Deployment" width="100%" />
</p>

Seviye 3 (Sistem Entegratörü) için [`ros2/pusula_autonomy_node.py`](ros2/pusula_autonomy_node.py), EO/IR füzyon, küçük hedef tespiti, Gimbal PID ve `GPSDeniedEKF` çıktısını ROS 2 topic sözleşmesine bağlar:

| Topic | Tip | DDS QoS Profili | Açıklama |
| :--- | :--- | :--- | :--- |
| `/camera/eo`, `/camera/ir` | `sensor_msgs/Image` | `Best-Effort`, KeepLast(1) | Düşük gecikmeli canlı EO/IR kare akışı |
| `/imu/data` | `sensor_msgs/Imu` | `Best-Effort`, KeepLast(5) | Yüksek frekanslı IMU dead-reckoning beslemesi |
| `/mavros/setpoint_velocity/cmd_vel` | `geometry_msgs/TwistStamped` | `Reliable`, 20 Hz Heartbeat | PX4 Offboard hız/yönelim komutu |
| `/pusula/gimbal_cmd` | `geometry_msgs/Vector3Stamped` | `Reliable` | Otonom Pan/Tilt açısal hız komutu (`deg/s`) |

```bash
# ROS 2 kurulu olmadan yerel mock doğrulama:
python ros2/pusula_autonomy_node.py --mock

# C++17 çekirdek + Python paketini tek imajda derleme:
docker build -t sayzek-pusula:latest .
docker run --rm sayzek-pusula:latest
```

---

## 🔧 SWaP-C Gömülü Donanım ve SDR Laboratuvar Özeti

<p align="center">
  <img src="assets/banner_hardware_lab.svg" alt="SWaP-C Hardware & SDR Field Lab" width="100%" />
</p>

| Platform / Donanım | INT8 Performans | TDP Güç | Ağırlık | İdeal Savunma Kullanımı |
| :--- | :---: | :---: | :---: | :--- |
| **NVIDIA Jetson Orin Nano** | `40 TOPS` | `7W–15W` | `~175 g` | Taktik mini-İHA EO/IR tespit & takip |
| **NVIDIA Jetson AGX Orin** | `275 TOPS` | `15W–60W` | `~510 g` | Çoklu sensör füzyonu, İDA/İKA ana bilgisayarı |
| **Hailo-8 M.2 NPU** | `26 TOPS` | `2.5W` | `< 10 g` | Ultra düşük SWaP-C dolanan mühimmat |
| **AMD Xilinx Kria KV260 / Versal** | FPGA/DPU | `7W–30W` | `~200 g` | Deterministik düşük gecikmeli RF/SDR + görüntü |
| **USRP B210 / BladeRF 2.0** | `70 MHz–6 GHz` | `5W` | `~150 g` | Bilişsel EH, STFT şelale, ISAC prototipleme |

Tüm donanım, termal iletim, EMI/EMC (`MIL-STD-461G`) ve titreşim izolasyonu detayları için: [docs/11-hardware-swap-c-field-guide.md](docs/11-hardware-swap-c-field-guide.md).

---

## 💻 Hızlı Başlangıç, CLI, API Örnekleri ve 17 Senaryo Galerisi

<p align="center">
  <img src="assets/banner_cli_quickstart.jpg" alt="Interactive CLI Simulator & Verified Tests" width="100%" />
</p>

```bash
# 1. Kurulum
git clone https://github.com/bahattinyunus/sayzek-atp-pusula.git
cd sayzek-atp-pusula
pip install -e ".[dev]"

# 2. Tüm 14 alt sistemi tek komutta çalıştırın
python -m pusula demo

# 3. Modül bazlı CLI alt komutları
python -m pusula swap-c | ew | swarm | eoir | tactical | telemetry | marl | assess | vision2035 | health | cyber | route | phm | fedavg | dashboard | roadmap

# 4. 223 birim ve entegrasyon testini doğrulayın
python -m pytest -v
```

### 🧩 Kopyala-Yapıştır Python API Hızlı Örnekleri

<details>
<summary><b>1) SWaP-C Pareto Optimizasyonu + INT8 Niceleme</b></summary>

```python
from pusula import HARDWARE_PRESETS, ModelSpec, compute_swap_c_pareto_frontier

model = ModelSpec(
    name="MiniUAV-EOIR-v2",
    parameters_m=6.4,
    gflops=13.5,
    activation_mb_fp32=48.0,
    max_latency_ms=12.0,
    max_power_watts=20.0,
    max_weight_grams=250.0,
)
pareto = compute_swap_c_pareto_frontier(
    model,
    hardware_list=[HARDWARE_PRESETS["jetson-orin-nano"], HARDWARE_PRESETS["tactical-npu-rtos"]],
)
for pt in pareto:
    print(pt.hardware_name, pt.precision, pt.pruning_sparsity, f"WCET={pt.wcet_ms}ms", f"{pt.energy_per_inference_mj}mJ")
```

</details>

<details>
<summary><b>2) Katmanlı Counter-UAS Bayesian Sensör Füzyonu + ROE Kapısı</b></summary>

```python
from pusula import AirThreatTrack, CUASDefenseCoordinator, CUASSensorEvidence

coord = CUASDefenseCoordinator()
tracks = [
    AirThreatTrack(
        track_id="FPV-01",
        range_m=380.0,
        closing_speed_mps=42.0,
        altitude_m=65.0,
        evidence=CUASSensorEvidence(radar_prob=0.88, rf_link_prob=0.82, acoustic_prob=0.91, eoir_prob=0.85, ood_score=0.10),
        in_civilian_zone=False,
        collateral_risk=0.04,
        human_approved=False,
    )
]
for rec in coord.prioritize_threats(tracks):
    print(rec.track_id, rec.posterior_prob, rec.recommended_effector, rec.roe_status, rec.violated_rules)
```

</details>

<details>
<summary><b>3) Taktik Siber-EH IDS & Byzantine Dayanıklı Federe Öğrenme</b></summary>

```python
from pusula import simulate_tactical_cyber_attack, simulate_tactical_federated_learning

ids_report = simulate_tactical_cyber_attack(seed=42)
print("Siber-IDS Recall:", ids_report["recall"], "Precision:", ids_report["precision"], ids_report["alert_counts"])

fed_report = simulate_tactical_federated_learning(num_nodes=7, byzantine_nodes=1, rounds=10, dim=64, seed=42)
print("İyileşme:", f"{fed_report['error_reduction_ratio']:.1f}x", "INT8 Bant Tasarrufu:", f"%{fed_report['bandwidth_savings_pct']:.2f}")
```

</details>

### 🎯 17 Çalıştırılabilir Mühendislik Senaryosu (`examples/`)

| # | Betik | Kapsam |
| :-: | :--- | :--- |
| `01` | [`01_edge_swap_c_benchmark.py`](examples/01_edge_swap_c_benchmark.py) | SWaP-C Pareto cephesi & FP32/FP16/INT8/Pruning hassasiyet taraması |
| `02` | [`02_ew_swarm_mission.py`](examples/02_ew_swarm_mission.py) | 4 İHA, 2 RF karıştırma bölgesi, otomatik EKF geçişi & 12. adımda İHA-1 kayıp devri |
| `03` | [`03_eoir_tactical_opord.py`](examples/03_eoir_tactical_opord.py) | 15-kare EO/IR kapalı döngü takip & 5 paragraflı Türkçe OPORD üretimi |
| `04` | [`04_telemetry_link_budget.py`](examples/04_telemetry_link_budget.py) | 44-bayt CRC-16 telemetri bit-hatası yakalama & temiz/karıştırmalı RF bütçesi |
| `05` | [`05_marl_and_ew_waterfall.py`](examples/05_marl_and_ew_waterfall.py) | İşbirlikçi MARL sürü eğitimi & STFT şelale anti-jamming EP kazanımı |
| `06` | [`06_synthetic_dataset_eval.py`](examples/06_synthetic_dataset_eval.py) | 4 hava koşulunda 24 sahnelik COCO veri seti & `AP@0.5 / FAR` değerlendirmesi |
| `07` | [`07_vision_2035_event_and_trn.py`](examples/07_vision_2035_event_and_trn.py) | Nöromorfik DVS olay kamerası (`0.1 ms`) & 8-noktalı GPS-Denied TRN |
| `08` | [`08_isac_and_roe_assurance.py`](examples/08_isac_and_roe_assurance.py) | Eşzamanlı OFDM haberleşme+radar (ISAC) & 4 zıt Neuro-Symbolic ROE vakası |
| `09` | [`09_counter_uas_defense.py`](examples/09_counter_uas_defense.py) | Katmanlı Anti-İHA Bayesian füzyon, TTI sıralaması & ROE efektör kapısı |
| `10` | [`10_maritime_ida_colregs.py`](examples/10_maritime_ida_colregs.py) | Denizde İDA devriyesi, CPA/TCPA & COLREGs Kurallar 13/14/15 kaçınma |
| `11` | [`11_adversarial_ood_defense.py`](examples/11_adversarial_ood_defense.py) | EO/IR hasmane yama saldırısı, medyan kurtarma & Mahalanobis OOD tespiti |
| `12` | [`12_sar_and_acoustic_intel.py`](examples/12_sar_and_acoustic_intel.py) | SAR Lee benek giderme (`13x ENL`), 2D CA-CFAR & akustik mini-İHA rotor tespiti |
| `13` | [`13_mumt_and_stanag_klv.py`](examples/13_mumt_and_stanag_klv.py) | STANAG 4609 (MISB ST 0601) KLV kodlama/çözme & 6-unsurlu heterojen MUM-T |
| `14` | [`14_cyber_ew_ids.py`](examples/14_cyber_ew_ids.py) | Sıfır-güven MAVLink/DDS IDS: CRC, Replay, GPS Spoofing & DoS flood tespiti |
| `15` | [`15_threat_aware_path_planning.py`](examples/15_threat_aware_path_planning.py) | DEM radar LOS maskeleme & 3B tehdit farkındalıklı A* düşük görünürlüklü rota |
| `16` | [`16_predictive_maintenance_phm.py`](examples/16_predictive_maintenance_phm.py) | İHA itki/batarya sağlık indeksi, RUL kestirimi & `RTB_IMMEDIATE` eşiği |
| `17` | [`17_federated_edge_byzantine.py`](examples/17_federated_edge_byzantine.py) | DIL ağlarda INT8 sıkıştırmalı Byzantine dayanıklı Trimmed-Mean federe öğrenme |

---

## 🛠️ Geliştirici Olgunluk Modeli (Roadmap)

<p align="center">
  <img src="assets/banner_roadmap.jpg" alt="SAYZEK-ATP-PUSULA Geliştirici Olgunluk Modeli L1-L4" width="100%" />
</p>

1. **Seviye 1: Araştırmacı (Skor `< 40`)** — Python, PyTorch/TF, açık veri setleri üzerinde model eğitimi.
2. **Seviye 2: Gömülü Yapay Zekâ Mühendisi (Skor `40–64`)** — ONNX/TensorRT, INT8/FP16 niceleme, C++17 sıfır-tahsisli çekirdekler, Jetson/NPU bellek & WCET optimizasyonu, uçta PHM.
3. **Seviye 3: Sistem Entegratörü (Skor `65–84`)** — ROS 2 (DDS), PX4/MAVLink, STANAG 4609 KLV, EO/IR + Gimbal + GPS-Denied EKF/TRN kapalı döngü entegrasyonu.
4. **Seviye 4: Sistem Mimarı (Skor `≥ 85`)** — Merkeziyetsiz MARL/MUM-T sürüleri, bilişsel EH/ISAC, Siber-IDS, Byzantine FedAvg, OOD/ROE güvence mimarisi ve kapalı ağ taktik C2 tasarımı.

### 🗓️ 90 Günlük SAYZEK-ATP Mühendislik Ustalık Sprint Planı

| Faz | Odak | Hedef Modüller & Çıktı |
| :--- | :--- | :--- |
| **1–30. Gün** | Edge-AI SWaP-C, C++17 RTOS & PHM | `edge_ai.py`, `benchmarks.py`, `predictive_maintenance.py`, `cpp/` (INT8 + WCET + 0-alloc) |
| **31–60. Gün** | Bilişsel EH, Siber-IDS, EO/IR & ROS 2 | `cognitive_ew.py`, `ew_waterfall.py`, `cyber_ew_ids.py`, `eo_ir_targeting.py`, `ros2/` |
| **61–90. Gün** | GPS-Denied Sürü, ISAC, ROE & C2 Mimari | `swarm_autonomy.py`, `path_planning.py`, `isac_sim.py`, `roe_verifier.py`, `federated_edge.py` |

> Kendi seviyenizi ölçmek için `python -m pusula assess`, mülakat ve 12 haftalık ayrıntılı sprint planı için [docs/16-career-interview-and-system-design-guide.md](docs/16-career-interview-and-system-design-guide.md) rehberine bakın.

---

## 🎓 SAYZEK-ATP Tez Kataloğu, Standartlar ve Teknik Kütüphane

<p align="center">
  <img src="assets/banner_thesis_compass.svg" alt="SAYZEK-ATP R&D Compass" width="100%" />
</p>

- [🏗️ Sistem Mimarisi ve OODA Diyagramı](docs/architecture.md)
- [1. Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu](docs/01-edge-ai-swap-c.md)
- [2. Bilişsel Elektronik Harp (Cognitive EW)](docs/02-cognitive-ew.md)
- [3. Sürü Zekası ve Dağıtık Otonomi](docs/03-swarm-autonomy.md)
- [4. Elektro-Optik (EO/IR) Hedefleme](docs/04-eo-ir-targeting.md)
- [5. Sentetik Veri ve Kapalı Ağ Taktik Karar Destek](docs/05-synthetic-data-tactical-llm.md)
- [6. ROS 2, MAVLink ve Docker Uç Dağıtım Rehberi](docs/06-ros2-mavlink-deployment.md)
- [7. Taktik Telemetri, MARL, STFT Şelale ve Sentetik Veri Değerlendirmesi](docs/07-telemetry-marl-datasets.md)
- [8. 🔭 Savunma Sanayii Yapay Zekâ Vizyonu (2026–2035)](docs/08-vision-2026-2035.md)
- [9. 🎓 SAYZEK-ATP Tez ve Ar-Ge Proje Kataloğu (25 Somut Konu)](docs/09-sayzek-atp-thesis-catalog.md)
- [10. 🛡️ Savunma Standartları (DO-178C, MIL-STD, STANAG), Güvenlik ve AI V&V](docs/10-standards-safety-vv.md)
- [11. 🔧 Gömülü Savunma Donanımı ve SWaP-C Saha Rehberi](docs/11-hardware-swap-c-field-guide.md)
- [12. 📚 Savunma Yapay Zekâsı Teknik Sözlüğü (A–Z, 85+ Terim) & Kaynak Kütüphanesi](docs/12-glossary-and-reading-list.md)
- [13. ⚓ Katmanlı Anti-İHA (Counter-UAS), Denizde İDA (COLREGs) ve Hasmane Dayanıklılık](docs/13-counter-uas-and-maritime-ida.md)
- [14. 🦀 Rust Güvenlik-Kritik Çekirdek, SAR/Akustik, STANAG 4609 KLV, MUM-T & Air-Gapped Panel](docs/14-rust-sar-mumt-dashboard.md)
- [15. 🔐 Taktik Siber-EH IDS, 3B Tehdit Farkındalıklı A*, PHM/RUL & Byzantine Federe Öğrenme](docs/15-cyber-ew-path-planning-phm-federated.md)
- [16. 🎯 Savunma YZ Mülakat, Sistem Tasarımı & 90 Günlük SAYZEK-ATP Ustalık Rehberi](docs/16-career-interview-and-system-design-guide.md)
- [🛠️ Geliştirici Olgunluk Modeli (Seviye 1 → 4)](docs/roadmap-maturity-model.md)
- [🔒 Güvenlik ve Sorumlu Savunma YZ Politikası (SECURITY.md)](SECURITY.md)
- [📝 Sürüm Geçmişi (CHANGELOG.md)](CHANGELOG.md)

---

## 📊 Referans Mühendislik Metrikleri

| Alt Sistem | Senaryo / Konfigürasyon | Doğrulanmış Sonuç |
| :--- | :--- | :--- |
| **Edge-AI SWaP-C** | `Tactical-YOLO-Tiny` → `Jetson Orin Nano` (INT8 + %30 Pruning) | **4.0x** sıkıştırma, **SQNR > 41 dB**, **WCET 2.06–2.32 ms** |
| **GPS-Denied V-SLAM EKF** | 80 adım IMU sapması vs. IMU + periyodik V-SLAM güncellemesi | Salt IMU RMSE **27.17 m** → EKF RMSE **1.02–1.15 m** |
| **GPS-Denied TRN (DEM+NCC)** | 8-noktalı RF-sessiz (EMCON) arazi eşleştirme görevi | Ortalama hata **0.05 m**, min NCC **0.9942** |
| **Nöromorfik Olay Kamerası** | 900 px/s hızlı mini-İHA asenkron DVS akışı | Etkin gecikme **0.015–0.14 ms**, ortalama hata **1.05 px** |
| **ISAC OFDM** | Tek QPSK-OFDM dalga formu (256 alt taşıyıcı) | **54.6 Mbps** (`BER=0.0000`) + **0.16 m** radar menzil hatası |
| **Bilişsel EH & EP** | Çoklu ton karıştırma altında statik kanal vs. `FrequencyAgilityEP` | Paket hayatta kalma: **%0.0** → **%100.0** |
| **EO/IR Çoklu-Hava Tespit** | 24 sahne (`clear`, `foggy_night`, `sandstorm`, `thermal_clutter`) | **Recall %100**, **F1 0.993**, **AP@0.5 1.000**, **FAR 0.042** |
| **SAR Lee + 2B CA-CFAR** | 4-look Gamma speckle SAR + metalik hedef reflektörleri | Arka plan varyansı **-%91.1**, **13.0x ENL**, **%100 Recall** |
| **Denizde İDA & COLREGs** | Sea-State 3 devriye + aykırı geçiş yapan sivil gemi | **109 adım**, `min_cpa = 134.25 m`, **0 çarpışma** |
| **Taktik Siber-EH IDS** | 1080 paketlik karma akış (CRC, Replay, Spoof, Flood, Yetkisiz) | **Recall %98.12**, **Precision %100.00**, **0 yanlış pozitif** |
| **3B Tehdit Farkındalıklı A\*** | 64×64 DEM + radar LOS kubbesi (Naif vs. Düşük Görünürlüklü) | Maruziyet **230.47 → 0.00**, arazi maskeleme **%50.0 → %77.9** |
| **Uçta Kestirimci Bakım (PHM)** | 80 uçuş döngüsü ivmelenen rulman/batarya bozunması | `HI=0.86 (NOMINAL)` → `0.57 (INSPECTION)` → `0.00 (RTB)` |
| **Byzantine INT8 FedAvg** | 7 düğümlü DIL ağda zehirleme saldırısı (`FedAvg` vs `Trimmed-Mean`) | **369x–448x** daha düşük hata, **%71.88–74.22** INT8 tasarrufu |
| **Otomatik Doğrulama** | `python -m pytest -q` + GitHub Actions (Python + C++17 + Rust) | **223/223 test geçti** |

---

## ❓ Sıkça Sorulan Sorular ve Etik İlkeler

* **Bu depo gizli askeri veri veya ihracat kontrolüne tabi kod içeriyor mu?**
  Hayır. Depodaki tüm algoritmalar, sentetik veri üreteçleri, dokümanlar ve kıyaslamalar **%100 açık kaynak, kamuya açık akademik ilkeler ve sentetik fizik modelleri** üzerine kuruludur. Detaylar için [SECURITY.md](SECURITY.md) belgesine bakın.
* **Kinetik / yüksek riskli otonom kararlar nasıl ele alınıyor?**
  NATO Sorumlu Yapay Zekâ İlkeleri doğrultusunda tüm yüksek riskli kararlar [`roe_verifier.py`](src/pusula/roe_verifier.py) ve [`rust/src/lib.rs`](rust/src/lib.rs) içinde deterministik `RULE-01..05` ve zorunlu **Human-in-the-Loop (`HOLD_FOR_HUMAN`)** kapısına tabidir.
* **GPU veya ROS 2 kurulu olmadan çalıştırabilir miyim?**
  Evet! Tüm 25 Python modülü, 17 örnek senaryo, `ros2/pusula_autonomy_node.py --mock` ve 223 birim testi yalnızca standart CPU + `numpy`/`scipy`/`rich` ile saniyeler içinde çalışır.

---

## 🤝 Katkıda Bulunma (Contributing)

Bu repo yaşayan bir organizmadır. Yeni bir optimizasyon tekniği, akademik makale özeti, C++/Rust çekirdeği veya savunma sanayiine uyarlanabilecek açık kaynak bir araç keşfederseniz [CONTRIBUTING.md](CONTRIBUTING.md) rehberini inceleyip bir **Pull Request (PR)** oluşturun.

> *"Muharebe sahasında teknolojiyi tüketen değil, teknolojinin mimarisini ve sınırlarını belirleyenler kazanır."*

---
*Geliştiriciler tarafından, Türkiye'nin savunma sanayisi vizyonuna ve SAYZEK hedeflerine açık kaynak ekosisteminden katkı sunmak amacıyla hazırlanmıştır.*
ਊ瀼愠楬湧∽散瑮牥㸢 㰠畳㹢敄楳湧戠⁹猼牴湯㹧牁瑡䐠湹浡捩㱳猯牴湯㹧⼼畳㹢㰊瀯ਾ

---

<!-- ARAT-DYNAMICS-BRAND -->
<div align="center">

<h3>sayzek atp pusula — SİSTEM TASARIMI</h3>

<p>
  <i>Disiplinler arası sistem düşüncesi ve ileri teknoloji odağında geliştirilen proje.</i>
</p>

<p>
  <a href="https://github.com/ARAT-DYNAMICS">
    <img src="https://img.shields.io/badge/ARAT_DYNAMICS-ENGINEERING-0B1F3A?style=for-the-badge" alt="Arat Dynamics Engineering" />
  </a>
  <a href="https://github.com/bahattinyunus/sayzek-atp-pusula#readme">
    <img src="https://img.shields.io/badge/PROJECT%20FOCUS-S%C4%B0STEM%20TASARIMI-C8102E?style=for-the-badge" alt="PROJECT FOCUS: SİSTEM TASARIMI" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/OPEN_SOURCE-ARAT_DYNAMICS-1E293B?style=for-the-badge" alt="Open source by Arat Dynamics" />
  </a>
</p>

<p>
  <strong>Building What Comes Next</strong><br/>
  <sub>Tasarım &amp; Mühendislik: <a href="https://github.com/ARAT-DYNAMICS"><strong>Arat Dynamics</strong></a> &nbsp;·&nbsp; <a href="https://github.com/bahattinyunus"><strong>Bahattin Yunus ÇETİN</strong></a></sub>
</p>

<p>
  <sub><a href="https://github.com/bahattinyunus/sayzek-atp-pusula#readme">↑ Başa Dön</a></sub>
</p>

</div>
<!-- /ARAT-DYNAMICS-BRAND -->
