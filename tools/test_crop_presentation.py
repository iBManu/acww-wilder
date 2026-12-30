"""Linked icon-palette and golden-hole visibility regressions; no GPU emulation."""
import argparse,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
p=argparse.ArgumentParser();p.add_argument('--region',choices=['eu','us1'],required=True)
region=p.parse_args().region
folder=root/('build' if region=='eu' else 'build/us1-port-compile')
s={n:int(a,16) for a,n in (line.split() for line in (folder/'heap.map').read_text().splitlines())}
base=0x0229f9a0 if region=='eu' else json.loads((folder/'layout.json').read_text())['heap_base']
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
from arm_test_core import load_core
load_core(u,root,region);u.mem_map(0x05000000,0x1000)
u.mem_write(base,(folder/('extracted/arm9/hx_autoload.bin' if region=='eu' else 'heap.bin')).read_bytes())
entries=json.loads((root/'build/runtime-map-us1.json').read_text())['sources']
mp={a:int(v['target'],16) for name in ('src/heap/eu_fruit_menu.c','src/heap/eu_public_field.c') for a,v in entries[name].items()}
for source in entries.values():
    for address, mapping in source.items():
        if int(address, 16) < 0x02203D20:
            mp.setdefault(address, int(mapping['target'], 16))
native=lambda a:mp[f'0x{a:08X}'] if region=='us1' else a
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
stop,stack,item,chars,point,glow=0x23ff000,0x23f0000,0x23d0000,0x23d1000,0x23d2000,0x23d3000
st={'visible':1,'phase':2,'draws':[]}
live=0x023d4000
def put(a,v,n=4):u.mem_write(a,(v&((1<<(n*8))-1)).to_bytes(n,'little'))
def get(a):return int.from_bytes(u.mem_read(a,4),'little')

def api(uc,pc,size,ctx):
    a,b,c,d=[uc.reg_read(r) for r in regs];r=None
    if pc==native(0x02095550):r=0x023c8000
    elif pc in (s['glowing_daily'],s['crops_tick'],native(0x02117994)):r=0
    elif pc==s['public_draw_mesh']:
        mdl=get(s['s_glow_mesh']+0x5c)
        shape=mdl+0x140
        stream=(shape+get(shape+8))&0xffffffff
        st['glow_dl']=list(struct.unpack('<%dI'%(get(shape+12)//4),bytes(uc.mem_read(stream,get(shape+12)))))
        r=0
    elif pc==native(0x0204ED00):r=live
    elif pc==native(0x020B55BC):r=0
    elif pc==s['crop_draw_world']:st['draws'].append((a,b,c,d));r=0
    elif pc==native(0x02064458):
        path=bytes(uc.mem_read(a,64)).split(b'\0',1)[0].decode()
        folder=root/('build/extracted/files' if region=='eu' else 'build/us1-port/extracted/files')
        blob=(folder/path).read_bytes();assert len(blob)==c==130
        uc.mem_write(b,blob);r=c
    elif pc==native(0x02297308):r=16
    elif pc==native(0x022976e0):r=chars
    elif pc==native(0x0204ecc8):r=item
    elif pc==s['glowing_visible']:put(a,40);put(b,40);r=st['visible']
    elif pc==s['glowing_record']:put(glow+6,st['phase'],1);r=glow
    if r is not None:uc.reg_write(UC_ARM_REG_R0,r);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,api)
def call(name,*args):
    for r,v in zip(regs,args):u.reg_write(r,v)
    u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(s[name]|1,stop,count=500000)
    assert u.reg_read(UC_ARM_REG_PC)==stop,name
    return u.reg_read(UC_ARM_REG_R0)
put(native(0x022982d0)+16,9,1)
for code in (0x1669,0x1671,0x1672,*range(0x16B1,0x16B8)):
    u.mem_write(0x05000000,b'\xA5'*0x1000);put(item,code,2)
    assert call('hook_fruit_badge_icon',0,item,0)==16
    assert call('hook_fruit_badge_chars',0,16)!=chars
    assert 7<=call('hook_crop_icon_palette',0,16)<=14
    assert call('hook_crop_icon_palette',0,16)==9,'native palette must resume'
    assert bytes(u.mem_read(0x05000000,0x1000))==b'\xA5'*0x1000, 'custom icons must never recolour native UI palettes'
# Seeds use the original flower-seed packet and its native palette. Counts
# still use the shared badge, but the single seed needs no sprite override.
for code in (0x1660,0x1668):
    put(item,code,2);call('hook_fruit_badge_icon',0,item,0)
    pixels=call('hook_fruit_badge_chars',0,16)
    assert (pixels==chars)==(code==0x1660)
    assert call('hook_crop_icon_palette',0,16)==9
put(item,0x1660,2)
call('hook_fruit_badge_icon',0,item,1)
assert call('hook_fruit_badge_chars',0,16)==chars
assert call('hook_crop_icon_palette',0,16)==9,'wrapped presents retain native appearance'
print(f'PASS {region}: pumpkin, seed badge, stack digits and portable-plant PNG palette; native items, presents and reserved UI colours preserved.')
for code in (0xfc,0xfd,0xfff1,0x1001):
    for phase in (1,2,3):
        for visible in (0,1):
            for x in (39,40):
                put(item,code,2);put(point,x<<13);put(point+8,40<<13)
                st.update(phase=phase,visible=visible)
                for layer in (0,1):
                    hidden=code in (0xfc,0xfd) and phase==2 and visible and x==40 and layer==0
                    assert call('hook_public_preview_item',0,point,layer)==(0 if hidden else item)
                    assert bytes(u.mem_read(item,2))==struct.pack('<H',code),'render filter must not mutate the hole'
print(f'PASS {region}: only the active golden hole loses its native drawing; ordinary holes, other tiles, buried layer and persistent grid remain intact.')

# The native live acre already contains the granted crop while the inventory
# and save layout snapshot still contains ITEM_EMPTY. Draw it immediately.
u.mem_write(live,b'\xf1\xff'*256);put(live+34*2,0xf01,2)
st['draws']=[];call('crops_draw_acre',2,3)
assert st['draws']==[(0xf01,(34*8192)+4096,(50*8192)+4096,0)],st['draws']
print(f'PASS {region}: a newly granted crop draws from the live acre before the inventory/save layout snapshot is refreshed.')

# Both supplied sprites clear the native grass overlay, not just bare soil.
mdl=0x023b0000;shape=mdl+0x140
put(s['s_glow_mesh']+184,mdl);put(s['s_glow_mesh']+0x5c,mdl)
put(mdl+12,0x100);put(mdl+0x101,1,1);put(mdl+0x106,8,2);put(mdl+0x10c,0x40)
put(shape+8,0x1234);put(shape+12,0x5678)
for phase in (1,2):
 st.update(visible=1,phase=phase)
 call('public_glowing_draw',2,2)
 dl=st['glow_dl']
 assert [(dl[8+4*i]>>16)&65535 for i in range(4)]==[512]*4
 assert (dl[7]&65535)==(0 if phase==1 else 512)
 assert (get(shape+8),get(shape+12))==(0x1234,0x5678)
print(f'PASS {region}: glowing mark and hole share the raised grass-clearance plane; UV phases and original model remain intact.')
