"""Replay native seed equipment against a captured EUR/USA Rev 1 RAM/state.

Only equipment requests, model construction and body refresh are stubbed.
Ordinal lookup, ordinal-to-item conversion and the held-item setter are native.
Use private snapshots with matching native region; no save is modified.
"""
import argparse,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_MEM_INVALID
from unicorn.arm_const import *
p=argparse.ArgumentParser(description=__doc__);p.add_argument('snapshot',type=Path);p.add_argument('--region',choices=['eu','us1'],required=True);args=p.parse_args()
region=args.region;folder=root/('build' if region=='eu' else 'build/us1-port-compile')
if region=='eu':syms={n:int(a,16) for a,n in (line.split() for line in (folder/'payload.map').read_text().splitlines())}
else:syms=json.loads((folder/'layout.json').read_text())['symbols']
mp=json.loads((root/'build/runtime-map-us1.json').read_text())['sources']
table={int(a,16):int(v['target'],16) for src in ('src/seed_tools.c','src/acww.h','src/heap/eu_design_brush.c') for a,v in mp[src].items()}
def native(a):
 if region=='eu':return a
 if a not in table:
  from remap_region import Remapper
  target,evidence=Remapper('us1').code(a,'arm9');assert target,(hex(a),evidence)
  table[a]=target
 return table[a]
ram=args.snapshot.with_suffix('.ram').read_bytes();state=args.snapshot.with_suffix('.state').read_bytes()
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
for a,n in ((0x02000000,0x400000),(0x01ff8000,0x8000),(0x027c0000,0x40000),(0x02500000,0x10000)):u.mem_map(a,n)
u.mem_write(0x02000000,ram)
for tag,base in ((b'ITCM',0x01ff8000),(b'DTCM',0x027c0000),(b'DTCM',0x027e0000)):
 at=state.index(tag);n=struct.unpack_from('<I',state,at+8)[0];u.mem_write(base,state[at+12:at+12+n])
core=folder/('payload_itcm.bin' if region=='eu' else 'core.bin');u.mem_write(0x01ffdb00,core.read_bytes())
from build_rom import encode_thumb_bl
from patches import EU_PATCHES
from regions.adme_rev1_wilder import ADDR
for mod,a,kind,old,hook,desc in EU_PATCHES:
 if hook in ('hook_seed_lookup','hook_seed_set_held'):
  at=ADDR[a] if region=='us1' else a;u.mem_write(at,encode_thumb_bl(at,syms[hook]))
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
stop,stack,ptr=0x0250f000,0x02508000,0x02500000
captured=[]
def stubs(uc,pc,size,context):
 r=None
 if pc==native(0x020097bc):r=1
 elif pc==native(0x0205e448):
  ip=uc.reg_read(UC_ARM_REG_R1);captured.append(int.from_bytes(uc.mem_read(ip,2),'little'));r=0
 elif pc==native(0x020103c0):r=0
 if r is not None:uc.reg_write(UC_ARM_REG_R0,r);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,stubs)
def invalid(uc,access,address,size,value,context):
 print('Native replay access failed',hex(address),'at',hex(uc.reg_read(UC_ARM_REG_PC)))
 return False
u.hook_add(UC_HOOK_MEM_INVALID,invalid)
def call(pc,*values):
 for r,v in zip(regs,values):u.reg_write(r,v)
 u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
 u.emu_start(pc|1,stop,count=3000000)
 assert u.reg_read(UC_ARM_REG_PC)==stop,hex(pc)
 return u.reg_read(UC_ARM_REG_R0)
rec=call(native(0x02097858));actor=call(native(0x02095550),4)
assert 0x02000000<rec<0x02400000 and 0x02000000<actor<0x02400000
# Native brush ordinal is zero-based 63; action 3F passes one-based 64.
u.mem_write(ptr,struct.pack('<H',0x1596));assert call(native(0x02061990),ptr)==63
for item in (0x1660,0x1668):
 assert call(syms['seed_equip_request'],actor,item,6,0xffffffff)==1
 call(native(0x02094a3c),64,0)
 actual=int.from_bytes(u.mem_read(rec+0x220a,2),'little')
 assert actual==item,(hex(item),hex(actual))
 if captured:assert captured[-1]==item
 u.mem_write(ptr,struct.pack('<H',item))
 assert call(syms['hook_seed_lookup'],ptr)==63
 assert call(native(0x0205ef54),ptr)==50
 print(f'PASS {region}: native ordinal -> held item {item:04X}; native model lookup -> 50.')

