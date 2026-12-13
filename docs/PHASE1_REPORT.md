# NDNMesh-AI Phase 1 raporu

**Tarih:** 12 Aralık 2026. **Karar: PARTIAL.** Çalışma 15 dakikalık bütçeyle sınırlandı. Fiziksel kart testi, 100'er Interest karşılaştırmaları ve 10 dakikalık kesintisiz deney başlatılmadı.

## Gerçekleştirilen çalışma

Ortak C++ çekirdek TLV kodlayıcı/çözücü, DigestSha256, PIT/FIB/CS, Nonce geçmişi ve jitter kuyruğunu içerir. Çalışma sırasında büyüyen protokol tablosu yoktur. Flooding ve Self-Learning ayrı `ForwardingStrategy` uygulamalarıdır. TinyStories modeli bu aşamaya eklenmedi.

NDN Packet Format v0.3'ün istenen alanları desteklenir; profil sınırları ve desteklenmeyen standart özellikler `PROTOCOL.md` içinde açıkça belirtilmiştir. Özellikle genel NFD uyumluluğu veya tüm v0.3 uzantılarının desteği iddia edilmez. DigestSha256 bütünlük kontrolüdür, kaynak kimlik doğrulaması değildir.

Beş mantıksal düğüm aynı C++ çekirdeğini kullanır. Kabul testleri deterministik sanal zamanla, UDP deneyleri ise WSL Ubuntu üzerinde beş ayrı işletim sistemi süreci ve gerçek loopback UDP soketiyle yürütüldü. Python sadece deney yönetimi ve ölçüm toplama içindir.

## Kabul testleri

`results/core_tests.txt`: **33 PASS, 0 FAIL**. Kapsam: SHA-256 bilinen vektör, VAR-NUMBER sınırları, Interest/Data roundtrip, tüm kesilmiş Data önekleri, digest değiştirme, eksik imza, bilinmeyen kritik alan, 1/2/3 atlama, diamond Nonce bastırma, HopLimit, PIT timeout, istenmeyen Data, komşu filtresi, fresh/stale CS, MustBeFresh, önek FIB öğrenme, öğrenilmiş yüz seçimi, B arızası/C toparlanması, flooding fallback, PIT/FIB/CS kapasitesi, kontrollü tam kayıp, CanBePrefix ve 5.000 bozuk paketlik tarama.

`results/sanitizer_tests.txt` ve `sanitizer_stderr.txt`: aynı çekirdek AddressSanitizer + UndefinedBehaviorSanitizer ile çalıştırıldı, 33/33 geçti ve stderr boştu. Bu sonlu tarama tüm olası bozuk girdiler için biçimsel güvenlik kanıtı değildir.

`results/independent_checks.json`: Interest wire baytları elle belirlenmiş referans hex ile eşleşti. Çok bloklu Data imzası Python hashlib SHA-256 ile bağımsız doğrulandı. Bu kontrol ikinci bir Python NDN ileticisi değildir.

## Gerçek UDP sonuçları

| Deney kimliği | Teslim | Ortalama RTT | Açıklama |
|---|---:|---:|---|
| udp_flooding | 3/3 | 177,667 ms | CS kapalı |
| udp_self_learning | 3/3 | 193,667 ms | CS kapalı |
| udp_cache | 3/3 | 59,000 ms | Yerel CS hit'leri ortalamaya dahil |
| udp_B_failure | 4/4 | 187,250 ms | B kapandı; ilk öğrenilen yol zaten C idi |
| udp_forced_B_to_C | 4/4 | 354,250 ms | Önce B öğrenildi, B kapandı, timeout ardından C öğrenildi |
| udp_loss | 0/2 | Yok | %100 kontrollü kayıp; beklenen başarısızlık |

İlk B-kapatma deneyi tek başına yol değişimini kanıtlamadığından, C başlangıcı geciktirilmiş ayrı deney yapıldı. `udp_forced_B_to_C/D.csv` içinde B öğrenmesi, flooding fallback ve C öğrenmesi sıralı olarak kayıtlıdır. Ham CSV ve düğüm stdout/stderr dosyaları her deney klasöründe saklandı. Ortalamalar kısa örneklemdir; stratejilerin istatistiksel sıralaması çıkarılamaz. Host RTT, Pico veya fiziksel radyo gecikmesi değildir.

## Pico 2 W hazırlığı ve derleme

Mevcut `/home/mazedrone/BinaryLED-tools/pico-sdk` ve ARM araç zinciri yeniden kullanıldı. `PICO_BOARD=pico2_w`, ARM Cortex-M33 hedefiyle gerçek UF2, ELF ve linker map üretildi. İlk link denemesinde SDK ile çakışan delete sembolleri kaldırıldı; son derleme başarılı oldu. Son kayıt `results/pico_build_final.log` dosyasındadır.

**Önemli kapsam:** teslim UF2'si `NDN_WIFI=OFF` ile oluşturulmuştur. Ortak NDN çekirdeği, USB olay kaydı ve dahili sıcaklık sensörü erişim kodu bulunur. Ağ taşıması kapalıdır ve açılışta `TRANSPORT_DISABLED` bildirir. Bu firmware'in çalışan kablosuz mesh olduğu iddia edilmez. Sensörün fiziksel doğruluğu ölçülmedi.

Wi-Fi taşıma kaynağı ortak 2,4 GHz WLAN, 224.0.23.170:56363 multicast, opsiyonel broadcast, IP/komşu filtresi ve mantıksal alıcı zarfını hazırlar. SDK'da cyw43-driver ve lwIP alt modül içerikleri eksik bulundu. Bu adaptör bu aşamada derlenmedi ve kartla denenmedi. Model/SDK kurulumu için önceki projelerde değişiklik yapılmadı.

Statik çekirdek bellek boyutu host'ta 61.528 bayttır. ARM flash/SRAM ölçümleri `results/pico_memory.json` ve `delivery/size.txt` içindedir. Firmware stack rezervi 4 KiB olarak ayrılmıştır; gerçek çalışma zamanı tepe kullanımı ölçülmedi. Wi-Fi etkin sürümün bellek tüketimi bundan farklı olacaktır.

## Sonraki aşama için teknik engeller

1. Ayrı SDK kopyasında eksik cyw43/lwIP bağımlılıklarını tamamlayıp Wi-Fi açık firmware'i derlemek.
2. Beş gerçek Pico 2 W üzerinde kaynak IP listesi, AP multicast ve komşu filtresini doğrulamak.
3. Gerçek sensör, fiziksel gecikme, kayıp ve bellek tepe kullanımını ölçmek.
4. 100'er Interest ve 10 dakikalık deneyleri hazır komutlarla yürütmek; bu raporda yapılmış gibi gösterilmedi.
5. Desteklenmeyen NDN uzantıları, Nonce geçmişi kapasitesi ve güven modeli sınırlarını kapsam kararıyla ele almak.

Phase 2 için çekirdek ve host kanıtları hazırdır. Fiziksel Wi-Fi hazır olmadığı için genel karar PARTIAL'dır. Dashboard, yeni model ve eğitim işi başlatılmadı. BinaryLED-AI ve MazeDroneAI dosyaları değiştirilmedi.
