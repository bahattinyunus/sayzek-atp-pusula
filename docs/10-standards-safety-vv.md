# 10. Savunma Standartları, Güvenlik ve Yapay Zekâ Doğrulama (V&V)

Savunma ve havacılık sistemlerinde bir yapay zekâ modelinin laboratuvarda yüksek doğruluk (`mAP`, `F1`) üretmesi, platforma entegre edilip göreve çıkabilmesi için yeterli değildir. Bir algoritmanın İHA, İDA, İKA veya komuta-kontrol (C2) sisteminde çalışabilmesi; **sertifikasyon standartlarına (DO-178C, DO-254, MISRA C++:2023)**, **çevresel ve elektromanyetik dayanıklılığa (MIL-STD-810H, MIL-STD-461G)**, **NATO birlikte çalışabilirlik arayüzlerine (STANAG 4586, STANAG 4609)** ve **deterministik yapay zekâ doğrulama (AI Assurance & V&V)** kapılarına uymasına bağlıdır.

Bu rehber, **SAYZEK-ATP-PUSULA** kapsamında geliştirilen uçta yapay zekâ ve otonomi bileşenlerinin sahaya hazır hâle getirilmesi için pratik mühendislik referansı sunar.

---

## 📑 İçindekiler

1. [Havacılık ve Gömülü Yazılım/Donanım Standartları (DO-178C, DO-254, MISRA C++:2023)](#1-havacılık-ve-gömülü-yazılımdonanım-standartları)
2. [Çevresel Dayanıklılık ve EMI/EMC (MIL-STD-810H & MIL-STD-461G)](#2-çevresel-dayanıklılık-ve-emiemc-mil-std-810h--mil-std-461g)
3. [NATO Birlikte Çalışabilirlik Standartları (STANAG 4586 & STANAG 4609)](#3-nato-birlikte-çalışabilirlik-standartları-stanag-4586--stanag-4609)
4. [NATO Sorumlu Yapay Zekâ İlkeleri ve İnsan Denetim Matrisi (HITL / HOTL / HOOTL)](#4-nato-sorumlu-yapay-zekâ-ilkeleri-ve-insan-denetim-matrisi)
5. [Yapay Zekâ Güvencesi ve Doğrulama (AI Assurance & V&V)](#5-yapay-zekâ-güvencesi-ve-doğrulama-ai-assurance--vv)
6. [Neuro-Symbolic ROE Doğrulama ve Güvenlik Monitörü Mimarisi](#6-neuro-symbolic-roe-doğrulama-ve-güvenlik-monitörü-mimarisi)

---

## 1. Havacılık ve Gömülü Yazılım/Donanım Standartları

### 1.1 DO-178C (ED-12C): Havacılık Yazılımı Tasarım Güvencesi

**RTCA DO-178C / EUROCAE ED-12C**, hava araçlarında çalışan yazılımların geliştirme, doğrulama, yapılandırma yönetimi ve kalite güvencesi süreçlerini tanımlar. Yazılımın kritikliği, sistem güvenlik değerlendirmesi (**ARP4754A / ARP4761**) sonucunda atanan **DAL (Design Assurance Level)** seviyesi ile belirlenir.

| DAL Seviyesi | Hata Koşulu (Failure Condition) | Örnek Platform Bileşeni | Yapısal Kod Kapsamı (Structural Coverage) | Bağımsız Doğrulama | Toplam Hedef (Objective) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DAL-A** | **Catastrophic** (Felaket — platform ve can kaybı) | Birincil uçuş kontrol yasası (FCC), çarpışma önleme son katmanı | **MC/DC** (*Modified Condition/Decision Coverage*) + Decision + Statement | Zorunlu (30+ hedef) | 71 |
| **DAL-B** | **Hazardous** (Tehlikeli — ağır hasar / görev kaybı) | Otonom iniş/kalkış yöneticisi, silah güvenlik kilidi (SMS) | **Decision Coverage** + Statement | Zorunlu (18+ hedef) | 69 |
| **DAL-C** | **Major** (Büyük — görev kabiliyetinde ciddi düşüş) | Sensör füzyonu (EO/IR), navigasyon yedekleyici, görev bilgisayarı | **Statement Coverage** | Kısmi (5 hedef) | 62 |
| **DAL-D** | **Minor** (Küçük — operatör iş yükü artışı) | Görev planlama arayüzü, veri kayıt/telemetri alt sistemi | Gereksinim tabanlı test (yapısal kapsam zorunlu değil) | İsteğe bağlı | 26 |
| **DAL-E** | **No Safety Effect** (Emniyete etkisi yok) | Eğitim simülatörü, görev sonrası analiz araçları | DO-178C kapsamı dışı | Yok | 0 |

> [!IMPORTANT]
> **Derin Öğrenme ve DO-178C Gerçeği:** Mevcut DO-178C çerçevesi, gereksinimden kaynak koda birebir izlenebilirlik (*traceability*) ve yapısal kod kapsamı (MC/DC) bekler. Milyonlarca ağırlıktan oluşan bir derin sinir ağı (DNN) doğrudan DAL-A/B olarak sertifikalandırılamaz. Bu nedenle savunma mimarilerinde **bölümleme (partitioning / ARINC 653)** ve **Simplex Güvenlik Monitörü** yaklaşımı kullanılır: YZ modeli DAL-C/D veya izole bir görev bölmesinde çalışırken, onun ürettiği komutları sınırlayan deterministik güvenlik monitörü (geofence, kinematik limitler, ROE kilidi) **DAL-A/B** seviyesinde klasik doğrulanabilir C/C++ kodu ile yazılır.

### 1.2 DO-254 (ED-80): Karmaşık Elektronik Donanım Güvencesi

**DO-254**, uçuş ve görev kritik **FPGA, ASIC ve PLD** tasarımlarının yaşam döngüsü güvencesini kapsar. Uçta YZ hızlandırması için kullanılan AMD Xilinx MPSoC/Versal veya Microchip PolarFire FPGA'lerde aşağıdaki pratikler zorunludur:

- **Gereksinim İzlenebilirliği:** Donanım gereksinimlerinden RTL (VHDL/SystemVerilog) modüllerine, sentezlenmiş ağ listesine (*netlist*) ve test senaryolarına çift yönlü izlenebilirlik.
- **Statik Zamanlama Kapanışı (STA — Static Timing Analysis):** Tüm saat etki alanlarında (*clock domains*) pozitif setup/hold slack garantisi ve saat geçişlerinde (*CDC*) çift-flip-flop/FIFO senkronizasyonu.
- **Radyasyon ve Tek Olay Bozulması (SEU/SEE):** Yüksek irtifa (MALE/HALE) ve uzay görevlerinde kozmik ışınların SRAM tabanlı FPGA yapılandırma belleklerinde bit çevirmesine (*bit-flip*) karşı **TMR (Triple Modular Redundancy)**, **ECC bellek** ve yapılandırma taraması (*configuration scrubbing*) uygulanır.
- **COTS Donanım Yönetimi (AC 20-152A):** Ticari işlemci/GPU (ör. NVIDIA Jetson) kullanımında servis geçmişi (*service experience*), mimari izolasyon ve harici donanım watchdog zorunludur.

### 1.3 MISRA C++:2023 — Güvenlik Kritik Gömülü C++17 Standardı

Modern savunma gömülü yazılımları (bkz. [`cpp/include/pusula_rt.hpp`](../cpp/include/pusula_rt.hpp)), C++17'nin ifade gücünü deterministik güvenlik garantileriyle birleştirmek için **MISRA C++:2023** kurallarını benimser:

| Kural Alanı | Pratik Mühendislik Kuralı | Savunma / RTOS Gerekçesi |
| :--- | :--- | :--- |
| **Bellek Yönetimi** | Dinamik bellek tahsisi (`new`, `delete`, `malloc`, `std::vector` büyümesi) çalışma döngüsünde yasaktır. | Heap parçalanması (*fragmentation*) ve belirsiz ayırma süresi WCET garantisini bozar. Sabit boyutlu `std::array` veya bellek havuzları (*static pools*) kullanılır. |
| **İstisna (Exception) Yönetimi** | Gerçek zamanlı kritik yolda C++ istisnaları (`throw`/`catch`) yerine deterministik durum kodları (`enum class Status`) veya değer-tabanlı sonuç tipleri kullanılır. | Stack unwinding süresi tahmin edilemez ve derleyici/ABI bağımlıdır. |
| **Tür ve Aritmetik Güvenliği** | `int`/`long` yerine sabit genişlikli `std::int32_t`, `std::uint16_t`; örtük daraltıcı dönüşümlere (*narrowing conversion*) izin verilmez. | Farklı mimarilerde (ARM64 vs. x86 vs. Cortex-M) taşma (*overflow*) ve işaret hatası engellenir. |
| **Tanımsız Davranış (UB)** | İşaretli tamsayı taşması, sıfıra bölme, dizi sınır aşımı, geçersiz işaretçi erişimi statik ve dinamik analizle tamamen elenir. | Derleyici optimizasyonları UB varsayımıyla kritik güvenlik kontrollerini silebilir. |
| **Eşzamanlılık** | Paylaşılan değişkenlerde veri yarışı (*data race*) yasaktır; kilit hiyerarşisi veya kilitsiz (lock-free SPSC) halka tamponlar kullanılır. | Öncelik ters çevrilmesi (*priority inversion*) ve kilitlenme (*deadlock*) önlenir. |

**Önerilen Statik Analiz Hattı:** CI/CD sürecinde `clang-tidy` (MISRA/CERT profilleri), `cppcheck`, ticari projelerde ise `Polyspace Bug Finder`, `Coverity` veya `Axivion` araçları zorunlu kapı (*merge gate*) olarak koşulur.

---

## 2. Çevresel Dayanıklılık ve EMI/EMC (MIL-STD-810H & MIL-STD-461G)

### 2.1 MIL-STD-810H: Çevresel Mühendislik ve Laboratuvar Testleri

**MIL-STD-810H** bir "tek tip geçer/kalır sertifikası" değil, platformun görev profiline göre **uyarlanması (tailoring)** gereken bir test metodolojisidir. Bir kara aracı (İKA) ile deniz üstü aracı (İDA) veya yüksek irtifa İHA'nın test profilleri farklıdır.

| Test Metodu | Başlık | Tipik Savunma Koşulu | YZ Donanımına Pratik Etkisi |
| :--- | :--- | :--- | :--- |
| **Method 501.7 / 502.7** | Yüksek / Düşük Sıcaklık | Çalışma: `-40 °C` ile `+71 °C` (Depolama: `-55 °C` / `+85 °C`) | Soğuk başlatmada (*cold soak*) lityum batarya voltaj düşüşü, yüksek sıcaklıkta Jetson/NPU termal kısıtlaması (*thermal throttling*) ve FPS düşüşü. |
| **Method 503.7** | Termal Şok | Dakikalar içinde `+70 °C` → `-40 °C` geçişi (ör. hızlı tırmanış) | BGA lehim çatlakları, PCB katman ayrılması (*delamination*), EO/IR optik odak kayması (*athermalization* gereksinimi). |
| **Method 507.6 / 509.7** | Nem ve Tuz Sisi (*Salt Fog*) | %95 bağıl nem; İDA ve kıyı İHA'larında %5 NaCl tuz spreyi | PCB korozyonu, konnektör oksitlenmesi. **Conformal coating** (akrilik/üretan/silikon) ve IP67/68 sızdırmazlık şarttır. |
| **Method 510.7** | Kum ve Toz | İnce silika tozu, 8–29 m/s rüzgâr hızı | Fanlı soğutucuların tıkanması → Fansız iletim soğutmalı (*conduction-cooled*) şasi zorunluluğu. |
| **Method 514.8** | Titreşim (*Vibration*) | Rotor/türbin harmonikleri ve rastgele PSD spektrumu (10–2000 Hz) | MEMS IMU gürültüsü, kamera *rolling shutter* (jello) bozulması, M.2/PCIe soketlerin gevşemesi (vidalı/kilitli konnektör şart). |
| **Method 516.8** | Mekanik Şok (*Shock*) | 20g–40g, 11 ms yarı-sinüs (mancınık fırlatma, sert iniş, patlama şoku) | Ağır soğutucu blokların PCB'yi kırması, mekanik disklerin (HDD) kullanılamaması (yalnızca endüstriyel SLC/pSLC NVMe/eMMC). |

### 2.2 MIL-STD-461G: Elektromanyetik Girişim ve Uyumluluk (EMI/EMC)

Modern muharebe sahasında platform hem **kendi sensörlerini kör etmemeli** (Emisyon) hem de **düşman radar/EH karıştırmasına dayanmalıdır** (Bağışıklık).

| Test Kodu | Kategori | Kapsam ve Sınırlar | Pratik Mühendislik Riski ve Çözümü |
| :--- | :--- | :--- | :--- |
| **CE102** | İletilen Emisyon (*Conducted Emissions*) | Güç hatlarında `10 kHz – 10 MHz` gürültü | Anahtarlamalı DC-DC dönüştürücülerin (buck/boost) platform güç barasını kirletmesi. **Çözüm:** Ortak mod bobini (*common-mode choke*) ve Pi-filtresi. |
| **CS114** | İletilen Bağışıklık (*Bulk Cable Injection*) | Kablo demetlerine `10 kHz – 200 MHz` RF enjeksiyonu | Uzun Ethernet/CAN/UART kablolarının anten gibi davranıp MCU/Jetson'ı kilitlemesi. **Çözüm:** 360° ekranlı kablolama, TVS diyotları ve diferansiyel sinyalleme. |
| **RE102** | Işınan Emisyon (*Radiated Emissions*) | `10 kHz – 18 GHz` havadan yayılan elektromanyetik alan | USB 3.0 ve PCIe saat harmoniklerinin `1.575 GHz` GPS L1 bandını bastırması (*self-jamming*). **Çözüm:** Faraday şasisi, EMI contaları, RF soğurucu pedler. |
| **RS103** | Işınan Bağışıklık (*Radiated Susceptibility*) | `2 MHz – 40 GHz`, askeri hava/deniz araçlarında **50–200 V/m** elektrik alan | Yüksek güçlü gemi radarı veya EH karıştırıcısı yakınında görev bilgisayarının resetlenmesi. **Çözüm:** Tam metal kafes, filtreli MIL-DTL-38999 konnektörler, donanım watchdog. |

---

## 3. NATO Birlikte Çalışabilirlik Standartları (STANAG 4586 & STANAG 4609)

### 3.1 STANAG 4586: İHA Kontrol Sistemi (UCS) Standart Arayüzü

**NATO STANAG 4586**, farklı üreticilere ait insansız hava araçlarının ortak bir Yer Kontrol İstasyonu (**UCS — Unmanned Control System**) üzerinden yönetilmesini sağlar. Mimari iki temel köprüye dayanır:

- **DLI (Data Link Interface):** UCS çekirdeği ile platforma özel modül arasındaki standart mesaj seti.
- **VSM (Vehicle Specific Module):** DLI mesajlarını platformun yerel protokolüne (ör. PX4 **MAVLink**, özel CAN/ARINC-429 protokolü) çeviren uyarlayıcı katman.

| LOI Seviyesi | Tanım (*Level of Interoperability*) | Operatör Yetkisi |
| :--- | :--- | :--- |
| **LOI 1** | Dolaylı veri alımı | Başka bir sistemden işlenmiş ISR/video verisini alma |
| **LOI 2** | Doğrudan veri alımı | Platformun veri bağından doğrudan EO/IR video ve telemetri alma |
| **LOI 3** | Faydalı yük kontrolü | EO/IR gimbal yönlendirme, lazer işaretleyici veya EH faydalı yükünü kontrol etme (uçuş kontrolü hariç) |
| **LOI 4** | Platform uçuş kontrolü | Rota, irtifa ve görev kontrolü (iniş/kalkış hariç) |
| **LOI 5** | Tam kontrol | İniş/kalkış dâhil platform ve faydalı yükün tam komutası |

### 3.2 STANAG 4609 (MISB ST 0601): FMV ve KLV Metadata

**STANAG 4609**, savunma elektro-optik/kızılötesi (**EO/IR**) video akışlarının (**FMV — Full Motion Video**) yalnızca piksel değil, her kareye senkronize edilmiş **KLV (Key-Length-Value)** metaverisi ile birlikte **MPEG-2 Transport Stream (MPEG-TS)** içinde iletilmesini zorunlu kılar.

KLV paketinde taşınan kritik alanlar (**MISB ST 0601 UAS Datalink Local Set**):
- **Precision Time Stamp (Tag 2):** UTC mikrosaniye hassasiyetinde zaman damgası (MISB ST 0603).
- **Platform Konum ve Yönelimi (Tag 5–7, 13–15):** İHA enlem, boylam, irtifa, yaw/pitch/roll.
- **Sensör ve Gimbal Geometrisi (Tag 16–20):** Yatay/düşey görüş açısı (HFOV/VFOV), gimbal azimut/elevasyon açıları.
- **Çerçeve Merkezi ve Hedef Koordinatları (Tag 21–25):** Lazer mesafe ölçer (*slant range*) ile hesaplanan yer ayak izi (*footprint*) ve hedef koordinatları.

> [!TIP]
> **YZ Hedefleme Entegrasyonu:** EO/IR nesne tespit modeliniz piksel koordinatı `(u, v)` ürettiğinde, aynı kareye bağlı STANAG 4609 KLV paketi ve sayısal yükseklik modeli (DTED/DEM) kullanılarak hedefin 3B dünya koordinatları `(lat, lon, alt)` milisaniyeler içinde hesaplanır ve doğrudan C2 haritasına veya sürü konsensüs ağına basılır.

---

## 4. NATO Sorumlu Yapay Zekâ İlkeleri ve İnsan Denetim Matrisi

### 4.1 NATO'nun 6 Sorumlu Yapay Zekâ İlkesi (PRU)

NATO Yapay Zekâ Stratejisi (2021, 2024 güncellemesi), askeri YZ sistemlerinin tasarımından imhasına kadar şu **6 temel ilkeye** uymasını şart koşar:

1. **Hukuka Uygunluk (*Lawfulness*):** Sistemler Uluslararası İnsancıl Hukuk (IHL), Cenevre Sözleşmeleri ve geçerli Angajman Kurallarına (ROE) tam uyumlu geliştirilmeli ve kullanılmalıdır.
2. **Sorumluluk ve Hesap Verebilirlik (*Responsibility and Accountability*):** YZ bir karar önerdiğinde veya uyguladığında, komuta zincirindeki insan sorumluluğu hiçbir koşulda makineye devredilemez; denetim kayıtları (*immutable audit logs*) tutulmalıdır.
3. **Açıklanabilirlik ve İzlenebilirlik (*Explainability and Traceability*):** Operatörler, modelin bir hedefi neden "düşman" olarak sınıflandırdığını (güven skoru, dikkat haritası, sensör kanıtı, doktrin kaynağı) anlayabilmeli; veri ve model sürümleri baştan sona izlenebilmelidir.
4. **Güvenilirlik (*Reliability*):** Sistemler açıkça tanımlanmış kullanım zarfı (*Operational Design Domain — ODD*) içinde tekrarlanabilir, tutarlı ve dayanıklı çalışmalı; ODD dışına çıkıldığında bunu tespit edip güvenli moda geçmelidir.
5. **Yönetilebilirlik (*Governability*):** İnsan operatörler her an sistemi durdurabilmeli, görev parametrelerini değiştirebilmeli veya manuel kontrolü devralabilmelidir (*graceful degradation* ve *kill-switch*).
6. **Önyargı Azaltma (*Bias Mitigation*):** Eğitim verisindeki coğrafi, mevsimsel, sensör veya sınıf dengesizliklerinden kaynaklanan sistematik hatalar ölçülüp azaltılmalıdır.

### 4.2 İnsan Denetim Matrisi (HITL / HOTL / HOOTL)

| Denetim Modu | Açılımı ve Mekanizma | Tepki Süresi | Tipik Savunma Görevleri | Risk ve Zorunlu Kilit |
| :--- | :--- | :--- | :--- | :--- |
| **HITL** | **Human-in-the-Loop** (İnsan Döngüde): YZ tespit/öneri yapar; eylem için **açık insan onayı** zorunludur. | Saniyeler – Dakikalar | Kinetik angajman, OPORD onayı, sivil yoğunluklu bölgede hedef doğrulama | Düşük yanlış angajman riski; yüksek operatör iş yükü. Kriptografik onay imzası ve zaman aşımı (*timeout*) zorunludur. |
| **HOTL** | **Human-on-the-Loop** (İnsan Döngü Üstünde): Sistem otonom icra eder; insan izler ve belirlenen pencerede **veto/iptal** edebilir. | Yüzlerce ms – Saniyeler | Sürü görev dağılımı (CBBA), otonom rota/kaçınma, otomatik EO/IR hedef kilitleme, röle konumlandırma | RF kesintisinde önceden tanımlı **Fail-Safe** davranışına (eve dön / bekle) geçmelidir. |
| **HOOTL** | **Human-out-of-the-Loop** (İnsan Döngü Dışında): Tam otonom tepki; insan müdahalesi fiziksel olarak mümkün değildir. | Mikrosaniye – Milisaniye | Aktif Koruma Sistemleri (APS — gelen RPG/ATGM önleme), CIWS yakın hava savunma, Bilişsel EH ani frekans atlama (EP) ve chaff/flare salımı | **Yalnızca savunma amaçlı (defensive)** veya sıkı sınırlı elektromanyetik koruma görevlerinde; sert donanımsal angajman zarfı ile sınırlandırılır. |

---

## 5. Yapay Zekâ Güvencesi ve Doğrulama (AI Assurance & V&V)

Klasik yazılım V&V süreçleri ("kod gereksinime uyuyor mu?") veri güdümlü modeller için yetersizdir. Savunma YZ güvencesi dört teknik sütuna dayanır:

### 5.1 Dağılım Dışı (OOD — Out-of-Distribution) Tespiti

Muharebe sahası, eğitim setinde hiç görülmemiş (**unknown-unknown**) düşman platformları, yeni kamuflaj ağları, aşırı duman veya bilinmeyen radar dalga şekilleriyle doludur. Standart Softmax çıktıları OOD girdilerde bile tehlikeli biçimde `%99` güven verebilir.

- **Özellik Uzayı Uzaklığı (Mahalanobis Distance):** Modelin sondan bir önceki katmanındaki (*penultimate layer*) öznitelik vektörünün, bilinen sınıfların Gauss dağılımına olan uzaklığı ölçülür.
- **Enerji Tabanlı OOD Skoru (Energy Score):** $E(x) = -T \cdot \log \sum_i e^{f_i(x)/T}$ formülüyle logitlerin serbest enerjisi hesaplanır; yüksek enerji OOD alarmı üretir.
- **Epistemik Belirsizlik Kestirimi:** Derin topluluklar (*Deep Ensembles*) veya son katman Laplace yaklaşımı ile model belirsizliği ölçülür; eşik aşıldığında hedef `"UNKNOWN_THREAT"` olarak etiketlenir ve operatöre (HITL) yükseltilir.
- **Sinyal Alanında Karşılığı:** [`src/pusula/ew_waterfall.py`](../src/pusula/ew_waterfall.py) modülünde spektral entropi ve medyan/MAD adaptif eşikleme ile bilinmeyen RF emisyonlarının işaretlenmesi.

### 5.2 Hasmane Dayanıklılık (Adversarial Robustness)

Düşman, YZ algılayıcılarını yanıltmak için hem dijital hem **fiziksel** saldırılar uygulayabilir:
- **EO/IR Fiziksel Saldırılar:** Araç üzerine yerleştirilen basılı *adversarial patch* yamaları, termal battaniyeler veya sahte ısı kaynakları (*decoy flares*) ile nesne tespitini bastırma.
- **RF / EH Saldırıları:** Modülasyon sınıflandırıcıyı yanıltmak için kasıtlı düşük güçlü bozucu sinyal enjeksiyonu (*evasion attack*).
- **Savunma Mekanizmaları:**
  1. **Çoklu-Modal Çapraz Doğrulama:** EO kameranın "boş yol" dediği bir noktada LWIR termal kameranın yüksek ısı imzası ve radarın RCS dönüşü alması durumunda çelişki bayrağı (*sensor disagreement flag*) kaldırılır.
  2. **Adversarial Training & Fiziksel Dönüşüm:** Eğitim sırasında rastgele gürültü, tıkanıklık (*occlusion*), termal karmaşa ve PGD (*Projected Gradient Descent*) pertürbasyonları eklenir.
  3. **Sertifikalı Savunma (*Randomized Smoothing*):** Girdiye Gauss gürültüsü ekleyerek belirli bir $L_2$ yarıçapı içinde tahminin değişmeyeceğine dair matematiksel alt sınır garantisi verilir.

### 5.3 Deterministik WCET (Worst-Case Execution Time) Analizi

Gerçek zamanlı bir savunma sisteminde "ortalama 12 ms" hiçbir şey ifade etmez; önemli olan **en kötü durum çalışma süresinin (WCET)** görev son tarihinden (*deadline*) küçük olmasıdır (`WCET <= D`).

- **Statik WCET Analizi:** Kontrol döngüsü ve güvenlik monitörü (C/C++) için **AbsInt aiT** veya **Rapita RVS** gibi araçlarla derlenmiş makine kodunun kontrol akış grafiği (CFG) ve işlemci boru hattı/önbellek modeli üzerinden matematiksel üst sınır çıkarılır.
- **Ölçüm Tabanlı Profilleme (p99.99 / EVT):** GPU/NPU üzerinde çalışan TensorRT motorları için donanım mimarisi kapalı olduğundan, **Extreme Value Theory (EVT)** ile stres altında (maksimum sıcaklık + eşzamanlı DMA/ağ yükü) `p99.99` gecikme profili çıkarılır ve `%25–40` güvenlik payı (*headroom*) bırakılır.
- **İşletim Sistemi İzolasyonu:** Linux `PREEMPT_RT` yaması, `isolcpus` ile çekirdek sabitleme, `SCHED_FIFO` gerçek zamanlı öncelik, `mlockall(MCL_CURRENT | MCL_FUTURE)` ile sayfa hatası (*page fault*) engelleme.

---

## 6. Neuro-Symbolic ROE Doğrulama ve Güvenlik Monitörü Mimarisi

İstatistiksel derin öğrenme modellerini (Sinirsel / *Neural*) kesin matematiksel/hukuki kurallarla (Sembolik / *Symbolic*) birleştiren **Neuro-Symbolic Simplex Mimarisi**, savunma otonomisinde sertifikasyon köprüsü kurar:

```mermaid
flowchart TD
    subgraph SENSORS["1. Çoklu-Modal Sensör Katmanı"]
        EO["EO / LWIR Kameralar"]
        RF["SDR / Radar / IFF"]
        NAV["IMU + V-SLAM + KLV"]
    end

    subgraph NEURAL["2. Sinirsel Algı ve Öneri Katmanı (DAL-C/D / İzole Bölme)"]
        DNN["Derin Öğrenme Algılayıcı\n(Hedef Tespiti & Sınıflandırma)"]
        PLAN["Taktik YZ Planlayıcı\n(COA / Rota / EH Karşı Tedbir)"]
        OOD{"OOD & Belirsizlik Kapısı\n(Energy Score / Çapraz Doğrulama)"}
    end

    subgraph SYMBOLIC["3. Sembolik ROE & Güvenlik Monitörü (DAL-A/B Deterministik)"]
        ROE["Sembolik ROE Motoru\n(SMT / Datalog Kuralları:\nIFF, Geofence, No-Strike List)"]
        KIN["Kinematik & WCET Monitörü\n(Simplex Güvenlik Zarfı)"]
    end

    subgraph HUMAN["4. Komuta ve İcra Katmanı"]
        HITL{"İnsan Onay Kapısı\n(HITL / HOTL)"}
        FALLBACK["Güvenli Geri Dönüş\n(Safe Fallback / Loiter / RTH)"]
        ACT["Eyleyiciler & Görev İcrası\n(PX4 / Gimbal / EH Verici)"]
    end

    EO --> DNN
    RF --> DNN
    NAV --> DNN
    DNN --> OOD
    OOD -- "In-Distribution (Güvenli)" --> PLAN
    OOD -- "OOD / Sensör Çelişkisi" --> FALLBACK
    PLAN --> ROE
    RF --> ROE
    NAV --> ROE
    ROE -- "ROE İhlali / Yasak Bölge" --> FALLBACK
    ROE -- "Kural Doğrulandı" --> KIN
    KIN -- "Zarf / WCET İhlali" --> FALLBACK
    KIN -- "Deterministik Güvenli" --> HITL
    HITL -- "Onay / Veto Yok" --> ACT
    HITL -- "Operatör İptali" --> FALLBACK
```

### Mimari İlkeler ve Doğrulama Kontrol Listesi

1. **İki Katmanlı Bağımsızlık:** Sinirsel katman çökse, sonsuz döngüye girse veya hasmane saldırıyla yanıltılsa bile, **Sembolik ROE ve Kinematik Monitör** ayrı bir bellek koruma alanında (veya ayrı bir güvenlik MCU'sunda — ör. TMS570 / STM32H7) çalışır ve yasak eylemi fiziksel olarak engeller.
2. **İspatlı Kural Tabanı:** Yasaklı bölgeler (*No-Strike List*), dost-düşman tanıma (**IFF Mode 5**), angajman zarfı ve minimum güvenli mesafe kuralları, açık metin yerine **SMT çözücü (Z3)** veya deterministik sonlu durum makinesi (FSM) ile doğrulanır.
3. **Değiştirilemez Kara Kutu (Immutable Audit Log):** Her karar döngüsünde sensör özeti, OOD skoru, ROE doğrulama sonucu, operatör onay kimliği ve zaman damgası kriptografik özet zinciriyle (*hash chain*) kaydedilir.

---

### İlgili Dokümanlar

- [1. Uçta Bilişim (Edge-AI) ve SWaP-C](01-edge-ai-swap-c.md)
- [6. ROS 2, MAVLink ve Docker Dağıtımı](06-ros2-mavlink-deployment.md)
- [11. Gömülü Savunma Donanımı ve SWaP-C Saha Rehberi](11-hardware-swap-c-field-guide.md)
- [12. Savunma Yapay Zekâsı Teknik Sözlüğü ve Kaynak Kütüphanesi](12-glossary-and-reading-list.md)
