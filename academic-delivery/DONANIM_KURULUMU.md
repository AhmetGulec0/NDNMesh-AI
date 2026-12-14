# Fiziksel Pico 2 W hazırlığı

**Fiziksel kart, Wi-Fi multicast ve sensör testi yapılmadı.** Aşağıdaki açıklama mevcut Phase 2 kaynaklarının yapılandırma yöntemidir. Phase 3 firmware'i değiştirmez ve yeni ARM derlemesi yapmaz.

Gerekli kurulum: beş Raspberry Pi Pico 2 W, uygun USB güç/veri kabloları ve tüm kartların eriştiği ortak Wi-Fi AP. Ortak AP üzerindeki mantıksal NDN overlay kullanılır; 802.11s radyo mesh uygulanmaz.

| Düğüm | Derleme kimliği NDN_NODE_ID | İzinli komşular | Rol |
|---|---:|---|---|
| A | 0 | B, C | Üretici |
| B | 1 | A, D | İletici |
| C | 2 | A, D | Alternatif iletici |
| D | 3 | B, C, E | İletici |
| E | 4 | D | Tüketici |

Mevcut `delivery/phase2/NDNMesh-Phase2.uf2` **varsayılan E=4 kimliği** için derlenmiştir; aynı dosyayı beş düğümde kullanmak doğru değildir. İleride fiziksel kurulumda her kimlik için ayrı build dizini kullanılmalıdır. Örnek yapılandırma (bu aşamada çalıştırılmadı):

```bash
export PICO_SDK_PATH=/home/mazedrone/NDNMesh-phase2-sdk
cmake -S phase2 -B build/hardware-A -DNDN_PICO=ON -DPICO_BOARD=pico2_w -DNDN_NODE_ID=0
cmake --build build/hardware-A -j2
```

B–E için son parametreyi 1–4 ve build dizinini ilgili düğüm adı yapın. Flashlama, USB BOOTSEL yöntemiyle ilgili UF2'nin karta kopyalanmasıdır. Bu tarif fiziksel başarı kanıtı değildir.

Firmware açılışta USB Serial üzerinden şu **tek satırı**, alanları boşluklarla ayırarak bekler:

```text
SSID PASSWORD IP_A IP_B IP_C IP_D IP_E
```

Buradaki sözcükler yer tutucudur; gerçek şifreyi kaynak dosyasına, rapora veya yedek paketine koymayın. Wi-Fi adı/şifre içinde boşluk mevcut parser tarafından desteklenmez. DHCP rezervasyonlarıyla beş IP'yi sabitleyin, tüm kartlarda aynı IP eşlemesini girin. Yapılandırma her yeniden başlatmada USB'den girilir; kalıcı credential dosyası oluşturulmaz. Seri oturum kaydına şifreyi dahil etmeyin.

Taşıma multicast grubu `224.0.23.170`, UDP portu `56363`. Kaynak IPv4, port, komşuluk ve çerçeve hedef kimliği filtrelenir. AP istemci izolasyonu/multicast engeli gerçek kurulumda ayrıca kontrol edilmelidir. Bu filtreler kriptografik kimlik doğrulama değildir.

Bağlantıdan sonra E Serial girişine `/mesh/A/ping/1` veya `/mesh/A/temp/42` ve Enter gönderilir. Firmware'de sıcaklık dahili ADC kanal 4 üzerinden okunacak şekilde yazılmıştır; gerçek sıcaklık kalibrasyonu/doğrulaması yapılmadı. Host panelindeki sıcaklık bunun yerine açıkça sentetiktir. Panel şimdilik USB fiziksel kartlarını yönetmez.

Önceki linker ölçümü: flash 633.428 bayt; statik SRAM 192.800 bayt; minimum heap 2.048 ve stack 4.096 bayt dahil 198.944 bayt. Bunlar derleme ölçümüdür; gerçek tepe heap/stack değildir. SHA-256 bütünlüğü `results/phase3/integrity.json` dosyasındadır. Firmware içindeki modelin 100 ms zaman bütçesi dönüşte kontrol edilir; fiziksel inference gecikmesi ölçülmeden gerçek zaman garantisi verilemez.

## Fiziksel cihaz kabul testi planı (henüz uygulanmadı)

1. Beş Pico 2 W ve USB veri kablolarını hazırlayın. Ortak 2,4 GHz Wi-Fi ağı kullanın.
2. A-E için doğru kimlikli firmware üretip ayrı kartlara yükleyin; mevcut E UF2 diğer kimliklere aynen yüklenmez.
3. USB üzerinden SSID/parola ve beş IP eşlemesini girin; parolaları kaydetmeyin.
4. AP multicast ve kaynak IP/komşu filtrelemesini gerçek paketlerle doğrulayın.
5. Ping/Data, CS fresh/stale, HopLimit ve yanlış komşu reddini test edin.
6. B bağlantısını kesip C üzerinden ilk Data süresini fiziksel saatle ölçün.
7. Gerçek model inference gecikmesi ve çalışma zamanı stack/heap tepesini ölçün.
8. Her kartın seri kaydını, firmware hash ve hata sonuçlarını ayrı saklayın. Başarısız testleri rapordan çıkarmayın.
