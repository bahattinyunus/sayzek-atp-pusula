# 12. Savunma Yapay Zekâsı Teknik Sözlüğü (A–Z) ve Kaynak Kütüphanesi

Bu doküman, savunma sanayiinde yapay zekâ, uçta bilişim, elektronik harp, sürü otonomisi ve komuta-kontrol alanlarında çalışan mühendisler ve araştırmacılar için **80+ temel teknik terimi** içeren A–Z sözlüğü, **açık kaynaklı savunma veri setlerini**, **simülasyon platformlarını** ve **temel araştırma yönelimlerini** bir araya getirir.

---

## 📑 Hızlı Erişim

- **Sözlük:** [A](#a) · [B](#b) · [C](#c) · [D](#d) · [E](#e) · [F](#f) · [G](#g) · [H](#h) · [I](#i) · [J](#j) · [K](#k) · [L](#l) · [M](#m) · [N](#n) · [O](#o) · [P](#p) · [Q](#q) · [R](#r) · [S](#s) · [T](#t) · [U](#u) · [V](#v) · [W](#w) · [Z](#z)
- **Kaynaklar:** [Açık Kaynak Veri Setleri](#açık-kaynak-veri-setleri-kütüphanesi) · [Simülatörler ve Dijital İkizler](#simülatörler-ve-dijital-ikiz-platformları) · [Temel Araştırma Yönelimleri](#temel-araştırma-yönelimleri)

---

## 📖 Savunma Yapay Zekâsı Teknik Sözlüğü (A–Z)

### A

- **AESA (Active Electronically Scanned Array — Aktif Elektronik Taramalı Dizi):** Mekanik hareket olmadan yüzlerce bağımsız gönderme/alma (T/R) modülüyle ışını mikrosaniyeler içinde elektronik olarak yönlendirebilen modern radar mimarisi. Çoklu hedef takibi, düşük yakalanma olasılığı (LPI) ve eşzamanlı EH/haberleşme görevlerine olanak tanır.
- **AI Assurance (Yapay Zekâ Güvencesi):** Bir YZ sisteminin tanımlı görev zarfı (ODD) içinde güvenilir, açıklanabilir, hasmane saldırılara dayanıklı ve emniyetli çalıştığına dair kanıt tabanlı mühendislik disiplini.
- **Air-Gapped (Hava Boşluklu / Kapalı Ağ):** Dış internete veya güvensiz ağlara fiziksel ve kablosuz hiçbir bağlantısı bulunmayan güvenlik izoleli bilgi işlem ortamı. Taktik C2 ve LLM sistemleri tamamen yerel model ağırlıkları ve yerel indekslerle (*offline*) çalışmak zorundadır.
- **AP@0.5 (Average Precision at IoU 0.5):** Nesne tespit modellerinde, tahmin edilen sınırlayıcı kutunun gerçek kutuyla en az %50 örtüştüğü (IoU ≥ 0.5) durumlardaki kesinlik-duyarlılık eğrisi altındaki alan.
- **ARW (Angle Random Walk — Açı Rastgele Yürüyüşü):** Jiroskop sinyalindeki yüksek frekanslı beyaz gürültünün zamanla integrasyonu sonucu oluşan açısal sürüklenme metriği (`°/√saat`).
- **ATR (Automatic Target Recognition — Otomatik Hedef Tanıma):** EO/IR, SAR veya akustik sensör verilerinden potansiyel hedefleri (tank, İHA, gemi, radar) otonom olarak tespit, sınıflandırma ve teşhis etme kabiliyeti.

### B

- **BFT (Byzantine Fault Tolerance — Bizans Hata Toleransı):** Sürü veya dağıtık C2 ağında bazı düğümlerin arızalanması, paket kaybetmesi veya düşman tarafından ele geçirilip yanıltıcı veri yayınlaması durumunda dahi ağın doğru konsensüse ulaşabilme özelliği.
- **BM25 (Best Matching 25):** Anahtar kelime frekansı ve doküman uzunluğu normalizasyonuna dayanan, GPU gerektirmeyen, tamamen deterministik ve kapalı ağlarda (air-gapped) doktrin/talimname araması için yüksek hızlı bilgi erişim algoritması.
- **BVR (Beyond Visual Range — Görüş Ötesi Menzil):** Optik göz temasının ötesinde, genellikle 35–40 km'den uzak mesafelerde radar, veri bağı ve ağ merkezli sensör füzyonu ile yürütülen hava muharebesi.

### C

- **C2 / C4ISR (Command & Control / Command, Control, Communications, Computers, Intelligence, Surveillance, Reconnaissance):** Askeri birliklerin ve otonom platformların görev planlama, komuta, muhabere, istihbarat ve gözetleme faaliyetlerini bütünleştiren üst sistem mimarisi.
- **CBBA (Consensus-Based Bundle Algorithm — Konsensüs Tabanlı Paket Algoritması):** İHA/İKA sürülerinde merkezi bir sunucu olmadan, ajanların yerel teklif (bid) ve komşu konsensüsü üzerinden çatışmasız görev paylaşımı yapmasını sağlayan dağıtık algoritma.
- **CFAR (Constant False Alarm Rate — Sabit Yanlış Alarm Oranı):** Radar ve EO/IR küçük hedef tespitinde, değişen gürültü ve karmaşa (*clutter*) arka planına karşı yanlış alarm olasılığını sabit tutmak için yerel komşuluk istatistiklerine göre dinamik eşik hesaplayan algoritma (CA-CFAR, OS-CFAR).
- **COA (Course of Action — Hareket Tarzı):** Taktik karar destek ve harp oyunlarında belirli bir görevi başarmak için oluşturulan, kuvvet oranı, risk ve lojistik açısından kıyaslanan alternatif harekât planı.
- **COTS / MOTS (Commercial / Military Off-The-Shelf):** Ticari piyasadan hazır temin edilen (COTS) veya askeri standartlara göre dayanıklılaştırılmış hazır (MOTS) donanım/yazılım bileşenleri.

### D

- **DAL (Design Assurance Level — Tasarım Güvence Seviyesi):** DO-178C ve DO-254 standartlarında yazılım veya donanım arızasının emniyete etkisine göre atanan beş kademeli kritiklik derecesi (`DAL-A` felaket → `DAL-E` etkisiz).
- **DDS (Data Distribution Service):** ROS 2'nin temelini oluşturan, aracısız (*brokerless*), yayıncı-abone (*pub/sub*) mimarili ve ince ayarlı hizmet kalitesi (**QoS**) sunan gerçek zamanlı veri dağıtım standardı.
- **DRFM (Digital Radio Frequency Memory — Sayısal RF Bellek):** Düşman radar darbesini yüksek hızda örnekleyip sayısal belleğe alan, ardından frekans/zaman/faz kaydırması ekleyerek geri yayınlayıp sahte menzil veya hız hedefleri üreten elektronik aldatma (EA) teknolojisi.
- **DVS (Dynamic Vision Sensor — Olay Tabanlı Kamera):** Sabit kare hızı yerine yalnızca ışık şiddeti değişen pikselleri mikrosaniye hassasiyetinde asenkron olay akışı olarak üreten nöromorfik görüntü sensörü.

### E

- **ECCM / EP (Electronic Counter-Countermeasures / Electronic Protection — Elektronik Koruma):** Düşman karıştırma ve aldatma faaliyetlerine karşı dost radar ve haberleşme sistemlerinin çalışmaya devam etmesini sağlayan (ör. frekans atlama, ışın yönlendirme) teknikler bütünü.
- **ECM / EA (Electronic Countermeasures / Electronic Attack — Elektronik Taarruz):** Düşmanın elektromanyetik spektrum kullanımını engellemek, zayıflatmak veya aldatmak için uygulanan karıştırma (jamming) ve DRFM aldatma eylemleri.
- **EKF (Extended Kalman Filter — Genişletilmiş Kalman Filtresi):** Doğrusal olmayan sistem dinamiklerini (ör. 3B İHA hareketi, IMU + V-SLAM + GPS füzyonu) yerel doğrusallaştırma (Jacobian) ile gerçek zamanlı kestiren durum tahmin filtresi.
- **EMI / EMC (Electromagnetic Interference / Compatibility):** Elektronik sistemlerin istenmeyen elektromanyetik gürültü yaymaması ve dış elektromanyetik alanlardan etkilenmeden çalışabilmesi disiplini (bkz. MIL-STD-461G).
- **EO / IR (Electro-Optical / Infrared):** Gündüz görünür ışık (EO) ve kızılötesi termal (IR) bantlarda çalışan askeri görüntüleme, keşif ve hedefleme sensör sistemleri.
- **ESM / ES (Electronic Support Measures / Electronic Warfare Support — Elektronik Destek):** Düşman RF emisyonlarını pasif olarak dinleme, tespit etme, yön bulma ve tehdit sınıflandırma faaliyetleri.

### F

- **FAR (False Alarm Rate — Yanlış Alarm Oranı):** Hedef tespit veya radar sistemlerinde birim kare veya birim zaman başına üretilen yanlış pozitif alarm sayısı; savunma sistemlerinde operatör yorgunluğunu önlemek için kritik eşiktir.
- **FHSS (Frequency-Hopping Spread Spectrum — Frekans Atlamalı Yayılı Spektrum):** Verici ve alıcının sözde-rastgele bir diziye göre saniyede yüzlerce/binlerce kez taşıyıcı frekans değiştirerek karıştırma ve dinlemeye karşı direnç kazandığı haberleşme tekniği.
- **FOG (Fiber Optic Gyroscope — Fiber Optik Jiroskop):** Sagnac etkisiyle fiber optik bobin içinde zıt yönlü lazer ışınlarının faz farkından açısal hız ölçen, yüksek hassasiyetli ve hareketli parçası olmayan navigasyon sınıfı jiroskop.
- **FP16 / INT8:** Yapay zekâ modellerinin bellek ayak izini ve güç tüketimini azaltmak için 32-bit kayan nokta (FP32) ağırlıklarının 16-bit yarı duyarlıklı kayan noktaya (FP16) veya 8-bit tamsayıya (INT8) dönüştürülmüş gösterimleri.
- **Friis İletim Denklemi:** Serbest uzayda verici gücü, anten kazançları, dalga boyu ve mesafeye bağlı olarak alıcıya ulaşan sinyal gücünü hesaplayan temel RF bağlantı bütçesi formülü.

### G

- **Geofence (Coğrafi Çit):** Otonom platformların dışına çıkmasını (keep-in) veya içine girmesini (keep-out / yasak bölge) donanım/yazılım seviyesinde engelleyen 3B sanal sınır.
- **GNC (Guidance, Navigation, and Control — Güdüm, Seyrüsefer ve Kontrol):** Otonom platformun "neredeyim?" (Navigation), "nereye gitmeliyim?" (Guidance) ve "eyleyicileri nasıl sürmeliyim?" (Control) sorularını çözen çekirdek kontrol mimarisi.
- **GNSS / GPS-Denied (Küresel Seyrüsefer Uydu Sistemi / GPS'siz Ortam):** GPS/GLONASS/Galileo uydu sinyallerinin karıştırıldığı (jamming), aldatıldığı (spoofing) veya fiziksel olarak erişilemediği (tünel, yoğun kent, EH sahası) harekât ortamı.

### H

- **HITL / HOTL / HOOTL:** İnsan denetim seviyeleri — *Human-in-the-Loop* (insan onayı zorunlu), *Human-on-the-Loop* (otonom icra + insan vetosu), *Human-out-of-the-Loop* (tam otonom milisaniye tepki).
- **Hungarian Algorithm (Macar Algoritması):** Çoklu hedef takibinde mevcut izler (*tracks*) ile yeni tespitler (*detections*) arasında minimum toplam maliyetli birebir eşleştirmeyi $O(n^3)$ sürede bulan optimizasyon algoritması.
- **HW-NAS (Hardware-Aware Neural Architecture Search):** Sinir ağı mimarisini yalnızca doğruluk için değil, hedef donanımın (Jetson/NPU/FPGA) gerçek gecikme (WCET), enerji (mJ) ve bellek kısıtlarını da optimizasyon hedefine katarak otomatik arayan yöntem.

### I

- **IFF (Identification Friend or Foe — Dost-Düşman Tanıma):** Kriptolu radar sorgu-cevap protokolleriyle (NATO Mode 5) dost hava, deniz ve kara unsurlarını kesin olarak tanımlayarak dost ateşini (*fratricide*) önleyen sistem.
- **IMU (Inertial Measurement Unit — Ataletsel Ölçüm Birimi):** 3 eksen ivmeölçer ve 3 eksen jiroskop (opsiyonel manyetometre) ile platformun doğrusal ivmesini ve açısal hızını ölçen temel seyrüsefer sensörü.
- **IoU (Intersection over Union):** Tahmin edilen hedef kutusu ile gerçek hedef kutusunun kesişim alanının birleşim alanına oranı; nesne tespit doğruluğunun temel geometrik metriğidir.
- **ISAC (Integrated Sensing and Communications — Entegre Algılama ve Haberleşme):** Aynı RF donanımı, spektrumu ve dalga şeklini hem radar/hedef algılama hem de veri haberleşmesi için eşzamanlı kullanan yeni nesil savunma haberleşme paradigması.
- **ISR (Intelligence, Surveillance, and Reconnaissance — İstihbarat, Gözetleme ve Keşif):** Muharebe sahasındaki tehdit, arazi ve unsurlara dair sürekli sensör verisi toplama ve anlamlandırma görev sınıfı.

### J

- **Jamming (Karıştırma — Spot / Barrage / Sweep):** Düşman RF alıcısının SINR oranını düşürmek için tek dar frekansa yüksek güç basma (*Spot*), geniş bandı topluca gürültüyle kaplama (*Barrage*) veya frekans bandını hızla tarama (*Sweep*) teknikleri.
- **Jitter (Gecikme Salınımı):** Gerçek zamanlı kontrol döngülerinde veya paket iletiminde ardışık döngü süreleri arasındaki sapma; düşük jitter determinizmin temel göstergesidir.

### K

- **Kalman Filtresi:** Gürültülü sensör ölçümleri ile fiziksel hareket modelini birleştirerek doğrusal Gauss sistemlerinde optimal durum tahmini (konum, hız) üreten özyinelemeli algoritma.
- **KLV (Key-Length-Value — STANAG 4609):** EO/IR video akışına kare bazında senkronize gömülen, sensör konumu, gimbal açısı ve zaman damgası gibi metaverileri taşıyan ikili kodlama formatı.
- **Knowledge Distillation (Bilgi Damıtma):** Büyük ve yüksek doğruluklu bir "öğretmen" (*teacher*) modelin çıktı dağılımlarını kullanarak, SWaP-C kısıtlı donanıma sığan çok daha küçük bir "öğrenci" (*student*) modeli eğitme tekniği.

### L

- **Link Budget (Bağlantı Bütçesi):** Verici gücü, anten kazançları, yol kaybı, atmosferik zayıflama, karıştırma gücü ve alıcı hassasiyetini hesaba katarak RF haberleşme hattının güvenilirlik marjını (dB) belirleyen mühendislik hesabı.
- **LOI (Level of Interoperability — STANAG 4586):** Bir yer kontrol istasyonunun farklı bir üreticiye ait insansız platform üzerinde sahip olduğu 1'den 5'e kadar kademeli kontrol yetki seviyesi.
- **LWIR (Long-Wave Infrared — 8–14 µm):** Soğutmasız mikrobolometre sensörlerle tam karanlıkta, dumanda ve tozda ortam sıcaklığındaki nesnelerin termal ışımasını algılayan kızılötesi bant.

### M

- **MARL (Multi-Agent Reinforcement Learning — Çoklu-Ajan Pekiştirmeli Öğrenme):** Birden fazla otonom ajanın ortak bir ortamda merkezi eğitim / dağıtık icra (**CTDE**) gibi paradigmalarla işbirlikçi (sürü çevreleme) veya rekabetçi politikalar öğrendiği YZ alt alanı.
- **MAVLink (Micro Air Vehicle Link):** İHA uçuş kontrolcüleri (PX4, ArduPilot) ile görev bilgisayarları ve yer istasyonları arasında düşük ek yüklü ikili telemetri ve komut iletimi sağlayan hafif mesajlaşma protokolü.
- **MC/DC (Modified Condition/Decision Coverage):** DO-178C DAL-A yazılımlarında zorunlu olan; her koşulun karar sonucunu tek başına bağımsız olarak etkilediğini kanıtlayan en sıkı yapısal test kapsamı metriği.
- **MEMS (Micro-Electro-Mechanical Systems):** Silikon çip üzerine mikrometre ölçeğinde üretilen, düşük SWaP-C maliyetli ivmeölçer ve jiroskop sensör teknolojisi.
- **MIL-STD-461G / MIL-STD-810H:** Askeri donanımların sırasıyla elektromanyetik uyumluluk/bağışıklık (EMI/EMC) ve çevresel dayanıklılık (sıcaklık, şok, titreşim, tuz sisi, kum) test standartları.
- **MISRA C++:2023:** Güvenlik kritik gömülü sistemlerde C++17'nin güvenli, deterministik ve tanımlanmamış davranıştan arınmış bir alt kümesini tanımlayan kodlama standardı.
- **MUM-T (Manned-Unmanned Teaming — İnsanlı-İnsansız Takım Çalışması):** İnsanlı savaş uçağı, helikopter veya zırhlı araçların otonom İHA/İKA/İDA sürüleriyle ortak ağ üzerinden eşgüdümlü görev icra etmesi doktrini.
- **MWIR (Mid-Wave Infrared — 3–5 µm):** Genellikle kriyojenik soğutmalı sensörlerle çalışan, uzun menzilli yüksek hassasiyetli termal görüntüleme ve sıcak hedef (motor/egzoz) tespit bandı.

### N

- **NETD (Noise Equivalent Temperature Difference):** Bir termal kameranın gürültü tabanından ayırt edebildiği en küçük sıcaklık farkı (mK — milikelvin); değer düştükçe termal hassasiyet artar.
- **Neuro-Symbolic AI (Nöro-Sembolik YZ):** Derin sinir ağlarının algı/örüntü tanıma gücünü, mantıksal kurallar ve formel doğrulama (SMT/Datalog) tabanlı sembolik muhakeme ile birleştirerek açıklanabilir ve ROE uyumlu kararlar üreten hibrit mimari.
- **NPU (Neural Processing Unit):** Tensör çarpım-toplam (MAC) işlemlerini yüksek enerji verimliliğiyle (TOPS/W) yürütmek üzere özelleştirilmiş uçta yapay zekâ hızlandırıcı işlem birimi.

### O

- **OODA Döngüsü (Observe, Orient, Decide, Act — Gözlemle, Yönlen, Karar Ver, İcra Et):** John Boyd tarafından geliştirilen, muharebe üstünlüğünü düşmandan daha hızlı ve isabetli karar döngüsü kurmaya bağlayan temel harekât doktrini.
- **OOD (Out-of-Distribution — Dağılım Dışı):** Modelin eğitim verisindeki istatistiksel dağılımın dışında kalan yeni, görülmemiş veya aşırı bozulmuş girdileri tespit ederek aşırı güvenli yanlış tahminleri önleme disiplini.
- **OPORD (Operation Order — Harekât Emri):** NATO standartlarında 5 ana paragraftan (1. Durum, 2. Vazife, 3. İcra, 4. İdari/Lojistik, 5. Komuta-Muhabere) oluşan resmi askeri görev emri formatı.

### P

- **PAPR (Peak-to-Average Power Ratio — Tepe/Ortalama Güç Oranı):** Bir RF sinyalinin anlık tepe gücünün ortalama gücüne oranı; modülasyon sınıflandırmada (OFDM vs. tek taşıyıcı) ve güç yükselteci verimliliğinde kritik özniteliktir.
- **Pareto Cephesi (Pareto Front):** Birbiriyle çelişen çoklu hedeflerde (ör. doğruluk vs. gecikme vs. enerji) diğer bir metriği kötüleştirmeden daha fazla iyileştirilemeyen optimal çözümler kümesi.
- **PID Kontrolcü (Proportional-Integral-Derivative):** Ölçülen hata değerine oransal, integral ve türevsel tepki vererek gimbal hedef kilitleme veya uçuş stabilizasyonu sağlayan klasik kapalı döngü denetleyici.
- **PREEMPT_RT:** Standart Linux çekirdeğini tam kesilebilir (*fully preemptible*) hâle getirerek mikrosaniye düzeyinde deterministik gerçek zamanlı görev zamanlaması sağlayan yama seti.
- **Pruning (Budama):** Derin sinir ağlarında önemsiz ağırlıkların veya tüm konvolüsyon kanallarının (*structured pruning*) silinerek işlem yükü (FLOPs) ve bellek boyutunun düşürülmesi tekniği.

### Q

- **QoS (Quality of Service — Hizmet Kalitesi):** DDS / ROS 2 ağlarında güvenilirlik (`RELIABLE` vs `BEST_EFFORT`), kalıcılık (`TRANSIENT_LOCAL` vs `VOLATILE`) ve son tarih (`DEADLINE`) politikalarını belirleyen iletişim sözleşmesi.
- **Quantization — PTQ / QAT (Niceleme):** Model ağırlık ve aktivasyonlarını düşük bit genişliğine (INT8/INT4) indirme. **PTQ** (*Post-Training Quantization*) eğitim sonrası kalibrasyonla hızlı sıkıştırma; **QAT** (*Quantization-Aware Training*) ise niceleme gürültüsünü eğitime dâhil ederek minimum doğruluk kaybı sağlar.

### R

- **RAG (Retrieval-Augmented Generation — Erişim Destekli Üretim):** Büyük dil modellerinin halüsinasyon riskini azaltmak için yanıt üretmeden önce yerel, doğrulanmış doktrin/istihbarat veritabanından ilgili pasajları getirip bağlama eklediği mimari.
- **RCS (Radar Cross Section — Radar Kesit Alanı):** Bir hedefin gelen radar enerjisini alıcıya ne ölçüde geri yansıttığını gösteren etkin alan metriği (`m²` veya `dBsm`).
- **RL (Reinforcement Learning — Pekiştirmeli Öğrenme):** Bir ajanın çevreyle etkileşerek ödül fonksiyonunu maksimize eden karar politikasını (ör. Bilişsel EH karıştırma seçimi, sürü manevrası) öğrendiği makine öğrenmesi paradigması.
- **ROE (Rules of Engagement — Angajman Kuralları):** Askeri kuvvetlerin ve otonom sistemlerin hangi koşullarda, hangi hedeflere ve hangi yetkiyle güç kullanabileceğini belirleyen bağlayıcı hukuki ve taktik yönergeler.
- **RTOS (Real-Time Operating System — Gerçek Zamanlı İşletim Sistemi):** Görevlerin kesin zaman sınırları (WCET/deadline) içinde tamamlanmasını garanti eden deterministik zamanlayıcılı işletim sistemi (VxWorks, QNX, FreeRTOS, Zephyr, Linux PREEMPT_RT).

### S

- **SAR (Synthetic Aperture Radar — Yapay Açıklıklı Radar):** Platformun hareketinden yararlanarak sanal bir dev anten açıklığı oluşturan; bulut, yağmur ve karanlıktan etkilenmeden yüksek çözünürlüklü yer haritalaması ve hedef tespiti yapan radar teknolojisi.
- **SDR (Software-Defined Radio — Yazılım Tanımlı Radyo):** Modülasyon, filtreleme ve sinyal işleme katmanlarının sabit donanım yerine yazılım/FPGA üzerinde esnek biçimde tanımlandığı radyo mimarisi.
- **SEU / SEE (Single-Event Upset / Effect):** Yüksek irtifa veya uzay ortamında iyonlaştırıcı radyasyonun bellek veya FPGA hücresinde geçici bit çevirmesine yol açması olayı.
- **SINR (Signal-to-Interference-plus-Noise Ratio):** İstenen sinyal gücünün düşman karıştırma (interference) ve termal gürültü toplamına oranı; EH altında haberleşme ve radar başarımının ana göstergesidir.
- **SNN (Spiking Neural Network — Dürtüsel Sinir Ağı):** Biyolojik nöronlara benzer biçimde yalnızca eşik aşıldığında ayrık zamanlı dürtüler (*spikes*) üreten, olay tabanlı kameralar ve nöromorfik çiplerle ultra düşük güçte çalışan üçüncü nesil sinir ağı.
- **SQNR (Signal-to-Quantization-Noise Ratio):** Model niceleme (quantization) veya ADC örnekleme sürecinde orijinal sinyal gücünün niceleme hatası gücüne oranı (dB).
- **STANAG (Standardization Agreement):** NATO üyesi ülkeler arasında teknik, operasyonel ve lojistik birlikte çalışabilirliği sağlayan standart anlaşmalar bütünü (ör. STANAG 4586, 4609, 4676).
- **STFT (Short-Time Fourier Transform):** Zamanla değişen (durağan olmayan) RF sinyallerini kısa zaman pencerelerine bölerek zaman-frekans (şelale / *spectrogram*) düzleminde analiz eden dönüşüm.
- **SWaP-C (Size, Weight, Power and Cost):** Savunma platformlarının fiziksel hacim, kütle, elektriksel/termal güç ve birim maliyet kısıtlarını ifade eden temel sistem mühendisliği tasarım çerçevesi.
- **SWIR (Short-Wave Infrared — 0.9–1.7 µm):** Sis/pus penetrasyonu yüksek ve askeri lazer işaretleyicileri doğrudan görebilen kısa dalga kızılötesi görüntüleme bandı.

### T

- **TensorRT:** NVIDIA GPU'ları üzerinde derin öğrenme modellerini katman birleştirme (*layer fusion*), INT8/FP16 kalibrasyon ve donanıma özel çekirdek seçimiyle yüksek hızda koşturan çıkarım derleyicisi.
- **TRL (Technology Readiness Level — Teknoloji Hazırlık Seviyesi):** Bir teknolojinin temel ilkeden (TRL 1) laboratuvar doğrulamasına (TRL 4) ve gerçek muharebe/görev ortamında kanıtlanmasına (TRL 9) kadar olgunluğunu ölçen 9 kademeli ölçek.
- **TRN (Terrain-Referenced Navigation — Arazi Referanslı Seyrüsefer):** Radar/lazer altimetre veya optik görüntüleri yüklü sayısal yükseklik/uydu haritalarıyla (DEM) eşleştirerek GPS olmadan konum belirleyen seyrüsefer yöntemi.

### U

- **UAV / USV / UGV (İHA / İDA / İKA):** Sırasıyla İnsansız Hava Aracı, İnsansız Deniz Aracı ve İnsansız Kara Aracı platform sınıfları.
- **UCB1 (Upper Confidence Bound):** Çok kollu haydut (*Multi-Armed Bandit*) problemlerinde keşif (*exploration*) ile sömürü (*exploitation*) dengesini matematiksel güven aralığıyla kuran çevrimiçi öğrenme algoritması (Bilişsel EH taktik seçiminde kullanılır).

### V

- **V&V (Verification and Validation — Doğrulama ve Geçerleme):** *Verification* ("sistemi doğru inşa ettik mi?" — gereksinim ve standart uyumu) ve *Validation* ("doğru sistemi mi inşa ettik?" — gerçek saha görev etkinliği) süreçleri.
- **V-SLAM (Visual Simultaneous Localization and Mapping):** Kamera görüntülerindeki görsel öznitelikleri ve IMU verilerini birleştirerek GPS olmadan eşzamanlı konum kestirimi ve 3B çevre haritalaması yapan algoritma.

### W

- **Watchdog Timer (Bekçi Zamanlayıcı):** Gömülü yazılım kilitlendiğinde veya belirli sürede "hayattayım" sinyali (*heartbeat*) göndermediğinde sistemi otomatik olarak güvenli duruma alan veya yeniden başlatan bağımsız donanım sayacı.
- **WCET (Worst-Case Execution Time — En Kötü Durum Çalışma Süresi):** Bir yazılım görevinin olası tüm girdi ve donanım durumları altında alabileceği en uzun çalışma süresi; gerçek zamanlı sistemlerde görev son tarihini (`deadline`) aşmamalıdır.

### Z

- **Zero-Alloc (Sıfır Dinamik Bellek Tahsisi):** Gerçek zamanlı çalışma döngüsü başladıktan sonra `malloc`/`new` çağrısı yapmadan tüm tampon ve tensörlerin önceden ayrılmış sabit bellek havuzlarında işlenmesi prensibi.

---

## 📊 Açık Kaynak Veri Setleri Kütüphanesi

Savunma YZ araştırmalarında model geliştirme, kıyaslama (*benchmark*) ve ön eğitim (*pre-training*) için yaygın kullanılan açık kaynak veri setleri:

| Veri Seti | Alan / Modalite | Ölçek ve Özellikler | Savunma YZ Kullanımı |
| :--- | :--- | :--- | :--- |
| **VisDrone** | İHA / EO Görüntüleme | 10.000+ görüntü, 288 video klibi, 2.6M+ etiketli küçük nesne | İHA perspektifinden küçük hedef tespiti ve çoklu hedef takibi (MOT) |
| **DOTA (v1.0 / v2.0)** | Hava / Uydu EO | 11.268 yüksek çözünürlüklü görüntü, 1.79M+ **yönelimli (OBB)** kutu (uçak, gemi, araç, helikopter, depo) | Havadan ISR, yönelimli nesne tespiti (Oriented Object Detection) |
| **xView / xBD** | Uydu EO (0.3 m GSD) | 1M+ nesne örneği (60 sınıf); xBD'de afet/hasar tespiti | Stratejik uydu istihbaratı, muharebe hasar değerlendirmesi (BDA) |
| **FLIR Thermal ADAS** | Termal LWIR + EO | 26.000+ senkronize termal ve RGB kare | Gece/sis koşullarında termal tespit ve EO/IR sensör füzyonu |
| **LLVIP** | Eşleşmiş EO + LWIR | 15.488 piksel hizalı (*paired*) düşük ışık RGB–Termal görüntü | Çoklu spektral füzyon mimarileri ve gece yaya/hedef tespiti |
| **Anti-UAV / SIRST / IRSTD-1k** | Küçük Termal Hedef (IR) | Düşük SNR, arka plan karmaşalı, birkaç piksellik İHA ve nokta hedefler | Karşı-İHA (C-UAS), CFAR + derin öğrenme küçük hedef tespiti |
| **DeepSig RadioML (2016.10A / 2018.01A)** | RF / IQ Sinyalleri | 24 dijital/analog modülasyon, `-20 dB` ile `+30 dB` arası SNR, 2.5M+ sinyal çerçevesi | Otomatik modülasyon sınıflandırma (AMC), Bilişsel EH spektrum algılama |
| **TorchSig** | RF / Geniş Bant Sinyal | Programatik IQ sinyal üreteci ve geniş bant spektrum veri seti | Çoklu sinyal tespiti, karıştırma ve bozulma altında dayanıklı EH modelleri |
| **MSTAR / OpenSARShip** | SAR (Radar Görüntü) | Askeri kara araçları (tank, ZPT) ve deniz hedeflerinin SAR görüntüleri | Her hava koşulunda SAR Otomatik Hedef Tanıma (ATR) |
| **TorchGeo** | Çoklu-Spektral Uzaktan Algılama | PyTorch tabanlı coğrafi veri yükleyiciler ve uydu veri setleri koleksiyonu | Arazi sınıflandırma, TRN harita eşleştirme, değişiklik tespiti |

---

## 🎮 Simülatörler ve Dijital İkiz Platformları

| Platform | Odak Alanı | Öne Çıkan Teknik Özellikler | Savunma YZ Entegrasyonu |
| :--- | :--- | :--- | :--- |
| **Gazebo (Harmonic / Garden) + PX4 SITL** | İHA / İKA / Sürü Robotik | ROS 2 doğal köprüsü, fizik motoru, GPS/IMU/kamera/LiDAR sensör eklentileri | Donanım öncesi (SITL/HITL) otonomi, MAVLink offboard ve sürü testleri |
| **AirSim / Colosseum (Unreal Engine)** | Foto-gerçekçi İHA / İKA | Yüksek görsel gerçekçilik, hava durumu API'si (sis, kar, yağmur, kum fırtınası), derinlik/segmentasyon maskeleri | Sentetik EO/IR veri üretimi, V-SLAM ve zorlu hava koşullarında uçuş testi |
| **NVIDIA Isaac Sim / Omniverse** | Dijital İkiz & Çoklu-Robot | GPU hızlandırmalı PhysX, ışın izleme (RTX), sentetik veri üreteci (Replicator), paralel RL eğitimi | Binlerce paralel ajanla MARL eğitimi, sim-to-real alan rastgeleleştirme (*domain randomization*) |
| **VRX (Virtual RobotX)** | İnsansız Deniz Aracı (İDA) | Gazebo tabanlı hidrodinamik, dalga, rüzgâr ve denizcilik sensör simülasyonu | Otonom deniz gözetleme, engel sakınma (COLREGs) ve İDA sürü görevleri |
| **GNU Radio + RFNoC** | Bilişsel EH & SDR | Gerçek zamanlı IQ akış grafikleri, USRP/BladeRF donanım bağlantısı, Python/C++ özel bloklar | Spektrum algılama, FHSS atlama, STFT/CFAR ve RL tabanlı karşı tedbir prototipleme |
| **ns-3** | Taktik Ağ & Haberleşme | Paket düzeyinde ayrık olay simülatörü; MANET, LTE/5G, RF yayılım ve karıştırma modelleri | Kesintili taktik ağlarda (DDIL) sürü konsensüsü ve telemetri gecikme analizi |

---

## 🔬 Temel Araştırma Yönelimleri

SAYZEK Akademik Tez Programı (ATP) ve savunma sanayii Ar-Ge projelerinde yüksek etki potansiyeline sahip 6 öncelikli araştırma ekseni:

1. **SWaP-C Kısıtlı Uçta YZ ve Ortak Tasarım (Co-Design):**
   - Donanım farkındalıklı mimari arama (**HW-NAS**), yapılandırılmış budama (*structured pruning*) ve 4-bit/karma hassasiyetli niceleme (**Mixed-Precision QAT**).
   - Olay tabanlı kameralar (DVS) ile eşleşen ultra düşük güçlü **Dürtüsel Sinir Ağları (SNN)** ve FPGA/Versal AI Engine üzerinde mikrosaniye çıkarım.
2. **Bilişsel Elektronik Harp ve ISAC:**
   - Eğitim setinde bulunmayan yeni radar/haberleşme dalga şekillerini yakalayan **Açık Küme (Open-Set / OOD) RF Sınıflandırma**.
   - Kısmi gözlemlenebilir ortamda (POMDP) çevrimiçi pekiştirmeli öğrenme ile uyarlanabilir karıştırma (EA) ve frekans çevikliği (EP).
   - **ISAC** dalga şekilleriyle tek platformdan eşzamanlı algılama ve karıştırmaya dayanıklı haberleşme.
3. **GPS-Denied Seyrüsefer ve Dayanıklı Sürü Zekâsı:**
   - Gece/düşük doku koşullarında **Termal-Ataletsel Odometri (TIO)** ve uydu haritası eşleştirmeli **TRN**.
   - Yüksek paket kaybı, RF sessizliği (*EMCON*) ve düğüm kaybı altında çalışabilen Bizans hata toleranslı dağıtık görev atama (**CBBA**) ve **CTDE MARL**.
4. **Çoklu-Spektral EO/IR Füzyon ve Küçük Hedef Tespiti:**
   - Gündüz EO, LWIR ve SWIR akışlarını atmosferik bozulmaya göre uyarlamalı ağırlıklandıran **Cross-Modal Attention** füzyon ağları.
   - 3×3 piksel boyutundaki uzak mini/FPV İHA'ların yüksek arka plan karmaşasında düşük FAR ile tespiti ve kapalı döngü gimbal takibi.
5. **Kapalı Ağ (Air-Gapped) Taktik LLM ve Nöro-Sembolik C2:**
   - 3B–14B parametreli nicelenmiş (INT4/AWQ) yerel modellerle sıfır internet bağımlı doktrin RAG, otomatik OPORD üretimi ve çoklu-ajan harp oyunu simülasyonu.
   - Dil modellerinin ürettiği harekât önerilerini **SMT/Datalog** tabanlı deterministik ROE ve lojistik kısıt çözücüleriyle doğrulama.
6. **Sertifikalanabilir Savunma YZ (AI Assurance & V&V):**
   - EASA AI Concept Paper ve NATO PRU çerçevelerine uyumlu **Simplex Güvenlik Monitörleri**, fiziksel hasmane saldırılara karşı sertifikalı savunmalar ve ölçülebilir **WCET + OOD** güvence metrikleri.

---

### İlgili Dokümanlar

- [10. Savunma Standartları, Güvenlik ve Yapay Zekâ Doğrulama (V&V)](10-standards-safety-vv.md)
- [11. Gömülü Savunma Donanımı ve SWaP-C Saha Rehberi](11-hardware-swap-c-field-guide.md)
- [Geliştirici Olgunluk Modeli (Roadmap)](roadmap-maturity-model.md)
