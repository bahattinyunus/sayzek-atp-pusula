# 📜 Değişiklik Günlüğü (CHANGELOG)

Bu projedeki tüm önemli değişiklikler bu dosyada belgelenir.

Biçim [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/) ilkelerini temel alır ve proje [Anlamsal Sürümleme (Semantic Versioning)](https://semver.org/lang/tr/) standardını izler.

---

## [1.5.0] - 2026-12-04

### Eklendi
- **Taktik Siber-EH & Sıfır-Güven MAVLink/DDS IDS (`src/pusula/cyber_ew_ids.py`)**: `CRC_TAMPER`, `UNAUTHORIZED_SRC`, `REPLAY_ATTACK`, Haversine 3B kinematik `GPS_SPOOFING` ve 1.0 saniyelik kayan pencerede `FLOOD_DOS` saldırı tespiti; zehirlenmeyen taban izleme ve `%98.12` recall / `%100.00` precision doğrulaması.
- **3B Tehdit Farkındalıklı Rota Planlama & Radar LOS Maskeleme (`src/pusula/path_planning.py`)**: DEM üzerinde 3B ışın engelleme (`compute_radar_visibility_map`) ile radar kör bölgelerini hesaplayan ve 8-komşuluklu A* (`ThreatAwareAStarPlanner`) ile radar maruziyetini `230.47 → 0.00` düzeyine düşüren düşük görünürlüklü rota planlayıcı.
- **Uçta Kestirimci Bakım — PHM & RUL (`src/pusula/predictive_maintenance.py`)**: Titreşim RMS, motor sıcaklığı, batarya gerilimi ve akım telemetrisi üzerinden `[0, 1]` sağlık indeksi, doğrusal eğim tabanlı kalan faydalı ömür (RUL) kestirimi ve `NOMINAL` / `SCHEDULE_INSPECTION` / `RTB_IMMEDIATE` karar motoru.
- **DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme (`src/pusula/federated_edge.py`)**: Düşük bağlantı kalitesi (`min_link_quality`) filtreleme, `quantize_tensor_int8` ile `~%72–74` yukarı bağlantı bant genişliği tasarrufu ve zehirleme saldırılarına karşı `trimmed_mean` / `median` toplama (`448.5x` hata iyileşmesi).
- **4 Yeni Örnek Senaryo, 4 Yeni CLI Alt Komutu & Birim Testleri**:
  - `examples/14_cyber_ew_ids.py`, `examples/15_threat_aware_path_planning.py`, `examples/16_predictive_maintenance_phm.py`, `examples/17_federated_edge_byzantine.py`
  - `python -m pusula cyber | route | phm | fedavg` CLI komutları
  - Toplam **223** geçen birim ve entegrasyon testi (`tests/test_cyber_ew_ids.py`, `tests/test_path_planning.py`, `tests/test_predictive_maintenance.py`, `tests/test_federated_edge.py`).
- **2 Yeni Teknik Rehber & 2 Koyu-Tema SVG Banner**:
  - `docs/15-cyber-ew-path-planning-phm-federated.md`
  - `docs/16-career-interview-and-system-design-guide.md` (12+ sistem tasarımı mülakat senaryosu & 90 günlük SAYZEK-ATP ustalık sprint planı)
  - `assets/banner_cyber_fedavg.svg` & `assets/banner_route_phm.svg`

---

## [1.4.0] - 2026-12-03

### Eklendi
- **Güvenlik-Kritik Rust Kütüphanesi (`rust/src/lib.rs`)**: `#![forbid(unsafe_code)]` garantili, DAL-A/B Simplex güvenlik monitörü uyumlu bit-düzeyinde **CRC-16/CCITT-FALSE** telemetri doğrulayıcısı ve deterministik **ROE Güvenlik Kapısı** (sivil yasak bölge, OOD eşiği, tali hasar sınırı ve zorunlu HITL kontrolü).
- **SAR + Akustik İstihbarat Modülü**: Çarpımsal benek (*multiplicative speckle*) üretimi, kenar koruyan **Lee uyarlamalı benek süzgeci**, **2B CA-CFAR** hedef tespiti ve RF-sessiz (EMCON) mikro-İHA'lar için **akustik rotor-harmonik (BPF)** algılama motoru.
- **STANAG 4609 / MISB ST 0601 KLV & Heterojen MUM-T Koordinatörü**: MISB ST 0601 KLV paket kodlama/çözümleme (BER uzunluk, 16-bayt UL anahtarı, yerel etiketler ve checksum) ile **İHA (UAV) + İDA (USV) + İKA (UGV) + İnsanlı C2** çoklu-alan görev koordinasyonu.
- **Kapalı Ağ (Air-Gapped) Sıfır-CDN HTML5 Taktik Pano (`pusula.dashboard_exporter`)**: Harici ağ/CDN isteği yapmadan tek dosyada sistem sağlığı, MUM-T harekât durumu, sensör alarmları ve ROE denetim günlüğü sunan çevrimdışı HTML5 dışa aktarıcısı.
- **Yeni Teknik Rehber ve Yönetişim Dosyaları**:
  - `docs/14-rust-sar-mumt-dashboard.md`: Rust (DAL-A/B), SAR + Akustik istihbarat, STANAG 4609 KLV / MUM-T (Mermaid mimari diyagramı ile) ve Air-Gapped HTML5 pano teknik rehberi.
  - `SECURITY.md`: Türkçe ve İngilizce çift dilli Güvenlik ve Sorumlu Savunma YZ Politikası (kapsam, ITAR/EAR/gizli veri yasakları, zafiyet bildirim süreci ve HITL ROE taahhüdü).
  - `CHANGELOG.md`: Keep a Changelog uyumlu sürüm geçmişi.

---

## [1.3.0] - 2026-12-03

### Eklendi
- **Vizyon 2026–2035 Ansiklopedisi ve Tez Kataloğu (`docs/08`–`docs/12`)**:
  - `docs/08-vision-2026-2035.md`: 10 yıllık savunma YZ teknoloji yol haritası.
  - `docs/09-sayzek-atp-thesis-catalog.md`: 25 somut SAYZEK-ATP yüksek lisans/doktora tez konusu.
  - `docs/10-standards-safety-vv.md`: DO-178C, DO-254, MISRA C++:2023, MIL-STD-810H/461G, STANAG 4586/4609 ve AI V&V rehberi.
  - `docs/11-hardware-swap-c-field-guide.md`: Jetson Orin, Hailo-8, FPGA ve SDR saha donanım rehberi.
  - `docs/12-glossary-and-reading-list.md`: 85+ terimlik savunma YZ sözlüğü ve okuma listesi.
- **Yeni Nesil Referans Modüller**:
  - `src/pusula/event_vision.py`: Nöromorfik olay tabanlı kamera (Event-Vision / DVS) hareket ve mikro-İHA algılama simülasyonu.
  - `src/pusula/terrain_nav.py`: GPS-Denied **Arazi Bağıl Seyrüsefer (TRN)** DEM yükseklik eşleştirme ve parçacık filtresi.
  - `src/pusula/isac_sim.py`: Çift işlevli **ISAC OFDM** (bütünleşik algılama ve haberleşme) menzil-Doppler simülatörü.
  - `src/pusula/roe_verifier.py`: **Neuro-Symbolic ROE Doğrulayıcı** (`RULE-01..05`) ve zorunlu HITL güvenlik kapısı.
- **Anti-İHA, Deniz Otonomisi, Hasmane Dayanıklılık & Sağlık Raporu**:
  - `src/pusula/counter_uas.py`: Çoklu sensör Bayesian füzyonlu katmanlı Anti-İHA (Counter-UAS) motoru.
  - `src/pusula/maritime_ida.py`: **COLREGs (Kurallar 13, 14, 15)** ve CPA/TCPA uyumlu denizde otonom İDA (USV) sürüsü.
  - `src/pusula/adversarial_defense.py`: Fiziksel yama / RF spoofing savunması ve **Mahalanobis OOD Güvenlik Duvarı**.
  - `src/pusula/report_generator.py`: Deterministik bütünleşik Sistem Sağlığı Rapor Üreticisi (Markdown & JSON).
  - `docs/13-counter-uas-and-maritime-ida.md`: C-UAS, İDA COLREGs ve Hasmane Dayanıklılık doktrini.
- **Amiral Gemisi README ve Görsel Varlıklar**: 15 banner'lı (yeni Nano Banana ve vektör SVG banner'lar dâhil) kapsamlı el kitabı formatında `README.md` ve 171 otomatik birim testi.

---

## [1.2.0] - 2026-12-03

### Eklendi
- **Taktik Telemetri ve RF Bağlantı Bütçesi (`src/pusula/telemetry.py`)**: `CRC-16/CCITT` korumalı 44 baytlık ikili telemetri çerçeveleme, paket bütünlüğü doğrulama ve karıştırma altında Friis / SINR bağlantı bütçesi hesabı.
- **Çoklu-Ajan Pekiştirmeli Öğrenme (`src/pusula/marl_swarm.py`)**: İşbirlikçi ödül paylaşımıyla tehdit hücrelerinden kaçınan ve hedef çevreleyen MARL sürü ortamı.
- **STFT Şelale (Waterfall) ve Elektronik Koruma (`src/pusula/ew_waterfall.py`)**: Adaptif medyan/MAD eşikli STFT spektrum analizi ve karıştırma altında `FrequencyAgilityEP` kanal atlama mekanizması.
- **Çoklu-Hava Sentetik Veri Seti ve Görüş Metrikleri (`src/pusula/dataset_pipeline.py`, `src/pusula/vision_metrics.py`)**: `clear`, `foggy_night`, `sandstorm`, `thermal_clutter` koşullarında COCO + `.npz` veri seti üretimi ile `IoU`, `Precision`, `Recall`, `F1`, `AP@0.5` ve `FAR` değerlendirme motoru.
- **Geliştirici Olgunluk Değerlendiricisi (`src/pusula/maturity_assessment.py`)**: Seviye 1 → Seviye 4 savunma YZ mühendislik yetkinlik değerlendirme aracı.
- **Dokümantasyon ve Görseller**: `docs/07-telemetry-marl-datasets.md` teknik rehberi ve 4 adet Nano Banana tematik banner.

---

## [1.1.0] - 2026-12-03

### Eklendi
- **SWaP-C Pareto Kıyaslama Motoru (`src/pusula/benchmarks.py`)**: Gecikme (`WCET`), enerji/çıkarım (`mJ`), bellek ve doğruluk ödünleşimlerini analiz eden Pareto cephesi motoru.
- **Bütünleşik EH + Sürü Görev Simülatörü (`src/pusula/mission_sim.py`)**: RF karıştırma bölgelerinde (`JammingZone`) otomatik GPS-Denied IMU + V-SLAM EKF geçişi ve kayıp İHA görev devri simülasyonu.
- **Otomatik 5 Paragraflı OPORD Üreticisi (`src/pusula/opord.py`)**: Durum, Vazife, İcra, İdari/Lojistik ve Komuta-Muhabere bölümlerini doktrin atıfları (`DOC-*`) ve HITL ROE kapılarıyla üreten karar destek modülü.
- **ROS 2 + PX4 MAVLink ve Docker Uç Dağıtımı**: `ros2/` referans düğümü, `docs/06-ros2-mavlink-deployment.md` dağıtım kılavuzu ve `Dockerfile` gömülü uç konteyneri.
- **Görsel Kimlik**: Hero banner ve sistem mimarisi infografik görselleri.

---

## [1.0.0] - 2026-12-03

### Eklendi
- **5 Temel Savunma YZ Odak Alanı Modülü**:
  - `src/pusula/edge_ai.py`: INT8/FP16 niceleme, budama ve SWaP-C profilleme.
  - `src/pusula/cognitive_ew.py`: Kör spektrum analizi, bilinmeyen tehdit tespiti ve UCB1 otonom karşı tedbir seçimi.
  - `src/pusula/swarm_autonomy.py`: Merkeziyetsiz sürü konsensüsü, görev devri ve GPS-Denied seyrüsefer.
  - `src/pusula/eo_ir_targeting.py`: EO/IR sensör füzyonu, CFAR küçük hedef tespiti, Kalman + Hungarian takip ve PID gimbal kontrolü.
  - `src/pusula/tactical_dss.py`: Kapalı ağ (air-gapped) BM25 doktrin RAG ve harp oyunu COA değerlendirme motoru.
- **Komut Satırı Arayüzü (CLI)**: `pusula` CLI (`src/pusula/cli.py`, `src/pusula/__main__.py`) ve Rich terminal çıktıları.
- **C++17 Gerçek Zamanlı RTOS Referans Çekirdeği (`cpp/`)**: Sıfır dinamik bellek tahsisli (`no-heap`) deterministik C++17 kütüphanesi ve CTest test paketi.
- **Temel Dokümantasyon ve CI**: `docs/01-edge-ai-swap-c.md` – `docs/05-synthetic-data-tactical-llm.md`, `docs/architecture.md`, `docs/roadmap-maturity-model.md`, `CONTRIBUTING.md`, GitHub Actions CI iş akışı ve ilk `pytest` birim test paketi.
