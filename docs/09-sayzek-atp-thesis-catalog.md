# 9. SAYZEK-ATP Tez ve Ar-Ge Proje Kataloğu (25 Somut Konu)

Bu katalog, **SSB SAYZEK-ATP** kapsamında lisans bitirme projesi, yüksek lisans tezi, doktora tezi veya savunma sanayii Ar-Ge projesi geliştirmek isteyen araştırmacılar için **5 stratejik savunma alanında 25 somut, uygulanabilir ve ölçülebilir** araştırma konusu sunar.

Her konu; gerçek saha kısıtlarını (**SWaP-C, GPS-Denied, elektronik harp, çoklu-spektral algılama ve kapalı ağ güvenliği**) esas alır ve yalnızca açık veri setleri/simülatörler kullanılarak akademik ortamda **TRL 2 → TRL 5** seviyesinde doğrulanabilecek şekilde tasarlanmıştır.

---

## 📋 Kataloğa Genel Bakış

| Alan | Konu Kodları | Lisans | Yüksek Lisans | Doktora | Odak Yetkinlikler |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **1. Uç Yapay Zekâ & SWaP-C** | `T-01` – `T-05` | 1 | 3 | 1 | INT4/INT8, SNN, HW-NAS, RISC-V/RTOS, WCET |
| **2. Bilişsel EH & ISAC** | `T-06` – `T-10` | 1 | 2 | 2 | I/Q DL, Open-Set RF, SSL, Anti-Jamming DRL, OTFS-ISAC |
| **3. Sürü & GPS-Denied** | `T-11` – `T-15` | 1 | 2 | 2 | EKF/V-SLAM, CBBA/GNN, TRN, Event VIO, MagNav |
| **4. EO/IR & Çoklu-Spektral** | `T-16` – `T-20` | 1 | 3 | 1 | EO+LWIR Füzyon, PINN Sim-to-Real, Mini-SAR, Akustik, Adversarial |
| **5. Kapalı Ağ C2 & Güvence** | `T-21` – `T-25` | 1 | 3 | 1 | Air-Gapped RAG, Neuro-Symbolic KG, Conformal UQ, RTA/SMT, HITL-ROE |

---

## ⚡ Alan 1: Uç Yapay Zekâ ve SWaP-C Mühendisliği (Edge-AI / SWaP-C)

### `T-01` INT8/INT4 Nicemlenmiş Küçük Hedef Tespit Ağlarının Uç Platformda WCET ve SQNR Analizi
* **Seviye:** Lisans
* **Problem Tanımı:** İHA kameralarında küçük hedeflerin ($<16\times16$ px) tespitinde kullanılan FP32 modelleri, gömülü uç işlemcilerde güç ve gecikme sınırlarını aşar; agresif nicemleme ise küçük hedeflerde ciddi doğruluk kaybına yol açar.
* **Önerilen Yöntem ve Mimari:** YOLOv8-nano / RT-DETR-tiny üzerinde PTQ (Post-Training Quantization) ile QAT (Quantization-Aware Training) ve karma duyarlıklı (mixed-precision: ilk/son katman INT8, ara katmanlar INT4) nicemleme karşılaştırması; TensorRT / ONNX Runtime / C++17 statik bellek çıkarım profili.
* **Açık Veri Seti ve Simülasyon Ortamı:** VisDrone-DET, Anti-UAV; NVIDIA Jetson Orin Nano / Raspberry Pi 5 + Linux `PREEMPT_RT`.
* **Hedef Başarı Metrikleri:** $\text{WCET}_{p99} \le 15\ \text{ms}$, $\text{SQNR} \ge 32\ \text{dB}$, FP32'ye göre $\Delta\text{AP@0.5} \le 1.5\%$, güç tüketimi $\le 10\ \text{W}$.

### `T-02` Olay Tabanlı (Event-Based) Kamera ve Hibrit ANN-SNN ile Düşük Güçlü Yüksek Hızlı Hedef Takibi
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Yakın hava savunma (C-UAS) ve yüksek hızlı İHA takibinde 30–60 FPS kare tabanlı kameralar hareket bulanıklığı ve yüksek güç tüketimi nedeniyle başarısız olur.
* **Önerilen Yöntem ve Mimari:** DVS olay akışlarını voksel ızgarasına dönüştüren hafif **Spiking Neural Network (LIF nöronlu SNN)** ön-ucu ile nicemlenmiş Kalman/SiamTrack arka-ucunu birleştiren hibrit ANN-SNN takip mimarisi; surrogate gradient eğitimi.
* **Açık Veri Seti ve Simülasyon Ortamı:** DSEC, Event-Camera Anti-UAV / ESIM & v2e olay simülatörü; SpikingJelly / Norse + PyTorch.
* **Hedef Başarı Metrikleri:** Tahmini eşdeğer işlem enerjisinde $\ge 8\times$ tasarruf (SOP/MAC oranı), takip gecikmesi $\le 3\ \text{ms}$, hızlı manevrada $\text{MOTA} \ge 0.80$.

### `T-03` SWaP-C Kısıtlı Mühimmat ve Mini-İHA İşlemcileri İçin Donanım-Farkında Mimari Arama (HW-NAS)
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Genel amaçlı mobil ağlar (MobileNet, EfficientNet), gömülü NPU/DSP'lerin SRAM boyutu ve bellek bant genişliği karakteristiğine uymadığı için düşük donanım kullanım oranıyla çalışır.
* **Önerilen Yöntem ve Mimari:** Hedef donanım gecikme ve enerji tahminleyicisini (lookup table / GNN latency predictor) doğrudan kayıp fonksiyonuna dâhil eden **Differentiable HW-NAS** (Once-for-All / FBNetV3 türevi) ile Pareto-optimal görme ağı sentezi.
* **Açık Veri Seti ve Simülasyon Ortamı:** VisDrone, xView (açık alt küme); TVM / TensorRT profiler, Jetson veya STM32N6/NPU simülatörü.
* **Hedef Başarı Metrikleri:** Aynı doğrulukta ($\text{AP@0.5} \ge 0.75$) baz modele göre $\ge 2.2\times$ daha yüksek FPS/Watt ve $\le 4\ \text{MB}$ tepe SRAM kullanımı.

### `T-04` RISC-V Vektör Uzantıları (RVV 1.0) İçin Sıfır-Tahsisli (Zero-Allocation) RTOS Çıkarım Derleyicisi
* **Seviye:** Doktora
* **Problem Tanımı:** Yerli RISC-V tabanlı savunma işlemcilerinde standart derin öğrenme çalışma zamanları dinamik bellek tahsisi yapar ve DO-178C benzeri deterministik WCET garantisi veremez.
* **Önerilen Yöntem ve Mimari:** ONNX grafiğini derleme zamanında statik bellek arenasına (graph coloring bellek planlaması) yerleştiren, RVV 1.0 SIMD talimatlarıyla INT8/INT4 GEMM çekirdekleri üreten ve statik WCET üst sınırı hesaplayan hafif C++17/MLIR tabanlı uç çıkarım derleyicisi.
* **Açık Veri Seti ve Simülasyon Ortamı:** MLPerf Tiny + özel EO/IR tespit modelleri; QEMU RISC-V (RVV 1.0), Spike, Gem5 ve FreeRTOS / Zephyr RTOS.
* **Hedef Başarı Metrikleri:** Dinamik bellek tahsisi = `0 byte`, skaler C++ referansına göre $\ge 5\times$ hızlanma, ölçülen gecikme sapması (jitter) $< 2\%$.

### `T-05` Batarya ve Görev-Farkında Dinamik Çıkışlı (Early-Exit) Uyarlamalı Uç Çıkarım Motoru
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Mini-İHA'lar uzun keşif uçuşlarında boş arka plan karelerini de yüksek yoğunluklu tehdit kareleriyle aynı hesaplama maliyetiyle işleyerek batarya ömrünü tüketir.
* **Önerilen Yöntem ve Mimari:** Çoklu ara çıkış (Early-Exit) dallarına sahip omurga + entropi ve kalan batarya durumuna göre çıkış eşiğini dinamik ayarlayan hafif kontrol politikası (Constrained MDP).
* **Açık Veri Seti ve Simülasyon Ortamı:** SeaDronesSee, VisDrone; PX4 SITL batarya modeli + ROS 2 düğümü.
* **Hedef Başarı Metrikleri:** Ortalama işlem gücünde $\ge 40\%$ tasarruf, kritik tehdit kaçırma oranında (False Negative Rate) artış $\le 0.5\%$.

---

## 📡 Alan 2: Bilişsel Elektronik Harp ve ISAC (Cognitive EW / ISAC)

### `T-06` Düşük SNR Altında Ham I/Q Verisi Üzerinde Karmaşık-Değerli CNN ve Spektrogram Füzyonu ile Modülasyon Sınıflandırma
* **Seviye:** Lisans
* **Problem Tanımı:** Taktik RF kanallarında düşük SNR ($< 0\ \text{dB}$), çok-yollu sönümleme ve taşıyıcı frekans kayması altında geleneksel istatistiksel modülasyon tanıma yöntemleri çöker.
* **Önerilen Yöntem ve Mimari:** Zaman domeni ham karmaşık I/Q dizilerini işleyen **Complex-Valued 1D-CNN (CV-CNN)** ile STFT/CWT spektrogramlarını işleyen hafif 2D-CNN'in geç-füzyon (attention-weighted) mimarisi.
* **Açık Veri Seti ve Simülasyon Ortamı:** RadioML 2018.01A, TorchSig; GNU Radio + kanal bozulma zinciri (Rayleigh/Rician + CFO).
* **Hedef Başarı Metrikleri:** $0\ \text{dB}$ SNR'da doğruluk $\ge 88\%$, $-6\ \text{dB}$ SNR'da $\ge 65\%$, tek çerçeve çıkarım süresi $\le 2\ \text{ms}$.

### `T-07` Zero-Day Radar ve Haberleşme Yayıcıları İçin Açık-Küme (Open-Set) RF Tanıma ve OOD Tespiti
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Kapalı-küme (closed-set) RF sınıflandırıcıları, tehdit kütüphanesinde yer almayan yeni bir radar dalga biçimini yüksek güvenle yanlış bir sınıfa atayarak elektronik destek (ES) sistemini yanıltır.
* **Önerilen Yöntem ve Mimari:** **Prototypical Metric Learning** + **Energy-Based OOD Scoring** ve **OpenMax** karşılaştırması; radar darbe içi modülasyon (LFM, NLFM, BPSK, Costas, Frank) üzerinde bilinmeyen yayıcı reddi ve otomatik kümeleme.
* **Açık Veri Seti ve Simülasyon Ortamı:** TorchSig + sentetik LPI radar darbe üreteci (Python/MATLAB/GNU Radio).
* **Hedef Başarı Metrikleri:** Bilinmeyen yayıcı tespitinde $\text{AUROC} \ge 0.94$ (@ $0\ \text{dB}$ SNR), $\text{FPR@95\%TPR} \le 12\%$, bilinen sınıflarda F1 $\ge 0.92$.

### `T-08` Etiketlenmemiş I/Q Akışlarından Öz-Denetimli (Self-Supervised) RF Temel Modeli ve Az-Örnekli Sürekli Öğrenme
* **Seviye:** Doktora
* **Problem Tanımı:** Savunma EH alanında etiketli düşman sinyali çok azdır; yeni tehditler ortaya çıktığında tüm ağı baştan eğitmek hem yavaş hem de felaket unutma (catastrophic forgetting) risklidir.
* **Önerilen Yöntem ve Mimari:** Ham I/Q sinyalleri üzerinde **Masked Signal Modeling (MSM)** + fiziksel RF veri artırmalı (Doppler, faz gürültüsü, kanal gecikmesi) **Contrastive Pre-training** ile RF Foundation Model eğitimi; ardından **Few-Shot Class-Incremental Learning (FSCIL)** ile 5–10 örnekte yeni yayıcı ekleme.
* **Açık Veri Seti ve Simülasyon Ortamı:** RadioML 2018.01A, Powder/RF-Fingerprinting açık veri setleri, USRP B210 donanım doğrulaması.
* **Hedef Başarı Metrikleri:** Sadece %5 etiketli veriyle tam denetimli modelin $\ge 95\%$ başarımına ulaşma; yeni sınıf eklemede eski sınıflarda doğruluk düşüşü $\le 3\%$.

### `T-09` Derin Pekiştirmeli Öğrenme (DRL) Tabanlı Bilişsel Anti-Jamming Taktik Haberleşme Linki
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Süpürmeli (sweep), takipçi (follower) ve akıllı (reactive) karıştırıcılar altında sabit frekans atlama desenleri hızla yakalanır ve İHA veri bağı kopar.
* **Önerilen Yöntem ve Mimari:** Kısmi gözlemlenebilir spektrum ortamını **POMDP** olarak modelleyen, **Double DQN / PPO** tabanlı dinamik kanal ve iletim gücü seçici; spektrum şelalesi (waterfall) üzerinden karıştırıcı stratejisini kestiren yardımcı öngörü modülü.
* **Açık Veri Seti ve Simülasyon Ortamı:** Özel Gymnasium RF-Jamming ortamı + GNU Radio / NS-3 + iki adet USRP/PlutoSDR ile gerçek RF testi.
* **Hedef Başarı Metrikleri:** Akıllı karıştırıcı altında paket iletim oranında (PDR) rastgele atlamaya göre $\ge +30\%$ artış, ortalama $\text{SINR} \ge +10\ \text{dB}$ kazanç, yakınsama süresi $< 200$ zaman dilimi.

### `T-10` Yüksek Doppler Ortamında ISAC İçin OTFS Ortak Dalga Biçimi Optimizasyonu ve Bilişsel Hüzme Yönetimi
* **Seviye:** Doktora
* **Problem Tanımı:** Yüksek hızlı İHA/sürü platformlarında OFDM tabanlı ISAC sistemleri ciddi taşıyıcılar arası girişime (ICI) uğrar ve algılama ile haberleşme arasında güç/hüzme ödünleşimi (trade-off) yönetilemez.
* **Önerilen Yöntem ve Mimari:** Gecikme-Doppler (Delay-Doppler) domeninde çalışan **OTFS-ISAC** dalga biçimi için derin öğrenme destekli kanal/hedef kestiricisi ve **Cramér-Rao Alt Sınırı (CRLB)** ile haberleşme kapasitesini (bps/Hz) birlikte optimize eden DRL hüzme yöneticisi.
* **Açık Veri Seti ve Simülasyon Ortamı:** Sionna (NVIDIA GPU-hızlandırmalı fiziksel katman simülatörü) / MATLAB Phased Array & OTFS ortamı.
* **Hedef Başarı Metrikleri:** Yüksek Doppler ($>300\ \text{m/s}$) altında OFDM'e göre bit hata oranında (BER) $\ge 10\times$ iyileşme, mesafe RMSE $\le 0.5\ \text{m}$, hız RMSE $\le 0.3\ \text{m/s}$.

---

## 🐝 Alan 3: Sürü Otonomisi ve GNSS-Bağımsız Seyrüsefer (Swarm / GPS-Denied)

### `T-11` GPS-Denied Ortamda IMU + Optik Akış / V-SLAM Tabanlı EKF Seyrüsefer ve PX4 SITL Doğrulaması
* **Seviye:** Lisans
* **Problem Tanımı:** GNSS karıştırması başladığında standart İHA otopilotları birkaç saniye içinde hız ve konum sürüklenmesine girerek görevi iptal eder veya kırıma uğrar.
* **Önerilen Yöntem ve Mimari:** Yüksek hızlı IMU ön-entegrasyonu ile optik akış / ORB-SLAM3 görsel odometri ölçümlerini birleştiren hata-durumlu **Error-State EKF (ES-EKF)**; görsel özellik kaybı anında kovaryans şişirme ve PX4 `VISION_POSITION_ESTIMATE` (MAVROS) entegrasyonu.
* **Açık Veri Seti ve Simülasyon Ortamı:** EuRoC MAV, TUM-VI; ROS 2 Humble + PX4 SITL + Gazebo Harmonic.
* **Hedef Başarı Metrikleri:** 1 km'lik GPS-Denied uçuşta konum sürüklenmesi $\le 1.5\%$ (ATE RMSE $\le 15\ \text{m}$), EKF güncelleme hızı $\ge 100\ \text{Hz}$, MAVLink offboard heartbeat kesintisiz $20\ \text{Hz}$.

### `T-12` Kesintili RF (DIL) Altında Heterojen İHA-İDA-İKA Sürüsü İçin Merkeziyetsiz CBBA ve GNN Görev Tahsisi
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Çok-alanlı sürülerde (hava-deniz-kara) her platformun farklı hız, menzil ve sensör kabiliyeti vardır; merkezî komuta bağlantısı koptuğunda görev çakışmaları ve kaynak israfı oluşur.
* **Önerilen Yöntem ve Mimari:** **CBBA (Consensus-Based Bundle Algorithm)** tabanlı kabiliyet-kısıtlı açık artırma protokolünü, komşu mesajlarını sıkıştıran **Graf Dikkat Ağı (GAT)** tabanlı durum kestirimi ile birleştiren merkeziyetsiz görev tahsis mimarisi.
* **Açık Veri Seti ve Simülasyon Ortamı:** ROS 2 çoklu-robot simülasyonu (Gazebo / Webots) + paket kayıplı RF kanal modeli (%30–%70 paket kaybı).
* **Hedef Başarı Metrikleri:** 20–50 heterojen unsurda %50 paket kaybı altında merkezî optimal çözüme göre görev tamamlama verimliliği $\ge 90\%$, konsensüs yakınsama süresi $\le 2.5\ \text{sn}$.

### `T-13` Uydu/DEM Haritaları ile İHA EO/IR Görüntülerini Çapraz-Modalite Eşleyen Arazi-Bağıl Seyrüsefer (TRN)
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Uzun menzilli GPS-Denied uçuşlarda V-SLAM/IMU sürüklenmesi zamanla birikir; mutlak konum düzeltmesi için İHA kamerasının gece/gündüz fark etmeksizin ön-yüklenmiş uydu haritalarıyla eşleşmesi gerekir.
* **Önerilen Yöntem ve Mimari:** EO/IR hava görüntüsü ile RGB uydu ortofotoları arasında mevsim ve modalite farkına dirençli **Cross-Modal Transformer / LightGlue + Contrastive Descriptor** eşleyici; RANSAC homografi + parçacık filtresi (Particle Filter) ile mutlak konum kestirimi.
* **Açık Veri Seti ve Simülasyon Ortamı:** University-1652, UAV-VisLoc, OpenTopography DEM + Sentinel-2 açık uydu görüntüleri.
* **Hedef Başarı Metrikleri:** Gündüz $\text{CEP}_{95} \le 12\ \text{m}$, gece (LWIR ↔ RGB uydu) $\text{CEP}_{95} \le 25\ \text{m}$, harita eşleme hızı $\ge 5\ \text{Hz}$ (Jetson Orin üzerinde).

### `T-14` Event-Based Görsel-Eylemsiz Odometri (EVIO) ve Faktör Grafiği ile Yüksek Dinamik Manevralarda Seyrüsefer
* **Seviye:** Doktora
* **Problem Tanımı:** Kaçınma manevrası yapan veya meskûn mahalde yüksek hızla uçan İHA'larda kare tabanlı VIO sistemleri hareket bulanıklığı ve düşük dinamik aralık nedeniyle izini kaybeder.
* **Önerilen Yöntem ve Mimari:** Olay tabanlı zaman yüzeyi (Time Surface) öznitelikleri, sürekli-zamanlı (Continuous-Time B-Spline) yörünge temsili ve IMU ön-entegrasyonunu sıkı bağlaşımlı **Faktör Grafiği (GTSAM)** içinde çözen gerçek zamanlı EVIO motoru.
* **Açık Veri Seti ve Simülasyon Ortamı:** UZHFPV-Event, TUM-VIE, DSEC; C++17 + GTSAM + ROS 2.
* **Hedef Başarı Metrikleri:** $>400^\circ/\text{sn}$ açısal hızda takip kaybı = `0`, relatif poz hatası (RPE) $\le 0.5\%$, işlem gecikmesi $\le 10\ \text{ms}$.

### `T-15` Manyetik Anomali Seyrüseferi (MagNav) İçin Fizik-Tabanlı Platform Gürültüsü Telafisi ve Füzyon
* **Seviye:** Doktora
* **Problem Tanımı:** Karıştırılamaz kabuk manyetik alanı seyrüsefer için idealdir; ancak İHA/uçağın kendi elektrik motorları, batarya akımları ve gövde ferromanyetizması sinyali 100x bastırır.
* **Önerilen Yöntem ve Mimari:** Klasik **Tolles-Lawson** lineer kalibrasyon modelini, akım/PWM/IMU girdilerini kullanan **Physics-Informed Neural Network (PINN)** ile genişleterek gerçek zamanlı manyetik telafi (aeromagnetic compensation) yapma ve parçacık/faktör grafiği ile kabuk haritası eşleme.
* **Açık Veri Seti ve Simülasyon Ortamı:** MIT-AFRL açık **MagNav.jl** uçuş veri seti + EMAG2v3 küresel manyetik anomali haritası.
* **Hedef Başarı Metrikleri:** Platform manyetik gürültü bastırma oranı (Figure of Merit iyileşmesi) $\ge 15\ \text{dB}$ (kalıntı RMSE $\le 1.5\ \text{nT}$), GNSS'siz seyrüsefer hatası $\text{DRMS} \le 30\ \text{m}$.

---

## 👁️ Alan 4: EO/IR, Çoklu-Spektral Algılama ve Sim-to-Real (EO-IR / Multimodal)

### `T-16` EO + LWIR Görüntü Füzyonu ile Gece/Sis Altında Küçük Hedef Tespiti ve Gimbal PID Takip Döngüsü
* **Seviye:** Lisans
* **Problem Tanımı:** Gündüz yüksek ayrıntı veren EO kameralar gece ve siste işlevsizleşirken, LWIR termal kameralar düşük doku nedeniyle yanlış alarmlara açıktır; iki kanalın gerçek zamanlı füzyonu ve gimbal stabilizasyonu gerekir.
* **Önerilen Yöntem ve Mimari:** Çift-akışlı (dual-stream) hafif omurga + **Cross-Modal Spatial Attention** füzyon modülü, Kalman/ByteTrack çoklu hedef takipçisi ve 2-eksenli Gimbal PID kontrol döngüsü.
* **Açık Veri Seti ve Simülasyon Ortamı:** LLVIP, FLIR ADAS Thermal, DroneVehicle (RGB-IR); Gazebo + ROS 2 gimbal simülasyonu.
* **Hedef Başarı Metrikleri:** Gece/düşük görünürlükte tekil EO/IR'a göre $\Delta\text{AP@0.5} \ge +7\%$, gimbal takip hatası $\text{RMSE} \le 0.3^\circ$, uçtan uca döngü $\ge 30\ \text{FPS}$.

### `T-17` Radyometrik Fizik Kısıtlı Sentetik Termal Veri Üretimi ve Sim-to-Real Alan Uyarlaması (UDA/TTA)
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Farklı iklim, saat ve coğrafyalarda askeri araçların gerçek LWIR verisini toplamak imkânsıza yakındır; standart oyun motoru render'ları ise gerçek termal fiziği (emissivite, güneş ısınması, atmosferik zayıflama) yansıtmaz.
* **Önerilen Yöntem ve Mimari:** Malzeme emissivite ve termal denge denklemleriyle zenginleştirilmiş sentetik LWIR veri hattı + hedef alanda etiketsiz **Test-Time Adaptation (Tent / CoTTA)** ile çalışma zamanı alan uyarlaması.
* **Açık Veri Seti ve Simülasyon Ortamı:** Blender/Unreal + fiziksel termal shader + gerçek test için FLIR/KAIST/OKUTAMA-IR veri setleri.
* **Hedef Başarı Metrikleri:** Sentetik eğitimden gerçek teste geçişte (Sim-to-Real gap) TTA sonrası $\Delta\text{AP@0.5} \le 4\%$, TTA ek gecikmesi $\le 3\ \text{ms/kare}$.

### `T-18` Mini-SAR + EO/IR Çapraz-Dikkat Füzyonu ile Kamuflaj ve Sahte Hedef (Decoy) Ayrımı
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Şişme veya ısıtmalı sahte hedefler (decoy) EO ve LWIR sensörlerini kandırabilir; ancak metalik gövde ve köşe yansıtıcı geometrisi nedeniyle SAR faz/genlik geri saçılım imzaları gerçek hedeflerden belirgin biçimde ayrılır.
* **Önerilen Yöntem ve Mimari:** Kompleks SAR genlik/faz öznitelikleri ile EO/IR özniteliklerini ortak gizli uzayda hizalayan **Modality-Dropout Cross-Attention** ağı; eksik sensör durumunda zarif bozunma analizi.
* **Açık Veri Seti ve Simülasyon Ortamı:** MSTAR (SAR), OpenSAR, SpaceNet 6 (Multi-Sensor All-Weather Mapping — SAR + EO).
* **Hedef Başarı Metrikleri:** Kamuflaj/sahte hedef ayrımında F1-Skoru $\ge 0.91$, tek sensör devre dışı kaldığında başarım düşüşü $\le 8\%$.

### `T-19` Çok-Sensörlü (EO/IR + Akustik Dizi) Pasif Hava Savunma Algılama Ağı ve 3B Yörünge Kestirimi
* **Seviye:** Doktora
* **Problem Tanımı:** Küçük, düşük radar kesit alanlı (RCS) ve plastik gövdeli sürü İHA'lar, aktif radar kullanımının riskli olduğu durumlarda pasif olarak tespit ve takip edilmelidir.
* **Önerilen Yöntem ve Mimari:** Mikrofon dizisinden (MUSIC / GCC-PHAT + CRNN) elde edilen akustik geliş açısı (DOA) ile EO/IR kamera yönelim açısını birleştiren **Unscented Kalman Filter (UKF) / Factor Graph** tabanlı pasif 3B nirengileme (triangulation) ve yörünge kestirimi.
* **Açık Veri Seti ve Simülasyon Ortamı:** DroneAudioDataset, Anti-UAV + açık çoklu-mikrofon akustik simülatörü (pyroomacoustics) + Gazebo.
* **Hedef Başarı Metrikleri:** 300 m menzilde pasif 3B konum RMSE $\le 4\ \text{m}$, akustik ön-uyarı ile EO/IR kilitlenme süresi $\le 0.8\ \text{sn}$, yanlış alarm oranı (FAR) $< 0.05/\text{saat}$.

### `T-20` Fiziksel Çekişmeli Saldırılara (Adversarial Patches & Termal Kamuflaj) Karşı Sertleştirilmiş EO/IR Tespit Hattı
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Araç üzerine yerleştirilen basılı desenler veya özel ısıtma/yalıtım yamaları, derin öğrenme tabanlı EO/IR hedef tespit modellerinin hedefi tamamen "görünmez" kılmasına yol açabilir.
* **Önerilen Yöntem ve Mimari:** Fiziksel dönüşüm beklentisi (EOT — Expectation Over Transformation) altında çoklu-spektral çekişmeli eğitim (**Adversarial Training**), öznitelik sıkıştırma (feature squeezing) ve yerel anomali maskeleme tabanlı savunma katmanı.
* **Açık Veri Seti ve Simülasyon Ortamı:** APRICOT, LLVIP, FLIR Thermal + özel fiziksel yama simülasyonu (PyTorch).
* **Hedef Başarı Metrikleri:** Fiziksel yama saldırısı altında $\text{AP@0.5}$ kaybını $>35\%$'ten $\le 6\%$'ya düşürme; temiz görüntülerde doğruluk kaybı $\le 1.5\%$.

---

## 🛡️ Alan 5: Kapalı Ağ Komuta-Kontrol ve Doğrulanabilir Yapay Zekâ (Air-Gapped C2 / Assurance)

### `T-21` Kapalı Ağ (Air-Gapped) Taktik Doküman ve İstihbarat Raporları İçin Yerel Nicemlenmiş SLM + Hibrit RAG
* **Seviye:** Lisans
* **Problem Tanımı:** İnternet erişimi olmayan taktik karargâhlarda operatörlerin yüzlerce sayfalık harekât emri, teknik bakım kılavuzu ve istihbarat raporunu saniyeler içinde sorgulaması gerekir.
* **Önerilen Yöntem ve Mimari:** Yerel sunucuda çalışan INT4 nicemlenmiş 7B–8B SLM (Llama-3 / Qwen / Mistral yerel ağırlıkları) + **Hibrit Arama (BM25 + Yoğun Vektör + Cross-Encoder Reranker)** + cümle düzeyinde zorunlu kaynak atıf doğrulayıcı.
* **Açık Veri Seti ve Simülasyon Ortamı:** Açık erişimli NATO/ABD askeri doktrin dokümanları (FM/ATP serisi) ve sentetik Türkçe taktik harekât senaryoları; `llama.cpp` / `vLLM` + FAISS + Docker (ağ erişimi kapatılmış `--network none`).
* **Hedef Başarı Metrikleri:** Retrieval Recall@5 $\ge 0.92$, kaynak dışı halüsinasyon oranı $\le 2\%$, ilk jeton gecikmesi (TTFT) $\le 600\ \text{ms}$ (tek GPU / 16 GB VRAM).

### `T-22` Nöro-Sembolik RAG ve Bilgi Grafiği (Knowledge Graph) ile Halüsinasyon Denetimli Taktik Harekât Planlama Asistanı
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Saf metin tabanlı RAG sistemleri, *"X birliğinin menzili Y hedefine yeter mi?"* veya *"Z bölgesi uçuşa yasak mı?"* gibi çok-adımlı uzamsal/mantıksal sorularda kritik hatalar yapar.
* **Önerilen Yöntem ve Mimari:** Varlık-ilişki (birlik, platform, menzil, mühimmat, coğrafi bölge) yapısını **Bilgi Grafiği (Neo4j / NetworkX)** üzerinde tutan, SLM'nin ürettiği sorgu/planı sembolik kural motoruyla çapraz doğrulayan **Neuro-Symbolic GraphRAG** mimarisi.
* **Açık Veri Seti ve Simülasyon Ortamı:** Sentetik APP-6 / taktik harita senaryoları + açık coğrafi veri (OpenStreetMap/DEM) + JSON-Schema/Cypher doğrulama seti.
* **Hedef Başarı Metrikleri:** Çok-adımlı mantıksal/sayısal sorularda standart RAG'a göre doğrulukta $\ge +25\%$ artış, kural ihlali içeren plan üretme oranı $= 0\%$.

### `T-23` Savunma Görüntü Sınıflandırıcıları İçin Conformal Prediction ve Evidential Deep Learning ile Kalibreli Belirsizlik Kestirimi
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Standart Softmax çıktıları aşırı özgüvenlidir (overconfident); eğitimde görülmemiş bir sivil araç veya yeni bir askeri platform karşısında model %99 güvenle yanlış sınıflandırma yapabilir.
* **Önerilen Yöntem ve Mimari:** **Evidential Deep Learning (Dirichlet dağılımı)** ile aleatoric/epistemic belirsizlik ayrıştırması ve **Split/Adaptive Conformal Prediction** ile istatistiksel kapsama garantili ($1-\alpha$) tahmin kümeleri üretimi.
* **Açık Veri Seti ve Simülasyon Ortamı:** MSTAR (SAR), VisDrone, xView (bilinen + ayrılmış OOD sınıfları).
* **Hedef Başarı Metrikleri:** Beklenen Kalibrasyon Hatası $\text{ECE} \le 0.02$, OOD tespitinde $\text{AUROC} \ge 0.95$, hedef kapsama garantisi ($\alpha=0.05$) için ampirik kapsama $\in [0.94, 0.96]$.

### `T-24` Otonom Görev ve Seyrüsefer İçin Simplex Mimarisi ve Biçimsel Doğrulama (SMT) Tabanlı Çalışma Zamanı Güvenlik Kalkanı (RTA)
* **Seviye:** Doktora
* **Problem Tanımı:** Derin pekiştirmeli öğrenme (DRL) veya sinir ağı tabanlı kontrolcüler yüksek performanslıdır ancak uçuş güvenliği (çarpışma önleme, geofence, hız/ivme zarfı) açısından biçimsel garanti veremez.
* **Önerilen Yöntem ve Mimari:** İleri kontrolcünün (Complex AI Controller) önerdiği aksiyonu, **Control Barrier Functions (CBF)** ve **Z3 SMT Çözücü** ile doğrulayan, güvenlik zarfı ihlalinde deterministik yedek kontrolcüye (Safety Controller) geçen **Simplex Runtime Assurance (RTA)** mimarisi.
* **Açık Veri Seti ve Simülasyon Ortamı:** PX4 SITL + ROS 2 + Gazebo (çoklu İHA + dinamik yasak bölge senaryoları); Z3 / OSQP çözücüleri.
* **Hedef Başarı Metrikleri:** 10.000 Monte Carlo uçuş senaryosunda güvenlik zarfı ihlali = `0`, kalkan doğrulama gecikmesi $\le 1\ \text{ms}$, görev başarım kaybı $\le 3\%$.

### `T-25` Human-in-the-Loop (HITL) Angajman Kuralları (ROE) Denetimi İçin Kriptografik Karar Günlüğü ve Açıklanabilir Taktik Arayüz (XAI-C2)
* **Seviye:** Yüksek Lisans
* **Problem Tanımı:** Otonom sistemlerin insan operatöre sunduğu önerilerin *"neden"* üretildiği şeffaf olmadığında otomasyon yanlılığı (automation bias) veya güven kaybı doğar; ayrıca görev sonrası hukuki/askeri denetlenebilirlik eksiktir.
* **Önerilen Yöntem ve Mimari:** Görsel/sensör kararları için gerçek zamanlı kavram-tabanlı açıklanabilirlik (**Concept Bottleneck / Grad-CAM++ + Belirsizlik Çubuğu**), operatör onayını **Ed25519** kriptografik imza ve hash-zinciriyle kaydeden değiştirilemez karar günlüğü (Audit Ledger) ve ROS 2/Web tabanlı taktik C2 paneli.
* **Açık Veri Seti ve Simülasyon Ortamı:** Sentetik ISR + ROE karar senaryoları, ROS 2 simülasyon akışı; kullanıcı/operatör bilişsel yük (NASA-TLX) ve karar doğruluğu deneyi.
* **Hedef Başarı Metrikleri:** Operatörün yanlış yapay zekâ önerisini yakalama oranında $\ge +35\%$ artış, karar süresi $\le 3\ \text{sn}$, kriptografik günlük doğrulama bütünlüğü = `%100`.

---

## ✅ SAYZEK-ATP Tez Başarı Kontrol Listesi (Uçtan Uca Mühendislik Rehberi)

Bir savunma yapay zekâ tezini *"yalnızca Jupyter Notebook'ta çalışan bir deney"* olmaktan çıkarıp **SAYZEK-ATP standartlarında referans bir Ar-Ge çıktısına** dönüştürmek için aşağıdaki 6 fazlı kontrol listesini izleyin:

### Faz 1: Literatür Taraması ve Operasyonel Problem Çerçeveleme
- [ ] Son 3 yılın üst düzey yayınları (IEEE T-AES, T-GRS, T-RO, CVPR/ICCV, ICRA/IROS, MILCOM) taranarak mevcut yöntemlerin **savunma kısıtları altındaki başarısızlık noktaları** belirlendi.
- [ ] Problem yalnızca makine öğrenmesi metriğiyle değil, **operasyonel SWaP-C, gecikme (WCET), SNR/görünürlük ve güvenlik kısıtlarıyla** tanımlandı.
- [ ] Kullanılacak veri setleri ve simülatörlerin lisans ve gizlilik uygunluğu (tamamen açık kaynak / sentetik) doğrulandı.

### Faz 2: Veri Hattı ve Tekrarlanabilir (Reproducible) Baz Model
- [ ] Rastgele tohumlar (seed), veri bölünmeleri (train/val/test — veri sızıntısı olmadan, coğrafya/uçuş bazlı ayrım) ve ortam bağımlılıkları (`Docker` / `pyproject.toml`) sabitlendi.
- [ ] En az 2 güçlü literatür baz modeli (baseline) aynı koşullar altında çalıştırılıp referans tablosu oluşturuldu.
- [ ] Sentetik veri kullanılıyorsa gerçek veri üzerindeki alan farkı (Sim-to-Real gap) ayrı bir test setinde ölçüldü.

### Faz 3: Yöntem Tasarımı, Ablation ve Güvenilirlik Analizi
- [ ] Önerilen her mimari bileşenin katkısı **Ablation Study** (bileşen eksiltme deneyi) ile nicel olarak kanıtlandı.
- [ ] Model yalnızca ideal koşullarda değil; **düşük SNR, sensör gürültüsü, modalite kaybı, OOD girdiler ve çekişmeli bozulmalar** altında stres testine tabi tutuldu.
- [ ] Belirsizlik kalibrasyonu (ECE) ve yanlış alarm / kaçırılan hedef (FPR/FNR) ödünleşimi raporlandı.

### Faz 4: Nicemleme, C++/RTOS Optimizasyonu ve WCET Profili
- [ ] Model FP32'den **INT8 / INT4** düzeyine indirildi; doğruluk kaybı ($\Delta\text{mAP}$ / $\Delta\text{F1}$) ve sinyal kalitesi (**SQNR**) ölçüldü.
- [ ] Kritik çıkarım veya filtre döngüsü **C++17** ile dinamik bellek tahsisi olmadan (`zero-allocation`) veya TensorRT/ONNX Runtime üzerinde gerçeklendi.
- [ ] Gömülü uç donanımında (Jetson, Raspberry Pi, RISC-V/QEMU veya hedef MCU) en az 1.000 tekrar üzerinden **ortalama, p95, p99 ve WCET gecikmesi** ile güç tüketimi (Watt) ölçüldü.

### Faz 5: ROS 2 / PX4 SITL–HITL Sistem Entegrasyonu
- [ ] Algoritma bağımsız bir **ROS 2** düğümü olarak paketlendi; taktik RF için uygun DDS QoS (`Best-Effort` vs. `Reliable`) ayarlandı.
- [ ] Kapalı döngü simülasyonda (**PX4 SITL + Gazebo** veya **GNU Radio / USRP** donanım döngüsünde) uçtan uca görev senaryosu çalıştırıldı.
- [ ] Hedef kaybı, sensör kopması veya güvenlik zarfı ihlali için deterministik **failsafe / güvenlik kalkanı** doğrulandı.

### Faz 6: Yayın, Açık Kaynak ve SAYZEK Sunumu
- [ ] Kod tabanı temiz, belgelenmiş (`README.md`, mimari diyagram, tek komutla çalışan demo) ve CI/unit testlerle doğrulanmış hâle getirildi.
- [ ] Bulgular en az bir ulusal/uluslararası konferans veya dergi makalesi (IEEE / SIU / SAVTEK vb.) taslağına dönüştürüldü.
- [ ] Savunma sanayii jürisi için **problem → SWaP-C kısıtı → mimari → canlı/kayıtlı HITL demo → nicel kazanım** akışında 10 dakikalık teknik sunum hazırlandı.

> [!WARNING]
> **Kaçınılması Gereken 4 Klasik Tez Hatası:**
> 1. *Sadece Masaüstü GPU Doğruluğu:* RTX 4090'da %99 doğruluk verip Jetson'da 2 FPS çalışan model sahada kullanılamaz.
> 2. *Rastgele Kare Bölünmesi (Frame Leakage):* Aynı uçuş videosunun ardışık karelerini train ve test'e bölmek sahte %99 başarı üretir; bölünme mutlaka **uçuş/görev/yayıcı bazlı** olmalıdır.
> 3. *İdeal Sensör Varsayımı:* Sıfır gürültülü IMU, kesintisiz GPS veya paket kayıpsız RF bağlantısı savunma gerçekliğini yansıtmaz.
> 4. *Ölçülmemiş Başarı İddiası:* "Daha hızlı" veya "daha güvenli" ifadeleri yerine her zaman **ms, Watt, dB, RMSE, CEP95, ECE ve AUROC** sayıları verilmelidir.

---

### 🔗 İlgili Dokümanlar
* [6. ROS 2, MAVLink ve Docker ile Uç Platforma Dağıtım](./06-ros2-mavlink-deployment.md)
* [7. Telemetri, MARL ve Açık Savunma Veri Setleri](./07-telemetry-marl-datasets.md)
* [8. Savunma Sanayii Yapay Zekâ Vizyonu (2026–2035)](./08-vision-2026-2035.md)
* [Geliştirici Olgunluk Modeli ve Yol Haritası](./roadmap-maturity-model.md)
