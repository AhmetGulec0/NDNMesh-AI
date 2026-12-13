# NDNMesh AI demo kılavuzu

Masaüstündeki **NDNMesh AI** kısayoluna çift tıklayın. Alternatif PowerShell komutu:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\ProjeX\NDNMesh-AI\scripts\start_dashboard.ps1
```

Panel: http://127.0.0.1:8765 . Mevcut Ubuntu-24.04 WSL, Python 3 ve `phase3/build/ndn_live` kullanılır; yeni paket gerekmez. Başlatıcı mevcut sunucuyu tekrar kullanır; Linux dosya kilidi ikinci panelin aynı ağ süreçlerini açmasını engeller. Bu script bu çalışma içinde gerçek sunucu başlangıcıyla doğrulandı.

1. TinyStories, Self-Learning veya Flooding seçin. CS tercihini belirleyip **Uygula / ağı yeniden başlat** düğmesine basın. Bu işlem tabloları ve sayaçları sıfırlar; eski kayıtlar korunur.
2. **Ping isteği gönder** ile E'den A'ya gerçek Interest yollayın. Data geldiğinde başarı, RTT ve kullanılan Data yolu görünür. Bir istek tamamlanmadan yeni istek göndermeyin.
3. **Sıcaklık iste** ile `synthetic_sensor:23.50C` host verisini alın. Bu fiziksel sensör ölçümü değildir.
4. B'yi kapatıp tekrar istekte bulunun. C açıksa protokol alternatif yolu deneyebilir. İlgili MODEL ve FALLBACK kayıtlarını inceleyin. B ve C birlikte kapatılırsa başarısızlık beklenir.
5. Düğüm seçicisinden PIT, FIB ve CS anlık tablolarını açın. Tablo örnekleme 100 ms, panel sorgulama 500 ms'dir; kısa PIT kayıtları ekranda kaçabilir. Kapalı düğümün son snapshot'ı geçmiş durumdur.
6. **Ağı güvenle durdur** yalnız C++ düğümlerini kapatır. Tekrar başlatmak için Uygula'yı kullanın. **Paneli ve ağı kapat** HTTP sunucusunu da kapatır. Tarayıcı sekmesini kapatmak ağ süreçlerini kapatmaz.

Paket animasyonları yalnız gerçek başarılı UDP gönderimlerinden türetilir; 650 ms görsel animasyon süresi ağ RTT'si değildir. Son iki saniyeden eski olaylar paket olarak yeniden oynatılmaz. Gerçek model girdisi ve tek-token sınıf çıktısı gösterilir; deterministik güvenlik müdahaleleri FALLBACK olarak ayrı sayılır. Paneldeki başarı oranı, o anda bekleyen istekleri de paydada içerdiğinden istek sürerken geçici düşebilir.

Ham demo kayıtları `results/phase3/dashboard_*/` içindedir. Performans grafikleri `results/phase3/plots/`, gerçek ekran görüntüleri `results/phase3/screenshots/` altındadır. Deney geçmişi tamamlanmış seri sonuçlarından okunur; panel performans deneylerini otomatik yeniden çalıştırmaz.

Sorun giderme: `results/phase3/dashboard_server.log` dosyasını okuyun. 8765/TCP ve 37000–37004/UDP başka uygulamaya ayrılmış olmamalıdır. Panel yalnız bu bilgisayarın loopback adresinde dinler. Yedekten yeni bilgisayara taşımada host yürütülebiliri için `cmake -S phase3 -B phase3/build && cmake --build phase3/build -j2` gerekir; bu komut firmware üretmez.
