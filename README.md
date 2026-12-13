# NDNMesh-AI — Gazebo Harmonic ve gerçek UDP ağı

## Final Gazebo demosu — temiz kaynak arşivinden

Kaynak ZIP içindeki NDNMesh-AI dizinini C:/ProjeX/NDNMesh-AI konumuna açın. WSL Ubuntu-24.04 ortamında CMake, C++17 derleyicisi, Python 3, Gazebo Harmonic ve Gazebo Python Transport bindings gerekir. WSL terminalinde önce host yürütülebilirini derleyin:

```bash
cd /mnt/c/ProjeX/NDNMesh-AI
cmake -S phase3 -B phase3/build -DCMAKE_BUILD_TYPE=Release
cmake --build phase3/build --target ndn_live -j2
```

Windows'ta **NDNMesh AI** kısayolunu veya `Start-NDNMesh-Gazebo.cmd` dosyasını açın. Başlatıcı results/phase3 ve results/gazebo dizinlerini hazırlar. Panel http://127.0.0.1:8765 adresindedir. Yalnız panel için `./scripts/start_dashboard.ps1` kullanılabilir.

Mevcut Gazebo kabul kaydı results/gazebo/acceptance.json, deney özetleri results/phase3 altındadır. Gazebo gerçek C++ host UDP olaylarını görselleştirir. Fiziksel Wi-Fi doğrulanmadı ve RP2350 emülasyonu kapsam dışıdır.

## Önceki Phase 3 ölçüm kayıtları

12 Aralık 2026: Üç strateji × üç atlama × CS açık/kapalı için 18 gerçek UDP serisi, toplam **1.800/1.800 Interest** tamamlandı. B arızası ve C alternatif yolu ayrıca ölçüldü. Gerçek C++/INT8 TinyStories kullanan Türkçe canlı panel hazırdır. **Fiziksel Pico 2 W testi yapılmadı.**

Yalnız paneli başlatmak için: `powershell -NoProfile -ExecutionPolicy Bypass -File C:\ProjeX\NDNMesh-AI\scripts\start_dashboard.ps1`. Panel: http://127.0.0.1:8765 . Kapatma düğmesi panel içindedir; aynı anda ikinci ağ açılması kilitle engellenir.

[Phase 3 raporu](docs/PHASE3_REPORT.md) · [Gerçek performans sonuçları ve 10 dakika kaydı](docs/PERFORMANCE_RESULTS.md) · [Demo kılavuzu](docs/DEMO_GUIDE.md) · [Fiziksel kurulum hazırlığı](docs/HARDWARE_SETUP.md).

Yeni kod `phase3/`, CSV/JSONL ve grafikler `results/phase3/` altındadır. Yeni eğitim veya firmware değişikliği yapılmadı. Önceki aşamaların metni aşağıda tarihsel kayıt olarak korunmuştur.

---
# NDNMesh-AI — Phase 1

## Phase 2 güncellemesi — 12 Aralık 2026

**Phase 2: PARTIAL.** Ayrı orijinal TinyStories fine-tuning tamamlandı. Sentetik topoloji ayrımlı testte FP32 ve gerçek C++ INT8 doğruluk %94,85; INT8 Macro F1 0,943694. Gerçek yerel UDP deneylerinde LLM normal ağ ve B arızası sonrası C yolunda 3/3 teslim sağladı; %20 kayıpta 2/3 teslim oldu. Model paketi 276.192 bayttır.

Wi-Fi açık, gerçek INT8 model bağlı `pico2_w` firmware derlendi: [Phase 2 UF2](delivery/phase2/NDNMesh-Phase2.uf2), [ELF](delivery/phase2/NDNMesh-Phase2.elf). Flash 633.428 bayt, rezervlerle SRAM 198.944 bayt. **Fiziksel kart testi yapılmadı.** Host inference ortalaması 7,093 ms olup Pico performansı değildir.

Yeni kaynaklar `phase2/`, ham kanıtlar `results/phase2/` altındadır. [Phase 2 raporu](docs/PHASE2_REPORT.md) ve [LLM yönlendirme açıklaması](docs/LLM_FORWARDING.md) güncel durumu içerir. Aşağıdaki Phase 1 metni önceki teslim kapsamını belgelemek için korunmuştur; Phase 1 UF2'si hâlâ Wi-Fi kapalıdır.

Raspberry Pi Pico 2 W hedefi için sabit bellekli C++ NDN çekirdeği ve beş düğümlü bilgisayar deneyi. **Durum: PARTIAL.** Host çekirdeği ve gerçek yerel UDP iletişimi doğrulandı. Pico 2 W için çekirdek/USB firmware derlendi; Wi-Fi taşıma kodu henüz derlenip fiziksel kartla doğrulanmadı. TinyStories bu aşamada yoktur.

## Topoloji ve görevler

```text
       B
     /   \
 A         D — E
     \   /
       C
```

A üretici, B/C/D iletici, E tüketicidir. Bağlantılar yalnız A-B, A-C, B-D, C-D, D-E'dir. `/mesh/A/ping/1` yanıtı `pong`, `/mesh/A/temp/42` host yanıtı açıkça `synthetic_sensor` etiketlidir. E-A yolu üç mantıksal ağ atlamasıdır.

## Çalıştırma (mevcut WSL Ubuntu-24.04)

```bash
cd /mnt/c/ProjeX/NDNMesh-AI
cmake -S . -B build/host -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build build/host -j4
./build/host/ndn_tests
python3 scripts/experiment.py --id benim_deneyim --strategy SELF_LEARNING --count 3 --duration 4
```

Her deney için yeni `--id` kullanın. Kayıtların üzerine sessizce yazılmaz. Çekirdek testi `results/core_tests.txt` ile belgelenmiş önceki sonuçları otomatik değiştirmez ancak `core_events.csv` ve ikili test örneklerini yeniden üretir.

Beş ayrı C++ süreç UDP 127.0.0.1:31000..31004 kullanır. Python yalnız süreçleri başlatır/durdurur ve CSV ölçümlerini birleştirir. Protokol, SHA-256 ve PIT/FIB/CS tamamen `core/` içindedir.

Seçenekler: `--strategy FLOODING|SELF_LEARNING`, `--cache 0|1`, `--loss 0..100`, `--delay MS`, `--kill-b-after SANİYE`, `--restart-b-after SANİYE`, `--start-c-after SANİYE`, `--base-port PORT`. Süreçlerin kapanması fiziksel kart kapatma deneyi değildir.

## Ölçülmüş sonuçlar

- 33/33 C++ çekirdek kontrolü geçti; AddressSanitizer ve UndefinedBehaviorSanitizer çalıştırmasında hata raporlanmadı.
- Gerçek UDP: Flooding 3/3, Self-Learning 3/3, önbellek 3/3.
- Önce B üzerinden öğrenip B'yi kapatma ve C'yi kullanma: 4/4. D günlüğü `LEARN,B`, `FALLBACK`, `LEARN,C` olaylarını içerir.
- %100 kontrollü paket kaybı: 0/2 teslim, beklenen başarısızlık kaydedildi.
- Ölçümler kısa host deneyleridir; sonuçlardan istatistiksel üstünlük veya fiziksel Wi-Fi performansı çıkarılamaz.

## Hazır ama çalıştırılmamış uzun deneyler

```bash
# Her strateji için 100 Interest; bu komutlar Phase 1'de çalıştırılmadı.
python3 scripts/experiment.py --id hundred_flood --strategy FLOODING --count 100 --interval 1000 --duration 103 --cache 0
python3 scripts/experiment.py --id hundred_learn --strategy SELF_LEARNING --count 100 --interval 1000 --duration 103 --cache 0
# 10 dakika gözlem; bu komut Phase 1'de çalıştırılmadı.
python3 scripts/experiment.py --id ten_minutes --strategy SELF_LEARNING --count 590 --interval 1000 --duration 600
```

## Pico 2 W

```bash
bash scripts/build_pico.sh
# Varsayılan NDN_WIFI=OFF, PICO_BOARD=pico2_w, düğüm E.
```

`delivery/NDNMesh-AI.uf2`, `.elf` ve `.elf.map` gerçek ARM derlemesidir. **Bu UF2 kablosuz mesh firmware'i değildir:** USB ve ortak çekirdek içerir; ağ gönderimi açıkça `TRANSPORT_DISABLED` bildirir. Wi-Fi sürücüsü/lwIP SDK alt modülleri eksik olduğu için çalışma bütçesinde yeni kurulum yapılmadı. Wi-Fi kaynak hazırlığı `firmware/wifi_transport.cpp` dosyasındadır. Gerekli alt modüller mevcut olduktan sonra `NDN_WIFI=ON bash scripts/build_pico.sh` denenebilir; henüz başarı iddiası yoktur.

Node seçimi: CMake `-DNDN_NODE_ID=0..4`. 2,4 GHz ortak WLAN, IPv4 adres listesi, UDP multicast 224.0.23.170:56363 ve opsiyonel broadcast planlanır. USB üzerinden Wi-Fi yapılandırması ve gerçek dahili sensör örneklemesi kodlanmıştır; kart üstünde doğrulanmamıştır. Ayrıntılar [mimari](docs/ARCHITECTURE.md), [protokol](docs/PROTOCOL.md) ve [Phase 1 raporu](docs/PHASE1_REPORT.md).

BinaryLED-AI ve MazeDroneAI kaynaklarına müdahale edilmedi. Mevcut SDK/ARM araç zinciri salt okunur kaynak olarak kullanıldı. Yeni LLM, eğitim, dashboard veya ücretli servis yoktur.

