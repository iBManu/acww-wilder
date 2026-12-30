"""Run the design-shop regressions against the linked USA ARM payload.

Native menu, file and card APIs are simulated; this is not an in-game UI test.
Use the contextual map and fail rather than guess missing/ambiguous addresses.
"""
import json
import re
from types import ModuleType
from pathlib import Path

root = Path(__file__).resolve().parent.parent
report = json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))
layout = json.loads((root/'build/us1-port-compile/layout.json').read_text(encoding='utf-8'))
source = (root/'tools/test_design_pages.py').read_text(encoding='utf-8')
table = {0x02000000: 0x02000000,
         0x0229F99F: layout['heap_base']-1,
         0x0229F9A0: layout['heap_base']}

def translate(match):
    address = int(match.group(), 16)
    if address >= 0x02300000:
        return match.group()  # simulated test memory, not a native address
    if address not in table:
        key = f'0x{address:08X}'
        targets = {int(entries[key]['target'],16)
                   for entries in report['sources'].values() if key in entries}
        if len(targets) != 1:
            raise AssertionError(f'Missing/ambiguous test dependency {key}: {targets}')
        table[address] = targets.pop()
    return hex(table[address])

source = re.sub(r'0x0[12][0-9a-fA-F]{6}\b', translate, source)
source = source.replace("build / 'heap.map'", "build / 'us1-port-compile/heap.map'")
source = source.replace("build / 'extracted/arm9/hx_autoload.bin'",
                        "build / 'us1-port-compile/heap.bin'")
source = source.replace("build / 'extracted/files/menu/desi/b_myd_bg.bch'",
                        "build / 'us1-port/extracted/files/menu/desi/b_myd_bg.bch'")
harness = ModuleType('usa_design_pages_harness')
harness.__file__ = str(root/'tools/test_design_pages.py')
exec(compile(source, harness.__file__, 'exec'), harness.__dict__)
print('PASS: compiled USA design pages, shop arrows, names and write-failure preservation.')
