from pathlib import Path
import json,csv,hashlib,statistics,math
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]; O=R/'results/phase3'; D=R/'docs'; P=O/'plots';P.mkdir(exist_ok=True)
rows=json.loads((O/'performance.json').read_text()); main=[x for x in rows if not x['experiment'].endswith('failure')]; fail=[x for x in rows if x['experiment'].endswith('failure')]
end=json.loads((O/'endurance/summary.json').read_text()) if (O/'endurance/summary.json').exists() else {'completed_600_seconds':False,'status':'Still running'}
integrity=[]
for manifest,base in [(R/'results/SHA256SUMS.txt',R),(R/'results/phase2/SHA256SUMS.txt',R/'phase2'),(R/'results/phase2/firmware_sha256.txt',R)]:
 for line in manifest.read_text().splitlines():
  if not line.strip():continue
  digest,name=line.split(maxsplit=1);path=base/name.strip().lstrip('*');actual=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
  integrity.append({'file':str(path.relative_to(R)),'expected':digest,'actual':actual,'match':actual==digest})
(O/'integrity.json').write_text(json.dumps(integrity,indent=2));assert all(x['match'] for x in integrity), 'Protected file mismatch'
fields=['experiment','strategy','hops','cache_enabled','requested','successful','failed','not_issued','mean_rtt_ms','median_rtt_ms','p95_rtt_ms','wire_packets','consumer_cache_hit_rate','model_decisions','fallback_events','mean_llm_inference_ms']
with (O/'performance.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19);titlefont=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',27)
def chart(filename,title,labels,series,unit):
 width=1300;height=max(380,140+len(labels)*54);im=Image.new('RGB',(width,height),'white');d=ImageDraw.Draw(im);d.text((30,22),title,fill='#15263c',font=titlefont)
 colors=['#128b86','#e0a13c','#5776cb'];mx=max([v for _,vals in series for v in vals]+[1])*1.13
 for j,(label,vals) in enumerate(series):d.text((35+j*350,65),label,fill=colors[j],font=font)
 for i,label in enumerate(labels):
  y=110+i*54;d.text((30,y),label,fill='#15263c',font=font)
  for j,(_,values) in enumerate(series):
   v=values[i];yy=y+j*14;length=v/mx*720;d.rectangle((360,yy,360+length,yy+10),fill=colors[j]);d.text((370+length,yy-5),f'{v:.2f}',fill=colors[j],font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13))
 d.text((30,height-30),'Gerçek C++ / WSL UDP; '+unit+' · Fiziksel Pico ölçümü değildir.',fill='#526377',font=font);im.save(P/filename)
off=[x for x in main if not x['cache_enabled']];short={'FLOODING':'Flooding','SELF_LEARNING':'Self-Learning','LLM_FORWARDING':'TinyStories'}
labels=[f"{short[x['strategy']]} / {x['hops']} atlama" for x in off]
chart('rtt_comparison.png','RTT karşılaştırması — CS kapalı',labels,[('Ortalama',[x['mean_rtt_ms'] for x in off]),('Medyan',[x['median_rtt_ms'] for x in off]),('p95',[x['p95_rtt_ms'] for x in off])],'ms')
chart('packet_success.png','Interest karşılanma oranı — CS kapalı',labels,[('Başarı (%)',[100*x['satisfaction_rate'] for x in off])],'%')
on=[next(y for y in main if y['strategy']==x['strategy'] and y['hops']==x['hops'] and y['cache_enabled']) for x in off]
chart('cache_comparison.png','Önbelleğin ortalama RTT etkisi',labels,[('CS kapalı',[x['mean_rtt_ms'] for x in off]),('CS açık',[x['mean_rtt_ms'] for x in on])],'ms; tüketici isabeti ayrıca CSV içinde')
chart('failure_recovery.png','B kapatıldıktan sonra ilk Data', [short[x['strategy']] for x in fail],[('Toparlanma',[x['recovery_to_first_data_ms'] or 0 for x in fail])],'ms; planlı tek arıza / strateji')
def table(data):
 s='| Strateji | Atlama | CS | Başarı | Ort. ms | Medyan ms | p95 ms | UDP TX | CS tüketici isabeti | LLM / fallback |\n|---|---:|---|---:|---:|---:|---:|---:|---:|---:|\n'
 for x in data:s+=f"|{x['strategy']}|{x['hops']}|{'Açık' if x['cache_enabled'] else 'Kapalı'}|{x['successful']}/{x['planned']}|{x['mean_rtt_ms']:.2f}|{x['median_rtt_ms']:.2f}|{x['p95_rtt_ms']}|{x['wire_packets']}|%{100*x['consumer_cache_hit_rate']:.1f}|{x['model_decisions']} / {x['fallback_events']}|\n"
 return s
failure='| Strateji | Başarı | İlk Data ms | D tarafından öğrenilen yüzler | LLM / fallback |\n|---|---:|---:|---|---:|\n'
for x in fail:failure+=f"|{x['strategy']}|{x['successful']}/{x['planned']}|{x['recovery_to_first_data_ms']}|{', '.join(dict.fromkeys(x['D_learned_faces']))}|{x['model_decisions']} / {x['fallback_events']}|\n"
method='''Beş ayrı gerçek C++ süreç ve localhost UDP soketleri kullanıldı. Core seed=42; taşıma gecikmesi gönderim başına sabit 2 ms, enjekte kayıp yok. Stratejiler ayrı portlarda eşzamanlı yürütüldü. Her strateji/atlama/CS birleşiminde 100 Interest: 18 seri, toplam 1.800 Interest. Tüketici 1 atlamada B (A–B), 2 atlamada D (A–B/A–C/B–D/C–D), 3 atlamada E (ayrıca D–E). Üretici A. İstek adı /mesh/A/ping/1; hedef aralık 250 ms, en fazla bir bekleyen uygulama isteği; fresh Data süresi 1.000 ms. Bu tekrar eden ad, önbelleğin etkisini ölçer; farklı adlardan oluşan iş yükünü temsil etmez.

Başarısız istekler requests.csv içinde tutulur, başarı paydasından çıkarılmaz. RTT yalnız yanıtlanan isteklerin uygulama REQUEST–DELIVER farkıdır; medyan ve nearest-rank p95 kullanılır. CS yerel yanıtında 0 ms, ölçüm çözünürlüğü nedeniyle mümkündür. UDP TX, sendto başarılı olan gerçek datagram sayısıdır; alıcıda teslim garantisi değildir. Tüketici isabet oranı CACHE/uygulama isteğidir. JSON ayrıca tüm düğümlerde CACHE/Interest RX oranını içerir.

NTFS/WSL üzerinde senkron CSV/JSONL ve snapshot yazımı, Python gözlemi, paralel stratejiler ve kesintisiz test CPU/disk yükü oluşturur. RTT taşıma gecikmesine ek bu yükü içerir; Pico veya gerçek radyo gecikmesi değildir. Tek seed ve tek çalışma istatistiksel üstünlük iddiasına yeterli değildir. Geçici snapshot okuma hatası nedeniyle yarım kalan çalışmalar *_interrupted_* altında ham kayıtları ve summary.json ile korundu; ana 18-seri tablosuna karıştırılmadı. Tamamlanmış seriler tekrar edilmedi.

Arıza deneyleri ayrı ayrı 20 Interest içerir. C başlangıçta kapalıdır, 1,0 s sonra açılır; B yaklaşık 1,3 s sonra kapatılır. Ölçüm kapatma komutunun monotonik zamanından tüketicide ilk sonraki DELIVER'a kadardır. Zamanlayıcı hassasiyeti ve uçuşta paketler bu ölçüme dahildir. D'nin C yüzünden FIB öğrenmesi alternatif yolu ayrıca kanıtlar.
'''
mem='| Deney | PIT ort./tepe % | FIB ort./tepe % | CS ort./tepe % | ru_maxrss tepe KiB |\n|---|---:|---:|---:|---:|\n'
for x in main:
 vals=[f"{100*x['occupancy'][k]['sampled_mean_fraction']:.2f} / {100*x['occupancy'][k]['sampled_max_fraction']:.2f}" for k in ['pit','fib','cs']]
 mem+=f"|{x['experiment']}|{'|'.join(vals)}|{max(x['peak_rss_kib_by_node'].values())}|\n"
llm=[x for x in rows if x['model_decisions']];calls=sum(x['model_decisions'] for x in llm);fallbacks=sum(x['fallback_events'] for x in llm);inf=sum(x['mean_llm_inference_ms']*x['model_decisions'] for x in llm)/calls
perf=f'''# Phase 3 performans sonuçları
12 Aralık 2026 — yalnız gerçek host / yerel UDP ölçümü.

## Yöntem
{method}
## 100 Interest serileri
{table(main)}
## Arıza ve alternatif yol
{failure}
## LLM ve bellek
Toplam {calls} gerçek model kararı, {fallbacks} fallback olayı; oran %{100*fallbacks/calls:.2f}. Karar ağırlıklı ortalama inference {inf:.3f} ms. Her seri için p95 inference summary.json içindedir. Fallback olayları protokol yeniden denemelerini de içerir; aynı karar başına birden çok olay olabilir. Modelin FLOOD etiketi fallback değildir.

PIT 16, FIB 8, CS 8 kayıt kapasitesi. Aşağıdaki doluluklar 100 ms aralıklı beş düğüm snapshot örneklerinin ortalaması ve örneklenen tepesidir; kısa süreli anlık tepeler kaçabilir. CS sayımı süresi dolmuş ama tahliye edilmemiş kayıtları da içerir. ru_maxrss süreç yüksek su çizgisidir; fork/exec öncesi başlatıcı bellek geçmişinden etkilenebilir ve salt C++ heap büyüklüğü değildir. Kesintisiz deneyde /proc üzerinden mevcut VmRSS/VmHWM ayrıca kaydedilir; bu değerler Pico SRAM değildir.

{mem}
## Kesintisiz deney
```json
{json.dumps(end,ensure_ascii=False,indent=2)}
```

## Kanıtlar
Ham CSV/JSONL: results/phase3/<deney>/. İstek muhasebesi requests.csv; birleşik performance.csv ve performance.json. Grafikler results/phase3/plots/ içindedir. Endurance memory_samples.json Linux süreç belleğini içerir.
'''
(D/'PERFORMANCE_RESULTS.md').write_text(perf,encoding='utf-8')
report=f'''# Phase 3 raporu
12 Aralık 2026. Host deneyleri ve canlı demo tamamlandı; fiziksel donanım doğrulaması bakımından **PARTIAL**.

## Kapsam ve koruma
Yeni model eğitilmedi, önceki projelere dokunulmadı. Phase 1 ve Phase 2 koruma manifestlerindeki {len(integrity)} dosya SHA-256 ile eşleşti (results/phase3/integrity.json). Mevcut checkpoint, INT8 ağırlıkları, Wi-Fi UF2/ELF/map değişmedi. Yeni derleme yalnız ayrı phase3/build/ndn_live host yürütülebiliridir; firmware derlenmedi. Phase 3 core kopyasına yalnız okuma amaçlı snapshot/FIB sayacı eklendi; packet/forwarder/SHA kaynakları korunmuştur. Gerçek inference Phase 2 C++ INT8 runtime'ını ve modelini kullanır.

## Deney sonucu
{sum(x['successful'] for x in main)}/{sum(x['planned'] for x in main)} Interest karşılandı; üç strateji, üç atlama ve CS açık/kapalı 18 seri tamamlandı. Başarısız ve kesintiye uğrayan kayıtlar silinmedi. LLM {calls} karar, {fallbacks} fallback, ortalama {inf:.3f} ms host inference. Ayrıntılı ortalama/medyan/p95, paket, CS, doluluk ve bellek ölçümleri PERFORMANCE_RESULTS.md içindedir.

{failure}
Kesintisiz testin gerçek sonucu: `{json.dumps(end,ensure_ascii=False)}`. Bu deney önceki değişmemiş Phase 2 host çalıştırılabilirini kullanır; dashboard ise ayrı gözlemlenebilir Phase 3 host süreçlerini kullanır. Farklı portlar çakışmayı önler.

## Canlı panel
Hafif standart Python HTTP sunucusu ve bağımlılıksız HTML/CSS/JS. Beş gerçek C++ UDP süreci, B/C açma-kapatma, üç strateji, CS kontrolü, ping/sıcaklık istekleri, gerçek PIT/FIB/CS snapshot, model girdisi/çıktısı, fallback ve geçmiş sonuç grafikleri bulunur. Animasyon yalnız başarılı gerçek WIRE_TX olaylarıyla başlar; ekranda görünebilmesi için süre ölçeklidir. Geçmiş olaylar yeni paket gibi oynatılmaz. Sıcaklık host tarafından sentetik olarak üretilir ve etiketlenir. Ağ süreçlerini durdurma ve paneli tamamen kapatma düğmeleri vardır. Loopback sunucu, aynı-origin kontrolü, tek süreç dosya kilidi ve ayrı UDP portları kullanılır.

Gerçek ekran görüntüsü: results/phase3/screenshots/dashboard_live.jpg. Canlı ping ve sıcaklık isteklerinin Data dönüşleri tarayıcıda doğrulandı. Kısayol ve başlatma scripti mevcut sunucuyu tekrar kullanır.

## Firmware ve sınırlılıklar
Wi-Fi + LLM UF2/ELF bütünlüğü doğrulandı. Önceki linker ölçümü: flash 633.428 bayt, statik SRAM 192.800 bayt, heap/stack rezervleriyle 198.944 bayt. Yeni fiziksel ölçüm değildir. E düğümüne ait mevcut firmware tüm kartlara aynı haliyle yüklenmemelidir; kimlikler derleme zamanında seçilir (HARDWARE_SETUP.md).

Fiziksel Pico 2 W, Wi-Fi/AP multicast, gerçek sensör, kart inference süresi ve çalışma zamanı SRAM tepesi doğrulanmadı. Host sonuçları fiziksel sonuç değildir. Deneyler tek seed/tek tekrar ve gözlem yükü altında alınmıştır. Modelin eğitim genelleme sonucu Phase 2 raporundaki sentetik test doğruluğudur; bu bölüm yeniden eğitim veya yeni genelleme iddiası içermez. 100 ms inference bütçesi çağrı sonrası kontrol edilir, sert gerçek zamanlı kesme değildir.

## Teslim
Kaynaklar phase3/, başlatıcı scripts/start_dashboard.ps1, gerçek ölçümler results/phase3/, raporlar docs/ içindedir. Final yedek masaüstünde NDNMesh-AI-PHASE3-FINAL.zip olarak hazırlanır. Akademik host demosu kullanılabilir; gerçek donanım iddiaları için hazır değildir.
'''
(D/'PHASE3_REPORT.md').write_text(report,encoding='utf-8')
(O/'final_summary.json').write_text(json.dumps({'main_success':sum(x['successful'] for x in main),'main_total':sum(x['planned'] for x in main),'llm_decisions':calls,'fallbacks':fallbacks,'inference_mean_ms':inf,'endurance':end,'integrity_files':len(integrity),'integrity_pass':True,'failure':fail},indent=2))
print(json.dumps({'cases':len(main),'success':sum(x['successful'] for x in main),'calls':calls,'fallbacks':fallbacks,'inference_ms':inf,'endurance':end,'integrity_files':len(integrity)},ensure_ascii=False))
