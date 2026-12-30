"""Check the native save callback identity, not only neighbouring table bytes."""
import json
import struct
from pathlib import Path
import regions
from regions.adme_rev1_wilder import ADDR

root=Path(__file__).resolve().parent.parent
report=json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))
target=int(report['sources']['src/heap/eu_attic_furniture.c']['0x020A1508']['target'],16)|1
native=(regions.REGIONS['us1']['vanilla']/'arm9/arm9.bin').read_bytes()
site=ADDR[0x020E31C4]
assert struct.unpack_from('<I',native,site-0x02000000)[0]==target
assert site==0x020E258C
assert site!=0x020E257C  # Similar neighbouring table entry, but a different activity.
print(f'PASS: USA save callback {site:#x} points at native writer {target:#x}.')
