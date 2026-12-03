# `pusula-safety-core` (Rust Emniyet-Kritik Referans Çekirdeği)

Bu dizin, **SAYZEK-ATP-PUSULA** mimarisinin yüksek emniyet kritik (safety-critical) bileşenleri için sıfır harici bağımlılıklı, `#![forbid(unsafe_code)]` korumalı **Rust 2021** referans paketini içerir.

## Savunma Emniyet-Kritik Modüllerinde Neden Rust?

Savunma ve havacılık sistemlerinde (özellikle **DO-178C DAL-A/B** aviyonik alt sistemleri, deterministik **ROE / Angajman Kuralları** güvenlik kapıları ve düşük seviyeli **taktik telemetri ayrıştırıcıları**) yazılım hataları doğrudan görev kaybına veya can güvenliği riskine yol açabilir. Rust, bu katman için benzersiz güvenceler sunar:

- **Çöp Toplayıcısız (No-GC) Bellek Güvenliği:** Sahiplik (*ownership*) ve ödünç alma (*borrowing*) modeli sayesinde arabellek taşması (*buffer overflow*), serbest bırakma sonrası kullanım (*use-after-free*) ve veri yarışları (*data races*) çalışma zamanı maliyeti olmadan derleme zamanında engellenir.
- **Deterministik Gerçek Zamanlı Gecikme:** Çöp toplayıcı duraklamaları (*GC stop-the-world pauses*) bulunmadığından sabit gecikme bütçeli gerçek zamanlı döngülerde öngörülebilir yürütme sağlar.
- **`#![forbid(unsafe_code)]` Garantisi:** Paket genelinde ham işaretçi (*raw pointer*) ve güvenli olmayan bloklar derleyici düzeyinde kesin olarak yasaklanır.
- **Kapalı Arıza (*Fail-Closed*) ve Paniksiz Tasarım:** Hatalı veya `NaN` telemetri ölçümleri panik üretmek yerine deterministik biçimde güvenli red (`RoeStatus::Denied`) kararına yönlendirilir.
- **Sıfır Harici Bağımlılık (`Zero External Crates`):** Tedarik zinciri saldırı yüzeyini minimize eder ve sertifikasyon/denetim (*audit*) kapsamını yalnızca standart kütüphane ile sınırlar.

## Python Referans Modülleriyle Birebir Eşleşme

| Rust Bileşeni (`rust/src/lib.rs`) | Python Referansı | Doğrulanan İşlev |
| :--- | :--- | :--- |
| `crc16_ccitt` | `src/pusula/telemetry.py` | CRC-16/CCITT-FALSE (`poly = 0x1021`, `init = 0xFFFF`, `b"123456789" -> 0x29B1`) |
| `verify_roe`, `RoePolicy`, `ProposedAction`, `AssuranceVerdict` | `src/pusula/roe_verifier.py` | `RULE-01`..`RULE-05` deterministik ROE & HITL doğrulaması (`Approved` / `HoldForHuman` / `Denied`) |

## Çalıştırma ve Doğrulama

Rust araç zinciri (`rustc` / `cargo`) kurulu bir ortamda aşağıdaki komutlarla birim testlerini ve CLI gösterimini çalıştırabilirsiniz:

### Depo Kök Dizininden

```bash
# Birim testlerini çalıştır (CRC-16 vektörleri + RULE-01..RULE-05 kapsamı)
cargo test --manifest-path rust/Cargo.toml

# 3 taktik senaryo için CLI demosunu çalıştır
cargo run --manifest-path rust/Cargo.toml
```

### `rust/` Dizini İçinden

```bash
cd rust
cargo test
cargo run
```
