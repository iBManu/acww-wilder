"""Regression: decorated attic floors cover one carpet or a 6x5 design grid."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
ret,part,model,item=0x023f1000,0x02310000,0x02320000,0x02330000
flush=[]
def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def call(code):
 put(item,code,2)
 for r,a in zip([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2],(part,item,0)):u.reg_write(r,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 u.emu_start(s['hook_attic_floor_record']|1,ret,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==ret

def native(uc,a,size,_):
 if a in (0x0222e710,0x020b55bc,0x02117994):
  if a==0x02117994:flush.append((uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1)))
  uc.reg_write(UC_ARM_REG_R0,7 if a==0x020b55bc else 0)
  uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
put(part+0x20f4,model)
for stem,magic,offset in [(1003,0x11d8,0x9f8),(1008,0x11d0,0x878)]:
 data=(root.parent/f'ADMP-extracted/files/bg/a256/{stem}.arc').read_bytes()
 original=data[offset:offset+524];assert len(original)==524
 put(model,magic);u.mem_write(model+0x77c,original)
 for code in range(0x1144,0x1188):
  call(code)
  buf=bytes(u.mem_read(model+0x77c,524))
  assert struct.unpack_from('<hh',buf,8)==(1024,2048)
  assert struct.unpack_from('<hh',buf,28)==(2048,2048)
  call(0xfff1);assert bytes(u.mem_read(model+0x77c,524))==original
 for code in [*range(0x1188,0x11a8),*range(0x1600,0x1618)]:
  call(code);buf=bytes(u.mem_read(model+0x77c,524))
  assert struct.unpack_from('<hh',buf,8)==(2048,3413)
  assert struct.unpack_from('<hh',buf,28)==(4096,3413)
  call(0xfff1);assert bytes(u.mem_read(model+0x77c,524))==original
assert flush and all(p==model+0x77c and length==524 for p,length in flush)
print('PASS both attic models: all 68 carpets, original and extra designs, repeated changes and exact restoration of the original floor.')
