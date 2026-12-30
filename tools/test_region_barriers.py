"""Exercise USA barrier edits, all connections and generated geometry.

Field, allocation and cache-flush APIs are mocked; this is not a GPU/FPS test.
"""
import json
import re
from pathlib import Path

root=Path(__file__).resolve().parent.parent
report=json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))
layout=json.loads((root/'build/us1-port-compile/layout.json').read_text(encoding='utf-8'))
def translate(match):
    value=int(match.group(),16)
    if value==0x02000000 or value>=0x02300000:return match.group()
    if value==0x0229F9A0:return hex(layout['heap_base'])
    key=f'0x{value:08X}'
    targets={int(e[key]['target'],16) for e in report['sources'].values() if key in e}
    assert len(targets)==1,(key,targets)
    return hex(targets.pop())
source=(root/'tools/test_barriers.py').read_text(encoding='utf-8')
source=re.sub(r'0x0[12][0-9a-fA-F]{6}\b',translate,source)
source=source.replace("root/'build/heap.map'","root/'build/us1-port-compile/heap.map'")
source=source.replace("root/'build/extracted/arm9/hx_autoload.bin'","root/'build/us1-port-compile/heap.bin'")
source=source.replace("root.parent/'ADMP-extracted/files/fg/obj_myD.nsbmd'",
                      "root.parent/'ADME1-extracted/files/fg/obj_myD.nsbmd'")
exec(compile(source,str(root/'tools/test_barriers.py'),'exec'),
     dict(__file__=str(root/'tools/test_barriers.py')))
print('PASS: USA compiled barriers and native USA path-model geometry checks.')
