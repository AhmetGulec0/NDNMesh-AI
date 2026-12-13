# Phase 3 performans sonuçları
12 Aralık 2026 — yalnız gerçek host / yerel UDP ölçümü.

## Yöntem
Beş ayrı gerçek C++ süreç ve localhost UDP soketleri kullanıldı. Core seed=42; taşıma gecikmesi gönderim başına sabit 2 ms, enjekte kayıp yok. Stratejiler ayrı portlarda eşzamanlı yürütüldü. Her strateji/atlama/CS birleşiminde 100 Interest: 18 seri, toplam 1.800 Interest. Tüketici 1 atlamada B (A–B), 2 atlamada D (A–B/A–C/B–D/C–D), 3 atlamada E (ayrıca D–E). Üretici A. İstek adı /mesh/A/ping/1; hedef aralık 250 ms, en fazla bir bekleyen uygulama isteği; fresh Data süresi 1.000 ms. Bu tekrar eden ad, önbelleğin etkisini ölçer; farklı adlardan oluşan iş yükünü temsil etmez.

Başarısız istekler requests.csv içinde tutulur, başarı paydasından çıkarılmaz. RTT yalnız yanıtlanan isteklerin uygulama REQUEST–DELIVER farkıdır; medyan ve nearest-rank p95 kullanılır. CS yerel yanıtında 0 ms, ölçüm çözünürlüğü nedeniyle mümkündür. UDP TX, sendto başarılı olan gerçek datagram sayısıdır; alıcıda teslim garantisi değildir. Tüketici isabet oranı CACHE/uygulama isteğidir. JSON ayrıca tüm düğümlerde CACHE/Interest RX oranını içerir.

NTFS/WSL üzerinde senkron CSV/JSONL ve snapshot yazımı, Python gözlemi, paralel stratejiler ve kesintisiz test CPU/disk yükü oluşturur. RTT taşıma gecikmesine ek bu yükü içerir; Pico veya gerçek radyo gecikmesi değildir. Tek seed ve tek çalışma istatistiksel üstünlük iddiasına yeterli değildir. Geçici snapshot okuma hatası nedeniyle yarım kalan çalışmalar *_interrupted_* altında ham kayıtları ve summary.json ile korundu; ana 18-seri tablosuna karıştırılmadı. Tamamlanmış seriler tekrar edilmedi.

Arıza deneyleri ayrı ayrı 20 Interest içerir. C başlangıçta kapalıdır, 1,0 s sonra açılır; B yaklaşık 1,3 s sonra kapatılır. Ölçüm kapatma komutunun monotonik zamanından tüketicide ilk sonraki DELIVER'a kadardır. Zamanlayıcı hassasiyeti ve uçuşta paketler bu ölçüme dahildir. D'nin C yüzünden FIB öğrenmesi alternatif yolu ayrıca kanıtlar.

## 100 Interest serileri
| Strateji | Atlama | CS | Başarı | Ort. ms | Medyan ms | p95 ms | UDP TX | CS tüketici isabeti | LLM / fallback |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
|FLOODING|1|Kapalı|100/100|60.51|58.00|95|200|%0.0|0 / 0|
|FLOODING|1|Açık|100/100|10.69|0.00|62|40|%80.0|0 / 0|
|FLOODING|2|Kapalı|100/100|122.54|125.00|158|538|%0.0|0 / 0|
|FLOODING|2|Açık|100/100|22.38|0.00|131|120|%80.0|0 / 0|
|FLOODING|3|Kapalı|100/100|186.64|189.50|236|737|%0.0|0 / 0|
|FLOODING|3|Açık|100/100|35.20|0.00|197|160|%80.0|0 / 0|
|SELF_LEARNING|1|Kapalı|100/100|59.32|57.50|95|200|%0.0|0 / 0|
|SELF_LEARNING|1|Açık|100/100|10.61|0.00|64|40|%80.0|0 / 0|
|SELF_LEARNING|2|Kapalı|100/100|127.78|129.00|168|402|%0.0|0 / 0|
|SELF_LEARNING|2|Açık|100/100|26.72|0.00|148|82|%80.0|0 / 0|
|SELF_LEARNING|3|Kapalı|100/100|185.90|188.50|229|602|%0.0|0 / 0|
|SELF_LEARNING|3|Açık|100/100|37.00|0.00|218|122|%80.0|0 / 0|
|LLM_FORWARDING|1|Kapalı|100/100|65.79|62.50|98|200|%0.0|100 / 0|
|LLM_FORWARDING|1|Açık|100/100|11.42|0.00|70|40|%80.0|20 / 0|
|LLM_FORWARDING|2|Kapalı|100/100|126.99|125.00|177|400|%0.0|200 / 0|
|LLM_FORWARDING|2|Açık|100/100|24.30|0.00|132|80|%80.0|40 / 0|
|LLM_FORWARDING|3|Kapalı|100/100|190.36|189.50|245|600|%0.0|300 / 0|
|LLM_FORWARDING|3|Açık|100/100|36.90|0.00|211|120|%80.0|60 / 0|

## Arıza ve alternatif yol
| Strateji | Başarı | İlk Data ms | D tarafından öğrenilen yüzler | LLM / fallback |
|---|---:|---:|---|---:|
|FLOODING|19/20|1491|B, C|0 / 0|
|SELF_LEARNING|20/20|735|B, C|0 / 2|
|LLM_FORWARDING|20/20|730|B, C|60 / 2|

## LLM ve bellek
Toplam 780 gerçek model kararı, 2 fallback olayı; oran %0.26. Karar ağırlıklı ortalama inference 9.247 ms. Her seri için p95 inference summary.json içindedir. Fallback olayları protokol yeniden denemelerini de içerir; aynı karar başına birden çok olay olabilir. Modelin FLOOD etiketi fallback değildir.

PIT 16, FIB 8, CS 8 kayıt kapasitesi. Aşağıdaki doluluklar 100 ms aralıklı beş düğüm snapshot örneklerinin ortalaması ve örneklenen tepesidir; kısa süreli anlık tepeler kaçabilir. CS sayımı süresi dolmuş ama tahliye edilmemiş kayıtları da içerir. ru_maxrss süreç yüksek su çizgisidir; fork/exec öncesi başlatıcı bellek geçmişinden etkilenebilir ve salt C++ heap büyüklüğü değildir. Kesintisiz deneyde /proc üzerinden mevcut VmRSS/VmHWM ayrıca kaydedilir; bu değerler Pico SRAM değildir.

| Deney | PIT ort./tepe % | FIB ort./tepe % | CS ort./tepe % | ru_maxrss tepe KiB |
|---|---:|---:|---:|---:|
|FLOODING_h1_cs0|0.35 / 6.25|2.46 / 12.50|0.00 / 0.00|17604|
|FLOODING_h1_cs1|0.04 / 6.25|2.46 / 12.50|2.46 / 12.50|20420|
|FLOODING_h2_cs0|1.91 / 6.25|7.27 / 12.50|0.00 / 0.00|20420|
|FLOODING_h2_cs1|0.68 / 6.25|7.23 / 12.50|7.23 / 12.50|21700|
|FLOODING_h3_cs0|2.85 / 6.25|9.73 / 12.50|0.00 / 0.00|21700|
|FLOODING_h3_cs1|0.86 / 6.25|9.68 / 12.50|9.68 / 12.50|21700|
|SELF_LEARNING_h1_cs0|0.36 / 6.25|2.46 / 12.50|0.00 / 0.00|14772|
|SELF_LEARNING_h1_cs1|0.06 / 6.25|2.46 / 12.50|2.46 / 12.50|17076|
|SELF_LEARNING_h2_cs0|1.03 / 6.25|4.90 / 12.50|0.00 / 0.00|17604|
|SELF_LEARNING_h2_cs1|0.21 / 6.25|4.90 / 12.50|4.90 / 12.50|20420|
|SELF_LEARNING_h3_cs0|1.95 / 6.25|7.34 / 12.50|0.00 / 0.00|20420|
|SELF_LEARNING_h3_cs1|0.40 / 6.25|7.35 / 12.50|7.35 / 12.50|21700|
|LLM_FORWARDING_h1_cs0|0.33 / 6.25|2.45 / 12.50|0.00 / 0.00|17604|
|LLM_FORWARDING_h1_cs1|0.05 / 6.25|2.46 / 12.50|2.46 / 12.50|20420|
|LLM_FORWARDING_h2_cs0|0.95 / 6.25|4.90 / 12.50|0.00 / 0.00|20420|
|LLM_FORWARDING_h2_cs1|0.23 / 6.25|4.90 / 12.50|4.90 / 12.50|21700|
|LLM_FORWARDING_h3_cs0|1.87 / 6.25|7.34 / 12.50|0.00 / 0.00|21700|
|LLM_FORWARDING_h3_cs1|0.35 / 6.25|7.35 / 12.50|7.35 / 12.50|21700|

## Kesintisiz deney
```json
{
  "started_utc": "2026-12-12T05:07:51.196722+00:00",
  "ended_utc": "2026-12-12T05:18:33.999889+00:00",
  "actual_elapsed_seconds": 600.334588836,
  "completed_600_seconds": true,
  "returncodes": [
    0,
    0,
    0,
    0,
    0
  ],
  "requested": 590,
  "delivered": 590,
  "failed": 0,
  "strategy": "LLM_FORWARDING",
  "cache": false,
  "environment": "five actual Phase 2 C++ processes, Linux loopback UDP",
  "physical_test": false,
  "utc_wall_elapsed_seconds": 642.803167,
  "clock_note": "600.335 seconds Linux monotonic; UTC wall difference includes host/VM scheduling or suspension effects"
}
```

## Kanıtlar
Ham CSV/JSONL: results/phase3/<deney>/. İstek muhasebesi requests.csv; birleşik performance.csv ve performance.json. Grafikler results/phase3/plots/ içindedir. Endurance memory_samples.json Linux süreç belleğini içerir.
