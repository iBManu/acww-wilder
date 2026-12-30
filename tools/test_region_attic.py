"""Run attic footprint/wardrobe-gate/floor-UV regressions on USA ARM code.

Native owner/scene/render APIs are simulated. The native wardrobe gate and
USA room-model display lists are loaded from the corresponding binaries.
"""
import json
import re
from pathlib import Path
from remap_region import Remapper
from regional_overlays import layouts

root=Path(__file__).resolve().parent.parent
report=json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))
layout=json.loads((root/'build/us1-port-compile/layout.json').read_text(encoding='utf-8'))
native=layouts(root/'build/us1-port/extracted')
mapper=Remapper('us1')
table={0x02000000:0x02000000,0x0229F9A0:layout['heap_base'],0x02207F60:native[4].base}
for old in (0x0220BF34,0x02213188,0x022132C8,0x02227cc8,0x0200d714,0x020b57a4):
    target,evidence=mapper.code(old,'ov004' if old>=0x02200000 else 'arm9')
    assert target is not None,(hex(old),evidence)
    table[old]=target
def translate(match):
    value=int(match.group(),16)
    if value>=0x02300000:return match.group()
    if value not in table:
        key=f'0x{value:08X}'
        targets={int(e[key]['target'],16) for e in report['sources'].values() if key in e}
        assert len(targets)==1,(key,targets)
        table[value]=targets.pop()
    return hex(table[value])
for name in ('test_attic_wardrobe.py','test_attic_floor_uv.py'):
    source=(root/'tools'/name).read_text(encoding='utf-8')
    source=re.sub(r'0x0[12][0-9a-fA-F]{6}\b',translate,source)
    source=source.replace("root/'build/heap.map'","root/'build/us1-port-compile/heap.map'")
    source=source.replace("root/'build/extracted/arm9/hx_autoload.bin'","root/'build/us1-port-compile/heap.bin'")
    source=source.replace("root/'build/extracted/arm9_overlays/ov004.bin'","root/'build/us1-port/extracted/arm9_overlays/ov004.bin'")
    # The clean USA archives are LZ77 wrapped; the resource adapter installs
    # uncompressed room archives. Check the actual candidate's display lists.
    source=source.replace("root.parent/f'ADMP-extracted/files/bg/a256/",
                          "root/f'build/us1-port/extracted/files/bg/a256/")
    exec(compile(source,str(root/'tools'/name),'exec'),dict(__file__=str(root/'tools'/name)))
print('PASS: USA attic footprint, native wardrobe gate and both native floor models.')
