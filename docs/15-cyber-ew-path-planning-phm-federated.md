# 15. Taktik Siber-EH IDS, 3B Tehdit Farkındalıklı Rota Planlama, Uçta Kestirimci Bakım (PHM) ve Byzantine Dayanıklı Federe Öğrenme

<p align="center">
  <img src="../assets/banner_cyber_fedavg.svg" alt="Cyber-EW IDS and Byzantine Federated AI Banner" width="100%" />
</p>

Bu doküman, **SAYZEK-ATP-PUSULA** mimarisinin **v1.5.0** neslinde sahaya sürülen dört kritik muharebe sahası dayanıklılık ve hayatta kalma katmanını tanımlar:

1. **Taktik Siber-EH & Sıfır-Güven MAVLink/DDS Saldırı Tespit Sistemi (`pusula.cyber_ew_ids`)** — CRC-16/CCITT bütünlük doğrulaması, tekrar (replay) saldırısı engelleme, Haversine tabanlı GNSS/GPS yanıltma (*spoofing*) kapısı ve kayan pencereli DoS taşma koruması.
2. **3B Tehdit Farkındalıklı Rota Planlama & DEM Radar Görüş Hattı Maskeleme (`pusula.path_planning`)** — Sayısal Yükseklik Modeli (DEM) üzerinde Bresenham ışın tıkanması (*ray occlusion*) ile radar kör noktalarının haritalanması ve 3B A* maliyet optimizasyonu.
3. **Uçta Kestirimci Bakım & Kalan Faydalı Ömür Kestirimi (`pusula.predictive_maintenance`)** — Çoklu sensör sağlık indeksi (*Health Index*) marjları, doğrusal/üstel RUL ekstrapolasyonu ve otonom `RTB_IMMEDIATE` karar kapısı.
4. **DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme (`pusula.federated_edge`)** — Koordinat bazlı *Trimmed-Mean* ve *Median* agregasyonu ile model zehirleme savunması ve INT8 yukarı bağlantı (*uplink*) sıkıştırması ile %75 bant genişliği tasarrufu.

---

## 📑 İçindekiler

1. [Taktik Siber-EH & Sıfır-Güven MAVLink/DDS IDS (`cyber_ew_ids.py`)](#1-taktik-siber-eh--sıfır-güven-mavlinkdds-ids-cyber_ew_idspy)
2. [3B Tehdit Farkındalıklı Rota Planlama & DEM Radar Görüş Hattı Maskeleme (`path_planning.py`)](#2-3b-tehdit-farkındalıklı-rota-planlama--dem-radar-görüş-hattı-maskeleme-path_planningpy)
3. [Uçta Kestirimci Bakım — PHM & RUL (`predictive_maintenance.py`)](#3-uçta-kestirimci-bakım--phm--rul-predictive_maintenancepy)
4. [DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme (`federated_edge.py`)](#4-dil-taktik-ağlarda-byzantine-dayanıklı-int8-federe-öğrenme-federated_edgepy)

---

## 1. Taktik Siber-EH & Sıfır-Güven MAVLink/DDS IDS (`cyber_ew_ids.py`)

### 1.1. Siber-Elektronik Harp Yakınsaması ve Sıfır-Güven Doktrini

Geleneksel askeri veri bağlarında RF katmanı (karıştırma/aldatma) ile siber katman (protokol enjeksiyonu, paket manipülasyonu, DoS) ayrı birimlerce ele alınırdı. Modern **Siber-EH (Cyber-EW)** harekât ortamında ise düşman, SDR tabanlı bir sahte yer kontrol istasyonu (GCS) üzerinden doğrudan **MAVLink v2** veya **ROS 2 DDS** veri yoluna sahte telemetri/komut çerçeveleri enjekte edebilir.

**Sıfır-Güven (Zero-Trust) Taktik Veri Yolu İlkesi:**
- RF demodülatörden çıkan hiçbir çerçeve, **kriptografik/bütünlük imzası, zaman-sıra tekilliği, hız sınırı ve kinematik tutarlılığı** doğrulanmadan uçuş kontrolcüsüne (FCC) veya görev bilgisayarına aktarılmaz.
- `pusula.cyber_ew_ids` modülü, [`pusula.telemetry.crc16_ccitt`](../src/pusula/telemetry.py) ile bit düzeyinde uyumlu çalışarak her gelen paketi dört ardışık deterministik güvenlik kapısından geçirir.

```mermaid
flowchart LR
    RX["RF / UDP / DDS Gelen Çerçeve"] --> G1{"1. CRC-16/CCITT\nBütünlük Kapısı"}
    G1 -->|"CRC Uyumsuz (Bit/Payload Tamper)"| A1["DROP + ALARM: TAMPER_DETECTED"]
    G1 -->|"CRC Geçerli"| G2{"2. Kayan Pencere\nDoS / Flood Sınırı"}
    G2 -->|"pps > Eşik"| A2["THROTTLE / DROP: DOS_FLOOD"]
    G2 -->|"Normal Debi"| G3{"3. Monotonik Sıra (seq)\n& Zaman Penceresi"}
    G3 -->|"Eski seq / Gecikmiş Δt"| A3["DROP + ALARM: REPLAY_ATTACK"]
    G3 -->|"Taze & Sıralı"| G4{"4. Haversine Kinematik\nGNSS Spoofing Kapısı"}
    G4 -->|"v_implied > v_max"| A4["QUARANTINE GNSS -> V-SLAM/TRN Devri"]
    G4 -->|"Fiziksel Tutarlı"| OK["ALLOW: Görev & Otopilot Veri Yoluna İlet"]
```

### 1.2. Dört Katmanlı Anomali ve Saldırı Tespit Matematiği

#### A. CRC-16/CCITT-FALSE Paket Manipülasyonu (Tamper) Tespiti
Her taktik telemetri çerçevesi (`MAGIC + VERSION + SYS_ID + SEQ + PAYLOAD`) ağ bayt sırasıyla (big-endian) paketlenir ve sonuna 16-bitlik **CRC-16/CCITT-FALSE** (polinom `0x1021`, başlangıç `0xFFFF`) eklenir. Alıcı tarafta yeniden hesaplanan sağlama toplamı paket sonundaki değerle örtüşmezse (`crc_calc != crc_recv`), RF kanal bozulması veya ortadaki adam (*MitM*) müdahalesi kesin olarak saptanır ve çerçeve işlenmeden reddedilir.

#### B. Tekrar Saldırısı (Replay Attack) Koruması
Saldırgan geçerli bir geçmiş paketi (geçerli CRC-16'sı ile birlikte) kaydedip saniyeler sonra yeniden yayınlayabilir. Bunu engellemek için her `sys_id` başına son kabul edilen sıra numarası $\text{seq}_{\text{last}}$ ve zaman damgası $t_{\text{last}}$ tutulur:

$$
\text{Geçerli Çerçeve} \iff \big(\text{seq}_k > \text{seq}_{\text{last}}\big) \;\land\; \big(|t_{\text{now}} - t_k| \le \Delta t_{\text{max\_skew}}\big)
$$

Sıra numarası geri sararsa ($\text{seq}_k \le \text{seq}_{\text{last}}$) veya zaman damgası izin verilen kayma penceresinin dışındaysa paket **Replay** olarak işaretlenir. (Paket sırasız gelişlere tolerans gerekiyorsa küçük bir $W_{\text{seq}}$ bitmaskeli pencere uygulanır.)

#### C. Haversine Formülü ile GNSS / GPS Yanıltma (Spoofing) Tespiti
Sahte GPS vericisi (*spoofer*) platformun alıcısına geçerli görünen ancak konum sıçraması yaratan NMEA/MAVLink koordinatları gönderir. Bir önceki doğrulanmış konum $(\phi_1, \lambda_1)$ (radyan) ile yeni bildirilen konum $(\phi_2, \lambda_2)$ arasındaki Dünya yüzeyi büyük daire (*great-circle*) mesafesi **Haversine denklemi** ile hesaplanır:

$$
a = \sin^2\!\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\!\left(\frac{\Delta\lambda}{2}\right)
$$

$$
d_{\text{horiz}} = 2 R_{\oplus} \cdot \operatorname{atan2}\!\left(\sqrt{a},\; \sqrt{1 - a}\right), \qquad R_{\oplus} = 6\,371\,000\text{ m}
$$

Dikey irtifa farkı $\Delta h = |h_2 - h_1|$ ile birleştirilen 3B yer değiştirme ve zımni hız:

$$
d_{3\text{D}} = \sqrt{d_{\text{horiz}}^2 + \Delta h^2}, \qquad v_{\text{implied}} = \frac{d_{3\text{D}}}{\max(\Delta t,\; \varepsilon)}
$$

Eğer $v_{\text{implied}} > v_{\text{platform\_max}} \cdot (1 + \eta_{\text{margin}})$ ise (örneğin seyir hızı $35\text{ m/s}$ olan bir İHA'da ani $450\text{ m/s}$ ışınlanma), IDS **`GPS_SPOOFING`** alarmı üretir ve sistemi otomatik olarak `pusula.swarm_autonomy.GPSDeniedEKF` + `pusula.terrain_nav.TerrainRelativeNavigator` yedek seyrüseferine geçirir.

#### D. Kayan Pencereli (Sliding-Window) DoS Taşma Koruması
Yüksek frekanslı sahte çerçeve taşması (*flood*), tek çekirdekli RTOS görevlerinde işlemci açlığına yol açar. Sabit uzunluklu $W_{\text{sec}}$ zaman penceresi içinde gelen paket zaman damgaları kuyrukta (*deque*) tutulur:

$$
\text{Rate}(t) = \frac{|\{t_i \in \mathcal{Q} : t - t_i \le W_{\text{sec}}\}|}{W_{\text{sec}}}
$$

Anlık paket hızı $\text{Rate}(t) > R_{\text{max\_pps}}$ eşiğini aştığında IDS **DoS Flood** durumuna geçer, önceliksiz telemetri akışını düşürür ve donanım/yazılım katmanında kaynak kısıtlama (*rate limiting*) uygular.

| Saldırı / Anomali Türü | Savunma Mekanizması | Tipik Tespit Eşiği | Otonom Müdahale |
| :--- | :--- | :--- | :--- |
| **Payload Tamper** | `CRC-16/CCITT-FALSE` doğrulaması | `crc_calc != crc_recv` (1 bit bile yakalanır) | Paketi düşür, tamper sayacını artır |
| **Replay Saldırısı** | Monotonik `seq` + `timestamp_ms` penceresi | `seq <= last_seq` veya `Δt > Δt_max` | Paketi reddet, olası sahte GCS uyarısı |
| **GPS / GNSS Spoofing** | Haversine 3B mesafe / zımni hız testi | $v_{\text{implied}} > v_{\max}$ (veya INS sapma eşiği) | GNSS karantinası + IMU/V-SLAM/TRN devri |
| **DoS / Veri Yolu Taşması** | Kayan pencereli paket hızı ölçümü | $\text{Rate}(t) > R_{\text{max\_pps}}$ | Hız sınırlama (*rate-limit*), kritik komut önceliği |

---

## 2. 3B Tehdit Farkındalıklı Rota Planlama & DEM Radar Görüş Hattı Maskeleme (`path_planning.py`)

<p align="center">
  <img src="../assets/banner_route_phm.svg" alt="3D Threat-Aware Routing and Edge PHM Banner" width="100%" />
</p>

### 2.1. Arazi Maskeleme Doktrini (Terrain-Masked Flight / NOE)

Düşman hava savunma radarları (SAM/ER) genellikle yüksek menzile sahiptir ancak **elektromanyetik dalgalar katı arazi kütlelerinin içinden geçemez** (VHF altı yer dalgaları hariç). **Arazi Maskeleme (Terrain Masking)** ve **Yeryüzü Kontur Uçuşu (Nap-of-the-Earth — NOE)** doktrini, İHA'nın doğrudan vadi tabanlarını ve sırt arkalarını kullanarak düşman radarlarının **Görüş Hattı (LOS — Line-of-Sight)** gölge bölgesinde kalmasını sağlar.

Bu sayede platform, radarın azami tespit menzili ($R_{\max}$) içinde dahi olsa fiziksel olarak aydınlatılamaz ve **erken tespit olasılığı ($P_d$) sıfıra indirgenir**.

### 2.2. Sayısal Yükseklik Modeli (DEM) Üzerinde Bresenham Işın Tıkanması (Ray Occlusion)

Bir radar vericisi $\mathbf{p}_r = (x_r, y_r, z_r)$ ile İHA'nın aday 3B düğümü $\mathbf{p}_u = (x_u, y_u, z_u)$ arasındaki görüş hattının arazi tarafından kesilip kesilmediğini belirlemek için DEM ızgarası üzerinde **2B/3B Bresenham çizgi taraması** (veya düzenli ışın örneklemesi) uygulanır.

Parametrik doğru denklemi $t \in (0, 1)$ için:

$$
x(t) = x_r + t(x_u - x_r), \qquad y(t) = y_r + t(y_u - y_r), \qquad z_{\text{ray}}(t) = z_r + t(z_u - z_r)
$$

Bresenham algoritması yalnızca tam sayı ızgara adımlarıyla $(i_k, j_k)$ ara hücreleri gezer (kayan noktalı bölme olmadan yüksek hız sağlar). Herhangi bir ara hücre $k \in \{1, \dots, M-1\}$ için DEM yer yüksekliği $z_{\text{DEM}}(i_k, j_k)$ ışın yüksekliğini geçiyorsa:

$$
\exists\, k \in \{1, \dots, M-1\} \quad \text{öyle ki} \quad z_{\text{DEM}}(i_k, j_k) \ge z_{\text{ray}}(t_k) + \Delta z_{\text{Fresnel}} \implies \text{Occluded}(\mathbf{p}_r, \mathbf{p}_u) = \text{True}
$$

- **Tıkanma Varsa (`Occluded = True`):** İHA radar gölgesindedir; ilgili radardan gelen tespit riski $0$ (veya yalnızca çoklu sıçrama/kırınım artığı) alınır.
- **Görüş Hattı Açıksa (`Occluded = False`):** Radar menzil denklemi gereği $R = \|\mathbf{p}_u - \mathbf{p}_r\|_2 \le R_{\text{radar}}$ ise tehdit yoğunluğu mesafe ile ters orantılı (ör. SNR $\propto 1/R^4$ veya yumuşak tehdit ağırlığı) olarak maliyet fonksiyonuna eklenir.

### 2.3. 3B A* Maliyet Fonksiyonu ve Kısıtlar

3B ızgara uzayında $(x, y, z_{\text{alt}})$ düğümleri üzerinde çalışan **3B A\*** planlayıcısı her komşu geçişi $(n \to n')$ için toplam maliyeti minimize eder:

$$
f(n') = g(n') + h(n'), \qquad g(n') = g(n) + C_{\text{step}}(n \to n')
$$

Adım maliyeti $C_{\text{step}}$, dört operasyonel bileşenin ağırlıklı toplamıdır:

$$
C_{\text{step}}(n \to n') = w_{\text{dist}} \cdot d_{3\text{D}}(n, n') + w_{\text{climb}} \cdot \max(0, \Delta z) + w_{\text{agl}} \cdot \Phi_{\text{AGL}}(n') + w_{\text{threat}} \cdot \sum_{r \in \mathcal{R}} \mathbf{1}_{\neg\text{Occluded}(r, n')} \cdot \Psi_r(n')
$$

Burada:
1. **$d_{3\text{D}}(n, n')$:** 26-komşuluk (veya yatay + dikey) Öklid adım mesafesi.
2. **$\max(0, \Delta z)$:** Tırmanma enerji cezası (pil/yakıt tüketimini ve akustik motor yükünü azaltır).
3. **$\Phi_{\text{AGL}}(n')$:** Yerden Yükseklik (*Above Ground Level*) güvenlik cezası. $\text{AGL} = z(n') - z_{\text{DEM}}(n') < h_{\min\_\text{safe}}$ ise geçiş **yasaklanır** (CFIT — *Controlled Flight Into Terrain* koruması).
4. **$\Psi_r(n')$:** Yalnızca radar görüş hattı açık olan ($\neg\text{Occluded}$) düğümlere uygulanan tehditExposure cezası; örneğin $\Psi_r(n') = \left(\frac{R_{\max,r}}{\max(R_r, R_{\min})}\right)^2$ veya sert SAM öldürme bölgesi (MEZ) bariyeri.

Sezgisel (*heuristic*) fonksiyon $h(n') = w_{\text{dist}} \cdot \|\mathbf{p}_{n'} - \mathbf{p}_{\text{goal}}\|_2$ kabul edilebilir (*admissible*) olduğu sürece en düşük risk-maliyetli rota deterministik olarak bulunur.

> [!TIP]
> **Modül Entegrasyonu:** `pusula.path_planning`, [`pusula.terrain_nav.generate_synthetic_dem`](../src/pusula/terrain_nav.py) ile üretilen sentetik DEM yükseklik haritalarını doğrudan tüketebilir. Üretilen 3B ara noktalar (*waypoints*), ardından [`pusula.roe_verifier.NeuroSymbolicROEVerifier`](../src/pusula/roe_verifier.py) üzerinden uçuşa yasak bölge (NFZ) kontrolüne sokulabilir.

---

## 3. Uçta Kestirimci Bakım — PHM & RUL (`predictive_maintenance.py`)

### 3.1. Muharebe Sahasında Reaktif Bakımdan Kestirimci Bakıma (CBM+ / PHM)

İnsansız platformlarda bir fırçasız motor rulmanının aşınması, LiPo/Li-Ion batarya hücresinin iç direncinin artması veya MEMS IMU sıcaklık sürüklenmesinin büyümesi görev ortasında ani düşüşe (*loss-of-control*) yol açabilir. **Uçta Kestirimci Bakım (PHM — Prognostics and Health Management)**, kritik alt sistemlerin sağlık durumunu gerçek zamanlı olarak hesaplayıp **Kalan Faydalı Ömür (RUL — Remaining Useful Life)** kestirimi yaparak İHA'yı kırım gerçekleşmeden üsse döndürür.

### 3.2. Çoklu Sensör Sağlık İndeksi (Health Index — HI) Marjları

Her izlenen sensör/alt sistem metriği $x_m(t)$ için nominal çalışma bandı $[x_m^{\text{nom}}, x_m^{\text{limit}}]$ tanımlanır. Normalize edilmiş bileşen sağlık marjı $s_m(t) \in [0, 1]$:

$$
s_m(t) = \text{clip}\!\left(1 - \frac{\max(0,\; x_m(t) - x_m^{\text{nom}})}{x_m^{\text{limit}} - x_m^{\text{nom}}},\; 0,\; 1\right)
$$

Tipik uçuş alt sistem metrikleri:
- **Tahrik / Motor:** Sargı sıcaklığı ($^\circ\text{C}$), faz akımı sapması, titreşim RMS ($g$).
- **Enerji / Batarya:** Yük altında gerilim çökmesi (*voltage sag*), hücre dengesizliği ($\Delta V_{\text{cell}}$), tahmini iç direnç ($R_{\text{int}}$).
- **Aviyonik / Sensör:** İşlemci termal marjı ($T_j$), IMU jiroskop gürültü tabanı / bias sapması.

Bileşen marjları kritik önem ağırlıkları $\alpha_m$ ($\sum \alpha_m = 1$) ve en zayıf halka (*bottleneck*) terimiyle bileşik **Sağlık İndeksi**ne ($H(t)$) dönüştürülür:

$$
H(t) = \gamma \cdot \min_m s_m(t) + (1 - \gamma) \cdot \sum_{m=1}^{M} \alpha_m s_m(t), \qquad \gamma \in [0.4, 0.7]
$$

Burada $\gamma$ katsayısı, tek bir kritik alt sistemin (ör. tek bir motorun aşırı ısınması) diğer sağlıklı bileşenler tarafından maskelenmesini önler.

### 3.3. Doğrusal ve Üstel RUL Ekstrapolasyonu

Son $K$ zaman adımındaki sağlık gözlemleri $\{(t_i, H_i)\}_{i=1}^K$ kullanılarak iki tamamlayıcı bozulma modeli üzerinden başarısızlık eşiği $H_{\text{fail}}$ (ör. `0.20` veya `0.30`) seviyesine kalan süre ($\text{RUL}$) kestirilir:

1. **Doğrusal Bozulma Ekstrapolasyonu (Kısa Ufuklu / Sabit Aşınma):**
   En küçük kareler doğrusal regresyonu ile bozulma eğimi $\hat{\beta} = -\frac{\text{Cov}(t, H)}{\text{Var}(t)}$ bulunur ($\hat{\beta} > 0$ bozulma yönü):
   $$
   \widehat{\text{RUL}}_{\text{lin}}(t) =
   \begin{cases}
   \dfrac{H(t) - H_{\text{fail}}}{\hat{\beta}}, & \hat{\beta} > \varepsilon \text{ ve } H(t) > H_{\text{fail}} \\
   0, & H(t) \le H_{\text{fail}} \\
   \infty \text{ (tavan değer)}, & \hat{\beta} \le \varepsilon
   \end{cases}
   $$

2. **Üstel Bozulma Ekstrapolasyonu (İvmelenen Yıpranma / Termal Kaçış):**
   Rulman yorulması ve batarya termal bozulması gibi süreçlerde hasar $D(t) = 1 - H(t)$ üstel olarak büyür: $D(t) = D_0 e^{\lambda t}$ (yani $\ln D(t) = \ln D_0 + \lambda t$). Doğrusal regresyon $\ln D(t)$ üzerinde kurularak bozulma hızı $\hat{\lambda} > 0$ elde edilir:
   $$
   \widehat{\text{RUL}}_{\text{exp}}(t) = \frac{1}{\hat{\lambda}} \ln\!\left(\frac{1 - H_{\text{fail}}}{1 - H(t)}\right)
   $$

> [!IMPORTANT]
> **Konservatif RUL Birleştirme:** Uçuş emniyeti açısından doğrusal ve üstel modellerden hangisi **daha erken arıza** öngörüyorsa ($\text{RUL}_{\text{safe}} = \min(\text{RUL}_{\text{lin}}, \text{RUL}_{\text{exp}})$) operasyonel karar kapısında o değer esas alınır.

### 3.4. Operasyonel Karar Kapısı ve `RTB_IMMEDIATE` Eşikleri

| Sağlık Durumu | Koşul (`Health Index` / `RUL`) | Otonom Platform Kararı | Sürü / C2 Etkisi |
| :--- | :--- | :--- | :--- |
| **`NOMINAL`** | $H(t) \ge 0.75$ ve $\text{RUL} > t_{\text{mission}}$ | Göreve tam performansla devam | Standart telemetri akışı |
| **`CAUTION`** | $0.55 \le H(t) < 0.75$ | İrtifa/hız zarfını daralt, sık telemetri | Bakım uyarısı (CBM+ kaydı) |
| **`RTB_PLANNED`** | $0.30 \le H(t) < 0.55$ veya $\text{RUL} < 1.5 \cdot t_{\text{return}}$ | Görevi devret, güvenli rotadan üsse dön | `DecentralizedConsensusAllocator` ile görev devri |
| **`RTB_IMMEDIATE`** | $H(t) \le 0.30$ veya $\text{RUL} \le t_{\text{return\_min}}$ | **Acil İptal & En Kısa Güvenli RTB / İniş** | Kritik alarm + otomatik yedek platform çağrısı |

---

## 4. DIL Taktik Ağlarda Byzantine Dayanıklı INT8 Federe Öğrenme (`federated_edge.py`)

### 4.1. DIL Ortamlar ve FedAvg'nin Zehirlenme Kırılganlığı

Sürü halindeki İHA/İKA/İDA platformları görev sırasında yeni kamuflaj desenleri, yeni radar modülasyonları veya lokal clutter profilleri gözlemler. Ham görüntü/IQ verisini merkeze göndermek hem **DIL (Disconnected, Intermittent, Limited-bandwidth)** taktik veri bağını tıkar hem de RF izini büyüterek OPSEC riski yaratır. **Federe Öğrenme (Federated Learning)** ile her uç düğüm yalnızca yerel ağırlık güncellemesini ($\Delta w_k$) paylaşır.

Ancak standart **FedAvg** algoritması:

$$
w^{(t+1)} = w^{(t)} + \sum_{k=1}^{K} \frac{n_k}{N} \Delta w_k^{(t)}
$$

**Byzantine hataya karşı sıfır dayanıklılığa sahiptir.** Sürüdeki $K$ düğümden **yalnızca bir tanesi ($f=1$)** düşman tarafından ele geçirilirse veya RF enjeksiyonuyla bozulursa, $\Delta w_{\text{byz}} = -10^4 \cdot \sum_{k \neq \text{byz}} \Delta w_k$ gibi tek bir kötücül vektör tüm küresel ortalamayı keyfi yöne çekerek modeli tamamen zehirler (*model poisoning*).

### 4.2. Koordinat Bazlı Byzantine-Dayanıklı Agregasyon Matematiği

`pusula.federated_edge`, her model parametresi/koordinatı $j \in \{1, \dots, d\}$ için aykırı ve kötücül güncellemeleri matematiksel olarak dışlayan iki deterministik operatör uygular:

#### 1. Koordinat Bazlı Medyan (*Coordinate-Wise Median*)
Her koordinat $j$ için $K$ düğümden gelen güncellemeler $\mathcal{U}_j = \{\Delta w_{1,j}, \dots, \Delta w_{K,j}\}$ bağımsız olarak sıralanır ve ortanca değer seçilir:

$$
\Delta w_{\text{agg}, j}^{\text{med}} = \text{median}\!\big(\Delta w_{1,j},\; \Delta w_{2,j},\; \dots,\; \Delta w_{K,j}\big)
$$

- **Kırılma Noktası (*Breakdown Point*):** Byzantine düğüm sayısı $f < \frac{K}{2}$ olduğu sürece (ör. $5$ düğümden $2$'si düşman kontrolünde olsa bile), kötücül sonsuz büyüklükteki vektörler küresel güncellemeyi saptıramaz.

#### 2. Koordinat Bazlı $\beta$-Kırpılmış Ortalama (*Coordinate-Wise Trimmed-Mean*)
Her koordinat $j$ için değerler küçükten büyüğe sıralanır: $\Delta w_{(1),j} \le \Delta w_{(2),j} \le \dots \le \Delta w_{(K),j}$. Kırpma oranı $\beta \in [0, 0.5)$ için $b = \lfloor \beta K \rfloor$ (en az beklenen Byzantine sayısı $b \ge f$ olacak şekilde) en küçük $b$ ve en büyük $b$ değer atılır, kalan $K - 2b$ değerin ortalaması alınır:

$$
\Delta w_{\text{agg}, j}^{\text{trim}} = \frac{1}{K - 2b} \sum_{k=b+1}^{K-b} \Delta w_{(k),j}
$$

| Agregasyon Yöntemi | $f$ Byzantine Düğüm Dayanımı | İstatistiksel Verimlilik (Temiz Ağda) | Hesaplama Karmaşıklığı |
| :--- | :--- | :--- | :--- |
| **Standart FedAvg** | **0** ($f=1$ ile çöker) | En yüksek (MMSE) | $O(K \cdot d)$ |
| **Koordinat Bazlı Median** | $f < K/2$ (Maksimum dayanım) | Orta (yalnızca tek merkez değeri kullanır) | $O(d \cdot K \log K)$ |
| **Koordinat Bazlı Trimmed-Mean** | $f \le b = \lfloor \beta K \rfloor < K/2$ | Yüksek ($K-2b$ dürüst düğümü korur) | $O(d \cdot K \log K)$ |

### 4.3. INT8 Yukarı Bağlantı (Uplink) Sıkıştırması (~%75 Bant Genişliği Azaltımı)

DIL taktik veri bağlarında (ör. `9.6 – 115.2 kbps` UHF/VHF veya düşük görev döngülü LPI bağları) her turda `FP32` (32-bit, parametre başına 4 bayt) ağırlık farkı göndermek mümkün değildir. `pusula.federated_edge`, [`pusula.edge_ai.quantize_tensor_int8`](../src/pusula/edge_ai.py) yaklaşımıyla yerel ağırlık farklarını **simetrik INT8** biçimine sıkıştırır:

$$
s = \frac{\max_j |\Delta w_j|}{127}, \qquad q_j = \text{clip}\!\left(\text{round}\!\left(\frac{\Delta w_j}{s}\right),\; -127,\; 127\right) \in \text{int8}
$$

Alıcı (küresel toplayıcı veya sürü lideri), 1 baytlık tamsayı dizisi $q$ ve tek bir 4 baytlık FP32 ölçek katsayısı $s$ üzerinden ağırlık farkını geri açar:

$$
\widehat{\Delta w}_j = q_j \cdot s
$$

**Bant Genişliği Kazancı:**
- $d$ parametreli bir model güncellemesi için:
  - **FP32 Aktarımı:** $4 d$ bayt
  - **INT8 Aktarımı:** $d + 4$ bayt (ölçek başlığı dâhil)
- Büyük/orta boyutlu tensörlerde ($d \gg 4$) sıkıştırma oranı:

$$
\text{Tasarruf Oranı} = 1 - \frac{d + 4}{4d} \approx 1 - \frac{1}{4} = \mathbf{75\%}
$$

Ek olarak, niceleme hatasının ($\mathbf{e}_k^{(t)} = \Delta w_k^{(t)} - \widehat{\Delta w}_k^{(t)}$) bir sonraki eğitim turundaki yerel gradyana eklenmesi (*error-feedback*) ile yakınsama kalitesi FP32 seviyesine yakın tutulur.

---

### Doğrulama ve Çalıştırma Referansı

```bash
# v1.5.0 modüllerine ait birim testleri ve uçtan uca örnekleri çalıştırma
pytest tests/ -v
python examples/14_cyber_ew_ids.py
python examples/15_threat_aware_path_planning.py
python examples/16_predictive_maintenance_phm.py
python examples/17_federated_edge_byzantine.py
```

> [!NOTE]
> Bu dokümanda açıklanan tüm algoritmalar, eşik değerleri ve protokol kurguları tamamen **kamuya açık akademik literatür ve sentetik simülasyon verileri** üzerine kuruludur. Sorumlu savunma yapay zekâsı ilkelerimiz için [SECURITY.md](../SECURITY.md) dosyasına başvurunuz.
