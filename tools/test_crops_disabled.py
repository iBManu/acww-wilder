"""Execute dormant crop entry points and ordinance compatibility in linked ARM code."""
import argparse,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
from arm_test_core import load_core
from features import CROPS_ENABLED
assert not CROPS_ENABLED
p=argparse.ArgumentParser();p.add_argument('--region',choices=['eu','us1'],required=True);r=p.parse_args().region
folder=root/('build' if r=='eu' else 'build/us1-port-compile')
s={n:int(a,16) for a,n in (line.split() for line in (folder/'heap.map').read_text().splitlines())}
if r=='eu':s.update({n:int(a,16) for a,n in (line.split() for line in (folder/'payload.map').read_text().splitlines())})
if r=='us1':s.update(json.loads((folder/'layout.json').read_text())['symbols'])
base=0x0229F9A0 if r=='eu' else json.loads((folder/'layout.json').read_text())['heap_base']
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000);load_core(u,root,r)
u.mem_write(base,(folder/('extracted/arm9/hx_autoload.bin' if r=='eu' else 'heap.bin')).read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
stop,stack,record,items=0x023ff000,0x023f0000,0x023e0000,0x023d0000
calls=[]
def hook(uc,pc,size,data):
 if pc==s['town_ordinance_record']:
  calls.append(pc);uc.reg_write(UC_ARM_REG_R0,record);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,hook)
def call(name,*args):
 for reg,value in zip(regs,args):u.reg_write(reg,value)
 for i,value in enumerate(args[4:]):u.mem_write(stack+i*4,int(value).to_bytes(4,'little'))
 u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
 u.emu_start(s[name]|1,stop,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==stop,name
 return u.reg_read(UC_ARM_REG_R0)
# No model, NPC, clock, field or card API is installed: unexpected use fails.
for name,args in [
 ('seed_visitor_wednesday',(0,)),('seed_visitor_available',()),
 ('seed_visitor_tile',(1,1)),('seed_visitor_try',(0,)),
 ('crop_icon',(0x1669,)),('crop_item_state',(0x1660,)),
 ('crops_mesh_ready',()),('seed_equip_request',(0,0x1660,0,0)),
 ('crops_commit',(0,0,0x0f01,0,0,0,0,0,0,0))]:
 assert call(name,*args)==0,name
for name,args in [('crops_tick',()),('crops_water',(0,)),('crops_draw_acre',(1,1)),('seed_visitor_tick',(0,)),('seed_visitor_draw',())]:call(name,*args)
before=bytes(range(128));u.mem_write(items,before)
assert call('seed_visitor_purchase',items,0,items+100,3)==0
assert call('crop_seed_order',items,0,9)==0
assert bytes(u.mem_read(items,len(before)))==before
for item in range(0x1660,0x16b8):
 assert call('crop_icon',item)==0 and call('crop_item_state',item)==0
 u.mem_write(items,item.to_bytes(2,'little'))
 assert call('hook_item_value',items)==0
# Keep recognition of saved field tokens so native rendering never sees them.
assert call('crop_is',0xf01) and call('crop_stage',0xf01)==1
assert not call('crop_is',0x1fff)
# A stored crop ordinance stays dormant, and unrelated changes preserve its bit.
u.mem_write(record,(0xa70b).to_bytes(2,'little'))
assert call('town_ordinances')==3
calls.clear();assert call('town_ordinance_set',8,1)==0 and not calls
assert call('town_ordinance_set',1,0)==1
assert int.from_bytes(u.mem_read(record,2),'little')==0xa70a
assert call('town_ordinances')==2
assert call('town_ordinance_set',4,1)==1 and call('town_ordinances')==6
assert int.from_bytes(u.mem_read(record,2),'little')==0xa70e
print(f'PASS {r}: crops, visitor, calendar-facing availability, purchases, planting and crop ordinance disabled; inventory and dormant save flags preserved.')
