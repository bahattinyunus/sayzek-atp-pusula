# 14. Güvenlik-Kritik Rust (DAL-A/B), SAR + Akustik İstihbarat, STANAG 4609 KLV / MUM-T ve Kapalı Ağ (Air-Gapped) HTML5 Taktik Pano

Bu doküman, **SAYZEK-ATP-PUSULA** mimarisinin v1.4.0 neslinde eklenen dört ileri savunma mühendisliği katmanını tanımlar:

1. **Bellek-Güvenli ve Deterministik Rust Çekirdeği (`#![forbid(unsafe_code)]`)** — DAL-A/B güvenlik-kritik telemetri bütünlüğü ve Angajman Kuralları (ROE) güvenlik kapısı (`rust/src/lib.rs`).
2. **Sentetik Açıklıklı Radar (SAR) ve Pasif Akustik İstihbarat** — Çarpımsal benek (*multiplicative speckle*), Lee uyarlamalı süzgeç, 2B CA-CFAR hedef tespiti ve mikro-İHA pervane harmonik analizi.
3. **STANAG 4609 / MISB ST 0601 KLV Üstveri Çerçeveleme ve Heterojen MUM-T Koordinasyonu** — İHA + İDA + İKA + İnsanlı C2 çoklu-alan ekip çalışması.
4. **Kapalı Ağ (Air-Gapped) Sıfır-CDN HTML5 Taktik Pano (`pusula.dashboard_exporter`)** — Harici ağ bağlantısı olmadan tek dosyada harekât ve sistem sağlığı görselleştirmesi.

---

## 📑 İçindekiler

1. [Güvenlik-Kritik Savunma Modülleri için Rust (`#![forbid(unsafe_code)]`)](#1-güvenlik-kritik-savunma-modülleri-için-rust-forbidunsafe_code)
2. [SAR Görüntü İşleme (Speckle, Lee, 2B CA-CFAR) ve Akustik Mikro-İHA Tespiti](#2-sar-görüntü-işleme-speckle-lee-2b-ca-cfar-ve-akustik-mikro-iha-tespiti)
3. [STANAG 4609 / MISB ST 0601 KLV Çerçeveleme ve Heterojen MUM-T](#3-stanag-4609--misb-st-0601-klv-çerçeveleme-ve-heterojen-mum-t)
4. [Kapalı Ağ (Air-Gapped) Sıfır-CDN HTML5 Taktik Pano](#4-kapalı-ağ-air-gapped-sıfır-cdn-html5-taktik-pano)

---

## 1. Güvenlik-Kritik Savunma Modülleri için Rust (`#![forbid(unsafe_code)]`)

### 1.1. Neden DAL-A/B Savunma Yazılımında Rust?

Havacılık ve savunma sertifikasyon standardı **DO-178C** (bkz. [10-standards-safety-vv.md](10-standards-safety-vv.md)) kapsamında **DAL-A (Catastrophic)** ve **DAL-B (Hazardous)** yazılımlarda bellek güvenliği zafiyetleri (tampon taşması, serbest bırakılmış bellek kullanımı / *use-after-free*, veri yarışı / *data race*, tanımsız davranış / *UB*) kabul edilemez. Geleneksel C/C++ ekosisteminde bu hatalar ancak ağır MISRA kuralları, harici statik analizörler ve yüksek maliyetli manuel incelemelerle bastırılabilirken; **Rust** bu garantileri derleme zamanında (*compile-time*) sahiplik (*ownership*), ödünç alma (*borrow checker*) ve güçlü tip sistemiyle matematiksel olarak zorunlu kılar.

| Mühendislik Ölçütü | C++17 (MISRA C++:2023) | Rust (`#![forbid(unsafe_code)]`) |
| :--- | :--- | :--- |
| **Bellek Güvenliği** | Geliştirici disiplini + statik analiz (`clang-tidy`, Polyspace) | Derleyici garantisi (sıfır çöp toplayıcı / no-GC) |
| **Eşzamanlılık / Veri Yarışı** | Çalışma zamanı disiplini, TSan testi gerektirir | `Send` / `Sync` özellikleri ile derleme zamanında engellenir |
| **WCET & Determinizm** | Sıfır heap tahsisi ile mükemmel | `no_std` / yığın (stack) tahsisi ile aynı düzeyde deterministik |
| **Hata İşleme** | Durum kodları (`enum class`) | Cebirsel `Result<T, E>` ve `Option<T>` — gözden kaçırılamaz |
| **Güvenlik Sertifikasyonu** | Olgun (DO-178C / MISRA ekosistemi) | **Ferrocene** (ISO 26262 ASIL-D / IEC 61508 SIL-4; DO-178C yol haritasında) |
| **Simplex Monitörü Uyumu** | Yüksek | Çok yüksek — `#![forbid(unsafe_code)]` ile `unsafe` bloklar derleyici düzeyinde yasaklanır |

> [!IMPORTANT]
> **`#![forbid(unsafe_code)]` İlkesi:** Kütüphane kökünde (`rust/src/lib.rs`) tanımlanan `#![forbid(unsafe_code)]` özniteliği, alt modüllerde `#[allow(unsafe_code)]` ile dahi aşılamaz. Bu sayede tüm telemetri ayrıştırma ve ROE doğrulama mantığı %100 güvenli Rust alt kümesinde kalır.

### 1.2. `rust/src/lib.rs` Mimari Bileşenleri

**SAYZEK-ATP-PUSULA** Rust çekirdeği, **Simplex Güvenlik Mimarisi** içinde yapay zekâ önerilerini son kapıda denetleyen iki deterministik DAL-A/B referans bileşeni barındırır:

1. **Bit-Uyumlu CRC-16/CCITT-FALSE Telemetri Doğrulayıcısı:**
   - Polinom: `0x1021`, başlangıç değeri: `0xFFFF`, son XOR: `0x0000` (Python `pusula.telemetry` modülü ve C++17 çekirdeği ile birebir bit uyumlu).
   - Her taktik telemetri çerçevesi işlenmeden önce sıfır dinamik bellek tahsisli döngüyle bütünlük kontrolünden geçirilir; tek bitlik RF bozulması veya enjeksiyon girişimi anında reddedilir.
2. **Deterministik ROE Güvenlik Kapısı (ROE Gate):**
   - Yapay zekâ hedefleme/görev modüllerinden gelen eylem önerilerini sabit kurallarla denetler:
     - **Sivil Yasak Bölge (No-Strike Zone) Kilidi:** Hedef sivil veya korumalı bölgedeyse koşulsuz `DENY`.
     - **OOD Güvenlik Duvarı Eşiği:** Mahalanobis / belirsizlik skoru belirlenen eşiği (ör. `0.35`) aştığında algılayıcı güvenilmez kabul edilerek `DENY`.
     - **Tali Hasar (Collateral Damage) Sınırı:** Tahmini tali hasar riski üst sınırı geçtiğinde angajman durdurulur.
     - **Zorunlu İnsan-Döngüde (HITL) Onayı:** Kinetik/ölümcül veya yüksek riskli eylemler, kriptografik/operatör onay bayrağı olmadan kesinlikle onaylanmaz; ya `REQUIRE_HITL` durumuna alınır ya da reddedilir.
   - Tüm kontroller tam sayı / sabit eşik ve paniksiz (*panic-free*) aritmetik ile sabit zamanda ($O(1)$) tamamlanır.

```bash
# Rust güvenlik-kritik kütüphanesini derleme ve birim testlerini çalıştırma
cd rust
cargo test
```

---

## 2. SAR Görüntü İşleme (Speckle, Lee, 2B CA-CFAR) ve Akustik Mikro-İHA Tespiti

EO/IR sensörler yoğun bulut, sis, kum fırtınası ve duman altında körleşirken; aktif mikrodalga **Sentetik Açıklıklı Radar (SAR)** her hava koşulunda ve gece/gündüz yüksek çözünürlüklü yüzey görüntüsü üretir. Yakın mesafede ve RF-sessiz (EMCON) uçan mikro-İHA'lara karşı ise **pasif akustik rotor-harmonik algılama**, radar ve RF katmanlarının boşluğunu kapatır.

### 2.1. SAR Çarpımsal Benek Gürültüsü (Multiplicative Speckle)

SAR, tutarlı (*coherent*) bir mikrodalga görüntüleme sistemi olduğundan, aynı çözünürlük hücresindeki çoklu saçıcıların faz girişimi sonucunda görüntülerde toplamsal Gauss gürültüsü yerine **çarpımsal benek (speckle)** gürültüsü oluşur:

$$
I(x, y) = R(x, y) \cdot n(x, y)
$$

Burada $R(x, y)$ gerçek yüzey geri saçılım kesiti (*radar cross-section / backscatter*), $n(x, y)$ ise $L$-bakışlı (*$L$-look*) SAR yoğunluk görüntüsü için ortalaması $1$ ve varyansı $\sigma_n^2 = \frac{1}{L}$ olan **Gamma dağılımlı** gürültüdür:

$$
p(n) = \frac{L^L}{\Gamma(L)} \, n^{L-1} e^{-L n}, \qquad n \ge 0
$$

- Tek bakışlı (*single-look*, $L=1$) SAR görüntüsünde benek standart sapması sinyal ortalamasına eşittir ($\text{ENL} = 1$).
- Çoklu bakış (*multi-look*, ör. $L=4$) benek varyansını azaltır ancak uzamsal çözünürlüğü düşürür; bu nedenle **kenar koruyan uyarlamalı süzgeçler** zorunludur.

### 2.2. Lee Uyarlamalı Benek Süzgeci (Lee Despeckling Filter)

Standart Gauss veya ortalama süzgeçleri küçük askeri hedefleri (tank, gemi, radar aracı) bulanıklaştırır. **Lee Süzgeci**, minimum ortalama karesel hata (MMSE) prensibiyle yerel istatistiklere göre ağırlık hesaplar. $(2w+1)\times(2w+1)$ boyutlu yerel pencerede gözlenen ortalama $\bar{I}$ ve yerel varyans $\text{Var}(I)$ kullanılarak:

$$
\text{Var}(R) = \frac{\text{Var}(I) - \bar{I}^2 \sigma_n^2}{1 + \sigma_n^2}, \qquad
k = \text{clip}\!\left(\frac{\text{Var}(R)}{\text{Var}(I) + \varepsilon},\; 0,\; 1\right)
$$

$$
\hat{R}(x, y) = \bar{I}(x, y) + k(x, y) \cdot \big(I(x, y) - \bar{I}(x, y)\big)
$$

- **Homojen arka planda** ($\text{Var}(I) \approx \bar{I}^2 \sigma_n^2$): $k \to 0$ olur ve çıktı yerel ortalamaya ($\bar{I}$) yakınsayarak beneği güçlü biçimde bastırır.
- **Keskin kenar veya parlak metalik hedefte** ($\text{Var}(I) \gg \bar{I}^2 \sigma_n^2$): $k \to 1$ olur ve pikselin özgün yansıması korunur.

### 2.3. 2B Hücre Ortalamalı CFAR (2D CA-CFAR)

Deniz yüzeyi, orman veya kentsel alan gibi değişen arka plan (*clutter*) seviyelerinde sabit bir piksel eşiği aşırı yanlış alarma yol açar. **2B CA-CFAR (Cell-Averaging Constant False Alarm Rate)** her test hücresi (**CUT — Cell Under Test**) etrafında iki eş merkezli halka tanımlar:

- **Koruma Halkası (Guard Ring):** Hedef enerjisinin arka plan kestirimine sızmasını (*target self-masking*) önler.
- **Eğitim Halkası (Training Ring — $N$ hücre):** Yerel clutter ortalaması $\hat{\mu}_{\text{bg}} = \frac{1}{N} \sum_{i \in \mathcal{T}} I_i$ (veya yerel standart sapma $\hat{\sigma}_{\text{bg}}$) hesaplanır.

Üstel / Gamma arka plan modeli için hedef yanlış alarm olasılığı $P_{fa}$ verildiğinde CFAR eşik çarpanı $\alpha$ ve karar kuralı:

$$
\alpha = N \left(P_{fa}^{-1/N} - 1\right), \qquad
T(x, y) = \alpha \cdot \hat{\mu}_{\text{bg}}(x, y)
$$

$$
I_{\text{CUT}}(x, y) > T(x, y) \implies \text{Hedef Tespit Edildi } (H_1)
$$

Yoğun çoklu-hedef sahnelerinde (ör. limandaki gemi konvoyu) komşu hedeflerin eşiği aşırı yükseltmesini önlemek için **OS-CFAR (Ordered-Statistic)** veya **GO/SO-CFAR** türevleri ile çapraz doğrulama önerilir.

### 2.4. Akustik Rotor-Harmonik Mikro-İHA Tespiti

Fiber-optik güdümlü veya önceden programlanmış otonom (EMCON / RF-sessiz) FPV/mikro-İHA'lar hiçbir RF sinyali yaymaz. Ancak elektrik motorları ve dönen pervaneleri, atmosferde belirgin bir **harmonik akustik parmak izi** oluşturur.

Pervane dönüş hızı $\text{RPM}$ ve kanat sayısı $N_{\text{kanat}}$ (tipik olarak 2 veya 3) olmak üzere **Kanat Geçiş Frekansı (BPF — Blade Passage Frequency)**:

$$
f_{\text{BPF}} = \frac{\text{RPM}}{60} \cdot N_{\text{kanat}}
$$

Örneğin $6000\text{ RPM}$ ile dönen 2 kanatlı bir quadcopter rotorunun temel frekansı $f_{\text{BPF}} = 200\text{ Hz}$'dir ve spektrumda $400\text{ Hz}, 600\text{ Hz}, 800\text{ Hz}, \dots$ ($k \cdot f_{\text{BPF}}$) tepe harmonikleri gözlenir.

**Algılama Hattı:**
1. **Pencereleme ve FFT / Welch PSD:** Mikrofon akışı Hann/Hamming penceresi ile kısa çerçevelere (ör. `50–200 ms`) bölünerek güç spektral yoğunluğu $P(f)$ hesaplanır.
2. **Alçak Frekans Rüzgâr Bastırma:** `50–80 Hz` altı yüksek-geçiren süzgeç (*high-pass*) ile rüzgâr ve uzak araç uğultusu bastırılır.
3. **Harmonik Tarak / Harmonik Çarpım Spektrumu (HPS):** Aday temel frekans $f_0 \in [80, 450]\text{ Hz}$ aralığında ilk $K$ harmoniğin (ör. $K=4$) normalize spektral gücü toplanır veya çarpılır:
   $$
   S_{\text{harm}}(f_0) = \sum_{k=1}^{K} w_k \cdot \text{SNR}(k \cdot f_0)
   $$
4. **Sınıflandırma ve C-UAS Füzyonu:** Harmonik düzenlilik skoru ve bant-dışı gürültü tabanı oranı eşiği geçtiğinde, akustik kanıt log-olasılık oranı olarak C-UAS Bayesian füzyon motoruna (`pusula.counter_uas`) aktarılır.

---

## 3. STANAG 4609 / MISB ST 0601 KLV Çerçeveleme ve Heterojen MUM-T

### 3.1. STANAG 4609 ve MISB ST 0601 KLV Video Üstverisi

NATO harekât sahasında bir İHA'nın EO/IR veya SAR görüntüsünün başka bir müttefik unsurun yer kontrol istasyonu (UCS) ya da ortak harekât resmi (COP) tarafından anında **jeo-referanslı** işlenebilmesi için video akışı **STANAG 4609** standardına uygun **MPEG-2 Transport Stream (TS)** içine **MISB ST 0601 KLV (Key-Length-Value)** paketleri hâlinde gömülür.

Her KLV paketi üç alandan oluşur:
- **Key (16 Bayt Evrensel Anahtar / UL):** MISB ST 0601 UAS Datalink Local Set sabit ön eki:
  `06 0E 2B 34 02 0B 01 01 0E 01 03 01 01 00 00 00`
- **Length (BER Uzunluk Kodlaması):** Kısa biçimde (`< 128` bayt) 1 bayt; uzun biçimde (`≥ 128` bayt) `0x80 | n` + `n` baytlık big-endian uzunluk.
- **Value (Yerel Etiket-Uzunluk-Değer / LDS Çiftleri):** Her telemetri parametresi 1 baytlık etiket numarası (*Tag*), BER uzunluk ve ölçeklenmiş tamsayı değer olarak paketlenir.

| MISB ST 0601 Etiketi | Alan Adı | Kodlama / Ölçek | Taktik Kullanım |
| :--- | :--- | :--- | :--- |
| **Tag 2** | Precision Time Stamp | `uint64` (UTC mikrosaniye) | Çoklu sensör / PTP zaman eşlemesi |
| **Tag 5 / 6 / 7** | Platform Heading / Pitch / Roll | Ölçekli `uint16` / `int16` | Sensör görüş hattı (LOS) dönüşümü |
| **Tag 13 / 14 / 15** | Sensor Latitude / Longitude / True Altitude | `int32` (`±90°`, `±180°`), `uint16` (`-900..19000 m`) | Platformun 3B dünya konumu (WGS-84) |
| **Tag 16 / 17** | Sensor Horizontal / Vertical FOV | `uint16` (`0..180°`) | Görüntü ayak izi (*footprint*) hesabı |
| **Tag 23 / 24 / 25** | Frame Center Lat / Lon / Elevation | `int32`, `uint16` | Hedef pikselinin doğrudan koordinata izdüşümü |
| **Tag 1** | Checksum | `uint16` (16-bit running checksum) | Paketin son 4 baytı; aktarım bütünlüğü kontrolü |

> [!TIP]
> **Ölçekleme ve Hassasiyet:** MISB ST 0601, kayan noktalı (`float/double`) aktarım yerine sabit aralıklı `int32`/`uint16` ölçekleme kullanarak hem bant genişliğini %40–60 azaltır hem de farklı işlemci mimarileri (ARM64, x86, DSP) arasında bit-düzeyinde deterministik çözümleme sağlar.

### 3.2. Heterojen MUM-T (Manned-Unmanned Teaming) Görev Koordinasyonu

Modern çoklu-alan (*Multi-Domain Operations — MDO*) harekâtında üstünlük, tek tip İHA sürüsüyle değil; **hava (İHA / UAV)**, **deniz (İDA / USV)**, **kara (İKA / UGV)** ve **İnsanlı Komuta-Kontrol (Manned C2)** unsurlarının ortak görev resmi altında eşgüdümlü çalışmasıyla sağlanır.

```mermaid
flowchart TB
    subgraph C2["İnsanlı Komuta-Kontrol (Manned C2 / UCS)"]
        CMD["Görev Emri (OPORD) & LOI 2-4 Yönetimi"]
        HITL["Zorunlu HITL ROE Onay Kapısı (Rust Gate)"]
        COP["Ortak Harekât Resmi (COP) & Air-Gapped Pano"]
    end

    subgraph COORD["Heterojen MUM-T Görev Koordinatörü"]
        ALLOC["Yetenek-Tabanlı Görev Atama & Yük Dengeleme"]
        KLV["STANAG 4609 / MISB ST 0601 KLV Veri Köprüsü"]
        DEGRADE["Haberleşme Kaybı & Otonom Devralma Motoru"]
    end

    subgraph AIR["Hava Alanı (UAV / İHA)"]
        UAV1["ISR / SAR-EO İHA (Yüksek İrtifa Gözetleme)"]
        UAV2["RF Röle & EH Destek İHA"]
    end

    subgraph SEA["Deniz Alanı (USV / İDA)"]
        USV1["COLREGs Uyumlu Devriye İDA"]
        USV2["Liman / Kıyı Koruma C-UAS İDA"]
    end

    subgraph LAND["Kara Alanı (UGV / İKA)"]
        UGV1["Akustik + Yer Radarı Keşif İKA"]
        UGV2["Lojistik / Çevre Güvenlik İKA"]
    end

    CMD --> ALLOC
    ALLOC -->|"Görev Paketleri (CRC-16)"| UAV1
    ALLOC -->|"Görev Paketleri (CRC-16)"| UAV2
    ALLOC -->|"Görev Paketleri (CRC-16)"| USV1
    ALLOC -->|"Görev Paketleri (CRC-16)"| USV2
    ALLOC -->|"Görev Paketleri (CRC-16)"| UGV1
    ALLOC -->|"Görev Paketleri (CRC-16)"| UGV2

    UAV1 -->|"KLV Video + SAR İzleri"| KLV
    USV1 -->|"AIS / Radar / COLREGs Durumu"| KLV
    UGV1 -->|"Akustik BPF + Kara İzleri"| KLV

    KLV --> COP
    KLV --> HITL
    HITL -->|"Onaylı / Reddedilmiş Karar"| ALLOC
    DEGRADE -.->|"Bağ Koptuğunda Yedek Plan"| ALLOC
```

**Koordinasyon İlkeleri:**
1. **Yetenek Matrisi ve Maliyet Fonksiyonu:** Her görev (ör. *Kıyı SAR Taraması*, *RF-Sessiz İHA Akustik Dinleme*, *Deniz Geçit Kontrolü*) gerektirdiği sensör/alan yetenekleriyle tanımlanır. Koordinatör, her platformun uygunluğunu batarya/yakıt durumu, mesafe, sensör kapsama alanı ve tehdit riski üzerinden skorlayarak en yüksek faydalı eşleşmeyi seçer.
2. **Çapraz-Alan İpucu Aktarımı (Cross-Domain Cueing):** Kara konuşlu İKA'nın pasif akustik dizisi `210 Hz` BPF sinyali yakaladığında, koordinatör İHA'nın EO/IR gimbalini veya İDA'nın C-UAS radarını otomatik olarak ilgili azimut/koordinata yönlendirir (*slew-to-cue*).
3. **Kademeli Zarif Düşüş (Graceful Degradation):** Bir unsur devre dışı kaldığında veya EH karıştırmasıyla C2 bağı koptuğunda, görevler öncelik sırasına göre sağ kalan yetenekli unsurlara devredilir; ancak kinetik angajman yetkisi hiçbir koşulda insan onayı (HITL) olmaksızın otonomlaştırılmaz.

---

## 4. Kapalı Ağ (Air-Gapped) Sıfır-CDN HTML5 Taktik Pano

### 4.1. Savunma Ağlarında Neden Sıfır-CDN ve Tek Dosya?

Komuta-kontrol merkezleri, gemi savaş harekât merkezleri (SHM) ve sahadaki mobil yer kontrol istasyonları dış internete fiziksel olarak kapalı (**air-gapped**) ağlarda çalışır. Modern web arayüzlerinin yaygın biçimde kullandığı harici CDN bağımlılıkları (`unpkg`, `jsdelivr`, Google Fonts, harici harita karoları):

- Kapalı ağda **yüklenemez** ve harekât panosunu işlevsiz bırakır.
- Kısmi bağlantılı test ortamlarında **DNS/HTTP sızıntısı (OPSEC ihlali)** ve **tedarik zinciri saldırısı (supply-chain tampering)** riski doğurur.
- Ağır frontend derleme zincirleri (*node_modules*) sertifikasyon ve sürüm dondurma süreçlerini karmaşıklaştırır.

### 4.2. `pusula.dashboard_exporter` Tasarım Mimarisi

`pusula.dashboard_exporter` modülü, tüm taktik ve tanılama verilerini harici hiçbir ağ isteği yapmayan **tek bir kendi kendine yeten HTML5 dosyası** (`.html`) olarak üretir:

| Mimari Katman | Uygulama Yaklaşımı | Güvenlik / Operasyonel Fayda |
| :--- | :--- | :--- |
| **Stil & Tipografi** | Satır içi (*inline*) koyu-tema taktik CSS + sistem yazı tipleri | Sıfır harici font/CSS isteği; gece harekât merkezinde düşük göz yorgunluğu |
| **Görselleştirme** | Saf satır içi SVG / HTML5 Canvas grafikleri ve taktik radar/harita katmanı | D3/Chart.js CDN'i gerekmeden keskin vektörel gösterim |
| **Veri Gömme** | Deterministik HTML-kaçışlı (*escaped*) JSON veri bloğu | XSS koruması ve tek dosyada taşınabilir görev sonrası analiz (AAR) |
| **İçerik Güvenliği (CSP)** | Katı `<meta http-equiv="Content-Security-Policy">` kuralı | Harici ağ çıkışını tarayıcı motoru düzeyinde kesin olarak engeller |
| **Sıfır Kurulum** | Herhangi bir modern çevrimdışı tarayıcıda doğrudan `file://` açılabilir | USB / kapalı ağ paylaşımında ek sunucu gerektirmez |

### 4.3. Taktik Pano Bileşenleri ve Kullanım

Üretilen çevrimdışı pano aşağıdaki operasyonel panelleri tek ekranda birleştirir:
- **Sistem Sağlığı & KPI Şeridi:** Alt sistemlerin (SWaP-C, Bilişsel EH, GPS-Denied TRN/EKF, ISAC, C-UAS, İDA COLREGs, OOD Güvenlik Duvarı) geçer/kalır durumu ve deterministik metrik özetleri.
- **Çoklu-Alan MUM-T Durum Görünümü:** İHA, İDA ve İKA unsurlarının konumları, görev atamaları ve STANAG 4609 KLV akış sağlığı.
- **Sensör & İstihbarat Akışı:** SAR 2B CA-CFAR tespit özeti, akustik mikro-İHA BPF uyarıları ve STFT spektrum alarm kayıtları.
- **ROE & OOD Güvenlik Kapısı Günlüğü:** Onaylanan, HITL bekleyen ve reddedilen eylemlerin kural kimlikleriyle (`RULE-01..05`) denetlenebilir kaydı.

> [!NOTE]
> Bu dokümanda açıklanan tüm algoritmalar ve veri formatları tamamen **kamuya açık akademik literatür ve sentetik simülasyon verileri** üzerine kuruludur. Sorumlu savunma yapay zekâsı ve güvenlik bildirim politikamız için [SECURITY.md](../SECURITY.md) dosyasına başvurunuz.
