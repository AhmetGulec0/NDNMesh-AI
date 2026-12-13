# NDNMesh-AI Phase 2

12 Aralık 2026. **Karar: PARTIAL.** Tek sınırlı fine-tuning, gerçek C++ INT8 yönlendirme ve kısa UDP deneyleri tamamlandı. Wi-Fi ve model içeren Pico 2 W ARM firmware derlendi. Fiziksel kart/ağ testi yapılmadı. 100'er Interest ve 10 dakikalık deney çalıştırılmadı.

## Eğitim ve veri

Orijinal TinyStories 260K checkpoint kopyası kullanıldı. SHA-256: `eec953f9d0f139e894ef8996302680e64b24813c7a98425424f5c85f7cf4abb1`. BinaryLED dağıtım modeli veya Drone V5 ağırlıkları kullanılmadı. Model 260.032 parametredir. Tokenizer değişmedi, 512 token sözlüğü ve 64 token context kullanıldı. Kodlanmış istem 39 tokendir. Tüm veri tokenizer ile doğrulandı.

10.000 eğitim, 2.000 doğrulama, 2.000 test örneği üretildi. Beş etiketli düğümlü bağlı grafiklerin adjacency kimlikleri kümeler arasında ayrıldı. Aynı istemin kümeler arasında bulunması üretimde engellendi ve sonradan bağımsız denetlendi. Ayrım izomorfizm sınıflarına göre değildir; etiketli topoloji matrislerine göredir. Sonuç, sentetik gözlemler üzerindeki öğretmen stratejisiyle uyumdur; optimum gerçek ağ performansı iddiası değildir.

Öğretmen yalnız model girdisindeki bağlantı, RTT/kayıp sınıfı, geçmiş başarı, FIB, erişilebilirlik ve timeout gözlemlerini kullanır. Gizli grafik kenarları, gelecekteki arıza veya hedefe gerçek kalan mesafe öğretmene verilmez.

Tek eğitim çalışması 1142 adım ve 110.109 saniye sürdü. Son checkpoint kaydedildi; test başarısıyla checkpoint seçimi veya hiperparametre araması yapılmadı. Doğrulama doğruluğu %94.30.

| Ölçüm | Eğitim öncesi | FP32 sonrası | Gerçek C++ INT8 |
|---|---:|---:|---:|
| Test doğruluğu | %0.00 | %94.85 | %94.85 |
| Macro F1 | 0.000000 | 0.943769 | 0.943694 |
| Geçersiz çıktı | %100.00 | %0.00 | %0.00 |

INT8 paket 276,192 bayt, checkpoint 1,058,454 bayttır. Gerçek C++ test ortalama inference süresi 7.093 ms (2.000 örnek); PyTorch tek istek ortalaması 7.594 ms (20 örnek). Her ikisi bilgisayar CPU ölçümüdür. INT8 C++ çıktı matrisi nicemlenmiş PyTorch referansıyla eşleşti.

## Gerçek UDP deneyleri

Her strateji aynı kısa senaryoda üç istek gönderdi. Her ağ beş ayrı C++ süreç ve gerçek localhost UDP soketi kullandı. Strateji ağları farklı port aralıklarında eşzamanlı çalıştırıldı; ortak CPU yükü ölçümleri etkileyebilir. CS kapalıydı. Kayıp senaryosunda taşıma katmanı %20 kayıp uyguladı. B gecikmesi, B içeren her gönderime 200 ms ekledi. Arıza senaryosunda C 0,7 saniyede açıldı, B 0,9 saniyede kapandı. Küçük örneklerden istatistiksel üstünlük çıkarılamaz.

| Senaryo | Strateji | Teslim | Ortalama RTT ms | TX | FALLBACK |
|---|---|---:|---:|---:|---:|
|normal|FLOODING|3/3|177.667|24|0|
|normal|SELF_LEARNING|3/3|159.000|20|0|
|normal|LLM_FORWARDING|3/3|155.667|18|0|
|failure|FLOODING|3/3|189.333|21|0|
|failure|SELF_LEARNING|3/3|391.333|22|2|
|failure|LLM_FORWARDING|3/3|390.000|21|2|
|B_delay|FLOODING|3/3|198.667|24|0|
|B_delay|SELF_LEARNING|3/3|191.333|20|0|
|B_delay|LLM_FORWARDING|3/3|383.000|28|3|
|loss|FLOODING|2/3|191.000|22|0|
|loss|SELF_LEARNING|0/3|—|32|4|
|loss|LLM_FORWARDING|2/3|478.000|33|5|
|invalid_injection|LLM_FORWARDING|3/3|184.667|33|15|

Geçersiz karar senaryosu gerçek inference sonrasında uygulanan açık fault injection'dır. Modelin doğal olarak geçersiz çıktı ürettiği iddia edilmez. Kayda geçen `INJECTED_INVALID_DECISION`, deterministik güvenlik katmanını sınar. Model kararları `MODEL`, güvenlik/timeout düzeltmeleri `FALLBACK` olarak ayrılır. FLOOD model etiketi ile hata sonrası flooding aynı şey değildir.

## ARM, Wi-Fi ve bellek

Eski SDK'ya dokunmadan `/home/mazedrone/NDNMesh-phase2-sdk` kopyasında yalnız cyw43-driver ve lwIP alt modülleri tamamlandı. Mevcut TinyUSB tekrar kullanıldı. Wi-Fi açık `PICO_BOARD=pico2_w` ARM Cortex-M33 derlemesi başarılıdır. `delivery/phase2/NDNMesh-Phase2.uf2`, ELF ve map dosyası yeni teslim çıktılarıdır. LLM INT8 ağırlıkları ve inference çalışma alanı bu ELF içinde bağlıdır.

- Flash: 633,428 bayt.
- Statik SRAM: 192,800 bayt.
- Minimum heap rezervi: 2,048; stack rezervi: 4,096 bayt.
- Rezervlerle SRAM: 198,944 bayt.

Bu değerler linker ölçümüdür; çalışma zamanı tepe SRAM ve fiziksel inference süresi ölçülmedi. Multicast 224.0.23.170, port 56363 ve kaynak IP/komşu filtresi korundu. Bu ağ ortak AP üzerindeki mantıksal NDN overlay'idir, radyo seviyesinde 802.11s mesh değildir. Wi-Fi, AP multicast, ADC ve gerçek kartta LLM yönlendirme doğrulanmadı.

## Koruma ve sınırlılıklar

Phase 1 çekirdek, host, firmware ve teslim dosyaları SHA-256 karşılaştırmasıyla değişmeden doğrulandı. Phase 2 ayrı `phase2/` altında ilerledi. Önceki iki projenin modelleri ve kaynakları değiştirilmedi.

100 ms inference bütçesi çağrı dönüşünde kontrol edilir, gerçek zamanlı preemption değildir. Pico üzerinde bunun aşılması olasıdır; firmware bu durumda açık FALLBACK kullanacak şekilde hazırlanmıştır. Bu davranış fiziksel kartta henüz ölçülmedi. Mevcut gözlemler yerel başarılı Data ve PIT zaman aşımından türetilir; bilinmeyen komşu başlangıçta erişilebilir varsayılır. Bu sentetik eğitim dağılımıyla gerçek ağ arasında fark yaratabilir.

Phase 3 için engeller: gerçek kart ve Wi-Fi doğrulaması, gerçek inference zaman bütçesi, stack/heap tepe ölçümü, daha geniş/tekrarlı ağ karşılaştırması. Yeni geliştirme veya uzun deney bu çalışma içinde başlatılmadı.


## Son çekirdek kontrolü
Phase 2 çekirdeği, Phase 1'in 33 kabul denetimiyle ayrı sonuç klasöründe çalıştırıldı: 33 PASS, 0 FAIL. Phase 1 kayıtlarının üzerine yazılmadı. Kanıt: results/phase2/core_regression.txt.
