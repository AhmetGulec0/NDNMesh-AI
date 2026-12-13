from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[1]
text=(root/'delivery/size.txt').read_text();sections={}
for line in text.splitlines():
 m=re.match(r'\s*(\.\S+)\s+(\d+)\s+(\d+)',line)
 if m:sections[m[1]]=int(m[2])
symbols=(root/'results/pico_symbols.txt').read_text()
m=re.search(r'^([0-9a-f]+)\s+\w\s+__flash_binary_end$',symbols,re.M)
static=sum(sections.get(n,0) for n in ['.ram_vector_table','.data','.bss','.tdata','.tbss','.uninitialized_data'])
result={'target':'pico2_w ARM Cortex-M33','wifi_enabled':False,'physical_test':False,'flash_image_bytes':int(m[1],16)-0x10000000,'static_sram_bytes':static,'heap_reservation_bytes':sections['.heap'],'stack_reservation_bytes':sections['.stack_dummy'],'sram_with_reservations_bytes':static+sections['.heap']+sections['.stack_dummy'],'runtime_peak_measured':False}
(root/'results/pico_memory.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
