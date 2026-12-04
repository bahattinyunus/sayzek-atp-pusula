# 16. Savunma Sanayii Yapay Zekâ ve Otonom Sistemler Mülakat, Sistem Tasarımı ve 90 Günlük SAYZEK-ATP Ustalık Rehberi

Savunma sanayiinde (ASELSAN, ROKETSAN, TUSAŞ, BAYKAR, HAVELSAN, STM vb.) bir yapay zekâ veya otonom sistemler mühendisi mülakata girdiğinde, sorular sivil teknoloji şirketlerindeki *"100 milyon satırlık veride Transformer nasıl eğitilir?"* ekseninden tamamen ayrılır. Savunma mülakatlarında jüri şu dört sorunun cevabını arar:

1. **Kısıt Altında Çalışabilirlik (SWaP-C & WCET):** Algoritman **15W** güç bütçeli gömülü kartta deterministik **p99 / WCET** son tarihini tutturabiliyor mu?
2. **Çekişmeli ve Kör Ortam Dayanıklılığı:** GPS karıştırıldığında, RF bağı koptuğunda, sis/kar yağdığında veya düşman sahte paket enjekte ettiğinde sistemin **zarif düşüş (graceful degradation)** planı nedir?
3. **Güvenlik, Sertifikasyon ve Etik:** Yapay zekâ yanıldığında platformu ve sivilleri koruyan **deterministik güvenlik duvarı (OOD + DO-178C Simplex + HITL ROE)** nerede duruyor?
4. **Mühendislik Derinliği:** Python prototipinden **C++17 / Rust / ROS 2 / MAVLink / STANAG** entegrasyonuna ve **HIL (Hardware-in-the-Loop)** testine kadar uçtan uca sahiplik kurabiliyor musun?

Bu rehber; **12 uçtan uca savunma YZ sistem tasarımı senaryosunu**, mülakatlarda elenmeye yol açan **10 kritik mimari hatayı (anti-pattern)** ve `SAYZEK-ATP-PUSULA` deposundaki tüm modül ve örneklere (`01`–`17`) birebir eşlenmiş **90 Günlük Ustalık Sprint Yol Haritasını** sunar.

---

## 📑 İçindekiler

1. [Mülakatta Sistem Tasarımı Cevaplama Çerçevesi (6 Adımlı Savunma Şablonu)](#1-mülakatta-sistem-tasarımı-cevaplama-çerçevesi)
2. [12 Gerçekçi Savunma YZ Sistem Tasarımı Senaryosu & Model Cevaplar (Seviye 1 → 4)](#2-12-gerçekçi-savunma-yz-sistem-tasarımı-senaryosu--model-cevaplar)
3. [Mülakatlarda Sık Yapılan 10 Kritik Mimari Hata (Anti-Patterns)](#3-mülakatlarda-sık-yapılan-10-kritik-mimari-hata)
4. [90 Günlük SAYZEK-ATP Mühendislik Ustalık Sprint Yol Haritası (Hafta 1–12)](#4-90-günlük-sayzek-atp-mühendislik-ustalık-sprint-yol-haritası)

---

## 1. Mülakatta Sistem Tasarımı Cevaplama Çerçevesi

Bir sistem tasarımı sorusu aldığınızda doğrudan model mimarisi (ör. "YOLOv8 kullanırım") saymaya başlamayın. Cevabınızı şu **6 katmanlı savunma mimarisi şablonu** ile yapılandırın:

```mermaid
flowchart LR
    S1["1. Görev & SWaP-C\nKısıtları (W, kg, WCET)"] --> S2["2. Sensör & Veri\nZaman/Koordinat Füzyonu"]
    S2 --> S3["3. Çekirdek Algoritma\n& INT8 / C++17 Hızlandırma"]
    S3 --> S4["4. Zarif Düşüş\n(GPS/Link Kaybı Yedeği)"]
    S4 --> S5["5. AI Assurance\n(OOD + Simplex ROE + HITL)"]
    S5 --> S6["6. V&V, HIL Testi\n& Telemetri / KLV"]
```

1. **Görev Profili ve Kısıtları Sabitle:** Platform tipi, güç (W), kütle (g), **WCET** (ms), ortam (MIL-STD-810H/461G) ve yazılım kritiklik seviyesi (DAL-A..E).
2. **Sensör Modaliteleri ve Zaman Eşleme:** Tek sensöre bağımlı kalma; PTP/KLV zaman damgası ve ortak koordinat çerçevesini (ENU/NED) belirt.
3. **Algoritma, Niceleme ve Gömülü İcra:** FP32'den **INT8/FP16**'ya geçiş, SQNR kaybı kontrolü, C++17 zero-allocation döngü tasarımı.
4. **Hata Toleransı ve Zarif Düşüş (*Graceful Degradation*):** GNSS kesilirse ne olur? Veri bağı koparsa ne olur? Tek motor arızalanırsa ne olur?
5. **Güvenlik Kapısı (*Simplex + OOD + ROE*):** Çıkarım modelini güvenlik-kritik kısıt denetleyicisinden izole et; death/kinetic kararlarda **HITL** zorunluluğunu açıkça vurgula.
6. **Doğrulama (V&V) ve Saha İzlenebilirliği:** Sentetik veri + HIL + donanım watchdog + kapalı ağ (*air-gapped*) loglama.

---

## 2. 12 Gerçekçi Savunma YZ Sistem Tasarımı Senaryosu & Model Cevaplar

| # | Senaryo Başlığı | Olgunluk Seviyesi | İlgili `pusula` Modülleri |
| :-: | :--- | :--- | :--- |
| **01** | 15W Jetson Orin Nano Üzerinde Deterministik EO/IR Hedef Tespit & Gimbal Takip | Seviye 1 → 2 | `edge_ai`, `eo_ir_targeting`, `cpp/pusula_rt.hpp` |
| **02** | GPS-Denied (Karıştırılmış) Ortamda V-SLAM + IMU + TRN Devralma Mimarisi | Seviye 2 → 3 | `swarm_autonomy`, `terrain_nav`, `cyber_ew_ids` |
| **03** | Bilişsel Elektronik Harp (Cognitive EW) — *Unknown-Unknown* Radar Yanıtı | Seviye 3 | `cognitive_ew`, `ew_waterfall`, `telemetry` |
| **04** | Katmanlı Anti-İHA (Counter-UAS) — Bayesian Füzyon + HITL ROE Kapısı | Seviye 3 → 4 | `counter_uas`, `sar_and_acoustic`, `roe_verifier` |
| **05** | DIL Taktik Ağda Byzantine Dayanıklı INT8 Federe Öğrenme | Seviye 4 | `federated_edge`, `edge_ai`, `telemetry` |
| **06** | Denizde Otonom İDA (USV) Sürüsü ve COLREGs Çatışma Önleme | Seviye 3 | `maritime_ida`, `eo_ir_targeting` |
| **07** | Kapalı Ağ (Air-Gapped) Taktik Karar Destek ve Sıfır-Halüsinasyon RAG | Seviye 2 → 3 | `tactical_dss`, `opord` |
| **08** | DO-178C / ARINC 653 Simplex Güvenlik Mimarisi ve Rust ROE Kapısı | Seviye 4 | `roe_verifier`, `adversarial_defense`, `rust/src/lib.rs` |
| **09** | DEM Radar Görüş Hattı Maskelemesi ile 3B Tehdit Farkındalıklı Rota Planlama | Seviye 3 | `path_planning`, `terrain_nav` |
| **10** | Uçta Kestirimci Bakım (PHM/RUL) ve Otonom `RTB_IMMEDIATE` Karar Kapısı | Seviye 2 → 3 | `predictive_maintenance`, `swarm_autonomy` |
| **11** | Taktik Siber-EH & Sıfır-Güven MAVLink/DDS Saldırı Tespit Sistemi (IDS) | Seviye 3 | `cyber_ew_ids`, `telemetry` |
| **12** | Çoklu-Alan MUM-T Operasyonunda SAR + Akustik İstihbarat ve STANAG 4609 KLV | Seviye 4 | `sar_and_acoustic`, `mumt_stanag`, `dashboard_exporter` |

---

### Senaryo 1 (Seviye 1 → 2): 15W Jetson Orin Nano Üzerinde Deterministik EO/IR Hedefleme Hattı

**Soru:** *Taktik bir mini-İHA üzerinde yalnızca **15W güç** ve **175g kütle** bütçeniz var (NVIDIA Jetson Orin Nano). 30 Hz EO+LWIR (640×512) akışında küçük hedefleri tespit edip 2 eksenli gimbalı kilitleyecek sistemi, Python GC ve bellek parçalanması olmadan nasıl tasarlarsınız?*

**Model Cevap:**
1. **SWaP-C ve Niceleme (`pusula.edge_ai`, `pusula.benchmarks`):**
   - Model FP32 olarak bırakılmaz; kalibrasyon veri setiyle (`pusula.dataset_pipeline`) simetrik **INT8** (TensorRT) niceleme uygulanır. SQNR (Sinyal-Niceleme-Gürültü Oranı) ve küçük hedef `AP@0.5` düşüşü Pareto cephesinde doğrulanır.
   - `15W` modunda termal kısıtlamayı (*thermal throttling*) önlemek için kare hızı 30 Hz (`33.3 ms` dönem) içinde **WCET < 20 ms** hedeflenir (`13 ms` termal/sistem marjı).
2. **Sıfır-Tahsisli C++17 RTOS İletişim Hattı (`cpp/include/pusula_rt.hpp`):**
   - Gerçek zamanlı döngüde `malloc`/`new`/`std::vector` büyümesi tamamen yasaklanır (MISRA C++:2023).
   - Kamera sürücüsü (Üretici) ile TensorRT/Kalman takip iş parçacığı (Tüketici) arasında kilit-siz (**Lock-Free SPSC Ring Buffer**) sabit bellek havuzu kullanılır.
3. **Sensör Füzyonu, Takip ve Gimbal Kontrolü (`pusula.eo_ir_targeting`):**
   - Gündüz/sis koşullarına göre uyarlamalı ağırlıklı EO+IR füzyonu (`fuse_eo_ir`) sonrası yerel arka plan bastırmalı küçük nesne tespiti (`SmallObjectDetector`) çalıştırılır.
   - Çoklu hedef eşlemesi Hungarian (`linear_sum_assignment`) + sabit kovaryanslı **2B Kalman İzleyici** (`KalmanTargetTracker`) ile yapılır; kısa süreli oklüzyonda hedef kaybı engellenir.
   - Çıkan piksel hatası, anti-windup korumalı **Pan/Tilt PID** kontrolcüsüyle (`GimbalPIDController`) 100 Hz alt döngüde gimbal motorlarına basılır.

**Kritik Takip Sorusu:** *"Termal ısınma nedeniyle Jetson frekans düşürürse ve WCET 33 ms'yi aşarsa sistem nasıl davranır?"*
-> **Yanıt:** Sabit boyutlu halka tamponda en güncel kare (*drop-oldest* politikası) işlenir; Kalman tahmin adımı (predict-only) takip izini korur ve donanım telemetrisi görev bilgisayarına çözünürlük/ROI küçültme (*dynamic foveation*) komutu verir.

---

### Senaryo 2 (Seviye 2 → 3): GPS-Denied (Karıştırılmış) Ortamda V-SLAM + IMU + TRN Devralma Mimarisi

**Soru:** *İHA'nız 45 dakikalık bir derin keşif görevinde yoğun L1/L2 GNSS karıştırması ve aldatması (spoofing) bölgesine giriyor. GNSS'i ne zaman karantinaya alırsınız ve konum sürüklenmesini (drift) metre bandında nasıl tutarsınız?*

**Model Cevap:**
1. **Sahte/Karıştırılmış GNSS Tespiti (`pusula.cyber_ew_ids`):**
   - Sadece uydu sayısına veya `fix_type`'a güvenilmez. İki ardışık GNSS paketi arasında **Haversine formülü** ile hesaplanan zımni hız $v_{\text{implied}} > v_{\max}$ ise veya C/N0 ani sıçrama/düşüş gösteriyorsa GNSS verisi **karantinaya** alınır.
2. **Kısa/Orta Süreli Çekirdek: IMU + V-SLAM EKF (`pusula.swarm_autonomy.GPSDeniedEKF`):**
   - Yüksek frekanslı IMU ön-entegrasyonu (100–400 Hz) ile görsel odometri / V-SLAM hız ve açısal değişim ölçümleri Genişletilmiş Kalman Süzgeci (EKF) içinde birleştirilir. Bu geçiş tek başına sürüklenmeyi saf IMU'daki onlarca metreden `~1–2 m` seviyesine indirir.
3. **Uzun Süreli Mutlak Düzeltme: Arazi Göreli Seyrüsefer (`pusula.terrain_nav`):**
   - V-SLAM zamanla biriken (*unbounded*) sürüklenmeye sahiptir. Bunu sıfırlamak için aşağı bakan altimetre/LiDAR veya EO/IR stereo yükseklik profili, yerleşik **DEM (Sayısal Yükseklik Modeli)** ile korelasyon/parçacık süzgeci üzerinden eşleştirilir (**TRN**).
   - Gece veya yüksek dinamik aralıkta optik kamera bulanıklaşırsa **Event-Based Kamera** (`pusula.event_vision`) mikrosaniye çözünürlüklü optik akış desteği sağlar.

**Kritik Takip Sorusu:** *"Dümdüz deniz veya çöl üzerinde uçarken TRN arazi özelliği bulamazsa ne olur?"*
-> **Yanıt:** DEM gradyan varyansı (bilgi matrisi) düşük olduğunda TRN güncelleme ağırlığı düşürülür; İHA daha yüksek irtifada optik ufuk / yıldız izleyici (*star tracker*) veya önceden bilinen RF fenerleriyle/rölelerle TDOA menzil kestirimine geçer.

---

### Senaryo 3 (Seviye 3): Bilişsel Elektronik Harp — "Unknown-Unknown" Radar Tehdidine Yanıt

**Soru:** *Daha önce kütüphanenizde (ESM/ELINT veritabanında) hiç bulunmayan yeni bir AESA radar dalga şekliyle aydınlatılıyorsunuz. Klasik kural tabanlı kütüphane eşleşmesi başarısız olduğunda sistem nasıl tepki verir?*

**Model Cevap:**
1. **Kör Spektrum ve STFT Şelale Analizi (`pusula.cognitive_ew`, `pusula.ew_waterfall`):**
   - Ham IQ örnekleri üzerinde kısa zamanlı Fourier dönüşümü (**STFT**) çalıştırılır. Sabit eşik yerine gürültü tabanına duyarsız **Medyan + MAD (Median Absolute Deviation)** uyarlamalı eşikleme ile sinyal varlığı saptanır.
   - **Spektral Entropi**, **PAPR (Tepe-Ortalama Güç Oranı)**, bant genişliği ve darbe tekrar aralığı (PRI) öznitelikleri çıkarılır.
2. **OOD / Unknown-Unknown İşaretlemesi:**
   - Çıkarılan öznitelik vektörü bilinen modülasyon kümelerine (`BPSK`, `QPSK`, `FMCW`, `FHSS`) uzaklık açısından değerlendirilir; Mahalanobis uzaklığı eşiği aşarsa sinyal **`UNKNOWN_THREAT`** sınıfına alınır.
3. **Çevrimiçi Karşı Tedbir Öğrenmesi (`CognitiveJammerAgent` — UCB1) & EP:**
   - Sistem pasif kalmak yerine **UCB1 (Upper Confidence Bound)** çok-kollu haydut (*multi-armed bandit*) ajanıyla (`DRFM_DECEPTION`, `SPOT_JAMMING`, `SWEEP_JAMMING`, `BARRAGE_NOISE`) taktiklerini güvenli enerji bütçesi içinde dener; düşman radarının takip kilidini bozma/tarama moduna geçme geri bildirimini ödül olarak kullanıp saniyeler içinde en etkin tekniğe yakınsar.
   - Kendi haberleşme bağını korumak için **`FrequencyAgilityEP`** ve **`FHSSPredictor`** (Markov geçiş matrisi) ile karıştırılan kanallardan otonom kaçar.

---

### Senaryo 4 (Seviye 3 → 4): Katmanlı Anti-İHA (Counter-UAS) + HITL ROE Kapısı

**Soru:** *Kritik bir hava üssünü kuşların yoğun olduğu kıyı şeridinde düşük RCS'li FPV sürüsüne karşı koruyacaksınız. Yanlış alarm (kuşlara ateş açma) riskini nasıl minimize edersiniz ve angajman zincirini nasıl kurarsınız?*

**Model Cevap:**
1. **Çoklu Sensör Bayesian Log-Odds Füzyonu (`pusula.counter_uas`):**
   - Dört modalite ortak PTP zaman damgasında birleştirilir: **Mikro-Doppler Radar** (pervane kanat yan bantları), **Pasif RF TDOA** (kumanda bağı), **Akustik Dizi** (`pusula.sar_and_acoustic` ile `f_BPF = (RPM/60)*N_blade` harmonik imzası — fiber-optik/EMCON İHA'ları da yakalar), **EO/IR Gimbal** (görsel doğrulama).
   - Her modalitenin anlık çevre güven ağırlığı $w_s$ (ör. şiddetli rüzgârda akustik $w_{\text{ac}}$ düşer) ile log-olasılık oranı $L_t(H_1)$ güncellenir.
2. **Kademeli Efektör Katmanları:**
   - **Dış Katman (1.5–5 km):** Kuş/dost riski düşük hasarlı **Soft-Kill** (yönlü AESA RF karıştırma, protokol devralma).
   - **İç Katman (< 1.5 km):** **Hard-Kill** (HPM, Lazer veya parçacıklı mühimmat).
3. **Hasmane Kalkan ve Zorunlu HITL ROE (`pusula.roe_verifier`, `pusula.adversarial_defense`):**
   - EO/IR görüntüsüne basılabilecek karşıt yama (*adversarial patch*) veya sahte radar izleri **Mahalanobis OOD** kapısında süzülür.
   - Kinetik (**Hard-Kill**) hiçbir eylem **Neuro-Symbolic ROE Kapısı** ve kriptografik **İnsan-Döngüde (HITL)** komutan onayı olmadan tetiklenmez; sivil hava koridoru kesişimi otomatik `DENY` üretir.

---

### Senaryo 5 (Seviye 4): DIL Taktik Ağda Byzantine Dayanıklı INT8 Federe Öğrenme

**Soru:** *Sahadaki 8 keşif İHA'sı görev sırasında yeni kamuflajlı hedefler görüyor. Ham görüntü göndermeden yerel modellerini ortak geliştirmek istiyorlar; ancak veri bağı dar (DIL) ve 2 İHA düşman tarafından ele geçirilip zehirli ağırlık gönderebilir. Nasıl tasarlarsınız?*

**Model Cevap:**
1. **Veri Yerelliği ve Bant Genişliği Kısıtı (`pusula.federated_edge`):**
   - Ham video yerine yalnızca yerel eğitim sonrası ağırlık farkları ($\Delta w_k$) gönderilir.
   - Her $\Delta w_k$ tensörü simetrik **INT8**'e nicelenir ($q_j = \text{clip}(\text{round}(\Delta w_j / s), -127, 127)$) + 4 bayt ölçek katsayısı $s$. Bu işlem `FP32`'ye göre **~%75 uplink bant genişliği tasarrufu** sağlar; niceleme artığı bir sonraki turun yerel eğitimine *error-feedback* olarak eklenir.
2. **Byzantine Zehirleme Savunması:**
   - Standart **FedAvg** tek bir kötücül düğümle ($f=1$) dahi tamamen çöker. Bunun yerine küresel toplayıcıda **Koordinat Bazlı Kırpılmış Ortalama (Trimmed-Mean)** ($\beta \ge f/K$, yani $8$ düğümde en az $b=2$ en küçük ve $2$ en büyük değer koordinat bazında atılır) veya **Koordinat Bazlı Medyan** ($f < K/2$ kırılma noktası) kullanılır.
3. **Taşıma Güvenliği (`pusula.telemetry`, `pusula.cyber_ew_ids`):**
   - Her ağırlık dilimi `CRC-16/CCITT-FALSE` ve sıra numarasıyla çerçevelenir; bozuk paketler agregasyona hiç sokulmaz.

---

### Senaryo 6 (Seviye 3): Denizde Otonom İDA (USV) Sürüsü ve COLREGs Çatışma Önleme

**Soru:** *Otonom İDA sürünüz kalabalık bir boğazda sivil ticari gemilerle karşılaşarak devriye atıyor. Deniz hukukuna (COLREGs) aykırı manevra yapmadan hedef önlemeyi nasıl garanti edersiniz?*

**Model Cevap:**
1. **Kinematik Çatışma Kestirimi (`pusula.maritime_ida`):**
   - Radar, AIS ve EO/IR izlerinden her temas için **En Yakın Yaklaşma Noktası (CPA)** ve **CPA'ya Kalan Süre (TCPA)** hesaplanır (`compute_cpa`).
2. **COLREGs Karşılaşma Sınıflandırması ve Kural Motoru (`classify_colregs_encounter`):**
   - Bağıl kerteriz ve pruva açısına göre temas **`HEAD_ON`** (Pruva-Pruvaya -> Kural 14: İki tekne de *sancağa* döner), **`CROSSING`** (Aykırı Geçiş -> Kural 15: Sancağında gemi gören yol verir) veya **`OVERTAKING`** (Yetişme -> Kural 13) olarak sınıflandırılır.
   - Çarpışma kaçınma manevrası yapay zekâdan değil, deterministik **COLREGs Denetleyicisinden** (`COLREGsAvoidanceController`) gelir; sürü görev planlayıcısı yalnızca bu yasal kısıt zarfı içinde optimize edilir.

---

### Senaryo 7 (Seviye 2 → 3): Kapalı Ağ (Air-Gapped) Taktik Karar Destek ve Sıfır-Halüsinasyon RAG

**Soru:** *Tugay harekât merkezinde internet bağlantısı sıfır. Komutana görev emri (OPORD) taslağı ve Hareket Tarzı (COA) önerisi üretecek bir KDS kuracaksınız. Büyük dil modelinin sahte doktrin veya yanlış ROE kuralı uydurmasını (halüsinasyon) nasıl önlersiniz?*

**Model Cevap:**
1. **Tamamen Çevrimdışı Erişim (`pusula.tactical_dss.AirGappedDoctrineRAG`):**
   - Harici API ve vektör bulutu yoktur. Onaylı askeri doktrin ve harekât talimatnameleri yerel **BM25** dizini (veya kapalı ağ yerel gömme modeli) ile taranır; her sonuç doğrudan doktrin ID'si ve paragraf atfıyla (`DoctrineCitation`) döner.
2. **Deterministik Harp Oyunu ve ROE Kapısı (`pusula.opord`):**
   - Aday Hareket Tarzları (**COA**), `TacticalWargameEngine` ile yakıt, tehdit maruziyeti ve başarı olasılığı üzerinden nicel olarak puanlanır.
   - Üretilen her `TacticalOPORD`, `ROEGate` üzerinden sivil bölge ve yetki kontrolünden geçer; doktrinde dayanağı olmayan hiçbir aksiyon önerisi onaylı taslağa giremez.

---

### Senaryo 8 (Seviye 4): DO-178C Simplex Güvenlik Mimarisi ve `#![forbid(unsafe_code)]` Rust Kapısı

**Soru:** *Derin pekiştirmeli öğrenme (DRL) tabanlı bir uçuş/angajman modülünü DO-178C sertifikasyonuna tabi bir hava aracına nasıl entegre edersiniz?*

**Model Cevap:**
1. **DO-178C Gerçeği ve Bölümleme (ARINC 653):**
   - Milyonlarca parametreli sinir ağları için **MC/DC yapısal kod kapsamı** üretilemez; bu nedenle sinir ağı doğrudan **DAL-A/B** sertifikalandırılamaz.
2. **Simplex Güvenlik Mimarisi:**
   - **Yüksek Performanslı (Karmaşık) Alt Sistem (DAL-C/D):** YZ / DRL planlayıcı izole zaman/bellek bölmesinde çalışır ve aday eylem üretir.
   - **Güvenlik-Kritik Monitör & Yedek Kontrolcü (DAL-A/B):** `pusula.roe_verifier` ve `rust/src/lib.rs` (`#![forbid(unsafe_code)]`) referansında olduğu gibi paniksiz, sıfır dinamik tahsisli, $O(1)$ zamanlı deterministik kapı; kinematik zarfı, geofence'i, tali hasarı, **Mahalanobis OOD** skorunu (`pusula.adversarial_defense`) ve **HITL** bayrağını doğrular. İhlal durumunda kontrol anında doğrulanmış klasik yedek kontrolcüye (*baseline controller*) devredilir.

---

### Senaryo 9 (Seviye 3): DEM Radar Görüş Hattı Maskelemesi ile 3B Rota Planlama

**Soru:** *İHA'nız düşman SAM radarlarının kapsama alanı içinden geçerek hedef bölgeye sızmak zorunda. Sabit 2B en kısa yol yerine radarlara yakalanmayan 3B rotayı gerçek zamanlıya yakın hızda nasıl üretirsiniz?*

**Model Cevap:**
1. **DEM Üzerinde Bresenham Işın Tıkanması (`pusula.path_planning`, `pusula.terrain_nav`):**
   - Radar konumu ile her aday 3B ızgara noktası arasındaki doğru boyunca **Bresenham ışın taraması** yapılır. Ara hücrelerden herhangi birinde $z_{\text{DEM}} \ge z_{\text{ray}} + \Delta z_{\text{margin}}$ sağlanıyorsa nokta **radar gölgesinde (occluded)** kabul edilir ve radar riski sıfırlanır.
2. **3B A* Çok Amaçlı Maliyet Fonksiyonu:**
   - Adım maliyeti $C_{\text{step}}$: $w_{\text{dist}} d_{3\text{D}} + w_{\text{climb}} \max(0, \Delta z) + w_{\text{agl}} \Phi_{\text{AGL}} + w_{\text{threat}} \sum \mathbf{1}_{\neg\text{Occluded}} \Psi_r$ formülüyle hesaplanır.
   - Minimum yerden yükseklik ($\text{AGL} < h_{\min}$) ihlal edilen düğümler **CFIT koruması** amacıyla sert olarak elenir. Böylece İHA doğal vadileri ve sırt arkalarını takip ederek radar ufkunun altında kalır.

---

### Senaryo 10 (Seviye 2 → 3): Uçta Kestirimci Bakım (PHM/RUL) ve `RTB_IMMEDIATE` Karar Kapısı

**Soru:** *Otonom sürü görevindeki bir İHA'nın 3 numaralı motorunda rulman aşınması ve bataryasında iç direnç artışı başlıyor. Araç havada düşmeden önce bu durumu nasıl tespit eder ve sürü görevini nasıl aksatmazsınız?*

**Model Cevap:**
1. **Bileşik Sağlık İndeksi (`pusula.predictive_maintenance`):**
   - Motor sargı sıcaklığı, faz akımı/titreşim RMS, batarya voltaj çökmesi ve IMU gürültüsü $[0, 1]$ aralığında normalize marjlara dönüştürülür. En kötü bileşeni maskelememek için $\min_m s_m(t)$ ağırlıklı ($\gamma$) **Health Index** $H(t)$ hesaplanır.
2. **Konservatif RUL Ekstrapolasyonu:**
   - Kayan penceredeki $H(t)$ verisinden hem **doğrusal** ($\hat{\beta}$) hem de termal kaçış/yorulma için **üstel** ($\hat{\lambda}$) bozulma eğrileri uydurulur; emniyet gereği $\text{RUL}_{\text{safe}} = \min(\text{RUL}_{\text{lin}}, \text{RUL}_{\text{exp}})$ seçilir.
3. **`RTB_IMMEDIATE` ve Sürü Devri (`pusula.swarm_autonomy`):**
   - $H(t) \le 0.30$ veya $\text{RUL}_{\text{safe}} \le t_{\text{return\_min}}$ olduğunda **`RTB_IMMEDIATE`** tetiklenir. İHA en kısa güvenli rotadan üsse dönerken üzerindeki keşif/röle görevlerini `DecentralizedConsensusAllocator` ile komşu sağlıklı unsurlara devreder.

---

### Senaryo 11 (Seviye 3): Taktik Siber-EH & Sıfır-Güven MAVLink/DDS Saldırı Tespit Sistemi

**Soru:** *Düşman, veri bağınızın frekansını çözüp sahte MAVLink/DDS paketleri (GPS sıçraması, eski komut tekrarı, flood DoS) enjekte etmeye başlıyor. Otopilotun bu paketlerle ele geçirilmesini nasıl önlersiniz?*

**Model Cevap:**
- `pusula.cyber_ew_ids` mimarisinde RF alıcı ile otopilot arasına **4 kapılı Sıfır-Güven IDS** konur:
  1. **`CRC-16/CCITT-FALSE` Bütünlük Kapısı (`pusula.telemetry`):** 1 bitlik manipülasyonu bile anında düşürür.
  2. **Kayan Pencereli DoS Sınırlayıcı:** $W_{\text{sec}}$ penceresinde paket hızı $R_{\max}$'ı aştığında akışı kısarak RTOS CPU açlığını önler.
  3. **Monotonik Sıra (`seq`) & Zaman Penceresi:** Tekrarlanan (*replay*) eski paketleri reddeder.
  4. **Haversine Kinematik Kapısı:** İki koordinat arasındaki 3B büyük-daire hızı platformun fiziksel $v_{\max}$ sınırını aşarsa `GPS_SPOOFING` alarmı üretip GNSS'i izole eder.

---

### Senaryo 12 (Seviye 4): Çoklu-Alan MUM-T’de SAR + Akustik İstihbarat ve STANAG 4609 KLV

**Soru:** *Yoğun bulut altı kıyı bölgesinde EO/IR kameralar körleşmiş durumda. İHA (SAR), İKA (pasif akustik) ve İDA'yı (deniz devriye) tek bir ortak harekât resminde (COP) nasıl çalıştırırsınız?*

**Model Cevap:**
1. **Bulut Altı SAR ve RF-Sessiz Akustik Tespit (`pusula.sar_and_acoustic`):**
   - İHA'daki SAR görüntüsünde çarpımsal benek gürültüsü kenar koruyan **Lee Süzgeci** ile temizlenir ve uyarlamalı **2B CA-CFAR** ile metalik hedefler çıkarılır.
   - Kara konuşlu İKA'daki mikrofon dizisi, RF-sessiz (EMCON) mikro-İHA'ları pervane kanat geçiş frekansı ($f_{\text{BPF}}$) harmonik taramasıyla tespit eder.
2. **NATO Birlikte Çalışabilirliği (`pusula.mumt_stanag`):**
   - Tüm video ve sensör izleri **STANAG 4609 / MISB ST 0601 KLV** (`Tag 2` UTC zaman damgası, `Tag 13–15` platform konumu, `Tag 23–25` çerçeve merkezi, `Tag 1` checksum) biçiminde kodlanır.
   - `MUMTCoordinator`, İKA'dan gelen akustik azimut bilgisini İDA/İHA sensörlerine *cross-domain cueing* olarak iletir; tüm harekât resmi internetsiz (**Zero-CDN Air-Gapped**) `pusula.dashboard_exporter` HTML5 panosunda görüntülenir.

---

## 3. Mülakatlarda Sık Yapılan 10 Kritik Mimari Hata

| # | Sık Yapılan Hata (Anti-Pattern) | Neden Sahada Felakete Yol Açar? | Doğru Savunma Mühendisliği Yaklaşımı |
| :-: | :--- | :--- | :--- |
| **1** | Gerçek zamanlı döngüde dinamik bellek tahsisi (`malloc`, `new`, büyüyen `vector`) | Heap parçalanması ve öngörülemez bellek ayırma süresi WCET'i patlatır; uçuş kontrol döngüsü kilitlenir. | Sabit boyutlu `std::array`, statik havuzlar ve **Lock-Free SPSC Ring Buffer** kullan (`cpp/include/pusula_rt.hpp`). |
| **2** | Ortalama (`p50`) çıkarım süresini performans ölçütü sanmak | 99 kare 10 ms'de bitip 100. kare GC/throttling yüzünden 120 ms sürerse güdüm döngüsü kararsızlaşır. | Her zaman **WCET**, `p99`/`p99.9` ve jitter üst sınırını ölç (`simulate_rtos_jitter`). |
| **3** | Softmax olasılığını kalibre edilmiş güven (confidence) sanmak | Ağ, hiç görmediği bir adversarial yama veya OOD sensör bozulması için `%99` emin skor üretebilir. | Öznitelik uzayında **Mahalanobis OOD mesafesi** + giriş medyan/bilateral temizleme ekle (`adversarial_defense.py`). |
| **4** | GNSS ve MAVLink telemetrisine doğrulamasız güvenmek | Basit bir SDR spoofer veya replay paketi İHA'yı düşman bölgesine yönlendirebilir. | **CRC-16 + Monotonik `seq` + Haversine kinematik hız testi** ile Sıfır-Güven IDS kur (`cyber_ew_ids.py`). |
| **5** | Sadece temiz/güneşli veriyle eğitilmiş EO/IR modelini sahaya sürmek | Sis, kum fırtınası, termal clutter ve küçük piksel hedef boyutunda `FAR` fırlar, `Recall` çöker. | Çoklu hava koşulunda sentetik veri + CFAR + EO/IR füzyonu (`dataset_pipeline.py`, `eo_ir_targeting.py`). |
| **6** | Çoklu sensör füzyonunda zaman damgası ve koordinat dönüşümünü atlamak | 50 ms senkronizasyon farkı yüksek hızlı bir hedefte metrelerce konumlama hatası üretir. | Ortak UTC/PTP zaman eşlemesi (**KLV Tag 2**) ve açık ENU/NED dönüşümleri kullan. |
| **7** | Sim-to-Real boşluğunu HIL ve termal test olmadan geçmek | Masaüstünde çalışan model, MIL-STD-810H ısı/titreşim altında hızla çöker. | FP32→INT8 SQNR doğrulaması + gerçek Jetson/FPGA üzerinde **HIL + termal soak** testi yap. |
| **8** | Otonom sisteme HITL ve deterministik ROE kilidi olmadan yetki vermek | Yanlış tespit durumunda sivil kayıp, dost ateşi ve uluslararası hukuk ihlali doğar. | **Neuro-Symbolic ROE + Rust Gate + Zorunlu HITL** kapısını fiziksel mimariye göm (`roe_verifier.py`). |
| **9** | DIL taktik ağda ham video veya FP32 ağırlık paylaşmak | Bant genişliği taşar, yüksek RF yayını düşman ESM/DF sistemlerine konum ele verir (OPSEC ihlali). | Uçta işleme, KLV özetleri, **INT8 uplink sıkıştırması (-%75 BW)** ve Byzantine agregasyon kullan (`federated_edge.py`). |
| **10** | Komuta-kontrol arayüzünde CDN veya dış bulut bağımlılığı bırakmak | Kapalı ağda (air-gapped) sistem açılmaz; yarı bağlantılı testte dış DNS sızıntısı oluşturur. | Tek dosyalık, katı CSP kurallı **Sıfır-CDN HTML5** çıktı üret (`dashboard_exporter.py`). |

---

## 4. 90 Günlük SAYZEK-ATP Mühendislik Ustalık Sprint Yol Haritası

Bu 12 haftalık program, **SAYZEK-ATP-PUSULA** deposundaki tüm dokümanları, modülleri ve `01`–`17` arası uçtan uca senaryoları kullanarak bir mühendisi **Seviye 1'den Seviye 4 Savunma Sistem Mimarı** düzeyine taşımak için tasarlanmıştır.

```mermaid
flowchart LR
    P1["Hafta 1–3 (Gün 1–21)\nFAZ 1: Seviye 1\nSentetik Veri, EO/IR, KDS"] --> P2["Hafta 4–6 (Gün 22–42)\nFAZ 2: Seviye 2\nSWaP-C, C++17 RTOS, PHM"]
    P2 --> P3["Hafta 7–9 (Gün 43–63)\nFAZ 3: Seviye 3\nBilişsel EH, Siber-IDS, ROS 2, 3B A*"]
    P3 --> P4["Hafta 10–12 (Gün 64–90)\nFAZ 4: Seviye 4\nMUM-T, C-UAS, Rust ROE, Federe AI"]
```

### Faz 1 (Hafta 1–3 | Gün 1–21): Seviye 1 — Sentetik Veri, EO/IR Hedefleme & Kapalı Ağ KDS

| Hafta | Odak Konusu | İncelenecek Dokümanlar & Modüller | Çalıştırılacak Senaryolar & Çıktılar |
| :-: | :--- | :--- | :--- |
| **Hafta 1** | Savunma YZ Doktrini, EO/IR Füzyon & Küçük Hedef Takibi | [04-eo-ir-targeting.md](04-eo-ir-targeting.md), `eo_ir_targeting.py` | Küçük nesne CFAR + Kalman + PID Gimbal analizi; `pytest tests/test_eoir_and_tactical.py` |
| **Hafta 2** | Çoklu-Hava Sentetik Veri Seti & Vizyon Metrikleri | [07-telemetry-marl-datasets.md](07-telemetry-marl-datasets.md), `dataset_pipeline.py`, `vision_metrics.py` | `python examples/06_synthetic_dataset_eval.py` — `clear`, `foggy_night`, `sandstorm` IoU & AP@0.5 raporu |
| **Hafta 3** | Kapalı Ağ (Air-Gapped) RAG, Harp Oyunları & OPORD | [05-synthetic-data-tactical-llm.md](05-synthetic-data-tactical-llm.md), `tactical_dss.py`, `opord.py` | `python examples/03_eoir_tactical_opord.py` — Sıfır halüsinasyonlu doktrin atıflı OPORD üretimi |

### Faz 2 (Hafta 4–6 | Gün 22–42): Seviye 2 — SWaP-C, C++17 Zero-Alloc RTOS & Uçta PHM

| Hafta | Odak Konusu | İncelenecek Dokümanlar & Modüller | Çalıştırılacak Senaryolar & Çıktılar |
| :-: | :--- | :--- | :--- |
| **Hafta 4** | INT8/FP16 Niceleme, Budama & Pareto Cephesi | [01-edge-ai-swap-c.md](01-edge-ai-swap-c.md), [11-hardware-swap-c-field-guide.md](11-hardware-swap-c-field-guide.md), `edge_ai.py`, `benchmarks.py` | `python examples/01_edge_swap_c_benchmark.py` — Jetson/Hailo/FPGA WCET & enerji/çıkarım Pareto raporu |
| **Hafta 5** | Taktik Telemetri (CRC-16), Hat Bütçesi & C++17 RTOS | [06-ros2-mavlink-deployment.md](06-ros2-mavlink-deployment.md), `telemetry.py`, `cpp/include/pusula_rt.hpp`, `cpp/edge_rt_demo.cpp` | `python examples/04_telemetry_link_budget.py` + `cmake -B build && cmake --build build && ctest` |
| **Hafta 6** | Uçta Kestirimci Bakım (PHM), Health Index & RUL | [15-cyber-ew-path-planning-phm-federated.md](15-cyber-ew-path-planning-phm-federated.md) (§3), `predictive_maintenance.py` | `python examples/16_predictive_maintenance_phm.py` — Doğrusal/üstel RUL eğrileri ve `RTB_IMMEDIATE` eşiği doğrulaması |

### Faz 3 (Hafta 7–9 | Gün 43–63): Seviye 3 — Bilişsel EH, Siber-EH IDS, GPS-Denied & 3B Rota Planlama

| Hafta | Odak Konusu | İncelenecek Dokümanlar & Modüller | Çalıştırılacak Senaryolar & Çıktılar |
| :-: | :--- | :--- | :--- |
| **Hafta 7** | Bilişsel EH, STFT Şelale, UCB1 & MARL Sürü | [02-cognitive-ew.md](02-cognitive-ew.md), [03-swarm-autonomy.md](03-swarm-autonomy.md), `cognitive_ew.py`, `ew_waterfall.py`, `marl_swarm.py`, `mission_sim.py` | `python examples/02_ew_swarm_mission.py` ve `python examples/05_marl_and_ew_waterfall.py` |
| **Hafta 8** | GPS-Denied V-SLAM/TRN, Event-Vision & ROS 2 Düğümü | [08-vision-2035.md](08-vision-2035.md), `swarm_autonomy.py`, `terrain_nav.py`, `event_vision.py`, `ros2/pusula_autonomy_node.py` | `python examples/07_vision_2035_event_and_trn.py` — EKF + TRN ile sürüklenme azaltımı deneyi |
| **Hafta 9** | Sıfır-Güven MAVLink/DDS IDS & 3B DEM Radar Maskeli Rota | [15-cyber-ew-path-planning-phm-federated.md](15-cyber-ew-path-planning-phm-federated.md) (§1–2), `cyber_ew_ids.py`, `path_planning.py` | `python examples/14_cyber_ew_ids.py` ve `python examples/15_threat_aware_path_planning.py` |

### Faz 4 (Hafta 10–12 | Gün 64–90): Seviye 4 — Çoklu-Alan MUM-T, C-UAS, OOD/Rust ROE & Federe Öğrenme

| Hafta | Odak Konusu | İncelenecek Dokümanlar & Modüller | Çalıştırılacak Senaryolar & Çıktılar |
| :-: | :--- | :--- | :--- |
| **Hafta 10** | ISAC, Neuro-Symbolic ROE, OOD Kalkanı & Rust DAL-A/B | [10-standards-safety-vv.md](10-standards-safety-vv.md), [14-rust-sar-mumt-dashboard.md](14-rust-sar-mumt-dashboard.md) (§1), `isac_sim.py`, `roe_verifier.py`, `adversarial_defense.py`, `rust/src/lib.rs` | `python examples/08_isac_and_roe_assurance.py`, `python examples/11_adversarial_ood_defense.py`, `cd rust && cargo test` |
| **Hafta 11** | Katmanlı C-UAS, Denizde İDA COLREGs & SAR/Akustik | [13-counter-uas-and-maritime-ida.md](13-counter-uas-and-maritime-ida.md), `counter_uas.py`, `maritime_ida.py`, `sar_and_acoustic.py` | `python examples/09_counter_uas_defense.py`, `examples/10_maritime_ida_colregs.py`, `examples/12_sar_and_acoustic_intel.py` |
| **Hafta 12** | STANAG 4609 MUM-T, Byzantine Federe AI & Olgunluk Değerlendirmesi | [09-sayzek-atp-thesis-catalog.md](09-sayzek-atp-thesis-catalog.md), `mumt_stanag.py`, `federated_edge.py`, `dashboard_exporter.py`, `maturity_assessment.py` | `python examples/13_mumt_and_stanag_klv.py`, `examples/17_federated_edge_byzantine.py`, tam `pytest` & çevrimdışı HTML5 pano |

---

### 90. Gün Mezuniyet ve Mülakat Hazırlık Kontrol Listesi

- [ ] Tüm birim testlerini (`pytest`), C++17 testlerini (`ctest`) ve Rust çekirdek testlerini (`cargo test`) hatasız çalıştırabiliyorum.
- [ ] `examples/01` – `examples/17` arasındaki her senaryonun matematiksel modelini ve **neden o mimari kararın verildiğini** beyaz tahtada 5 dakikada çizebiliyorum.
- [ ] `pusula.maturity_assessment` ile kendi mühendislik yetkinlik profilimi ölçüp zayıf kalan ekseni (ör. RTOS WCET veya DO-178C ROE) kapattım.
- [ ] SAYZEK-ATP tez/proje önerim için [09-sayzek-atp-thesis-catalog.md](09-sayzek-atp-thesis-catalog.md) içinden bir problem seçip kendi benchmark ve kapalı ağ HTML5 pano çıktımı (`pusula.dashboard_exporter`) ürettim.

> [!TIP]
> **Mülakat Altın Kuralı:** Jüriye *"X kütüphanesini çağırdım"* değil; *"15W güç bütçesi ve GPS-denied koşul altında, INT8 niceleme + Lock-Free C++17 halka tampon + Haversine spoof kapısı + Mahalanobis OOD + HITL ROE zincirini kurarak sistemin WCET ve güvenlik garantisini sağladım"* diyebildiğiniz gün, savunma sanayiinde Seviye 3–4 mühendis olarak fark yaratırsınız.
