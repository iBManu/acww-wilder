"""Run the compiled wardrobe confirmation and check native focus after an exchange.

Transfer APIs are mocked here; storage transfers have their own ARM/native tests.
"""
import json
import struct
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP
import build_rom
import regions
from regional_overlays import menu_plan

root=Path(__file__).resolve().parent.parent
layout=json.loads((root/'build/us1-port-compile/layout.json').read_text(encoding='utf-8'))
report=json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))
base=menu_plan(regions.REGIONS['us1']['vanilla'])[142]['end']
blob,symbols,_=build_rom.link_elf_object(root/'build/us1-port-compile/catalog.o',base,
    externs={name:address|1 for name,address in layout['symbols'].items()})
def address(value):
    return int(report['sources']['src/storage/wardrobe_catalog.h'][f'0x{value:08X}']['target'],16)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0x02000000,0x400000)
u.mem_map(0x02400000,0x1000)
u.mem_write(base,blob)
scene=0x02300000
end=0x02400000
result=1
calls=[]
stubs={layout['symbols']['home_wardrobe_apply']:'exchange',symbols['wc_baseline']:'baseline',
       symbols['collect']:'collect',address(0x02094988):'wear',
       address(0x0229976C):'scroll',address(0x02004100):'sound'}
def step(uc,pc,size,data):
    if pc==end:
        uc.emu_stop();return
    if pc in stubs:
        name=stubs[pc];calls.append(name)
        uc.reg_write(UC_ARM_REG_R0,result if name=='exchange' else 1)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR));return
    if not base<=pc<base+len(blob):
        raise AssertionError(f'Unexpected dependency {pc:#x}')
u.hook_add(UC_HOOK_CODE,step)
for result in (0,1):
    calls.clear()
    u.mem_write(scene,bytes(0x200))
    u.mem_write(scene+0xB6,struct.pack('<HH',0xD21,0))
    u.mem_write(scene+0xBF,b'\x05')
    u.mem_write(symbols['wc_selected'],struct.pack('<3H',1,0xFFFF,0xFFFF))
    u.mem_write(symbols['wc_original'],struct.pack('<3H',0x11AC,0xFFF1,0xFFF1))
    u.reg_write(UC_ARM_REG_SP,0x023FF000)
    u.reg_write(UC_ARM_REG_R0,scene)
    u.reg_write(UC_ARM_REG_LR,end|1)
    u.emu_start(symbols['wc_confirm']|1,end,count=100000)
    assert u.reg_read(UC_ARM_REG_PC)==end
    flags,row=struct.unpack('<HH',u.mem_read(scene+0xB6,4))
    focus=u.mem_read(scene+0xBF,1)[0]
    if result:
        assert row==0xFFFF and focus==6 and flags&0x60==0
        assert all(name in calls for name in ('exchange','baseline','collect','wear','scroll'))
    else:
        assert row==0 and focus==5 and flags==0xD21
        assert 'baseline' not in calls and 'wear' not in calls
print('PASS USA ARM: confirmation releases invalid row/cart focus; rejected exchange preserves the draft.')
