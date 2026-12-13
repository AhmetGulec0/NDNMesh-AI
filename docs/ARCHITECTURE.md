# Mimari

```mermaid
flowchart LR
 Python[Python deney yöneticisi] --> Host[5 ayrı C++ süreç]
 Host --> UDP[Loopback UDP / ayrı portlar]
 Host --> Core[Ortak ndn_core]
 Pico[Pico 2 W firmware] --> Core
 Pico --> WiFi[Wi-Fi adaptörü hazırlığı]
 Core --> TLV[TLV ve SHA-256]
 Core --> Tables[PIT / FIB / CS]
 Core --> Strategy[ForwardingStrategy]
 Strategy --> Flood[Flooding]
 Strategy --> Learn[Self-Learning]
```

## Modüller

- `core/packet.cpp`: sınır kontrollü TLV, Generic Name, Interest/Data kodlama ve çözme.
- `core/sha256.cpp`: sabit çalışma alanlı SHA-256; abc ve çok bloklu Data digest kontrolü.
- `core/forwarder.cpp`: tek olay döngülü iletici; protokol çalışırken heap tahsisi yok.
- `core/ndn.hpp`: arayüzler ve derleme zamanı kapasiteleri.
- `host/udp_main.cpp`: gerçek AF_INET UDP soketi, kaynak portu/komşu filtreleme, kontrollü kayıp/gecikme.
- `tests/test_core.cpp`: beş bağımsız mantıksal düğümün deterministik sanal saatli testi. Bu testte duvar saati RTT ölçülmez; ayrı UDP deneyleri gerçek monotonic saat kullanır.
- `firmware/main.cpp`: Pico SDK, RP2350 dahili sensör ve USB olay kayıtları.
- `firmware/wifi_transport.cpp`: fiziksel ağ için henüz derlenmemiş adaptör.

## Sabit kaynak sınırları

| Kaynak | Varsayılan |
|---|---:|
| PIT | 16 |
| FIB | 8 |
| CS | 8 |
| Gecikmeli iletim kuyruğu | 48 |
| Görülmüş Name/Nonce | 64 |
| Paket | 512 bayt |
| Kodlanmış Name içeriği | 128 bayt |
| Content | 256 bayt |

Kapasiteler `NDN_PIT_SIZE`, `NDN_FIB_SIZE`, `NDN_CS_SIZE`, `NDN_QUEUE_SIZE`, `NDN_SEEN_SIZE` derleme makrolarıyla değişir. PIT/FIB dolunca yeni kayıt reddedilir. CS round-robin değiştirir. Kuyruk dolması DROP olayıdır. Sonlu Nonce geçmişi round-robin değişir. Host `sizeof(Node)=61.528` bayttır; ARM ABI boyutu farklı olabilir. Host test yöneticisi nesne oluştururken heap kullanabilir; gömülü çekirdek çalışma sırasında dinamik tablo büyütmez. lwIP etkinleştirildiğinde kendi sabit havuzları ve sınırlandırılmış heap'i ayrıca bütçelenmelidir.

5–50 ms jitter xorshift ile üretilir; kriptografik rastgelelik değildir. Her yüz gönderimi sabit kuyrukta planlanır. PIT karşılanınca aynı bilete bağlı bekleyen Interest gönderimleri iptal edilir. Ulaşmış Data, birleştirilmiş downstream yüzlere gönderilir.

## Gerçek fiziksel ağın sınırı

Planlanan düzen, aynı 2,4 GHz AP'ye bağlı Pico 2 W cihazları üzerinde **mantıksal NDN mesh overlay**'idir. Radyo seviyesinde 802.11s/ad-hoc mesh veya AP'siz çok atlama iddia edilmez. Komşuluk uygulama katmanında sınırlandırılır. Multicast adresi 224.0.23.170, UDP portu 56363'tür. `NDN_USE_BROADCAST=1` derleme tanımı alternatif broadcast'i seçer. Her mantıksal yüz için alıcı seçen zarf kullanılır. AP multicast filtrelemesi, istemci izolasyonu ve gerçek paket kaybı henüz ölçülmedi.

Wi-Fi yapılandırması USB'den `SSID PASSWORD IP_A IP_B IP_C IP_D IP_E` satırıyla hazırlanmıştır. Boşluk içeren SSID/parola bu ilk parser'da desteklenmez. Sabit/DHCP rezervasyonlu IP listesi gerekir. Kimlik bilgileri kaynak koda kaydedilmez. Fiziksel yapılandırma ve UDP adaptörü henüz doğrulanmamıştır.

## Gelecekte LLM

`ForwardingStrategy::faces(eligible, learned)` seçilebilir yüz bitmask'ini döndürür. Şu an yalnız gerçek Flooding ve SelfLearning sınıfları vardır. TinyStories adaptörü, model dosyası veya sahte inference bulunmaz. LLM çıktısı eklenecekse yalnız uygun komşu maskesi içinde karar verecek ayrı adapter ve zaman/bellek bütçesi gerekecektir. Bu Phase 1 içinde uygulanmadı.

## CSV anlamı

Zaman damgası milisaniyedir. Host UDP kayıtları aynı makinedeki monotonic saat alanını kullanır. Sanal saatli çekirdek kayıtları her senaryoda sıfırdan başlar; deney kimliği ayırır. TX çekirdeğin taşıma katmanına teslimini ifade eder; enjekte edilen kayıp DROP/INJECTED_LOSS olarak ayrıca kaydedilir. DELIVER yalnız eşleşen PIT'in yerel tüketiciye gerçekten Data teslim etmesidir. RTT, bu PIT'in yerel başlangıcından teslimine kadardır. Sıfır ms yerel CS hit'inde mümkündür. Uygulanmayan Nonce/HopLimit/RTT alanları host CSV'de boştur. Kısa örneklerin ortalamaları performans üstünlüğü kanıtı değildir.
