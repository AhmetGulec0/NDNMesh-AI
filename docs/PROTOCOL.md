# Paket profili ve standart sınırları

## Dayanak

12 Aralık 2026 tarihinde resmi NDN Packet Format v0.3 belgeleri kontrol edildi:

- [TLV kodlama](https://docs.named-data.net/NDN-packet-spec/current/tlv.html)
- [Interest](https://docs.named-data.net/NDN-packet-spec/current/interest.html)
- [Data](https://docs.named-data.net/NDN-packet-spec/current/data.html)
- [İmza](https://docs.named-data.net/NDN-packet-spec/current/signature.html)

Uygulama, bu standardın istenen alanlarını içeren **sınırlı bir profilidir**, genel amaçlı NFD yerine geçmez. Üretilen çekirdek paketler NDN TLV biçimindedir. Uygulama profili yalnız GenericNameComponent kullanır. Signed Interest, ApplicationParameters, ForwardingHint, KeyLocator, diğer imza algoritmaları, diğer ad bileşeni türleri, ContentType/FinalBlockId ve NDNLP parçalama bu aşamada desteklenmez. Desteklenmeyen kritik alanlar reddedilir. ApplicationParameters özel olarak reddedilir.

## Alanlar

| Tür | Kod | Uygulama |
|---|---:|---|
| Interest / Data | 0x05 / 0x06 | Dış TLV |
| Name / GenericNameComponent | 0x07 / 0x08 | Bileşen temelli karşılaştırma |
| CanBePrefix / MustBeFresh | 0x21 / 0x12 | Sıfır uzunluklu bayrak |
| Nonce | 0x0A | Tam dört bayt |
| InterestLifetime | 0x0C | NNI, varsayılan 4000 ms |
| HopLimit | 0x22 | Tam bir bayt |
| MetaInfo / FreshnessPeriod | 0x14 / 0x19 | Önbellek tazeliği |
| Content | 0x15 | En fazla 256 bayt |
| SignatureInfo / SignatureType | 0x16 / 0x1B | DigestSha256 tür değeri 0 |
| SignatureValue | 0x17 | 32 bayt SHA-256 özeti |

VAR-NUMBER en kısa 1/3/5/9 bayt gösterimi kullanır; çok baytlı değerler big-endian'dır. Tür 0 ve 32 bit üstü tür numarası reddedilir. NNI uzunluğu yalnız 1/2/4/8 bayt olabilir. Ad önce gelir. Tekrarlanan alanlar, kesilmiş paketler, geçersiz uzunluklar, bilinmeyen kritik TLV'ler ve yanlış digest reddedilir. Bilinmeyen kritik olmayan alanlar atlanır. Kritik olmayan sıra dışı alanlar standart genişletilebilirlik kuralına göre atlanır.

Interest adında en az bir bileşen gerekir. Ağdan gelen Interest Nonce içermelidir; yerel eksik Nonce için çekirdek değer ekleyebilir. URI yardımcı işlevi basit `/mesh/A/...` metinlerini işler; yüzde kaçışlarını geri çözmez. Çözücüde Generic bileşen verileri ham bayt olarak saklanır.

Data için SignatureInfo ve SignatureValue zorunludur. Digest, Name TLV başlangıcından SignatureValue TLV öncesine kadarki özgün baytları kapsar. Dış Data başlığı imzalanmaz. Data iletiminde orijinal wire baytları korunur. `results/independent_checks.json`, sabit Interest referans baytlarını ve Data digest'inin bağımsız hashlib kontrolünü belgeler. DigestSha256 bütünlüğü denetler; üretici kimliğini doğrulamaz ve saldırgana karşı kaynak güveni sağlamaz.

## İletim politikaları

- HopLimit 0 girişte düşer. Kabul edilen pakette değer bir azaltılır; 0'a ulaşırsa yerel üretici/CS yanıtı mümkün, ağ iletimi yasaktır. Yerel tüketici isteği de aynı pipeline'a girer; üç bağlantılık referans deneyde başlangıç 8 kullanılır.
- Lifetime 0 uygulama tarafından reddedilir; kaynak tüketimini sınırlamak için 60.000 ms üstü değerler yerel politikayla sınırlandırılır.
- Aynı Name ve Nonce, 64 kayıtlık bounded seen tablosunda 60 saniyeye kadar bastırılır. Kapasite dolunca en eski yuva döner; sınırsız replay koruması iddiası yoktur.
- PIT anahtarı Name + CanBePrefix + MustBeFresh'tir. Farklı Nonce taşıyan eşdeğer istekler birleştirilir. İlk girişin süresi/RTT başlangıcı korunur.
- Data yalnız eşleşen ve süresi geçmemiş PIT varsa kabul edilir. MustBeFresh CS seçimine uygulanır. FreshnessPeriod yoksa/sıfırsa veri hemen stale kabul edilir.
- FIB, Data yönünden `/mesh/A` gibi ilk iki bileşenli üretici önekini öğrenir. Arama en uzun önek eşleşmesidir. Kayıt ömrü 30 saniyedir.
- Öğrenilmiş yoldaki PIT zaman aşımında ilgili öğrenme silinir, yeni Nonce ile bir kez flooding denenir. İkinci zaman aşımı PIT'i siler. Bu otomatik bir üretici uygulama retransmission mekanizmasının tamamı değildir.

## Taşıma ayrımı

Host: NDN TLV doğrudan UDP payload'udur. Fiziksel Wi-Fi hazırlığında ortak multicast ortamında mantıksal alıcıyı seçmek için `N M 01 sender receiver` biçiminde beş bayt yerel zarf kullanılır. Zarfın ardından aynı NDN TLV gelir. Bu zarf NDN Packet v0.3 veya NDNLPv2'nin bir parçası olarak sunulmaz. IP kaynak beyaz listesi ve topoloji filtreleri birlikte denetlenir. Bu filtreler kriptografik kimlik doğrulama değildir.
