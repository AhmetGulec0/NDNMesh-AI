# Test kanıtları

`test_core.cpp` gerçek `ndn_core` kodunu çağırır. Testteki ağ sanal zamanlı C++ olay kuyruğudur; Python protokol uygulaması yoktur. `results/core_events.csv` gerçek yürütme olaylarını içerir, fiziksel trafik kaydı değildir.

Host derlemesinden sonra proje kökünden `./build/host/ndn_tests` çalıştırılır. CTest kullanılırsa çalışma dizini proje kökü olmalıdır; CMake bunu ayarlar. Her PASS boolean denetimden gelir. Bozuk paket taraması yalnız crash/sanitizer davranışını sınar, tüm rastgele dizilerin kesin reddini iddia etmez.

`scripts/experiment.py` ayrı süreçlerde gerçek UDP deneyini başlatır. Her deney benzersiz kimlikle kendi CSV ve özetini üretir. `scripts/verify_evidence.py` yalnız mevcut sonuçları doğrular ve birleştirir; ağ deneylerini tekrarlamaz.
