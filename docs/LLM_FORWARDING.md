# Gerçek TinyStories yönlendirme

## Sınır ve mimari

Phase 2 kaynakları `phase2/` altındadır. Phase 1 çekirdeği, ELF/UF2 ve deneyleri yerinde korunmuştur. Host ve yeni Pico firmware aynı Phase 2 C++ çekirdeğini ve aynı INT8 inference kodunu kullanır. UDP çalışırken Python LLM servisi veya dış API yoktur. Python eğitim ve deney yönetimi içindir.

Üç strateji: FLOODING, SELF_LEARNING, LLM_FORWARDING. Sonuncusu gerçek transformer forward pass ve tüm 512 token içinden greedy autoregressive üretim yapar. Geçerli karar için EOS gerekir. Eğitim hedefi bir token sınıflandırıcısı ile model dışından değiştirilmez. Üretim en fazla altı tokenla sınırlıdır; baştaki SentencePiece boşluğu dışında bir karar karakteri beklenir.

## Kompakt protokol

İstem: `7` + A/B/C/D/E sırasıyla yedişer rakam + `=`. Toplam 37 ASCII karakter, orijinal tokenizer ile BOS dahil 39 token. Context 64 tokendir. Çıktı `0`, `1`, `2`, `3`, `4` veya `5` ve EOS'tur. 0..4 A..E yüzlerini, 5 FLOOD kararını temsil eder. Sözlük ve token ID eşlemesi değiştirilmez.

Her yüzün alan sırası:

1. Kullanılabilir komşu bağlantısı: 0/1. Gelen downstream yüzler uygun maske dışında tutulur.
2. RTT sınıfı: 0, 1, 2. Host ölçümlerinde <100 ms, 100–299 ms, ≥300 ms.
3. Kayıp sınıfı: 0, 1, 2. Gözlenmiş timeout oranı <%10, %10–39, ≥%40.
4. Önceki başarı: 0/1.
5. Öğrenilmiş FIB yüzü: 0/1.
6. Gözlenen erişilebilirlik: 0/1.
7. Son timeout: 0/1.

Komşu olmayan/uygun olmayan yüzün yedi alanı sıfırdır. Başlangıçta erişilebilirlik iyimser varsayılır, RTT 150 ms, kayıp 0 ve başarı 0'dır. Gerçek adaptör RTT ve başarıyı PIT karşılayan Data'dan, kayıp ve erişilebilirlik göstergelerini PIT timeout'undan türetir. Bunlar fiziksel link ölçümlerinin yerine geçen yerel tahminlerdir. Deneyde B'nin ne zaman kapanacağı modele verilmez.

Öğretmen uygun, erişilebilir, timeout olmayan ve kayıp sınıfı 2 olmayan yüzler arasında `2*RTT + 3*kayıp + (başarı?0:5) - (FIB?2:0)` skorunu en aza indirir. Eşitlikte küçük yüz numarası seçilir. Uygun aday yoksa FLOOD. Bu öğretmen gizli topolojiyi veya geleceği kullanmaz; bir gözlem tabanlı sezgiseldir. Modelin buna %94,85 uyumu, gerçek ağda optimum rota öğrendiğini göstermez.

## Güvenlik ve fallback

Üretilen sınıf aralığı, EOS, çıktı biçimi ve komşu maskesi denetlenir. Model geçersiz yüz seçerse karar reddedilir. Karar uygunsa yalnız seçilen yüze Interest gider. Model 5 üretirse bu normal LLM FLOOD kararıdır. Geçersiz çıktı, uygun olmayan yüz veya 100 ms inference bütçesinin aşılması açık `FALLBACK` kaydıyla flooding'e döner. 100 ms sınırı çağrı dönüşünde denetlenir; inference'i ortada kesen bir watchdog değildir. Pico üzerinde bu sınırın uygunluğu henüz ölçülmedi.

Seçilen yol zaman aşımında yeni Nonce ile bir flooding tekrarına izin verir. Bu da `FALLBACK` olarak kaydedilir. PIT/FIB/CS, HopLimit ve yinelenen Nonce kuralları modelin karar yetkisi dışında kalır. Model bu tabloları veya güvenlik kontrollerini değiştiremez.

`invalid_injection` deneyinde gerçek inference önce çalışır, sonra karar test amacıyla 99'a zorlanır. `INJECTED_INVALID_DECISION` kaydı bunun yapay arıza enjeksiyonu olduğunu belirtir. Bu kayıttaki 99 modelin doğal çıktısı olarak yorumlanmamalıdır. Test, güvenlik katmanının geçersiz kararı kabul etmeden gerçek ağda teslimi sürdürmesini sınar.

## Dosyalar ve yeniden çalıştırma

- `phase2/training/train.py`: veri üretimi, tek 110 saniyelik eğitim, değerlendirme, INT8 export. Çalıştırılması yeniden eğitim yapar; mevcut sonucu kullanmak için gerekmez.
- `phase2/models/routing.pt`: ayrı fine-tuning checkpoint'i.
- `phase2/models/routing_int8.bin` ve `int8_layout.json`: INT8 paket ve tensor yerleşimi.
- `phase2/llm/model_data.h`: aynı gerçek nicemlenmiş ağırlıkların salt okunur C++ gösterimi.
- `phase2/llm/tiny_runtime.cpp`: orijinal BinaryLED altyapısından uyarlanmış gerçek transformer inference.
- `results/phase2/metrics.json`, `native_metrics.json`, `int8_predictions.csv`: gerçek ölçümler ve 2.000 çıktı.
- `results/phase2/network_comparison.json`: 13 kısa deneyin özeti; her deney klasöründe ham CSV/log bulunur.

```bash
cd /mnt/c/ProjeX/NDNMesh-AI
cmake -S phase2 -B phase2/build/host -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build phase2/build/host -j4
phase2/build/host/route_evaluate phase2/data/test_native.tsv /tmp/ndn_route_recheck.csv
```

Pico Wi-Fi + LLM derlemesi:

```bash
export PICO_SDK_PATH=/home/mazedrone/NDNMesh-phase2-sdk
cmake -S phase2 -B phase2/build/pico2_w -G Ninja -DNDN_PICO=ON -DPICO_BOARD=pico2_w -DNDN_NODE_ID=4 -DCMAKE_BUILD_TYPE=Release -Dpicotool_DIR=/mnt/c/ProjeX/NDNMesh-AI/build/pico2_w/_deps/picotool
cmake --build phase2/build/pico2_w -j4
```

Teslim derlemesi E düğümü içindir. A/B/C/D için NDN_NODE_ID=0/1/2/3 seçilmelidir. Wi-Fi yapılandırması USB satırından `SSID PASSWORD IP_A IP_B IP_C IP_D IP_E` olarak girilir. Boşluk içeren SSID/parola desteklenmez. Bilgiler kaynak kodda saklanmaz. Sonra USB'den veri adı girilebilir. Multicast 224.0.23.170:56363 ve komşu IP filtresi korunur. Fiziksel kartta bu adımlar henüz doğrulanmadı.

## Kalan sınırlılıklar

İzomorfizmden bağımsız topoloji genellemesi, farklı düğüm sayısı, gerçek RF kaybı, kötü niyetli gözlem manipülasyonu, fiziksel gecikme ve runtime tepe bellek doğrulanmadı. Örnekler sentetik, ağ karşılaştırmaları senaryo başına üç istekli kısa gözlemlerdir. 100'er Interest ve 10 dakika testleri bu aşamada yapılmadı.
