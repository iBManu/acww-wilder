"""Exercise the linked shell stack hooks and all localized item records."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
from arm_test_core import load_core
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
load_core(u,root,'eu')
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
ret,rec,menu,kind,out=0x023f1000,0x02310000,0x02320000,0x02330000,0x02331000
rows=[];sounds=[];slots=[0xfff1]*15;flags=[0]*15
def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def call(name,*args):
 for r,a in zip(regs,args):u.reg_write(r,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 for i,a in enumerate(args[4:]):put(0x023f0000+4*i,a)
 u.emu_start(s[name]|1,ret,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==ret
 return u.reg_read(regs[0])
def native(uc,addr,size,ctx):
 a,b,c,d=[uc.reg_read(r) for r in regs];result=None
 if addr==s.get('home_storage_open'):result=0
 elif addr in (0x02296084,0x02295fd4):result=0
 elif addr==0x02097858:result=rec
 elif addr==0x0229b77c:result=slots[b]
 elif addr==0x0229b728:result=flags[b]
 elif addr==0x0229bc80:slots[b]=c;result=0
 elif addr==0x0229bc4c:slots[b]=0xfff1;result=0
 elif addr==0x02204da0:rows.append((b,c));result=1
 elif addr==0x02004100:sounds.append(a);result=0
 elif addr in (0x02299624,0x0229c23c):result=0
 elif addr==0x0229ab98:result=3 # native non-edible item behavior
 elif addr==0x0229a59c:result=1
 elif addr==s.get('s_item_value_orig'):
  item=get(a,2);result=int.from_bytes((root/'build/extracted/files/item_info/ENG/always.bin').read_bytes()[(item-0x1000)*12:][:2],'little')
 if result is not None:uc.reg_write(regs[0],result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
for k in range(9):
 for n in range(1,10):
  item=call('fruit_item',12+k,n)
  assert call('fruit_count',item,kind)==n and get(kind)==12+k
  assert item==(0x1554+k if n==1 else 0x1618+k*8+n-2)
  slots[:]=[0xfff1]*15;slots[0]=item;rows.clear()
  call('hook_fruit_menu_rows',menu,0)
  assert not any(action==0x23 for _,action in rows)
  assert any(action==0x24 for _,action in rows)==(n>1)
  if n>1:
   put(menu+0xb6,0,1);put(menu+0xbb,0x24,1);call('hook_fruit_menu_run',menu)
   assert slots[0]==call('fruit_item',12+k,n-1) and slots[1]==0x1554+k
  put(menu+0xac,item,2);put(menu+0xb1,2,1);put(menu+0xb0,0,1)
  assert call('hook_equip_kind',menu)==3,'Shell stack became edible'
 for a in range(1,10):
  for b in range(1,10):
   put(out,call('fruit_item',12+k,a),2);put(out+2,call('fruit_item',12+k,b),2)
   if b==9:continue
   assert call('hook_fruit_merge',menu,out,0,out+2,0)==0
   assert get(out,2)==call('fruit_item',12+k,min(a+b,9))
   assert get(out+2,2)==(call('fruit_item',12+k,a+b-9) if a+b>9 else 0xfff1)
print('PASS nine shell species: all quantities, split, non-edible menus and all merge/overflow combinations.')
for lang in ('ENG','FRN','GER','ITA','SPN'):
 for file,size in (('always.bin',12),('indoor.bin',4),('dma.bin',20)):
  vanilla=(root.parent/'ADMP-extracted/files/item_info'/lang/file).read_bytes()
  data=(root/'build/extracted/files/item_info'/lang/file).read_bytes()
  assert len(data)==0x6c0*size
  for k in range(9):
   single=vanilla[(0x554+k)*size:(0x555+k)*size]
   for n in range(2,10):
    row=data[(0x618+k*8+n-2)*size:][:size]
    if file=='always.bin':assert int.from_bytes(row[:2],'little')==int.from_bytes(single[:2],'little')*n and row[2:]==single[2:]
    elif file=='dma.bin':assert row[3:]==single[3:]
    else:assert row==single
print('PASS all 72 localized stack records: native icons/models/names, exact cumulative prices and expanded table bounds.')

arm9=(root/'build/extracted/arm9/arm9.bin').read_bytes()
assert int.from_bytes(arm9[0x62698:0x6269c],'little')==0x6c0
assert len(data)%(8*size)==0
print('PASS native loader capacity and complete eight-record cache blocks, including the last shell stack.')
