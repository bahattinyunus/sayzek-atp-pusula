# 13. Katmanlı Anti-İHA (Counter-UAS), Denizde Otonom İDA Sürüleri (COLREGs) ve Hasmane Dayanıklılık Doktrini

Bu doküman, **SAYZEK-ATP-PUSULA** mimarisi kapsamında modern asimetrik tehditlere karşı geliştirilen **Katmanlı Anti-İHA (C-UAS)** sistemlerini, deniz harekât sahasında **İnsansız Deniz Aracı (İDA / USV)** sürülerinin **COLREGs** uyumlu otonom seyrüseferini ve yapay zekâ sensör zincirini **hasmane saldırılara (adversarial attacks)** karşı koruyan **Mahalanobis OOD Güvenlik Duvarı** tasarımını tanımlar.

---

## 1. Katmanlı Anti-İHA (Counter-UAS) Mimarisi

Mikro, mini ve taktik sınıf İHA sürüleri; düşük radar kesit alanı (RCS < 0.01 m²), düşük termal iz ve alçak irtifa uçuş profilleri nedeniyle tek bir sensör modalitesi ile güvenilir biçimde tespit edilemez. Bu nedenle modern C-UAS doktrini, **çoklu sensör Bayesian füzyonu**, **kademeli yumuşak/sert öldürme (soft-kill / hard-kill) efektör katmanları** ve **deterministik Angajman Kuralları (ROE) güvenlik kapısı** üzerine kuruludur.

### 1.1. Çoklu Sensör Bayesian Füzyon Mimarisi

Dört tamamlayıcı algılama katmanı ortak bir zaman damgası (PTP/IEEE-1588) ve ortak koordinat çerçevesinde (ENU) birleştirilir:

| Sensör Katmanı | Etkin Menzil | Güçlü Yönü | Zayıf Yönü |
| :--- | :--- | :--- | :--- |
| **X/Ku-Bant Mikro-Doppler Radar** | 3 – 10 km | Her hava koşulunda 3B iz, pervane mikro-Doppler imzası | Şehir içi çoklu yansıma (clutter), kuş/İHA karışması |
| **Pasif RF Spektrum Algılayıcı (DF/TDOA)** | 2 – 8 km | Sıfır yayın (LPI), kumanda/telemetri protokolü parmak izi | Tam otonom RF-sessiz (EMCON) İHA'lara karşı kör |
| **Akustik Dizi (Beamforming)** | 0.2 – 0.8 km | Görüş hattı (NLOS) gerektirmeden pervane harmonik tespiti | Rüzgâr ve ortam gürültüsüne yüksek duyarlılık |
| **EO/IR Gimbal (MWIR + Dar Açı EO)** | 1 – 5 km | Görsel doğrulama (PID), faydalı yük ve mühimmat teşhisi | Sis, yoğun yağış ve dar görüş alanı (FOV) |

Her bir iz (track) $k$ için tehdit hipotezi $H_1$ (Düşman İHA) ve boş hipotez $H_0$ (Kuş / Gürültü / Dost) arasındaki **log-olasılık oranı (Log-Odds Ratio)** Bayesian ardıl güncelleme ile hesaplanır:

$$
L_t(H_1) = L_{t-1}(H_1) + \sum_{s \in \{\text{Radar, RF, Akustik, EO/IR}\}} w_s \cdot \ln \frac{P(z_t^{(s)} \mid H_1)}{P(z_t^{(s)} \mid H_0)}
$$

Burada $w_s \in [0, 1]$, anlık çevre koşullarına (yağış, RF karıştırma yoğunluğu, arka plan akustik tabanı) göre uyarlanan sensör güven ağırlığıdır. Ardıl olasılık $P(H_1 \mid Z_{1:t}) = \sigma(L_t(H_1))$ değeri, tekil bir sensörün yanlış alarm (false positive) üretmesi durumunda dahi diğer modalitelerin negatif kanıtlarıyla dengelenir.

### 1.2. Katmanlı Efektör Mimarisi ve ROE Güvenlik Kapısı

```mermaid
flowchart TD
    S1["Mikro-Doppler Radar (3-10 km)"] --> FUS["Bayesian Çoklu Sensör Füzyonu (Log-Odds + EKF İzleme)"]
    S2["Pasif RF / TDOA Algılayıcı (2-8 km)"] --> FUS
    S3["Akustik Dizi (0.2-0.8 km)"] --> FUS
    S4["EO/IR Gimbal + Küçük Nesne Tespiti"] --> FUS

    FUS --> OOD["Mahalanobis OOD & Hasmane Güvenlik Duvarı"]
    OOD -->|"OOD / Spoofing Şüphesi"| SAFE["Güvenli Mod: Sensör İzolasyonu & Operatör Uyarısı"]
    OOD -->|"Doğrulanmış İz (PID)"| ROE["Neuro-Symbolic ROE Doğrulayıcı (RULE-01..05)"]

    ROE -->|"Sivil Bölge / Yüksek Tali Hasar"| DENY["ANGAJMAN REDDİ (DENIED)"]
    ROE -->|"Dış Katman (1.5-5 km) - Otonom İzinli"| SOFT["Soft-Kill: Yönlü RF Karıştırma / GNSS Yanıltma / Siber Devralma"]
    ROE -->|"İç Katman (< 1.5 km) - HITL Zorunlu"| HITL["İnsan-Döngüde (HITL) Komutan Onayı"]

    HITL -->|"Onaylandı"| HARD["Hard-Kill: Yönlendirilmiş Enerji (HEL/HPM) / 35mm AHEAD / Önleyici İHA"]
    HITL -->|"Reddedildi / Zaman Aşımı"| TRACK["Pasif Takip ve Kaçınma Bildirimi"]
```

### 1.3. Yumuşak ve Sert Öldürme (Soft-Kill / Hard-Kill) Katmanları

1. **Katman 1 — Elektronik Taarruz / Soft-Kill (1.5 – 5 km):**
   - Dar hüzmeli faz dizili anten (AESA) ile sadece hedef azimut/yükseliş konisine yönlendirilen **C2/video bağı karıştırması** (dost haberleşmeyi korur).
   - **Protokol-farkında siber devralma (RF Cyber Takeover):** Bilinen İHA kontrol protokollerinde güvenli iniş komutu enjeksiyonu; kentsel alanlarda düşen enkaz riskini sıfıra indirir.
2. **Katman 2 — Yönlendirilmiş Enerji / HPM & HEL (0.5 – 2 km):**
   - **Yüksek Güçlü Mikrodalga (HPM):** Çoklu sürü saldırılarında geniş koni içinde İHA aviyoniklerini tek atımda devre dışı bırakır; atış başına maliyet düşüktür.
   - **Yüksek Enerjili Lazer (HEL):** Optik takip kilidi altında termal yapısal tahribat sağlar; atmosferik sönümleme nedeniyle EO/IR kilidi zorunludur.
3. **Katman 3 — Kinetik Son Savunma / Hard-Kill (< 1.5 km):**
   - Programlanabilir parçacıklı mühimmat (35 mm AHEAD/ATOM) ve otonom kinetik önleyici (interceptor) İHA'lar.
   - **ROE Güvenliği (`NeuroSymbolicROEVerifier`):** Her türlü kinetik ve yüksek enerjili angajman `RULE-01` (sivil yasak bölgesi), `RULE-04` (tali hasar eşiği) ve `RULE-05` (zorunlu İnsan-Döngüde / HITL onayı) kapısından geçmeden tetiklenemez.

---

## 2. Denizde Otonom İDA (USV) Sürüleri ve COLREGs Uyumu

İnsansız Deniz Araçları (İDA / USV), liman güvenliği, suüstü harbi (ASuW), denizaltı savunma harbi (ASW) ve mayın karşı tedbirleri (MCM) görevlerinde sürü halinde icra edilir. Sivil deniz trafiğinin yoğun olduğu boğazlar ve kıyı sularında (littoral waters), İDA sürülerinin **Uluslararası Denizde Çatışmayı Önleme Tüzüğü (COLREGs)** kurallarına deterministik olarak uyması yasal ve operasyonel zorunluluktur.

### 2.1. CPA / TCPA Çatışma Riski Kinematiği

Öz platform konumu $\mathbf{p}_o$, hız vektörü $\mathbf{v}_o$; hedef gemi (AIS + deniz radarı + EO/IR füzyonlu) konumu $\mathbf{p}_t$, hız vektörü $\mathbf{v}_t$ olsun. Bağıl konum $\mathbf{r} = \mathbf{p}_t - \mathbf{p}_o$ ve bağıl hız $\mathbf{v}_r = \mathbf{v}_t - \mathbf{v}_o$ tanımlandığında, **En Yakın Yaklaşma Zamanı (TCPA)** ve **En Yakın Yaklaşma Mesafesi (CPA)**:

$$
\text{TCPA} = -\frac{\mathbf{r} \cdot \mathbf{v}_r}{\|\mathbf{v}_r\|^2 + \varepsilon}, \qquad
\text{CPA} = \left\| \mathbf{r} + \max(0, \text{TCPA}) \cdot \mathbf{v}_r \right\|
$$

- $\text{TCPA} > 0$ ve $\text{CPA} < D_{\text{emniyet}}$ (ör. $D_{\text{emniyet}} = 250\text{ m}$) koşulu sağlandığında çatışma önleme (CA) durumu tetiklenir.
- Çoklu gemi senaryolarında sürü lideri veya dağıtık konsensüs planlayıcısı, hız engelleri (Velocity Obstacles — VO) uzayında COLREGs kısıtlarını sağlayan en düşük maliyetli rota ve sürat değişimini seçer.

### 2.2. COLREGs Kuralları 13, 14 ve 15 Uygulama Matrisi

| COLREGs Kuralı | Karşılaşma Geometrisi (Bağıl Kerteriz $\beta$) | İDA Sürüsünün Zorunlu Manevrası |
| :--- | :--- | :--- |
| **Kural 13 — Yetişme (Overtaking)** | Hedefin kıç feneri sektöründe ($112.5^\circ < \beta_{\text{hedef}} < 247.5^\circ$) yaklaşma | Yetişen İDA yol veren (give-way) teknedir; güvenli mesafeden sancak veya iskeleden geçer, yetişilenin önünü kesmez. |
| **Kural 14 — Pruva Pruvaya (Head-On)** | Karşılıklı pruva açısı ($|\beta| \le 6^\circ$ veya $354^\circ \le \beta$) | Her iki tekne **sancağa (starboard)** dönerek iskele-iskeleye (port-to-port) güvenli geçiş sağlar. |
| **Kural 15 — Aykırı Geçiş (Crossing)** | Diğer tekne İDA'nın sancak bordasından ($6^\circ < \beta \le 112.5^\circ$) yaklaşıyorsa | İDA yol verendir: **sancağa** rota değiştirerek hedef teknenin kıçından geçer veya sürat düşürür; hedef iskeleden geliyorsa rota/sürat korunur (stand-on) ancak çarpışma kaçınılmazsa Kural 17 acil kaçınma devreye girer. |

### 2.3. Deniz Durumu (Sea State) ve Akıntı Telafisi

Deniz ortamında İDA kontrolcüsü, salt kinematik değil **hidrodinamik bozucuları** da içermelidir:

1. **Akıntı ve Rüzgâr Sürüklenme Telafisi (ILOS — Integral Line-of-Sight):**
   - Yanal sürüklenme (crab angle) $\beta_c$, GPS/INS hız vektörü ile pusula pruvası arasındaki farktan kestirilir: $\psi_{\text{hedef}} = \gamma_p - \arctan\left(\frac{y_e + \sigma y_{\text{int}}}{\Delta}\right)$.
   - Boğazlarda 3–6 knot akıntıya karşı sürü formasyon geometrisinin (kama, hat, çevre koruma) bozulmaması için ortak akıntı vektörü sürü içi telemetri ile paylaşılır.
2. **Deniz Durumu (Douglas Sea State 3–5) ve Sensör Stabilizasyonu:**
   - Dalga periyodu kaynaklı yalpa (roll) ve baş-kıç vurma (pitch) hareketleri, deniz radarı deniz dönüşü (sea clutter) gürültüsünü artırır; bu etki CFAR (Constant False Alarm Rate) uyarlamalı eşikleme ve IMU-destekli gimbal ufuk kilidiyle bastırılır.
   - Yüksek deniz durumunda yakıt/batarya tüketimi ve itki kavitasyonu arttığından, sürat üst sınırı deniz durumuna bağlı olarak dinamik kısıtlanır.

---

## 3. Hasmane Dayanıklılık (Adversarial Resilience) ve Mahalanobis OOD Güvenlik Duvarı

Yapay zekâ tabanlı askeri algılama sistemleri, yalnızca doğal gürültüye değil, düşman tarafından kasıtlı tasarlanmış **fiziksel ve elektromanyetik aldatmalara** karşı da dayanıklı olmalıdır.

### 3.1. Tehdit Vektörleri: Adversarial Patch ve RF Spoofing

1. **Fiziksel Hasmane Yamalar (Adversarial Patches — EO & Termal):**
   - Zırhlı araç veya İHA gövdesi üzerine yerleştirilen yüksek kontrastlı desenler veya düşük emisyonlu termal (MWIR/LWIR) şeritler, CNN/ViT tabanlı nesne tespit modellerinde **yanlış negatif (gizleme / evasion)** veya **yanlış sınıflandırma (dost/sivil etiketi üretme)** oluşturabilir.
   - **Karşı Tedbirler:** Çoklu spektral çapraz doğrulama (EO + MWIR + Radar kinematik tutarlılığı), girdi dönüşüm savunmaları (rastgele kırpma/ölçekleme, JPEG/frekans süzgeci) ve hasmane eğitim (PGD adversarial training).
2. **RF Spoofing ve GNSS Yanıltma (Meaconing / Deceptive Jamming):**
   - Sahte AIS yayınları ("hayalet gemi"), sahte GNSS efemeris sinyalleri veya sahte C2/radar yankıları (DRFM — Digital Radio Frequency Memory) ile otonom platformların konum/hedef kestirimi saptırılabilir.
   - **Karşı Tedbirler:** GNSS-dışı çapraz doğrulama (IMU + V-SLAM EKF + Arazi Bağıl Seyrüsefer / TRN), çoklu anten geliş açısı (AoA) faz tutarlılığı kontrolü ve kriptografik telemetri doğrulaması (CRC + MAC).

### 3.2. Mahalanobis Dağılım Dışı (OOD) Güvenlik Duvarı

Derin sinir ağları, eğitim dağılımı dışındaki (Out-of-Distribution — OOD) veya hasmane manipüle edilmiş girdilerde dahi aşırı yüksek softmax güven skoru ($> 0.95$) üretebilir. Bu zafiyeti engellemek için, karar katmanı öncesinde ağın sondan bir önceki (penultimate) öznitelik vektörü $\mathbf{z} \in \mathbb{R}^d$ üzerinde **Mahalanobis OOD Güvenlik Duvarı** çalıştırılır:

$$
D_M(\mathbf{z}) = \min_{c \in \mathcal{C}} \sqrt{(\mathbf{z} - \boldsymbol{\mu}_c)^T \boldsymbol{\Sigma}^{-1} (\mathbf{z} - \boldsymbol{\mu}_c)}
$$

Burada $\boldsymbol{\mu}_c$, $c$ sınıfının eğitim öznitelik ortalaması; $\boldsymbol{\Sigma}$, paylaşılan (tied) düzenlileştirilmiş kovaryans matrisidir ($\boldsymbol{\Sigma}_{\text{reg}} = \boldsymbol{\Sigma} + \lambda \mathbf{I}$).

- **Normalleştirilmiş OOD Skoru:** $s_{\text{OOD}}(\mathbf{z}) = 1 - \exp\left(-\frac{D_M(\mathbf{z})^2}{2\tau^2}\right) \in [0, 1]$.
- **ROE Entegrasyonu (`RULE-02`):** Hesaplanan $s_{\text{OOD}}$ skoru doğrudan `ProposedAction.ood_score` alanına aktarılır. `NeuroSymbolicROEVerifier` politikasına göre $s_{\text{OOD}} > 0.35$ olduğunda angajman önerisi deterministik olarak **REDDEDİLİR (`DENIED`)**, ilgili sensör izi karantinaya alınır ve yedek modalitelere (ör. pasif EO/IR veya manuel operatör doğrulamasına) geçilir.

### 3.3. Sistem Sağlığı ve Sürekli Doğrulama

Katmanlı C-UAS, GPS-Denied navigasyon (EKF + TRN), çift işlevli RF (OFDM-ISAC), uçta SWaP-C determinizmi ve Neuro-Symbolic ROE kapılarının bütünleşik çalışma durumu, `pusula.report_generator` modülü aracılığıyla deterministik tanılama testleriyle doğrulanarak Markdown ve JSON formatında denetim raporu olarak üretilir.
