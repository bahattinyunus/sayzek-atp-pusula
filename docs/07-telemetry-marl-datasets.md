# 7. Taktik Telemetri, MARL Elektronik Koruma, Sentetik Çoklu-Hava EO/IR ve Olgunluk Matrisi

Bu teknik rehber, **SAYZEK-ATP-PUSULA** mimarisinde uç platformlardan muharebe sahası karar destek katmanına uzanan dört kritik mühendislik disiplinini bir araya getirir:

1. **Taktik Telemetri:** CRC-16 çerçeve bütünlüğü, Friis bağlantı bütçesi ve elektronik karıştırma altında SINR analizi.
2. **MARL Sürü İşbirliği ve Elektronik Koruma:** STFT şelale (waterfall) spektrum algılama ve bilişsel frekans çevikliği (FHSS).
3. **Sentetik Çoklu-Hava EO/IR Veri Seti Üretimi:** Zorlu atmosfer koşullarında sentetik görüntüleme ve **AP@0.5 / FAR** değerlendirme hattı.
4. **SAYZEK Geliştirici Olgunluk Değerlendirme Matrisi:** 6 eksenli sayısal puanlama ile Seviye 1 → Seviye 4 yol haritası.

---

## 1. Taktik Telemetri: CRC-16, Friis Bağlantı Bütçesi ve Karıştırma Altında SINR

Muharebe sahasında İHA/İKA/İDA platformları ile yer kontrol istasyonu (YKİ) veya sürü eşleri arasındaki RF veri bağı; mesafe kaybı, atmosferik zayıflama, çok yollu yayılım (multipath) ve düşman elektronik karıştırması (jamming) altında çalışır.

### 1.1. Taktik Telemetri Çerçeve Yapısı ve CRC-16/CCITT-FALSE Bütünlüğü

Her telemetri paketi, bozuk bitlerin otonomi döngüsüne (EKF, Gimbal PID, Sürü Konsensüsü) girmesini önlemek için deterministik bir başlık ve **CRC-16/CCITT-FALSE** (`poly = 0x1021`, `init = 0xFFFF`) sağlama toplamı taşır:

| Alan | Boyut (Bayt) | Açıklama |
| :--- | :---: | :--- |
| `SYNC` | 2 | Sabit çerçeve başlangıç işareti (`0xAA55`) |
| `SRC_ID / MSG_TYPE` | 2 | Platform kimliği ve mesaj türü (Durum, EO/IR İz, EH Uyarı) |
| `SEQ_NO` | 2 | Paket sıra numarası (kayıp/yeniden sıralama tespiti) |
| `PAYLOAD_LEN` | 1 | Yük uzunluğu (0–240 bayt) |
| `PAYLOAD` | $N$ | Sıkıştırılmış telemetri verisi (ör. konum, hız, batarya, SINR) |
| `CRC-16` | 2 | `SRC_ID..PAYLOAD` aralığı üzerinde `0x1021` CRC-16 sağlama toplamı |

> [!IMPORTANT]
> **Bütünlük vs. Yeniden İletim:** CRC-16 doğrulamasından geçemeyen gerçek zamanlı sensör/telemetri çerçeveleri derhâl düşürülmelidir (drop). ROS 2 DDS katmanında `BEST_EFFORT` QoS ile birlikte kullanıldığında, eski bir paketin tekrar gönderilmesini beklemek yerine en güncel çerçeve işlenir.

### 1.2. Friis Serbest Uzay Bağlantı Bütçesi (Link Budget)

Alıcı anten girişindeki yararlı sinyal gücü ($P_{rx}$, dBm), Friis yayılım denklemi ile hesaplanır:

$$P_{rx} = P_{tx} + G_{tx} + G_{rx} - L_{\text{FSPL}} - L_{\text{atm}} - L_{\text{sys}}$$

Burada serbest uzay yol kaybı ($L_{\text{FSPL}}$, dB), mesafe $d$ (metre), taşıyıcı frekans $f$ (Hz) ve ışık hızı $c = 3 \times 10^8\ \text{m/s}$ cinsinden:

$$L_{\text{FSPL}}(\text{dB}) = 20\log_{10}(d) + 20\log_{10}(f) + 20\log_{10}\left(\frac{4\pi}{c}\right)$$

Tipik bir taktik C-bant ($f = 5.0\ \text{GHz}$) veri bağı için bağlantı bütçesi örneği:

| Parametre | Değer | Birim |
| :--- | :---: | :--- |
| Verici Gücü ($P_{tx}$) | `30.0` (1 W) | dBm |
| Verici / Alıcı Anten Kazancı ($G_{tx} + G_{rx}$) | `6.0 + 9.0` | dBi |
| Menzil ($d = 10\ \text{km}$) Serbest Uzay Kaybı ($L_{\text{FSPL}}$) | `126.4` | dB |
| Atmosferik ve Sistem Kayıpları ($L_{\text{atm}} + L_{\text{sys}}$) | `3.5` | dB |
| **Alınan Sinyal Gücü ($P_{rx}$)** | **`-84.9`** | **dBm** |

### 1.3. Elektronik Karıştırma Altında SINR ve Kanal Kapasitesi

Düşman karıştırıcı (jammer) alıcı bant genişliği $B$ içine $J_{rx}$ (Watt) gücünde girişim enjekte ettiğinde, bağlantı kalitesi artık SNR değil **SINR (Signal-to-Interference-plus-Noise Ratio)** ile belirlenir:

$$\text{SINR}_{\text{lin}} = \frac{P_{rx,\text{W}}}{k_B T_0 F B + J_{rx,\text{W}}}, \qquad \text{SINR}_{\text{dB}} = 10\log_{10}(\text{SINR}_{\text{lin}})$$

Burada $N_0 = k_B T_0 F$ termal gürültü güç spektral yoğunluğu ($-174\ \text{dBm/Hz} + \text{NF}_{\text{dB}}$) değeridir. Shannon-Hartley teoremine göre karıştırma altındaki kuramsal veri hızı sınırı:

$$C = B \log_2\left(1 + \text{SINR}_{\text{lin}}\right)$$

- **$\text{SINR} \ge 12\ \text{dB}$:** Yüksek veri hızlı EO/IR video + tam telemetri akışı (QPSK/16-QAM).
- **$3\ \text{dB} \le \text{SINR} < 12\ \text{dB}$:** Düşük bit hızlı sıkıştırılmış telemetri ve hedef koordinat paketleri (BPSK + yüksek kodlama kazancı).
- **$\text{SINR} < 3\ \text{dB}$:** Link kopma eşiği; platform otonom olarak **frekans çevikliği (FHSS)** veya **GPS/RF-Denied yerel otonomi** moduna (`GPSDeniedEKF`) geçmelidir.

---

## 2. MARL Sürü İşbirliği ve Elektronik Koruma (STFT Waterfall + Frekans Çevikliği)

Tek bir platformun RF spektrumunu izlemesi kısıtlıdır; ancak bir sürüdeki birden fazla ajan yerel spektrum gözlemlerini birleştirerek düşman karıştırıcıya karşı **Elektronik Koruma (EP — Electronic Protection)** sağlayabilir.

### 2.1. STFT Şelale (Waterfall) Spektrogram Analizi

Yazılım Tanımlı Radyo (SDR) üzerinden alınan karmaşık taban bandı IQ örnekleri $x[n]$, kayan bir pencere $w[n]$ (ör. Hann penceresi) ile **Kısa Zamanlı Fourier Dönüşümü (STFT)** işleminden geçirilerek zaman-frekans şelale matrisi oluşturulur:

$$X[m, k] = \sum_{n=0}^{N-1} x[n + mH]\, w[n]\, e^{-j\frac{2\pi}{N}kn}, \qquad S_{\text{dB}}[m, k] = 20\log_{10}\left(|X[m, k]| + \epsilon\right)$$

Şelale matrisi $S_{\text{dB}}[m, k]$ üzerinden anlık olarak şu tehdit örüntüleri ayrıştırılır:
- **Dar Bant Karıştırıcı (Spot Jammer):** Belirli bir $k^*$ frekans kutusunda zaman boyunca sürekli yüksek enerji çizgisi.
- **Süpürmeli Karıştırıcı (Sweep/Chirp Jammer):** Zaman-frekans düzleminde diyagonal iz bırakan hareketli darbe.
- **Geniş Bant Baraj Karıştırıcı (Barrage Jammer):** Tüm kanallarda gürültü tabanının yükselmesi (düşük SINR, yüksek spektral düzlemsellik).

### 2.2. MARL Tabanlı İşbirlikçi Frekans Çevikliği (CTDE Mimarisi)

Sürü ajanları, kısmi gözlemlenebilir **Dec-POMDP** ortamında **Merkezi Eğitim, Merkeziyetsiz İcra (CTDE — Centralized Training, Decentralized Execution)** yaklaşımıyla eğitilir:

- **Yerel Gözlem ($o_i^t$):** Ajan $i$'nin kendi STFT kanal enerji vektörü, son paket teslim oranı (PDR), mevcut SINR ve komşu ajanlardan alınan son kanal durumu.
- **Eylem ($a_i^t$):** Sonraki zaman dilimi için seçilecek RF alt kanalı $c \in \{1, \dots, K\}$ ve iletim güç kademesi $p \in \{P_{\text{düşük}}, P_{\text{orta}}, P_{\text{yüksek}}\}$ (LPI/LPD — düşük tespit edilme olasılığı için güç kısıtı).
- **Ortak Ödül ($r^t$):**

$$r^t = \alpha \cdot \overline{\text{SINR}}^t - \beta \cdot N_{\text{çarpışma}}^t - \gamma \cdot N_{\text{karıştırılan}}^t - \lambda \cdot \overline{P}_{tx}^t$$

```mermaid
flowchart LR
    SDR["SDR IQ Akışı\n(x[n])"] --> STFT["STFT Şelale Matrisi\n(Zaman-Frekans Enerji)"]
    STFT --> DET["Tehdit & Karıştırıcı\nSınıflandırıcı"]
    DET --> MARL["MARL Politika Ağı\n(Merkeziyetsiz İcra)"]
    PEER["Komşu Sürü Ajanları\n(Sıkıştırılmış Kanal Durumu)"] --> MARL
    MARL --> FHSS["Frekans Çevikliği (FHSS)\n+ LPI Güç Kontrolü"]
    FHSS --> LINK["Taktik Veri Bağı\n(CRC-16 + SINR Geri Besleme)"]
    LINK --> MARL
```

Bu yapı `pusula.cognitive_ew` ve `pusula.mission_sim` modüllerindeki kör spektrum analizi, RL karşı tedbir ve sürü görev simülasyonu bileşenleriyle doğrudan örtüşür.

---

## 3. Sentetik Çoklu-Hava EO/IR Veri Seti Üretimi ve AP@0.5 / FAR Değerlendirmesi

Savunma sahasında gerçek hedef verileri (kamuflajlı zırhlı araç, düşük termal izli mini-İHA, sis altında deniz aracı) hem gizlilik hem de nadirlik nedeniyle sınırlıdır. Bu nedenle kontrollü **çoklu-hava sentetik EO/IR veri seti** üretimi zorunludur.

### 3.1. Fizik Tabanlı Çoklu-Hava EO/IR Bozulma Modeli

Sentetik sahne üreteci (`SyntheticBattlefieldGenerator`), aynı geometrik hedef maskesi için eş zamanlı EO (görünür bant) ve IR (LWIR 8–14 µm) kareleri üretirken atmosferik zayıflamayı **Beer-Lambert yasası** yaklaşımıyla modeller:

$$I_{\text{gözlenen}}(x, y) = I_{\text{sahne}}(x, y)\, e^{-\sigma_{\text{atm}} d} + A_{\text{hava}}\left(1 - e^{-\sigma_{\text{atm}} d}\right) + \eta_{\text{sensör}}$$

| Hava / Çevre Koşulu | EO Kontrast Etkisi | IR (Termal) Etki | Füzyon Stratejisi (`fuse_eo_ir`) |
| :--- | :--- | :--- | :--- |
| **Açık Gündüz (`clear_day`)** | Yüksek yapısal detay | Orta/yüksek kontrast | Dengeli ağırlık ($w_{\text{EO}} \approx 0.55$, $w_{\text{IR}} \approx 0.45$) |
| **Sisli Gece (`foggy_night`)** | Çok düşük sinyal, yüksek saçılım | Güçlü termal imza | IR baskın füzyon ($w_{\text{IR}} \ge 0.75$) |
| **Yağmur / Toz Fırtınası (`rain_dust`)** | Hareket bulanıklığı + damla gürültüsü | Hafif termal sönümleme | Adaptif yerel varyans tabanlı füzyon |
| **Yüksek Termal Arka Plan (`hot_clutter`)** | Net kenar/şekil bilgisi | Zemin ısınması nedeniyle düşük SNR | EO yapısal kenar + IR sıcaklık farkı |

### 3.2. AP@0.5 ve Yanlış Alarm Oranı (FAR) Değerlendirme Protokolü

Sivil bilgisayarla görme kıyaslamaları çoğunlukla yalnızca mAP odaklıdır. Savunma hedefleme sistemlerinde ise **yanlış alarm oranı (FAR)** en az tespit duyarlılığı kadar kritiktir; çünkü yüksek FAR, gimbal kilitlenmesinin sahte hedeflere sapmasına ve operatör/C2 bilişsel yükünün artmasına yol açar.

1. **IoU (Intersection over Union) Eşleştirme:** Tahmin edilen sınırlayıcı kutu $B_p$ ile gerçek etiket $B_{gt}$ arasındaki örtüşme $\text{IoU} = \frac{|B_p \cap B_{gt}|}{|B_p \cup B_{gt}|} \ge 0.50$ ise **Doğru Pozitif (TP)**, aksi hâlde **Yanlış Pozitif (FP)** sayılır.
2. **AP@0.5 (Average Precision @ IoU=0.50):** Güven skoruna göre sıralanmış tahminlerin Precision-Recall eğrisi altında kalan alan:

$$\text{AP@0.5} = \int_{0}^{1} p_{\text{interp}}(r)\, dr$$

3. **FAR (False Alarm Rate) / FPPI (False Positives Per Image):**

$$\text{FPPI} = \frac{\text{FP}}{N_{\text{kare}}}, \qquad \text{FAR} = \frac{\text{FP}}{\text{FP} + \text{TN}}$$

> [!TIP]
> **Saha Kabul Kriteri Önerisi:** Küçük hedef tespiti (`SmallObjectDetector`) ve çoklu-kare takip (`KalmanTargetTracker`) hattında yalnızca tek karelik `AP@0.5` değerine bakmayın; aynı zamanda 3-of-5 kare iz doğrulaması sonrasında **FPPI < 0.05** (20 karede 1'den az yanlış alarm) hedefini doğrulayın.

---

## 4. SAYZEK Geliştirici Olgunluk Değerlendirme Matrisi

`pusula.maturity_assessment` modülü, bir geliştiricinin 6 savunma YZ eksenindeki 0–100 arası yetkinlik puanlarını nesnel olarak değerlendirir ve **Seviye 1 → Seviye 4** olgunluk raporunu üretir.

### 4.1. Seviye Sınıflandırma Ölçeği

| Genel Puan Aralığı | Seviye | Rol Ünvanı | Temel Sorumluluk Odağı |
| :---: | :---: | :--- | :--- |
| `0.00 – 39.99` | **Seviye 1** | Araştırmacı | Python/PyTorch prototipleme, veri seti hazırlama ve temel model eğitimi |
| `40.00 – 64.99` | **Seviye 2** | Gömülü Yapay Zekâ Mühendisi | INT8/FP16 niceleme, SWaP-C Pareto optimizasyonu, sıfır tahsisli C++17 & RTOS |
| `65.00 – 84.99` | **Seviye 3** | Sistem Entegratörü | ROS 2 DDS QoS, PX4/MAVLink Offboard kontrol, sensör füzyonu ve GPS-Denied EKF |
| `85.00 – 100.00` | **Seviye 4** | Sistem Mimarı | Merkeziyetsiz sürü konsensüsü, bilişsel EH/EP ve kapalı ağ C2 mimarisi |

### 4.2. 6 Eksen ve `pusula` Modül Eşleme Matrisi

| Eksen Anahtarı | Yetkinlik Alanı | Önerilen `pusula` Modülleri |
| :--- | :--- | :--- |
| `edge_swap_c` | Uçta Bilişim (Edge-AI) ve SWaP-C Optimizasyonu | `pusula.edge_ai`, `pusula.benchmarks` |
| `cpp_rtos` | C++17 Gerçek Zamanlı Sistemler ve RTOS | `cpp/edge_rt_demo.cpp`, `pusula.edge_ai` |
| `cognitive_ew` | Bilişsel Elektronik Harp ve RF Spektrum | `pusula.cognitive_ew`, `pusula.mission_sim` |
| `swarm_vslam` | Sürü Zekâsı, ROS 2 ve GPS-Denied V-SLAM | `pusula.swarm_autonomy`, `ros2/pusula_autonomy_node.py` |
| `eo_ir_targeting` | EO/IR Sensör Füzyonu ve Hedefleme | `pusula.eo_ir_targeting`, `pusula.opord` |
| `air_gapped_c2` | Kapalı Ağ (Air-Gapped) C2 ve Sentetik Veri | `pusula.tactical_dss`, `pusula.opord` |

### 4.3. Programatik Kullanım Örneği

```python
from pusula.maturity_assessment import CompetencyProfile, MaturityAssessor

profil = CompetencyProfile(
    edge_swap_c=72.0,
    cpp_rtos=58.0,
    cognitive_ew=45.0,
    swarm_vslam=80.0,
    eo_ir_targeting=76.0,
    air_gapped_c2=68.0,
)

assessor = MaturityAssessor()
rapor = assessor.evaluate(profil)

print(f"Seviye {rapor.level}: {rapor.role_title} ({rapor.overall_score:.2f}/100)")
print("Önerilen modüller:", rapor.recommended_modules)
print(rapor.to_markdown())
```

---

## İlgili Kaynaklar

- [Geliştirici Olgunluk Modeli (Seviye 1 → 4)](roadmap-maturity-model.md)
- [2. Bilişsel Elektronik Harp](02-cognitive-ew.md)
- [4. Elektro-Optik (EO/IR) Hedefleme](04-eo-ir-targeting.md)
- [6. ROS 2, MAVLink ve Docker Uç Dağıtım Rehberi](06-ros2-mavlink-deployment.md)
