"""Run the linked outdoor draw path with two unavailable furniture models."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
from arm_test_core import load_core
s={n:int(a,16) for a,n in (line.split() for line in (root/'build/payload.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0x02000000,0x400000)
load_core(u,root,'eu')
ctx,cache,tile,base,stop=0x02300000,0x02320000,0x02340000,0x0229f9a0,0x023ff000
def put(a,v,n=4):u.mem_write(a,v.to_bytes(n,'little'))
put(0x021c95f8,1)
put(base,0x50485741)
put(base+8,base+0x101)
put(base+12,base+0x201)
put(s['s_cache'],cache)
put(cache,0x46545243)
put(cache+16,ctx)
put(cache+60,1)
calls=[]
def stub(uc,pc,size,data):
 if pc==s['update_player_tile']:v=0
 elif pc==s['tile_distance']:v=1
 elif pc==base+0x100:v=1
 elif pc==base+0x200:
  calls.append((frame,uc.reg_read(UC_ARM_REG_R1)))
  v=0xffffffff
 else:return
 uc.reg_write(UC_ARM_REG_R0,v)
 uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,stub)
for frame in range(1,121):
 put(ctx+0x6a6c,frame)
 for model in (2,3):
  put(tile,0x3000+model*4,2)
  u.reg_write(UC_ARM_REG_R0,ctx)
  u.reg_write(UC_ARM_REG_R1,tile)
  u.reg_write(UC_ARM_REG_R2,0)
  u.reg_write(UC_ARM_REG_SP,0x023f0000)
  u.reg_write(UC_ARM_REG_LR,stop|1)
  u.emu_start(s['draw_outdoor_furniture']|1,stop,count=5000)
  assert u.reg_read(UC_ARM_REG_PC)==stop
assert calls==[(start+i,2+i) for start in range(1,121,20) for i in range(2)],calls
print('PASS: 12 load attempts in 120 frames for two unavailable models, including periodic recovery.')
