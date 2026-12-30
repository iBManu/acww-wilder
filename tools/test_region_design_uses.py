"""Check USA extended-design references and brush ARM routines.

Native resource/field APIs are mocked. Native aliases and inserted field code
run from the built binaries; actual rendering still needs in-game validation.
"""
import re
import test_region_design_pages as port
from regions.adme_rev1_wilder import ADDR
from regional_overlays import layouts
from remap_region import Remapper

source = (port.root/'tools/test_design_uses.py').read_text(encoding='utf-8')
references = source.split('# Exercise the actual linked alias')[0]
draw = '# A previously bound ground material' + source.split('# A previously bound ground material')[1].split('# One brush stroke')[0]
copy = '# The stock CopySlot' + source.split('# The stock CopySlot')[1]
mapper = Remapper('us1')
for old in (0x0205CB2C,0x0205CE54,0x0205CE64,0x0203C784,0x0211942C,0x0205CE48):
    target,evidence = mapper.code(old,'arm9' if old<0x020E0000 else None)
    assert target is not None,(hex(old),evidence)
    port.table[old]=target
copy_start=port.table[0x0205CB2C]
assert ADDR[0x0205CB66]-copy_start==0x3A
assert ADDR[0x0205CB7C]-copy_start==0x50
copy = copy.replace("'extracted/arm9/arm9.bin'", "'us1-port/extracted/arm9/arm9.bin'")
copy = copy.replace('[0x5cb2c:0x5cc28]',f'[{copy_start-0x02000000}:{copy_start-0x02000000+0xfc}]')
production = '# Exercise the actual linked alias' + source.split('# Exercise the actual linked alias')[1].split('# A previously bound ground material')[0]
alias = ADDR[0x0203C780]
guard = ADDR[0x022211C6]
field_base = layouts(port.root/'build/us1-port/extracted')[3].base
port.table.update({0x0203C77C:alias-4,0x0203C780:alias,
                   0x02207F60:field_base,0x022211C6:guard,
                   0x022211C7:guard|1,0x022211D0:guard+10})
production = production.replace("'extracted/arm9/arm9.bin'", "'us1-port/extracted/arm9/arm9.bin'")
production = production.replace("'extracted/arm9_overlays/ov003.bin'", "'us1-port/extracted/arm9_overlays/ov003.bin'")
production = production.replace('[0x3c77c:0x3c784]',f'[{alias-4-0x02000000}:{alias+4-0x02000000}]')
brush = source.split('# One brush stroke')[1].split('# The stock CopySlot')[0]
# The old EU event address is a forbidden call, not a port dependency. Reject
# any unexpected native brush call rather than invent a mapping for that API.
brush = brush.replace('    elif addr==0x0221d458:events.append(1);result=0\n', '')
brush = brush.replace('    if result is not None:',
                      "    if result is None and addr not in port.table.values(): raise AssertionError(f'Unexpected brush API {addr:#x}')\n    if result is not None:")
source = references.replace('import test_design_pages as t', 't = port.harness')
source += '\n' + production
source += '\n' + draw
source += '\n# One brush stroke' + brush
source += '\n' + copy
source = re.sub(r'0x0[12][0-9a-fA-F]{6}\b', port.translate, source)
exec(compile(source, str(port.root/'tools/test_design_uses.py'), 'exec'), dict(port=port))
print('PASS: USA compiled references and brush paint/sound path; native APIs simulated.')
