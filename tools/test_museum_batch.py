"""Run batch donation and the real EU museum ledger/donation callback in ARM."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
for address,path in [(0x02000000,'arm9/arm9.bin'),(0x020e8180,'arm9/unk_autoload_2.bin'),(0x0229f9a0,'arm9/hx_autoload.bin'),(0x02257360,'arm9_overlays/ov047.bin')]:
 # The overlay base is read from its manifest below.
 if 'ov047' in path:
  import re
  address=int(re.search(r'^  - id: 47\n    base_address: (\d+)',(root/'build/extracted/arm9_overlays/overlays.yaml').read_text(),re.M)[1])
 u.mem_write(address,(root/'build/extracted'/path).read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
ret,rec,talk,tray,itemptr=0x023f1000,0x02310000,0x02320000,0x02330000,0x02331000
ledger=0x021f0748;original=[];said=[];allow=True;single=[]
def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def call(fn,*args):
 for r,a in zip(regs,args):u.reg_write(r,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 u.emu_start((s[fn] if isinstance(fn,str) else fn)|1,ret,count=1000000)
 assert u.reg_read(UC_ARM_REG_PC)==ret,hex(u.reg_read(UC_ARM_REG_PC))
 return u.reg_read(regs[0])
def native(uc,addr,size,ctx):
 a,b,c,d=[uc.reg_read(r) for r in regs];result=None
 if addr==0x02097858:result=rec
 elif addr==0x02097844:result=0
 elif addr==0x0206eec4:result=tray
 elif addr==0x0206eee8:
  u.mem_write(rec+0x1b22,struct.pack('<15H',*original));result=0
 elif addr in (0x02014db8,0x02014b20,0x020149ec):result=1
 elif addr==0x0202e20c:result=int(allow)
 elif addr==0x02067d60:said.append(get(b,1));result=0
 elif addr in (0x02015048,0x0209e4a8,0x02098368):result=0
 elif addr==0x0209d7e4:u.mem_write(a,bytes([0,0,12,20,11,26,0,0]));result=0
 elif addr==0x020993b0:put(rec+0x1b22+2*a,0xfff1,2);result=0
 elif addr==0x0225dd48:single.append(get(0x021ceb48,1));result=0
 if result is not None:uc.reg_write(regs[0],result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
def batch(items,pre_donated=(),cancel=False):
 global original
 u.mem_write(ledger,bytes(256));original=list(items)+[0xfff1]*(15-len(items))
 put(rec+0x1b40,0);put(rec+0x1b44,0)
 for item in pre_donated:
  put(itemptr,item,2);call(0x020704f8,ledger,itemptr)
 u.mem_write(tray,struct.pack('<15H',*original))
 put(s['s_batch_talk'],talk);put(s['s_batch_mode'],2,1);put(0x021ceb54,0 if cancel else 1,1)
 # Native tray mutates pockets before the callback; the backup must restore it.
 u.mem_write(rec+0x1b22,b'\xf1\xff'*15)
 if cancel:
  # The vanilla cancelled picker restores its own backup before this callback.
  u.mem_write(rec+0x1b22,struct.pack('<15H',*original))
 put(talk+0xb4,s['hook_batch_donate']|1);put(talk+0xb8,0)
 put(talk+0xbc,0);put(talk+0xc0,0)
 # Run the real native continuation dispatcher, including its B4/BC shuffle.
 call(0x0225e134,talk)
 if get(s['s_handoff_talk']):
  assert list(struct.unpack('<15H',u.mem_read(rec+0x1b22,30)))==original
  assert get(talk+0xb4)==s['batch_finish_receive']|1
  assert get(talk+0xbc)==0
  call(0x0225e134,talk)
  assert get(talk+0xb4)==s['batch_finish_handoff']|1
  call(0x0225e134,talk)
  assert get(s['s_handoff_talk'])==0
 assert get(talk+0xb4)==0 and get(talk+0xbc)==0
 return list(struct.unpack('<15H',u.mem_read(rec+0x1b22,30)))[:len(items)]
assert batch([0x450c,0x450d,0x4510])==[0xfff1,0x450d,0xfff1]
assert said[-1]==0xf1
assert batch([0x450c,0x4510],pre_donated=[0x450f])==[0x450c,0xfff1]
assert said[-1]==0xf1
assert batch([0x450c,0x450d],pre_donated=[0x450e])==[0x450c,0x450d]
assert said[-1]==0xee
assert batch([0x3894,0x38e4])==[0xfff1,0x38e4] and said[-1]==0xf1
assert batch([0x12b0,0x12b0,0x12ec])==[0xfff1,0x12b0,0xfff1]
assert batch([0x12b0,0x12b0,0x12b0])==[0xfff1,0x12b0,0x12b0] and said[-1]==0xf2
assert batch([0x450c,0x4510],cancel=True)==[0x450c,0x4510]
for items,previous,expected in (([0x450c],(),[0xfff1]),([0x450c],[0x450f],[0x450c]),([],(),[])):
 assert batch(items,pre_donated=previous)==expected
 assert get(talk+0xc4)==0xffffffff and get(talk+0xca,2)==0xfff1
 assert get(s['s_batch_talk'])==0 and get(s['s_batch_mode'],1)==0
for returned in range(1,15):
 assert batch([0x12b0]*(returned+1))==[0xfff1]+[0x12b0]*returned
 assert said[-1]==(0xed if returned==14 else 0xf0+returned)
assert not single,'Batch donations must never enter the single-picker hand-off'
print('PASS native museum ledger: duplicates/rotations, previously donated fossils, mixed genuine/forged paintings, insects/fish and cancel preservation.')
