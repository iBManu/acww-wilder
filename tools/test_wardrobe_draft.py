"""Linked EUR/USA wardrobe lists and equal-code model restoration.

Native wear/model APIs are simulated. In particular, wearing an already saved
code succeeds without refreshing the model, reproducing the reported mismatch.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
import build_rom
import regions
from regional_overlays import menu_plan

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--region',choices=['eu','us1'],required=True)
region=parser.parse_args().region
if region=='us1':
    folder=root/'build/us1-port-compile'
    layout=json.loads((folder/'layout.json').read_text(encoding='utf-8'))
    report=json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8'))['sources']
    object_path=folder/'catalog.o'
    exports=layout['symbols']
else:
    folder=root/'build'
    object_path=folder/'home_storage_catalog.o'
    exports={n:int(a,16) for a,n in (line.split() for line in (folder/'heap.map').read_text(encoding='utf-8').splitlines())}
    exports.update({n:int(a,16) for a,n in (line.split() for line in (folder/'payload.map').read_text(encoding='utf-8').splitlines())})
    report={}
def native(value):
    if region=='eu':return value
    key=f'0x{value:08X}'
    local=report['src/storage/wardrobe_catalog.h']
    if key in local:return int(local[key]['target'],16)
    values={int(entries[key]['target'],16) for entries in report.values() if key in entries}
    assert len(values)==1,(key,values)
    return values.pop()

base=menu_plan(regions.REGIONS[region]['vanilla'])[142]['end']
blob,symbols,_=build_rom.link_elf_object(object_path,base,externs={n:a|1 for n,a in exports.items()})
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0x01FF0000,0x10000)
u.mem_map(0x02000000,0x400000)
u.mem_map(0x04000000,0x1000)
u.mem_write(base,blob)
record,actor,cache,scene,stop=0x02300000,0x02310000,0x02320000,0x02330000,0x023F1000
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
offsets=[0x220C,0x2210,0x220E]
models=[0x11A8,0x1431,0x13D0]
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
api={native(0x02097858):'record',native(0x02095550):'actor',
     native(0x02094988):'wear',native(0x02010124):'shirt',
     native(0x020100E0):'refresh',native(0x0200FE64):'accessory',
     native(0x0200FB8C):'hat',native(0x02010D70):'kind',
     native(0x02010D5C):'hair',native(0x02004100):'sound',
     exports['home_storage_items']:'storage',exports['look_change']:'look',
     exports['body_colors_refresh']:'colors'}
def hook(uc,pc,size,context):
    if pc not in api:return
    a,b,c,d=[uc.reg_read(r) for r in regs]
    name=api[pc];answer=0
    if name=='record':answer=record
    elif name=='actor':answer=actor
    elif name=='storage':answer=cache
    elif name=='wear':
        item=get(a,2)
        if get(record+offsets[b],2)!=item:
            put(record+offsets[b],item,2);models[b]=item
        answer=1
    elif name in ('shirt','accessory','hat'):
        models[{'shirt':0,'accessory':1,'hat':2}[name]]=get(b,2)
    uc.reg_write(UC_ARM_REG_R0,answer)
    uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,hook)
def call(name,*args):
    for r,a in zip(regs,args):u.reg_write(r,a)
    u.reg_write(UC_ARM_REG_SP,0x023FF000);u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(symbols[name]|1,stop,count=100000)
    assert u.reg_read(UC_ARM_REG_PC)==stop,name
    return u.reg_read(UC_ARM_REG_R0)

for i,code in enumerate(models):put(record+offsets[i],code,2)
u.mem_write(cache,struct.pack('<2000H',0x11A9,0x1432,0x13D1,*([0xFFF1]*1997)))
u.mem_write(record+0x1B22,struct.pack('<15H',0x11AA,0x1433,0x13D2,*([0xFFF1]*12)))
put(symbols['limit'],100)
call('wc_baseline')
put(record+0x1B44,1)
call('wc_counts',scene)
assert call('wc_list',3)==2 and get(scene+0xCA,2)==2
before=list(models)
for row in (2,2024,0x7fff,0xffffffff):
    call('wc_try',3,row)
call('wc_try',5,1)
assert models==before
put(record+0x1B44,0)
original=bytes(u.mem_read(record,0x2400))
stored=bytes(u.mem_read(cache,4000))
call('wc_counts',scene)
for category,items in ((3,[0x11A8,0x11A9,0x11AA]),
                       (5,[0xF090,0x13D0,0x13D1,0x13D2]),
                       (6,[0xF090,0x1431,0x1432,0x1433])):
    count=call('wc_list',category)
    assert count==len(items)
    assert list(struct.unpack(f'<{count}H',u.mem_read(symbols['list'],2*count)))==items
    assert get(scene+0xC4+2*category,2)==count
    row=0 if category==3 else 1
    call('wc_try',category,row)
    part={3:0,5:2,6:1}[category]
    assert get(symbols['wc_selected']+2*part,2)==0xFFFF
    call('wc_try',category,row+1)
    assert models[part]==items[row+1]
assert models==[0x11A9,0x1432,0x13D1]
# Save codes still equal the originals, so the native wear API would do nothing.
assert bytes(u.mem_read(record,0x2400))==original
put(symbols['wc_ready'],1,1)
put(symbols['wc_camera'],0xFFFFFFFF)
call('wc_end',0)
assert models==[0x11A8,0x1431,0x13D0],models
assert bytes(u.mem_read(record,0x2400))==original
assert bytes(u.mem_read(cache,4000))==stored
# A worn full-face hat must enforce the same accessory exclusion as a stored
# hat after the player temporarily replaces it with an accessory.
put(record+offsets[2],0x13A8,2);put(record+offsets[1],0xFFF1,2)
call('wc_baseline')
call('wc_list',6);call('wc_try',6,1)
assert get(symbols['wc_selected']+4,2)==0xFFFE
call('wc_list',5);call('wc_try',5,1)
assert get(symbols['wc_selected']+2,2)==0xFFFE
print(f'PASS {region}: worn + pocket + stored clothing listed; selecting worn keeps it; Quit restores shirt/accessory/hat models even when saved codes already match, without transfers.')
