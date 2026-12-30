"""Exercise linked ARM storage transfers and copy-on-write snapshots."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
ret,rec,meta,legacy,cache,item=0x023f1000,0x02300000,0x02310000,0x02311000,0x02320000,0x02330000
card=bytearray(b'\xff'*0x80000);slot=-1;fail=False;writes=0;scene=1
available=0x20000;alloc_fail=False;read_fail=False

def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def call(name,*args):
 for r,a in zip(regs,args):u.reg_write(r,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 u.emu_start(s[name]|1,ret,count=3000000)
 assert u.reg_read(UC_ARM_REG_PC)==ret,name
 return u.reg_read(regs[0])
def native(uc,addr,size,ctx):
 global writes
 a,b,c,d=[uc.reg_read(r) for r in regs];answer=None
 if addr==s['home_storage_meta']:answer=meta
 elif addr==s['home_storage_slot']:answer=slot&0xffffffff
 elif addr==0x020b57cc:answer=int(1<=scene<=5)
 elif addr==0x020b57a4:answer=int(6<=scene<=8)
 elif addr==0x02097858:answer=rec
 elif addr==0x02098bc4:answer=0
 elif addr==0x02098bd8:answer=rec
 elif addr==0x02097cfc:answer=legacy
 elif addr==0x020e96a4:answer=available
 elif addr==0x020e9288:answer=0 if alloc_fail else cache
 elif addr==0x020e927c:answer=0
 elif addr==0x02050130:
  assert d+c<=len(card)
  if read_fail:answer=1
  else:uc.mem_write(b,bytes(card[d:d+c]));answer=0
 elif addr==0x02050218:
  assert b+d<=len(card);writes+=1
  if fail:answer=1
  else:card[b:b+d]=uc.mem_read(c,d);answer=0
 if answer is not None:uc.reg_write(regs[0],answer);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
put(0x021c7c70,0x80000);put(0x021f7ecc,1)
u.mem_write(rec,bytes(range(20)));u.mem_write(legacy,struct.pack('<90H',*range(0x3000,0x305a)))
assert [call('home_storage_capacity',i) for i in range(8)]==[100,200,400,800,1200,1600,2000,2000]
assert call('home_storage_open')==1
assert bytes(u.mem_read(cache,180))==bytes(u.mem_read(legacy,180))
for scene in [0,9,0x11,0x1a,0x20,0x2c]:
 assert call('home_storage_is_home')==0
 assert call('home_storage_open')==0
 put(item,0x1518,2);assert call('home_storage_deposit',item,0)==0 and get(item,2)==0x1518
 put(item,0xfff1,2);assert call('home_storage_withdraw',0,item)==0 and get(item,2)==0xfff1
for scene in range(1,9):
 assert call('home_storage_is_home')==1 and call('home_storage_open')==1
scene=1
for i in range(10):
 put(item,0x1518,2);assert call('home_storage_deposit',item,0)==1 and get(item,2)==0xfff1
put(item,0x1519,2);assert call('home_storage_deposit',item,0)==0 and get(item,2)==0x1519
put(item,0xfff1,2);assert call('home_storage_withdraw',99,item)==1 and get(item,2)==0x1518
assert call('home_storage_withdraw',0,item)==0 and get(item,2)==0x1518
before=bytes(u.mem_read(cache,4000));assert call('home_storage_snapshot',3)==1
assert card[0x40800:0x40800+4000]==before
slot=3;call('home_storage_reset');assert call('home_storage_open')==1
assert bytes(u.mem_read(cache,4000))==before
fail=True;assert call('home_storage_snapshot',4)==0
assert card[0x40800:0x40800+4000]==before
fail=False
selected,outfit=item+16,item+32
u.mem_write(selected,struct.pack('<3H',0,0,0xffff));u.mem_write(outfit,struct.pack('<3H',0x2400,0x2000,0xfff1))
assert call('home_wardrobe_apply',selected,outfit,0)==0
assert bytes(u.mem_read(cache,4000))==before
put(cache,0x11a8,2);put(cache+2,0x1431,2)
u.mem_write(selected,struct.pack('<3H',0,1,0xffff))
assert call('home_wardrobe_apply',selected,outfit,0)==1
assert list(struct.unpack('<3H',u.mem_read(outfit,6)))==[0x11a8,0x1431,0xfff1]
assert get(cache,2)==0x2400 and get(cache+2,2)==0x2000
print('PASS: all capacities, legacy 90-item import, full/occupied-slot refusal, exact transfers, snapshot reload, failed-write preservation and atomic outfit exchanges.')


# A reused resident slot, a wrapped item or a selection outside the house's
# capacity must not let an old draft transfer anything.
identity=bytes(u.mem_read(rec,20))
put(rec,0xee,1)
assert call('home_storage_open')==0
u.mem_write(rec,identity)
assert call('home_storage_open')==1
put(rec+0x1b22,0x11a9,2);put(rec+0x1b44,1)
put(cache+200,0x11a9,2)
for index in (100,2000,2015):
 u.mem_write(selected,struct.pack('<3H',index,0xffff,0xffff))
 protected=tuple(bytes(u.mem_read(a,n)) for a,n in [(cache,4000),(rec,0x228c),(outfit,6)])
 assert call('home_wardrobe_apply',selected,outfit,0)==0
 assert protected==tuple(bytes(u.mem_read(a,n)) for a,n in [(cache,4000),(rec,0x228c),(outfit,6)])
put(rec+0x1b44,0)
print('PASS: stale resident, locked slots, wrapped pockets and invalid indices rejected.')

# Clothes selected from pockets join the same atomic storage exchange.
u.mem_write(cache,struct.pack('<2000H',*([0xfff1]*2000)))
put(rec+0x1b22,0x11a9,2);put(rec+0x1b24,0x1432,2)
u.mem_write(selected,struct.pack('<3H',2000,2001,0xffff));u.mem_write(outfit,struct.pack('<3H',0x11a8,0x1431,0xfff1))
assert call('home_wardrobe_apply',selected,outfit,0)==1
assert get(rec+0x1b22,2)==0xfff1 and get(rec+0x1b24,2)==0xfff1
assert list(struct.unpack('<3H',u.mem_read(outfit,6)))==[0x11a9,0x1432,0xfff1]
assert list(struct.unpack('<2H',u.mem_read(cache,4)))==[0x11a8,0x1431]
for code in (0x12b0,0x12e8,0x450c,0x45db):
 put(item,code,2);assert call('home_storage_deposit',item,0)==1
 put(item,0xfff1,2);assert call('home_storage_withdraw',2,item)==1 and get(item,2)==code
print('PASS: pocket clothing exchanges and exact fish, bug and identified-fossil deposits/withdrawals.')

# A refused open must never replace the committed storage with an empty import.
assert call('home_storage_snapshot',4)==1
slot=4
saved_card=bytes(card);saved_meta=bytes(u.mem_read(meta,32))
expected_cache=bytes(u.mem_read(cache,4000))
call('home_storage_reset')
for available,alloc_fail,read_fail in [(0,False,False),(20383,False,False),(0x20000,True,False),(0x20000,False,True)]:
 put(item,0x1518,2)
 assert call('home_storage_open')==0
 assert call('home_storage_deposit',item,7)==0 and get(item,2)==0x1518
 assert bytes(card)==saved_card and bytes(u.mem_read(meta,32))==saved_meta
 assert call('home_storage_items')==0
available=0x20000;alloc_fail=read_fail=False
address=0x45000+0x800
card[address]^=1
assert call('home_storage_open')==0
assert bytes(u.mem_read(meta,32))==saved_meta and call('home_storage_items')==0
card[:]=saved_card
available=20384
assert call('home_storage_open')==1
assert bytes(u.mem_read(cache,4000))==expected_cache
available=0x20000
print('PASS: low RAM, allocation failure, failed reads and corrupt storage refuse access without removing the pocket item, changing metadata or overwriting the committed save; recovery reload preserves every item.')
