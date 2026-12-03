# 🛠️ Geliştirici Olgunluk Modeli (Seviye 1 → Seviye 4)

Bu yol haritası, akademik prototip aşamasından muharebe sahasına hazır otonom sistem mimarlığına geçiş adımlarını ve bu repodaki karşılıklarını listeler.

| Seviye | Rol | Çekirdek Yetkinlik | Bu Repodaki Pratik Karşılık |
| :--- | :--- | :--- | :--- |
| **Seviye 1** | Araştırmacı | Python, veri seti, model eğitimi | `SyntheticBattlefieldGenerator`, `SmallObjectDetector` |
| **Seviye 2** | Gömülü YZ Mühendisi | INT8/FP16 niceleme, C++17, WCET/SWaP-C | `SWaPCEvaluator`, `cpp/edge_rt_demo.cpp` |
| **Seviye 3** | Sistem Entegratörü | ROS 2, sensör füzyonu, Gimbal/MAVLink döngüsü | `fuse_eo_ir`, `KalmanTargetTracker`, `GimbalPIDController`, `GPSDeniedEKF` |
| **Seviye 4** | Sistem Mimarı | Merkeziyetsiz sürü, bilişsel EH, kapalı ağ karar destek | `DecentralizedConsensusAllocator`, `CognitiveJammerAgent`, `AirGappedDoctrineRAG` |
