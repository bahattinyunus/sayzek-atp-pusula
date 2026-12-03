# 📜 Değişiklik Günlüğü (CHANGELOG)

Bu projedeki tüm önemli değişiklikler bu dosyada belgelenir.

Biçim [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/) ilkelerini temel alır ve proje [Anlamsal Sürümleme (Semantic Versioning)](https://semver.org/lang/tr/) standardını izler.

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
