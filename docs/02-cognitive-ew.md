# 2. Bilişsel Elektronik Harp (Cognitive Electronic Warfare)

Modern elektromanyetik spektrumda önceden veritabanına kaydedilmemiş (**unknown-unknown**) radar ve haberleşme dalga formlarına saniyeler içinde yanıt vermek gerekir.

## Mimari Bileşenler (`src/pusula/cognitive_ew.py`)

- **`SyntheticRFGenerator`:** BPSK, QPSK, LFM Chirp, FHSS, Pulse Radar ve bilinmeyen çoklu-ton/darbe IQ sinyalleri üretir.
- **`BlindSpectrumAnalyzer`:** FFT/PSD, işgal edilen bant genişliği, spektral entropi, PAPR ve zaman-frekans dilimi analizi ile kör sınıflandırma yapar ve bilinmeyen tehditleri anomali skoruyla işaretler.
- **`CognitiveJammerAgent`:** UCB1 tabanlı pekiştirmeli öğrenme (RL) ile tehdit sınıfına en etkin karşı tedbiri (DRFM aldatma, nokta/yaygın/tarama karıştırma) çevrimiçi öğrenir.
- **`FHSSPredictor`:** Frekans atlama paternlerini geçiş matrisi üzerinden öğrenerek bir sonraki frekans kanalını tahmin eder.

## Hızlı Çalıştırma

```bash
python -m pusula ew
```
