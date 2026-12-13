# Phase 3 raporu
12 Aralık 2026. Host deneyleri ve canlı demo tamamlandı; fiziksel donanım doğrulaması bakımından **PARTIAL**.

## Kapsam ve koruma
Yeni model eğitilmedi, önceki projelere dokunulmadı. Phase 1 ve Phase 2 koruma manifestlerindeki 53 dosya SHA-256 ile eşleşti (results/phase3/integrity.json). Mevcut checkpoint, INT8 ağırlıkları, Wi-Fi UF2/ELF/map değişmedi. Yeni derleme yalnız ayrı phase3/build/ndn_live host yürütülebiliridir; firmware derlenmedi. Phase 3 core kopyasına yalnız okuma amaçlı snapshot/FIB sayacı eklendi; packet/forwarder/SHA kaynakları korunmuştur. Gerçek inference Phase 2 C++ INT8 runtime'ını ve modelini kullanır.

## Deney sonucu
1800/1800 Interest karşılandı; üç strateji, üç atlama ve CS açık/kapalı 18 seri tamamlandı. Başarısız ve kesintiye uğrayan kayıtlar silinmedi. LLM 780 karar, 2 fallback, ortalama 9.247 ms host inference. Ayrıntılı ortalama/medyan/p95, paket, CS, doluluk ve bellek ölçümleri PERFORMANCE_RESULTS.md içindedir.

| Strateji | Başarı | İlk Data ms | D tarafından öğrenilen yüzler | LLM / fallback |
|---|---:|---:|---|---:|
|FLOODING|19/20|1491|B, C|0 / 0|
|SELF_LEARNING|20/20|735|B, C|0 / 2|
|LLM_FORWARDING|20/20|730|B, C|60 / 2|

Kesintisiz testin gerçek sonucu: `{"started_utc": "2026-12-12T05:07:51.196722+00:00", "ended_utc": "2026-12-12T05:18:33.999889+00:00", "actual_elapsed_seconds": 600.334588836, "completed_600_seconds": true, "returncodes": [0, 0, 0, 0, 0], "requested": 590, "delivered": 590, "failed": 0, "strategy": "LLM_FORWARDING", "cache": false, "environment": "five actual Phase 2 C++ processes, Linux loopback UDP", "physical_test": false, "utc_wall_elapsed_seconds": 642.803167, "clock_note": "600.335 seconds Linux monotonic; UTC wall difference includes host/VM scheduling or suspension effects"}`. Bu deney önceki değişmemiş Phase 2 host çalıştırılabilirini kullanır; dashboard ise ayrı gözlemlenebilir Phase 3 host süreçlerini kullanır. Farklı portlar çakışmayı önler.

## Canlı panel
Hafif standart Python HTTP sunucusu ve bağımlılıksız HTML/CSS/JS. Beş gerçek C++ UDP süreci, B/C açma-kapatma, üç strateji, CS kontrolü, ping/sıcaklık istekleri, gerçek PIT/FIB/CS snapshot, model girdisi/çıktısı, fallback ve geçmiş sonuç grafikleri bulunur. Animasyon yalnız başarılı gerçek WIRE_TX olaylarıyla başlar; ekranda görünebilmesi için süre ölçeklidir. Geçmiş olaylar yeni paket gibi oynatılmaz. Sıcaklık host tarafından sentetik olarak üretilir ve etiketlenir. Ağ süreçlerini durdurma ve paneli tamamen kapatma düğmeleri vardır. Loopback sunucu, aynı-origin kontrolü, tek süreç dosya kilidi ve ayrı UDP portları kullanılır.

Gerçek ekran görüntüsü: results/phase3/screenshots/dashboard_live.jpg. Canlı ping ve sıcaklık isteklerinin Data dönüşleri tarayıcıda doğrulandı. Kısayol ve başlatma scripti mevcut sunucuyu tekrar kullanır.

## Firmware ve sınırlılıklar
Wi-Fi + LLM UF2/ELF bütünlüğü doğrulandı. Önceki linker ölçümü: flash 633.428 bayt, statik SRAM 192.800 bayt, heap/stack rezervleriyle 198.944 bayt. Yeni fiziksel ölçüm değildir. E düğümüne ait mevcut firmware tüm kartlara aynı haliyle yüklenmemelidir; kimlikler derleme zamanında seçilir (HARDWARE_SETUP.md).

Fiziksel Pico 2 W, Wi-Fi/AP multicast, gerçek sensör, kart inference süresi ve çalışma zamanı SRAM tepesi doğrulanmadı. Host sonuçları fiziksel sonuç değildir. Deneyler tek seed/tek tekrar ve gözlem yükü altında alınmıştır. Modelin eğitim genelleme sonucu Phase 2 raporundaki sentetik test doğruluğudur; bu bölüm yeniden eğitim veya yeni genelleme iddiası içermez. 100 ms inference bütçesi çağrı sonrası kontrol edilir, sert gerçek zamanlı kesme değildir.

## Teslim
Kaynaklar phase3/, başlatıcı scripts/start_dashboard.ps1, gerçek ölçümler results/phase3/, raporlar docs/ içindedir. Final yedek masaüstünde NDNMesh-AI-PHASE3-FINAL.zip olarak hazırlanır. Akademik host demosu kullanılabilir; gerçek donanım iddiaları için hazır değildir.

## Son demo denetimi
Tarayıcı düğmelerinden sıcaklık isteği gönderildi; ardından B kapatıldı. Ping C üzerinden gerçek Data ile karşılandı; panel 2/2 teslim, 6 model çağrısı ve 2 FALLBACK gösterdi. Kanıt: results/phase3/screenshots/dashboard_b_off.jpg. Bu kısa UI kontrolü ana 1.800 Interest ölçümüne dahil değildir. Sonunda panel ve tüm sahip olunan demo süreçleri güvenli kapatma uç noktasıyla durduruldu; masaüstü kısayolu yeniden açar.

