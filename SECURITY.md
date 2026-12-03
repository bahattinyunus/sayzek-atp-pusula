# 🛡️ Güvenlik ve Sorumlu Savunma Yapay Zekâsı Politikası / Security & Responsible Defense AI Policy

---

## 🇹🇷 Türkçe

### 1. Kapsam ve Akademik Amaç
**SAYZEK-ATP-PUSULA**, Savunma Sanayii Başkanlığı (SSB) ve YÖK iş birliğiyle yürütülen SAYZEK Akademik Tez Programı (ATP) vizyonundan ilham alan, tamamen **kamuya açık (unclassified)**, **açık kaynaklı** bir akademik araştırma, sistem mimarisi ve referans algoritma deposudur.

Bu depoda yer alan tüm Python, C++17, Rust, ROS 2 ve dokümantasyon bileşenleri:
- Yalnızca **kamuya açık bilimsel/mühendislik literatürüne** (IEEE, NATO STANAG kamuya açık özetleri, RTCA/DO standart kavramları, COLREGs vb.) dayanır.
- Yalnızca **sentetik olarak üretilmiş simülasyon verileri** ile çalışır.
- Eğitim, tez araştırması, yazılım mimarisi prototipleme ve güvenli sistem tasarımı amacıyla sağlanır; doğrudan operasyonel askeri kullanım için sertifikalandırılmış değildir.

### 2. Kesin Yasaklar (Katkı ve Kullanım Sınırları)
Bu depoya (Issue, Pull Request, Discussion veya ek dosya yoluyla) aşağıdaki içeriklerin eklenmesi **kesinlikle yasaktır**:
- **Gizli veya Kısıtlı Dokümanlar:** Herhangi bir kuruma, devlete veya şirkete ait gizli (*classified*), hizmete özel (*restricted / FOUO / NATO RESTRICTED*) belgeler, teknik şartnameler veya mimari diyagramlar.
- **Gerçek Askeri/Operasyonel Veriler:** Gerçek radar/elektronik harp (EH) kütüphaneleri, aktif askeri frekans tahsis tabloları, gerçek sensör kayıtları, platform performans parametreleri veya istihbarat verileri.
- **İhracat Kontrolüne Tabi Kod ve Tasarımlar:** **ITAR**, **EAR**, **Wassenaar Düzenlemesi** veya ulusal ihracat kontrol mevzuatına tabi kaynak kodları, güdüm/ateş kontrol donanım şemaları veya silah entegrasyonuna yönelik işlevsel yazılımlar.

Bu kuralı ihlal eden her türlü katkı derhâl kaldırılır, git geçmişinden temizlenir ve ilgili hesap bakım ekibince engellenir.

### 3. Sorumlu Savunma Yapay Zekâsı ve İnsan-Döngüde (HITL) ROE Taahhüdü
**SAYZEK-ATP-PUSULA**, **NATO Sorumlu Yapay Zekâ Kullanım İlkeleri** (*Hukuka Uygunluk, Sorumluluk ve Hesap Verebilirlik, Açıklanabilirlik ve İzlenebilirlik, Güvenilirlik, Yönetilebilirlik, Önyargı Azaltma*) doğrultusunda tasarlanmıştır:
- **Zorunlu İnsan-Döngüde (Human-in-the-Loop — HITL) Kontrolü:** Kinetik, yüksek riskli veya angajman içeren her karar önerisi, hem Python (`pusula.roe_verifier.NeuroSymbolicROEVerifier`) hem de bellek-güvenli Rust (`rust/src/lib.rs`, `#![forbid(unsafe_code)]`) katmanındaki deterministik **Angajman Kuralları (ROE) Güvenlik Kapısından** geçmek zorundadır. İnsan komutan onayı olmadan hiçbir ölümcül/kinetik eylem onaylanmaz.
- **Sivil Koruma ve OOD Kalkanı:** Sivil yasak bölgeler (*No-Strike Zones*), tali hasar eşikleri ve dağılım-dışı algılayıcı anomalileri (*Mahalanobis OOD*) deterministik olarak angajmanı reddeder.
- **Kapalı Ağ (Air-Gapped) Güvenlik Hijyeni:** Taktik pano dışa aktarıcısı (`pusula.dashboard_exporter`) sıfır dış ağ/CDN çağrısı yapar; telemetri katmanları `CRC-16/CCITT` bütünlük doğrulaması kullanır.

### 4. Desteklenen Sürümler

| Sürüm | Güvenlik Desteği |
| :--- | :--- |
| `1.4.x` | ✅ Destekleniyor |
| `< 1.4.0` | ❌ Desteklenmiyor (lütfen güncel sürüme yükseltin) |

### 5. Güvenlik Açığı Bildirim Süreci
Bu depoda bir yazılım zafiyeti (ör. bellek güvenliği hatası, HTML/XSS enjeksiyonu, telemetri ayrıştırıcı hatası, bağımlılık zafiyeti) veya politika ihlali (ör. hassas veri sızıntısı) tespit ederseniz:
1. **Herkese açık Issue açmayın.**
2. GitHub deposundaki **Security → Advisories → Report a vulnerability** (Özel Güvenlik Açığı Bildirimi) kanalını kullanın.
3. Bildiriminize şu bilgileri ekleyin: etkilenen dosya/sürüm, yeniden üretim adımları (PoC), beklenen etki ve varsa çözüm öneriniz.
4. **Yanıt Süreleri:**
   - Alındı teyidi: En geç **48 saat** içinde.
   - Teknik değerlendirme ve önceliklendirme (*triage*): En geç **5 iş günü** içinde.
   - Düzeltme ve eşgüdümlü açıklama (*coordinated disclosure*): Yama yayınlandıktan sonra bildirim sahibine (tercihine göre) teşekkür atfı ile duyurulur.

---

## 🇬🇧 English

### 1. Scope & Academic Purpose
**SAYZEK-ATP-PUSULA** is a strictly **unclassified**, **open-source** academic research, system architecture, and reference algorithm repository inspired by the SAYZEK Academic Thesis Program (ATP) vision.

All Python, C++17, Rust, ROS 2, and documentation artifacts in this repository:
- Rely exclusively on **publicly available academic and engineering literature** (IEEE publications, open NATO STANAG overviews, RTCA/DO assurance concepts, COLREGs, etc.).
- Operate solely on **synthetically generated simulation data**.
- Are provided strictly for education, thesis research, software architecture prototyping, and safety-critical systems engineering; they are **not certified** for operational military deployment.

### 2. Strict Prohibitions
Submitting any of the following to this repository (via Issues, Pull Requests, Discussions, or attachments) is **strictly prohibited**:
- **Classified or Restricted Material:** Any classified, confidential, proprietary, FOUO, or NATO RESTRICTED documents, specifications, or architectural blueprints.
- **Real Military or Operational Data:** Real radar/electronic warfare (EW) threat libraries, actual military frequency allocation tables, real sensor recordings, operational platform parameters, or intelligence datasets.
- **Export-Controlled Code or Designs:** Source code, guidance/fire-control schematics, or weaponization software subject to **ITAR**, **EAR**, the **Wassenaar Arrangement**, or national export-control regulations.

Any submission violating these prohibitions will be removed immediately, purged from history if necessary, and reported according to platform policies.

### 3. Responsible Defense AI & Human-in-the-Loop (HITL) ROE Commitment
**SAYZEK-ATP-PUSULA** adheres to the **NATO Principles of Responsible Use for AI** (*Lawfulness, Responsibility & Accountability, Explainability & Traceability, Reliability, Governability, Bias Mitigation*):
- **Mandatory Human-in-the-Loop (HITL) Gate:** Every kinetic, high-risk, or engagement action proposal must pass deterministic **Rules of Engagement (ROE)** verification in both Python (`pusula.roe_verifier.NeuroSymbolicROEVerifier`) and memory-safe Rust (`rust/src/lib.rs` with `#![forbid(unsafe_code)]`). No kinetic/lethal action is ever authorized without explicit human commander approval.
- **Civilian Protection & OOD Guardrails:** Civilian no-strike zones, collateral-damage ceilings, and out-of-distribution sensor anomalies (Mahalanobis OOD firewall) deterministically deny engagement.
- **Air-Gapped Security Hygiene:** The tactical dashboard exporter (`pusula.dashboard_exporter`) is strictly zero-CDN and offline-only; telemetry frames enforce `CRC-16/CCITT` integrity checks.

### 4. Supported Versions

| Version | Security Support |
| :--- | :--- |
| `1.4.x` | ✅ Supported |
| `< 1.4.0` | ❌ Unsupported (please upgrade to the latest release) |

### 5. Reporting a Vulnerability
If you discover a security vulnerability (e.g., memory-safety issue, HTML/XSS injection in the dashboard exporter, telemetry parser flaw, dependency vulnerability) or a policy violation (e.g., accidental upload of sensitive data):
1. **Do not open a public GitHub Issue.**
2. Report it privately via GitHub **Security → Advisories → Report a vulnerability**.
3. Include the affected version/file paths, clear reproduction steps (PoC), impact assessment, and any suggested remediation.
4. **Response Timeline:**
   - Initial acknowledgement: within **48 hours**.
   - Triage and severity assessment: within **5 business days**.
   - Remediation and coordinated disclosure: patched promptly with optional credit to the reporter upon release.
