from pathlib import Path
import json,re,hashlib
R=Path(__file__).resolve().parents[1];P=R.parent;O=P/'results/phase2'
sections={}
for line in (O/'arm_size.txt').read_text().splitlines():
 m=re.match(r'\s*(\.\S+)\s+(\d+)\s+(\d+)',line)
 if m:sections[m[1]]=int(m[2])
symbols=(O/'arm_symbols.txt').read_text();end=int(re.search(r'^([0-9a-f]+)\s+\w\s+__flash_binary_end$',symbols,re.M)[1],16)
static=sum(sections.get(k,0) for k in ['.ram_vector_table','.data','.bss','.tdata','.tbss','.uninitialized_data']);memory={'board':'pico2_w','wifi_enabled':True,'LLM_linked':True,'flash_bytes':end-0x10000000,'static_sram_bytes':static,'heap_reserved':sections['.heap'],'stack_reserved':sections['.stack_dummy'],'total_reserved_sram':static+sections['.heap']+sections['.stack_dummy'],'physical_test':False,'runtime_peak_measured':False}
(O/'arm_memory.json').write_text(json.dumps(memory,indent=2))
protected=[]
for line in (P/'results/SHA256SUMS.txt').read_text().splitlines():
 digest,relative=line.split('  ',1)
 if relative.split('/')[0] in ['core','host','firmware','delivery']:
  f=P/relative;protected.append({'file':relative,'unchanged':hashlib.sha256(f.read_bytes()).hexdigest()==digest})
assert protected and all(x['unchanged'] for x in protected)
(O/'phase1_integrity.json').write_text(json.dumps(protected,indent=2))
metrics=json.loads((O/'metrics.json').read_text());native=json.loads((O/'native_metrics.json').read_text());network=json.loads((O/'network_comparison.json').read_text())
rows='\n'.join('|{case}|{strategy}|{delivered}/{requested}|{rtt}|{tx}|{fallbacks}|'.format(**d,rtt='—' if d['rtt_mean_ms'] is None else f"{d['rtt_mean_ms']:.3f}") for d in network)
report=f'''# NDNMesh-AI Phase 2

12 Aralık 2026. **Karar: PARTIAL.** Tek sınırlı fine-tuning, gerçek C++ INT8 yönlendirme ve kısa UDP deneyleri tamamlandı. Wi-Fi ve model içeren Pico 2 W ARM firmware derlendi. Fiziksel kart/ağ testi yapılmadı. 100'er Interest ve 10 dakikalık deney çalıştırılmadı.

## Eğitim ve veri

Orijinal TinyStories 260K checkpoint kopyası kullanıldı. SHA-256: `{metrics['original_sha256']}`. BinaryLED dağıtım modeli veya Drone V5 ağırlıkları kullanılmadı. Model 260.032 parametredir. Tokenizer değişmedi, 512 token sözlüğü ve 64 token context kullanıldı. Kodlanmış istem 39 tokendir. Tüm veri tokenizer ile doğrulandı.

10.000 eğitim, 2.000 doğrulama, 2.000 test örneği üretildi. Beş etiketli düğümlü bağlı grafiklerin adjacency kimlikleri kümeler arasında ayrıldı. Aynı istemin kümeler arasında bulunması üretimde engellendi ve sonradan bağımsız denetlendi. Ayrım izomorfizm sınıflarına göre değildir; etiketli topoloji matrislerine göredir. Sonuç, sentetik gözlemler üzerindeki öğretmen stratejisiyle uyumdur; optimum gerçek ağ performansı iddiası değildir.

Öğretmen yalnız model girdisindeki bağlantı, RTT/kayıp sınıfı, geçmiş başarı, FIB, erişilebilirlik ve timeout gözlemlerini kullanır. Gizli grafik kenarları, gelecekteki arıza veya hedefe gerçek kalan mesafe öğretmene verilmez.

Tek eğitim çalışması {metrics['training']['steps']} adım ve {metrics['training']['seconds']:.3f} saniye sürdü. Son checkpoint kaydedildi; test başarısıyla checkpoint seçimi veya hiperparametre araması yapılmadı. Doğrulama doğruluğu %{metrics['validation']['accuracy']*100:.2f}.

| Ölçüm | Eğitim öncesi | FP32 sonrası | Gerçek C++ INT8 |
|---|---:|---:|---:|
| Test doğruluğu | %{metrics['before']['accuracy']*100:.2f} | %{metrics['after']['accuracy']*100:.2f} | %{native['accuracy']*100:.2f} |
| Macro F1 | {metrics['before']['macro_f1']:.6f} | {metrics['after']['macro_f1']:.6f} | {native['macro_f1']:.6f} |
| Geçersiz çıktı | %{metrics['before']['invalid_rate']*100:.2f} | %{metrics['after']['invalid_rate']*100:.2f} | %{native['invalid_rate']*100:.2f} |

INT8 paket {native['model_bytes']:,} bayt, checkpoint {metrics['checkpoint_bytes']:,} bayttır. Gerçek C++ test ortalama inference süresi {native['mean_inference_ms']:.3f} ms (2.000 örnek); PyTorch tek istek ortalaması {metrics['pytorch_inference_ms']['mean']:.3f} ms (20 örnek). Her ikisi bilgisayar CPU ölçümüdür. INT8 C++ çıktı matrisi nicemlenmiş PyTorch referansıyla eşleşti.

## Gerçek UDP deneyleri

Her strateji aynı kısa senaryoda üç istek gönderdi. Her ağ beş ayrı C++ süreç ve gerçek localhost UDP soketi kullandı. Strateji ağları farklı port aralıklarında eşzamanlı çalıştırıldı; ortak CPU yükü ölçümleri etkileyebilir. CS kapalıydı. Kayıp senaryosunda taşıma katmanı %20 kayıp uyguladı. B gecikmesi, B içeren her gönderime 200 ms ekledi. Arıza senaryosunda C 0,7 saniyede açıldı, B 0,9 saniyede kapandı. Küçük örneklerden istatistiksel üstünlük çıkarılamaz.

| Senaryo | Strateji | Teslim | Ortalama RTT ms | TX | FALLBACK |
|---|---|---:|---:|---:|---:|
{rows}

Geçersiz karar senaryosu gerçek inference sonrasında uygulanan açık fault injection'dır. Modelin doğal olarak geçersiz çıktı ürettiği iddia edilmez. Kayda geçen `INJECTED_INVALID_DECISION`, deterministik güvenlik katmanını sınar. Model kararları `MODEL`, güvenlik/timeout düzeltmeleri `FALLBACK` olarak ayrılır. FLOOD model etiketi ile hata sonrası flooding aynı şey değildir.

## ARM, Wi-Fi ve bellek

Eski SDK'ya dokunmadan `/home/mazedrone/NDNMesh-phase2-sdk` kopyasında yalnız cyw43-driver ve lwIP alt modülleri tamamlandı. Mevcut TinyUSB tekrar kullanıldı. Wi-Fi açık `PICO_BOARD=pico2_w` ARM Cortex-M33 derlemesi başarılıdır. `delivery/phase2/NDNMesh-Phase2.uf2`, ELF ve map dosyası yeni teslim çıktılarıdır. LLM INT8 ağırlıkları ve inference çalışma alanı bu ELF içinde bağlıdır.

- Flash: {memory['flash_bytes']:,} bayt.
- Statik SRAM: {memory['static_sram_bytes']:,} bayt.
- Minimum heap rezervi: {memory['heap_reserved']:,}; stack rezervi: {memory['stack_reserved']:,} bayt.
- Rezervlerle SRAM: {memory['total_reserved_sram']:,} bayt.

Bu değerler linker ölçümüdür; çalışma zamanı tepe SRAM ve fiziksel inference süresi ölçülmedi. Multicast 224.0.23.170, port 56363 ve kaynak IP/komşu filtresi korundu. Bu ağ ortak AP üzerindeki mantıksal NDN overlay'idir, radyo seviyesinde 802.11s mesh değildir. Wi-Fi, AP multicast, ADC ve gerçek kartta LLM yönlendirme doğrulanmadı.

## Koruma ve sınırlılıklar

Phase 1 çekirdek, host, firmware ve teslim dosyaları SHA-256 karşılaştırmasıyla değişmeden doğrulandı. Phase 2 ayrı `phase2/` altında ilerledi. Önceki iki projenin modelleri ve kaynakları değiştirilmedi.

100 ms inference bütçesi çağrı dönüşünde kontrol edilir, gerçek zamanlı preemption değildir. Pico üzerinde bunun aşılması olasıdır; firmware bu durumda açık FALLBACK kullanacak şekilde hazırlanmıştır. Bu davranış fiziksel kartta henüz ölçülmedi. Mevcut gözlemler yerel başarılı Data ve PIT zaman aşımından türetilir; bilinmeyen komşu başlangıçta erişilebilir varsayılır. Bu sentetik eğitim dağılımıyla gerçek ağ arasında fark yaratabilir.

Phase 3 için engeller: gerçek kart ve Wi-Fi doğrulaması, gerçek inference zaman bütçesi, stack/heap tepe ölçümü, daha geniş/tekrarlı ağ karşılaştırması. Yeni geliştirme veya uzun deney bu çalışma içinde başlatılmadı.
'''
(P/'docs/PHASE2_REPORT.md').write_text(report,encoding='utf-8');print(json.dumps(memory))
