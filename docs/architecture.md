# 🏗️ Sistem Mimarisi: SAYZEK-ATP-PUSULA

Bu doküman, savunma sanayii uçta yapay zekâ (Edge-AI), bilişsel elektronik harp, dağıtık sürü otonomisi, EO/IR hedefleme ve kapalı ağ (air-gapped) taktik karar destek katmanlarının uçtan uca entegrasyon mimarisini tanımlar.

## Uçtan Uca Muharebe Sahası OODA Mimarisi

```mermaid
flowchart LR
    subgraph SENSORS["Sensör Katmanı (Uç Platform)"]
        EO["Gündüz EO Kamera"]
        IR["Termal IR Sensör"]
        SDR["SDR / RF Alıcı (IQ)"]
        IMU["IMU + Görsel Odometri"]
    end

    subgraph EDGE["Edge-AI & RTOS Katmanı (SWaP-C)"]
        FUSION["EO/IR Sensör Füzyonu"]
        DET["Küçük Hedef Tespiti + Kalman Takip"]
        EW["Kör Spektrum Analizi + RL EH"]
        EKF["GPS-Denied V-SLAM EKF"]
    end

    subgraph AUTONOMY["Sürü & Karar Destek Katmanı"]
        SWARM["Merkeziyetsiz Konsensüs Görev Dağıtımı"]
        GIMBAL["Otonom Gimbal PID / MAVLink"]
        DSS["Air-Gapped Doktrin RAG & Harp Oyunu"]
    end

    EO --> FUSION
    IR --> FUSION
    FUSION --> DET --> GIMBAL
    SDR --> EW --> SWARM
    IMU --> EKF --> SWARM
    DET --> SWARM
    SWARM --> DSS
```

## Modül Haritası

| Odak Alanı | Python Modülü | C++ / Donanım Referansı |
| :--- | :--- | :--- |
| 1. Edge-AI & SWaP-C | `src/pusula/edge_ai.py` | `cpp/edge_rt_demo.cpp` |
| 2. Bilişsel Elektronik Harp | `src/pusula/cognitive_ew.py` | SDR / IQ DSP Hattı |
| 3. Sürü Zekası & GPS-Denied | `src/pusula/swarm_autonomy.py` | ROS 2 / DDS / PX4 MAVLink |
| 4. EO/IR Hedefleme | `src/pusula/eo_ir_targeting.py` | Gimbal PID / Kalman SORT |
| 5. Sentetik Veri & Taktik DSS | `src/pusula/tactical_dss.py` | Air-Gapped BM25 RAG & COA |
