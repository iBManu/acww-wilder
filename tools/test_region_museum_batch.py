"""Run batch donation against the USA ledger and native donation callback.

Pocket/menu/dialogue/calendar APIs are simulated, not the native ledger logic.
This does not replace an in-game museum UI test.
"""
import json
import re
from pathlib import Path
from remap_region import Remapper
from regional_overlays import layouts

root = Path(__file__).resolve().parent.parent
report = json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))
layout = json.loads((root/'build/us1-port-compile/layout.json').read_text(encoding='utf-8'))
mapper = Remapper('us1')
table = {0x02000000: 0x02000000, 0x0225e134: mapper.code(0x0225e134,'ov047')[0]}
for entries in report['sources'].values():
    for key, entry in entries.items():
        value = int(key,16)
        if value < 0x02203D20:
            target = int(entry['target'],16)
            assert value not in table or table[value] == target
            table[value] = target
table.update({int(k,16):int(v['target'],16)
              for k,v in report['sources']['src/heap/eu_museum_batch.c'].items()})

def translate(match):
    value = int(match.group(),16)
    if value >= 0x02300000:
        return match.group()
    if value not in table:
        target, evidence = mapper.code(value, 'arm9')
        assert target is not None, (hex(value), evidence)
        table[value] = target
    return hex(table[value])

source = (root/'tools/test_museum_batch.py').read_text(encoding='utf-8')
start = source.index('for address,path in ')
end = source.index('regs=',start)
source = source[:start] + 'load_native(u)\n' + source[end:]
source = source.replace("root/'build/heap.map'", "root/'build/us1-port-compile/heap.map'")
source = re.sub(r'0x0[12][0-9a-fA-F]{6}\b', translate, source)

def load_native(u):
    extracted = root/'build/us1-port/extracted'
    u.mem_write(0x02000000,(extracted/'arm9/arm9.bin').read_bytes())
    auto = extracted/'arm9/unk_autoload_2.yaml'
    base = int(re.search(r'^base_address: (\d+)',auto.read_text(),re.M)[1])
    u.mem_write(base,(auto.with_suffix('.bin')).read_bytes())
    u.mem_write(layout['heap_base'],(root/'build/us1-port-compile/heap.bin').read_bytes())
    native = layouts(extracted)
    u.mem_write(native[47].base,(extracted/'arm9_overlays/ov047.bin').read_bytes())

exec(compile(source,str(root/'tools/test_museum_batch.py'),'exec'),
     dict(__file__=str(root/'tools/test_museum_batch.py'),load_native=load_native))
print('PASS: USA compiled batch donation with native USA museum ledger/callback.')
