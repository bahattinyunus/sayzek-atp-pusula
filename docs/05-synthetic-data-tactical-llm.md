# 5. Sentetik Veri Üretimi ve Taktik Karar Destek (Harp Oyunları)

Savunma alanında gerçek muharebe verisi kısıtlıdır ve taktik yapay zekâ sistemleri dış internete kapalı (air-gapped) ortamlarda çalışmak zorundadır.

## Mimari Bileşenler (`src/pusula/tactical_dss.py`)

- **`SyntheticBattlefieldGenerator`:** Sisli gece veya açık hava koşullarında EO/IR sentetik sahneleri ve COCO uyumlu yer-gerçeği (ground-truth) etiketlerini üretir.
- **`AirGappedDoctrineRAG`:** Sıfır ağ bağımlılığı ile çalışan BM25 tabanlı çevrimdışı doktrin arama motoru; kapalı ağ LLM sistemleri için bağlam getirici (retriever) katmanıdır.
- **`TacticalWargameEngine`:** GPS karıştırması, görüş koşulları ve kuvvet oranına göre hareket tarzlarını (COA) başarı olasılığı ve beklenen kayıp ekseninde değerlendirir.

## Hızlı Çalıştırma

```bash
python -m pusula tactical --query "SWaP-C ve RTOS determinizm nedir?"
```
