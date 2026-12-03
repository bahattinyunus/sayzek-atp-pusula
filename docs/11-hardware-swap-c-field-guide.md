# 11. Gömülü Savunma Donanımı ve SWaP-C Saha Rehberi

Savunma yapay zekâ sistemlerinde algoritma seçimi donanımdan bağımsız yapılamaz. **SWaP-C (Size, Weight, Power and Cost — Boyut, Ağırlık, Güç ve Maliyet)** bütçesi; hangi sinir ağı mimarisinin çalışabileceğini, hangi RF bant genişliğinin gerçek zamanlı işlenebileceğini ve platformun havada, denizde veya karada ne kadar süre görev yapabileceğini doğrudan belirler.

Bu saha rehberi; uçta yapay zekâ işlem birimleri, yazılım tanımlı radyolar (SDR), uçuş kontrolcüleri, elektro-optik/termal kameralar, ataletsel sensörler (IMU) ve fiziksel platform entegrasyonu için mühendislik karşılaştırma tabloları ve tasarım kontrol listeleri sunar.

---

## 📑 İçindekiler

1. [Uçta Yapay Zekâ İşlem Birimleri (Edge AI Compute)](#1-uçta-yapay-zekâ-işlem-birimleri-edge-ai-compute)
2. [Yazılım Tanımlı Radyo (SDR) Platformları](#2-yazılım-tanımlı-radyo-sdr-platformları)
3. [Uçuş Kontrolcüleri, EO/IR Kameralar ve Ataletsel Sensörler (IMU)](#3-uçuş-kontrolcüleri-eoir-kameralar-ve-ataletsel-sensörler-imu)
4. [Platform Entegrasyonu: Termal, EMI, Titreşim ve Güç Hattı Tasarımı](#4-platform-entegrasyonu-termal-emi-titreşim-ve-güç-hattı-tasarımı)
5. [İHA / İDA / İKA Saha Entegrasyon Kontrol Listesi](#5-i̇ha--i̇da--i̇ka-saha-entegrasyon-kontrol-listesi)

---

## 1. Uçta Yapay Zekâ İşlem Birimleri (Edge AI Compute)

Aşağıdaki tablo, savunma ve otonomi projelerinde en yaygın kullanılan uç işlem platformlarını **SWaP-C**, determinizm ve çevresel dayanıklılık açısından karşılaştırır:

| Platform | Mimari | AI Performansı (INT8) | Güç Bütçesi (TDP) | Verimlilik (TOPS/W) | Bellek & Bant Genişliği | Sıcaklık Aralığı | Tipik Savunma Kullanımı |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **NVIDIA Jetson Orin Nano (8GB)** | 6-core ARM A78AE + 1024-core Ampere GPU | 40 TOPS *(Super modda 67 TOPS)* | 7 W – 15 W *(Super: 25 W)* | ~2.7 – 3.5 | 8 GB LPDDR5 (68–102 GB/s) | `-25 °C` .. `+80 °C` | Mikro/Mini İHA (2–5 kg), tek kamera EO/IR takip, V-SLAM |
| **NVIDIA Jetson Orin NX (16GB)** | 8-core ARM A78AE + 1024-core Ampere GPU + 2x NVDLA | 100 TOPS *(Super: 157 TOPS)* | 10 W – 25 W *(Super: 40 W)* | ~4.0 | 16 GB LPDDR5 (102 GB/s) | `-25 °C` .. `+85 °C` | Taktik İHA (5–25 kg), çift spektral EO+IR füzyon, çoklu hedef takibi, sürü düğümü |
| **NVIDIA Jetson AGX Orin (64GB / Industrial)** | 12-core ARM A78AE + 2048-core Ampere GPU + 2x NVDLA | 275 TOPS *(Industrial: 248 TOPS)* | 15 W – 60 W *(Ind: 75 W)* | ~4.6 | 64 GB LPDDR5 + ECC (204 GB/s) | **Industrial: `-40 °C` .. `+85 °C`** | MALE İHA, İKA, İDA, kapalı ağ (air-gapped) 7B–14B taktik LLM + çoklu sensör füzyonu |
| **Hailo-8 (M.2 / PCIe)** | Özel Veri Akışı NPU (*Structure-Driven Dataflow*) | 26 TOPS (yoğun/gerçek) | **2.5 W – 5 W** | **~5.2 – 10** | Host sistem belleği + çip içi SRAM | `-40 °C` .. `+85 °C` | Çok düşük güç kısıtlı İHA/akıllı kamera faydalı yükü, mevcut x86/ARM görev bilgisayarına AI hızlandırıcı |
| **AMD Xilinx Kria KV260** | Zynq UltraScale+ MPSoC (Quad A53 + Dual R5F + FPGA) | ~1.4 – 4 TOPS *(DPU yapılandırmasına göre)* | 5 W – 15 W | ~0.3 – 0.5 | 4 GB DDR4 | `0 °C` .. `+70 °C` *(K26I SOM: `-40 °C`..`+85 °C`)* | Deterministik düşük gecikmeli (<2 ms) görüntü işleme, özel DSP/RF ön işleme, FPGA prototipleme |
| **AMD Versal AI Core / AI Edge (VE2302 / VC1902)** | Adaptif SoC: ARM A72 + R5F + FPGA + AI Engine (AIE-ML) | 20 – 479 TOPS *(modele göre)* | 9 W – 75 W | ~3.0 – 6.4 | DDR4/LPDDR4X + HBM/NoC | `-40 °C` .. `+100 °C` *(XQR uzay/askeri)* | AESA radar sinyal işleme, Bilişsel EH (mikrosaniye FFT+YZ), füze arayıcı başlık, DO-254 projeleri |
| **Raspberry Pi 5 (8GB)** | Quad-core ARM Cortex-A76 | CPU ~0.2 TOPS *(AI HAT+ ile 13–26 TOPS)* | 5 W – 12 W | Düşük (ek NPU hariç) | 8 GB LPDDR4X | `0 °C` .. `+50 °C` *(ticari)* | **Yalnızca laboratuvar / eğitim / Seviye 1–2 prototip**; sahada endüstriyel sıcaklık ve EMC/güvenilirlik eksik |
| **STM32H7 / STM32N6 (MCU)** | H7: Cortex-M7 (480 MHz) / **N6: Cortex-M55 + Neural-ART NPU** | H7: ~0.005 TOPS / **N6: 0.6 TOPS (600 GOPS)** | **0.2 W – 1.0 W** | ~0.6 – 3.0 | 1–4.2 MB dahili SRAM | `-40 °C` .. `+85 °C` / `+125 °C` | Güvenlik monitörü (Simplex DAL-B), mikro drone (100 g), akustik/titreşim anomali tespiti, ultra düşük güç uyanma |

> [!WARNING]
> **TOPS Yanılgısına Dikkat:** Üreticilerin ilan ettiği *Sparse INT8 TOPS* değerleri, gerçek sahada nadiren elde edilir. Savunma seçiminde belirleyici olan; **gerçek bellek bant genişliği (GB/s)**, **batch=1 gecikmesi (p99 ms)**, **ECC bellek desteği** ve **`+70 °C` ortam sıcaklığında termal kısıtlamasız (non-throttled) sürekli performans**tır.

### Platform Sınıfına Göre Hızlı Seçim Matrisi

- **Mikro İHA / Dolaşan Mühimmat (< 2 kg, < 10 W):** STM32N6 (ultra hafif) veya Hailo-8 + düşük güçlü ARM / Jetson Orin Nano (7–10 W modu).
- **Taktik İHA (5–25 kg, 15–30 W):** Jetson Orin NX 16GB veya AMD Kria K26I (endüstriyel SOM).
- **MALE İHA / İKA / İDA (> 50 kg, 40–100 W):** Jetson AGX Orin Industrial (`-40 °C`..`+85 °C`, ECC) + yedekli FPGA/Versal.
- **Bilişsel EH / AESA Radar / Füze Arayıcı:** AMD Versal AI Edge / AI Core (deterministik mikrosaniye gecikme + yüksek hızlı RF-ADC/JESD204B arayüzü).

---

## 2. Yazılım Tanımlı Radyo (SDR) Platformları

Bilişsel Elektronik Harp (**Cognitive EW**), spektrum algılama ve taktik veri bağı geliştirmede kullanılan SDR platformlarının teknik kıyaslaması:

| SDR Platformu | Frekans Aralığı | Anlık Bant Genişliği (BW) | ADC / DAC Çözünürlüğü | Dupleks & Kanal | Arayüz & FPGA | Saat / Senkronizasyon | Savunma / EH Uygunluğu |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RTL-SDR (v3/v4)** | 24 MHz – 1.76 GHz *(direct sampling ile 500 kHz)* | 2.4 MHz *(kararlı)* | 8-bit ADC (yalnızca RX) | Sadece Alıcı (1×RX) | USB 2.0 (FPGA yok) | 1 PPM TCXO | Yalnızca eğitim, pasif spektrum izleme, ADS-B/AIS laboratuvar testleri. Dinamik aralık (~45 dB) EH için yetersiz. |
| **HackRF One** | 1 MHz – 6 GHz | 20 MHz | 8-bit ADC / DAC | Yarı Dupleks (1×RX veya 1×TX) | USB 2.0 + CPLD | Harici 10 MHz giriş/çıkış | Geniş bant RF prototipleme, tekrarlama/sinyal üretimi. 8-bit dinamik aralık güçlü karıştırıcı altında kolayca doyar (*clipping*). |
| **BladeRF 2.0 micro (xA4 / xA9)** | 47 MHz – 6 GHz | 56 MHz *(61.44 MSPS)* | **12-bit** ADC / DAC (AD9361) | Tam Dupleks **2×2 MIMO** | USB 3.0 + **Cyclone V FPGA** (49K / 301K LE) | 10 MHz VCTCXO + harici senkron | **Yüksek SWaP-C verimliliği.** İHA üzerinde kompakt spektrum algılama, xA9 modelinde FPGA içi STFT/CFAR hızlandırma. |
| **Ettus USRP B210** | 70 MHz – 6 GHz | 56 MHz *(tek kanal; 2×2'de 30.72 MSPS)* | **12-bit** ADC / DAC (AD9361) | Tam Dupleks **2×2 MIMO** | USB 3.0 + Spartan-6 FPGA | 10 MHz + 1 PPS + opsiyonel **GPSDO** | Akademik ve savunma Ar-Ge altın standardı. GNU Radio / UHD olgunluğu yüksek; 2 kanallı yön bulma (AoA/TDoA) testleri için ideal. |
| **Ettus USRP X310** | DC – 6 GHz *(UBX/TwinRX kartlarına göre)* | **160 MHz / kanal** | **14-bit** ADC / **16-bit** DAC | Tam Dupleks 2×2 MIMO *(faz uyumlu)* | **Dual 10 GbE / PCIe** + **Kintex-7 410T FPGA** | 10 MHz + 1 PPS + dahili GPSDO | Laboratuvar/araç üstü yüksek performanslı Bilişsel EH, DRFM prototipleme, RFNoC ile FPGA içi deterministik işleme. |

> [!TIP]
> **Saha RF Ön Uç (Front-End) Kuralı:** Çıplak bir SDR (ör. USRP B210 veya BladeRF) sahada doğrudan antene bağlanırsa güçlü dost/düşman vericiler ADC'yi doyurur veya LNA girişini yakar. Saha entegrasyonunda anten ile SDR arasına mutlaka **(1) RF Limiter (koruma diyodu)**, **(2) Band-Pass Filtre (BPF)** ve gerektiğinde **(3) Düşük Gürültülü Kuvvetlendirici (LNA)** eklenmelidir.

---

## 3. Uçuş Kontrolcüleri, EO/IR Kameralar ve Ataletsel Sensörler (IMU)

### 3.1 Uçuş Kontrolcüleri: Pixhawk 6X vs. Cube Orange+

| Özellik | Pixhawk 6X (Holybro / FMUv6X) | CubePilot Cube Orange+ |
| :--- | :--- | :--- |
| **Ana İşlemci (FMU)** | STM32H753 (Cortex-M7, 480 MHz, 2 MB Flash, 1 MB RAM) | STM32H757 (Cortex-M7 + M4, 480 MHz) |
| **IO Yardımcı İşlemci** | STM32F103 (bağımsız failsafe PWM yedekleme) | STM32F100 / dahili IO failsafe |
| **IMU Yedekliliği** | **Üçlü yedekli (Triple Redundant)**, ayrı güç hatlı, titreşim izoleli | **Üçlü yedekli**, ısı kontrollü (sabit sıcaklıkta bias kararlılığı), köpük izoleli |
| **Görev Bilgisayarı Arayüzü** | **100 Mbps Ethernet** + çift yüksek hızlı UART + Dual CAN | Dual CAN (DroneCAN) + yüksek hızlı UART (Ethernet taşıyıcı kartla) |
| **Modülerlik & Bakım** | Ayrılabilir FMU + Baseboard mimarisi; özel savunma taşıyıcı karta doğrudan takılabilir | Standart DF17 80-pin konnektör; geniş taşıyıcı kart ekosistemi (Kore, ADS-B carrier) |
| **Yazılım Ekosistemi** | PX4 (birincil referans) ve ArduPilot | ArduPilot (çok yaygın) ve PX4 |

### 3.2 Elektro-Optik, Termal ve Olay Tabanlı Kameralar

| Sensör Tipi | Spektral Bant | Çalışma Prensibi | Atmosfer / Gece Performansı | SWaP-C & Maliyet | Tipik Savunma Kullanımı |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EO (Visible RGB)** | 0.4 – 0.7 µm | CMOS / Global Shutter | Gündüz yüksek çözünürlük ve doku; gece/sis/dumanda kör | Çok düşük SWaP-C (`< 100 g`, `< 2 W`) | Gündüz teşhis (ID), plaka/işaret okuma, görsel odometri |
| **SWIR** *(Kısa Dalga IR)* | 0.9 – 1.7 µm | InGaAs sensör (yansıyan ışık) | **Sis, pus, ince duman ve cam arkasını görür**; `1.064 µm` ve `1.55 µm` lazer işaretleyici noktasını doğrudan tespit eder | Orta SWaP-C, yüksek maliyet | Deniz/sisli hava ISR, lazer nokta takibi (*Laser Spot Tracker*), kamuflaj ayrımı |
| **MWIR** *(Orta Dalga IR)* | 3 – 5 µm | **Soğutmalı** (Stirling kriyojenik soğutucu, ~77 K) InSb / MCT | Çok yüksek hassasiyet (`NETD < 20 mK`), uzun menzilli (10–25+ km) sıcak hedef tespiti (jet egzozu, araç motoru), yüksek nemde LWIR'dan üstün | **Yüksek SWaP-C** (1–5 kg, 15–40 W, soğutucu ömrü ~10.000 saat, yüksek maliyet) | MALE İHA gimbal (CATS/MX-15 sınıfı), deniz karakol, uzun menzil hedefleme |
| **LWIR** *(Uzun Dalga IR)* | 8 – 14 µm | **Soğutmasız** VOx / a-Si mikrobolometre | Tam karanlıkta, duman ve tozda ortam sıcaklığındaki insan/araç tespiti (`NETD 30–50 mK`); soğutucu yok, anında açılır | **Düşük SWaP-C** (`30–150 g`, `1–3 W`, orta maliyet) | Taktik/mini İHA gece görüşü, İKA/İDA yakın çevre farkındalığı, EO+LWIR füzyon |
| **Event-Based (DVS)** | 0.4 – 1.0 µm | Nöromorfik: Yalnızca parlaklık değişen pikseller asenkron olay üretir | **Mikrosaniye (µs) gecikme**, hareket bulanıklığı (*motion blur*) yok, **> 120 dB HDR** (güneş/patlama parlamasında kör olmaz) | Çok düşük güç (`< 1 W`), veri seyrek | Yüksek hızlı anti-İHA (FPV drone) tespiti, hızlı manevra V-SLAM, karanlık/parlak geçişler |

### 3.3 Ataletsel Ölçüm Birimleri (IMU): MEMS vs. FOG

GPS karıştırması (**GPS-Denied**) altında otonom seyrüseferin kalitesi doğrudan IMU'nun **jiroskop bias kararsızlığına** bağlıdır:

| Sınıf / Teknoloji | Jiroskop Bias Kararsızlığı | Açı Rastgele Yürüyüşü (ARW) | GPS-Denied 10 dk Serbest Sürüklenme *(V-SLAM hariç)* | SWaP-C (Ağırlık / Güç / Maliyet) | Kullanım Alanı |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Tüketici MEMS** (ör. ICM-42688-P) | `5 – 20 °/saat` | `0.2 – 0.5 °/√saat` | Kilometreler (yalnızca V-SLAM/optik akış ile desteklenirse kullanılabilir) | `< 1 g`, `< 0.05 W`, `\$10` | Mini İHA, Pixhawk içi yedekli stabilizasyon |
| **Taktik MEMS** (ör. ADIS16505, STIM300) | `0.3 – 3 °/saat` | `0.05 – 0.15 °/√saat` | Yüzlerce metre (V-SLAM / Doppler / TRN füzyonu ile metre altı) | `50 – 150 g`, `1 – 2 W`, `\$1K – \$10K` | Taktik İHA, İKA, İDA, güdüm kitleri |
| **FOG (Fiber Optik Jiroskop)** | `0.005 – 0.1 °/saat` | `0.002 – 0.02 °/√saat` | Onlarca metre (yüksek hassasiyetli INS) | `0.5 – 2.5 kg`, `5 – 15 W`, `\$15K – \$80K` | MALE İHA, seyir füzesi, denizaltı/İDA, topçu konumlandırma |
| **RLG (Ring Laser Gyro)** | `< 0.001 °/saat` | `< 0.001 °/√saat` | `< 1 deniz mili / saat` (stratejik INS) | `> 5 kg`, `> 20 W`, `>\$100K` | Muharip uçak, gemi ana seyrüsefer sistemi |

---

## 4. Platform Entegrasyonu: Termal, EMI, Titreşim ve Güç Hattı Tasarımı

Donanım seçimi tek başına yeterli değildir; sahadaki arızaların %70'inden fazlası **güç gürültüsü, aşırı ısınma, titreşim veya kendi kendine RF karıştırmadan** kaynaklanır.

```mermaid
flowchart LR
    subgraph PWR["Güç Katmanı (MIL-STD-704F / 1275E)"]
        BAT["Batarya / 28V Bara"] --> PROT["TVS + Ters Polarite +\nEMI Pi-Filtre"]
        PROT --> DCDC1["İzole DC-DC (12V/19V)\nGörev Bilgisayarı + Hold-Up"]
        PROT --> DCDC2["Ayrı Regülatör (5V)\nUçuş Kontrol + Sensörler"]
        BAT --> ESC["Motor / ESC Güç Yolu\n(Ayrı Yıldız Toprak)"]
    end

    subgraph SHIELD["Faraday Şasisi & İletim Soğutma (IP67)"]
        AI["Edge AI Compute\n(Jetson / Versal)"]
        SDR["SDR + RF Ön Uç\n(BPF + Limiter)"]
        TH["Termal Ped / Isı Borusu\n→ Alüminyum Gövde"]
        AI --- TH
    end

    subgraph ISO["Mekanik İzolasyon"]
        IMU["Uçuş Kontrol + IMU\n(Titreşim İzoleli)"]
        GIM["EO/IR Gimbal\n(Tel Halat / Elastomer)"]
    end

    DCDC1 --> AI
    DCDC1 --> SDR
    DCDC2 --> IMU
    AI <-->|"Ekranlı Ethernet / CAN"| IMU
    AI <-->|"Coax / MIPI / GigE"| GIM
```

### 4.1 Termal Yönetim
- **Fansız İletim Soğutma (*Conduction Cooling*):** Kum, toz ve tuz sisi (MIL-STD-810H) koşullarında fanlar ilk arızalanan parçadır. Görev bilgisayarı (ör. Jetson Orin NX/AGX) yüksek iletkenlikli termal pedler (`> 6 W/m·K`) veya bakır ısı boruları (*heat pipes*) ile doğrudan dış alüminyum/magnezyum şasiye bağlanmalıdır.
- **Sıcaklık Düşümü (*Thermal Derating*):** `+70 °C` ortam sıcaklığında güneş yükü (*solar loading*) de hesaba katılarak işlemci bağlantı sıcaklığı ($T_j$) üretici sınırının en az `15 °C` altında tutulmalıdır.
- **Soğuk Başlatma (*Cold Soak*):** `-40 °C` ortamda termostatik PCB ısıtıcıları veya kontrollü ön ısıtma dizisi uygulanmalıdır.

### 4.2 EMI/EMC Ekranlama
- **GNSS / GPS Kendini Kör Etme (*Self-Jamming*) Koruması:** USB 3.0 kabloları ve PCIe hatları `1.575 GHz` GPS L1 bandında geniş bant gürültü yayar. **Kural:** Mümkünse USB 3.0 yerine ekranlı **GigE Vision / Ethernet** veya **MIPI CSI-2** kullanın; zorunluysa bakır/alüminyum folyo + 360° topraklı ekranlama ve GPS antenine minimum `15–20 cm` fiziksel mesafe + toprak düzlemi (*ground plane*) koyun.
- **Konnektörler:** Sahada standart Molex/JST yerine dairesel kilitli, 360° ekran sonlandırmalı **MIL-DTL-38999** veya hafif İHA'larda **Omnetics / Harwin Gecko-MT / Hirose** konnektörler tercih edilmelidir.
- **RF İzolasyonu:** SDR alıcı/verici kartı ile yüksek hızlı dijital görev bilgisayarı arasında metal bölme duvarı (*RF partition wall*) bulunmalıdır.

### 4.3 Titreşim ve Şok İzolasyonu
- **Doğal Frekans Ayrıştırması:** İzolatörün doğal frekansı ($f_n$), platformun baskın rotor/motor titreşim frekansının ($f_d$) en az $\sqrt{2}$ katından daha düşük olmalıdır ($f_n \le f_d / 3$ idealdir). Örneğin 180 Hz motor titreşiminde izolatör $f_n \approx 15\text{–}30\text{ Hz}$ seçilir.
- **Tel Halat İzolatörler (*Wire Rope Isolators*):** Elastomerler `-40 °C`'de sertleşip `+70 °C`'de yumuşarken, paslanmaz çelik tel halat izolatörler tüm sıcaklık aralığında ve 40g şokta tutarlı sönümleme sağlar.
- **Kamera ve IMU:** EO/IR kameralarda **Global Shutter** tercih edilmeli; *Rolling Shutter* zorunluysa jello etkisini önlemek için çift kademeli titreşim sönümleme uygulanmalıdır.

### 4.4 Güç Hattı (Power-Rail) Tasarımı
- **Geçici Gerilim Koruması:** Hava araçlarında **MIL-STD-704F** (28V DC, 50V geçici sıçrama), kara araçlarında **MIL-STD-1275E** (28V DC, 100V *load dump* ve marş anında 16V'a düşüş) gereksinimleri için girişte yüksek enerjili **TVS diyotları**, **aktif gerilim sınırlayıcı (surge stopper)** ve **ters polarite MOSFET koruması** bulunmalıdır.
- **Brownout ve Hold-Up Kapasitörleri:** Yüksek akım çeken motor/eyleyici veya RF verici devreye girdiğinde görev bilgisayarının resetlenmemesi için `20–50 ms` destek sağlayacak *hold-up* kapasitör bankası ve izole DC-DC regülatör kullanılmalıdır.
- **Yıldız Topraklama (*Star Grounding*):** Yüksek akımlı motor/ESC dönüş akımları, hassas sensör (IMU, SDR, analog EO/IR) toprak hattı üzerinden kesinlikle geçmemelidir.

---

## 5. İHA / İDA / İKA Saha Entegrasyon Kontrol Listesi

Saha testine veya kalifikasyona çıkmadan önce doğrulanması gereken temel maddeler:

- [ ] **Termal Stres Testi:** `+60 °C` kabinde (veya tam yük altında) 60 dakika boyunca **thermal throttling olmadan** hedef FPS ve WCET (`p99`) korundu.
- [ ] **GNSS SNR Karşılaştırması:** Görev bilgisayarı, kameralar ve SDR **kapalıyken** ve **tam yükte açıkken** GPS uydu sayısı ve `C/N0` (dB-Hz) değerleri ölçüldü; düşüş `< 2 dB` sınırında.
- [ ] **Güç Kesintisi & Brownout:** Ani güç kesintisinde dosya sistemi bozulmuyor (`read-only rootfs` / `overlayfs` aktif), donanım watchdog kilitlenme durumunda `< 2 s` içinde sistemi kurtarıyor.
- [ ] **Mekanik Kilitleme:** Tüm M.2, PCIe, konnektör ve montaj vidalarında titreşime dayanıklı kilitleme (*Loctite 243* veya mekanik kilit) uygulandı; ağırlık merkezi (CG) doğrulandı.
- [ ] **Platforma Özel Koruma:**
  - **İHA:** Maksimum kalkış ağırlığı (MTOW) ve uçuş süresi marjı doğrulandı; fail-safe RTH/Loiter test edildi.
  - **İDA:** Tüm gövde geçişleri IP67/68 sızdırmazlık ve tuz sisi korumalı; PCB'ler *conformal coating* kaplı.
  - **İKA:** MIL-STD-1275E marş voltaj çökmesi (cranking) altında görev bilgisayarı kesintisiz çalışıyor; fiziksel acil durdurma (*E-Stop*) donanımsal olarak eyleyici gücünü kesiyor.

---

### İlgili Dokümanlar

- [1. Uçta Bilişim (Edge-AI) ve SWaP-C](01-edge-ai-swap-c.md)
- [2. Bilişsel Elektronik Harp](02-cognitive-ew.md)
- [10. Savunma Standartları, Güvenlik ve Yapay Zekâ Doğrulama (V&V)](10-standards-safety-vv.md)
- [12. Savunma Yapay Zekâsı Teknik Sözlüğü ve Kaynak Kütüphanesi](12-glossary-and-reading-list.md)
