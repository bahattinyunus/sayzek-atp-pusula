# 🤝 Katkıda Bulunma Rehberi (Contributing)

**SAYZEK-ATP-PUSULA** açık kaynaklı bir savunma yapay zekâsı doktrin ve referans mühendislik deposudur. Katkılarınız Türkiye'nin ve küresel açık kaynak topluluğunun savunma odaklı uçta yapay zekâ ve otonom sistem yetkinliğini ileri taşır.

## Katkı Alanları

1. **Referans Algoritmalar (`src/pusula/`)**: Yeni SWaP-C niceleme teknikleri, bilişsel EH modülleri, sürü konsensüs algoritmaları, EO/IR füzyon/takip yöntemleri veya taktik karar destek mekanizmaları.
2. **Gömülü / C++ Referanslar (`cpp/`)**: Deterministik bellek yönetimi, SIMD/NEON çekirdekleri, ROS 2 düğüm şablonları.
3. **Teknik Dokümantasyon (`docs/`)**: Makale özetleri, mimari diyagramlar, donanım kıyaslama (benchmark) tabloları.
4. **Testler (`tests/`)**: Birim testleri, sınır durumu (edge-case) testleri ve determinizm doğrulamaları.

## Güvenlik ve Etik İlkeler

- **Açık Kaynak ve Akademik Kapsam**: Bu depoya yalnızca kamuya açık (unclassified / open-source) akademik algoritmalar, sentetik veriler ve genel sistem mimarisi kalıpları eklenir.
- **Gizli/Kısıtlı Bilgi Yasağı**: Kurumlara özel gizli dokümanlar, gerçek askeri veri setleri, frekans tabloları veya ihracat kontrolüne tabi kaynak kodları kesinlikle paylaşılmamalıdır.

## Geliştirme Akışı

```bash
# 1. Repoyu klonlayın ve geliştirme ortamını kurun
git clone https://github.com/bahattinyunus/sayzek-atp-pusula.git
cd sayzek-atp-pusula
pip install -e ".[dev]"

# 2. Yeni bir dal (branch) oluşturun
git checkout -b feat/yeni-modul

# 3. Değişikliklerinizi yapın ve testleri çalıştırın
pytest -v

# 4. Pull Request (PR) gönderin
```

## Kod Standartları

- Python kodlarında tip ipuçları (type hints) ve anlaşılır docstring'ler kullanın.
- Sayısal algoritmalar deterministik tohum (seed) desteği sunmalıdır.
- Her yeni modül için `tests/` altında en az bir birim testi ekleyin.
