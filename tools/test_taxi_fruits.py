"""Exercise taxi navigation and native-safe lemon/fig town generation in linked ARM code."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
ret=0x023ff000;receiver=0x023e0000;record=0x023e0100;bits=0x023d0000;cell=0x023d0200
pick=0;lines=[];seen=[]
def put(a,v,size=4):u.mem_write(a,int(v).to_bytes(size,'little'))
def get(a,size=4):return int.from_bytes(u.mem_read(a,size),'little')
def hook(uc,a,size,data):
 if a==ret:uc.emu_stop();return
 result=None
 if a==0x02067c90:result=receiver
 elif a==0x020aa930:result=pick
 elif a==0x02067d60:lines.append(get(uc.reg_read(UC_ARM_REG_R1),1));result=0
 elif a==0x0204c440:seen.append(get(record+4));assert seen[-1]<5;result=0
 elif a==s['exotic_tree_record']:result=bits
 elif a==0x0204ed00:
  args=[uc.reg_read(r) for r in (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
  result=cell if args==[1,1,0] and get(uc.reg_read(UC_ARM_REG_SP))==0 else 0
 if result is not None:uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,hook)
def call(name,arg):
 u.reg_write(UC_ARM_REG_SP,0x023cf000);u.reg_write(UC_ARM_REG_LR,ret|1);u.reg_write(UC_ARM_REG_R0,arg)
 u.emu_start(s[name]|1,ret,count=1000000)
 assert u.reg_read(UC_ARM_REG_PC)==ret,name
put(receiver+0x3c,receiver)
for page,choices in ((0,[0,1,2,3]),(1,[4,5])):
 for pick,expected in enumerate(choices):
  put(s['s_taxi_resume'],15,1);put(receiver+0x1e,0x34+page,1)
  call('hook_taxi_fruit_answer',receiver)
  assert get(s['s_taxi_fruit'],1)==expected
  assert lines[-1]==15
for page in (0,1):
 pick=4 if page==0 else 2;put(s['s_taxi_resume'],15,1);put(receiver+0x1e,0x34+page,1)
 call('hook_taxi_fruit_answer',receiver);assert lines[-1]==(0x35 if page==0 else 0x34)
for chosen in (0,1,2,3,4,5,6,12):
 put(record+4,3);put(s['s_taxi_fruit'],chosen,1);put(cell,0x36,2);u.mem_write(bits,bytes(512))
 call('hook_exotic_town_trees',record)
 expected=chosen-1 if 1<=chosen<=5 else 3
 assert get(record+4)==expected and seen[-1]==expected
 assert get(cell,2)==0x36 and not get(bits,1)
 assert get(s['s_taxi_resume'],1)==0
print('PASS five original fruits, random/back navigation, native-safe generation and no exotic trees.')
for ordinal,stock in enumerate((0,1,2,3,4,2,4,3,0,1,0,4)):
 call('hook_exotic_fruit_id',ordinal)
 assert u.reg_read(UC_ARM_REG_R0)==0x1518+stock
print('PASS disabled fruit generation resolves all extra species to original fruit IDs.')
for item in (0x1598,0x15a1,0x15aa,0x15b3,0x15bc,0x15c5,0x15ce):
 for before in (0xfc,0xfd):
  u.reg_write(UC_ARM_REG_SP,0x023cf000);u.reg_write(UC_ARM_REG_LR,ret|1)
  for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),(0,receiver,item,before)):u.reg_write(reg,value)
  for i,value in enumerate((0x13,0,0,0,0,0)):put(0x023cf000+i*4,value)
  u.emu_start(s['hook_exotic_tile_put']|1,ret,count=100000)
  assert u.reg_read(UC_ARM_REG_PC)==ret and u.reg_read(UC_ARM_REG_R0)==0
print('PASS planting all seven additional fruit species is rejected without native side effects.')
