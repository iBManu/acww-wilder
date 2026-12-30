"""Exercise the linked shell stack hooks and all localized item records."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
from arm_test_core import load_core
load_core(u,root,"eu")
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
ret,rec,menu,kind,out=0x023f1000,0x02310000,0x02320000,0x02330000,0x02331000
home=1;requests=[];draws=[]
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
 if addr in (s.get('home_storage_open'),s.get('home_storage_is_home')):result=home
 elif addr==0x02295fd4:result=int(a==0x155d)
 elif addr in (0x0206f3e0,0x0206f420,0x0206efcc):requests.append(a);result=1
 elif addr==0x02097858:result=rec
 elif addr==0x02295c08:result=1
 elif addr==0x02088ad0:draws.append((b,c,d));result=1
 elif addr in (0x02064458,0x020b8be8,0x02002580):result=0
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

for code in (0x12b0,0x12e7,0x12e8,0x131f,0x450c,0x45db,0x1598):
 slots[0]=code;rows.clear();call('hook_fruit_menu_rows',menu,0)
 assert (0xf7,0x25) in rows,hex(code)
slots[0]=0x155d;rows.clear();call('hook_fruit_menu_rows',menu,0);assert (0xf7,0x25) not in rows
home=0;slots[0]=0x12b0;rows.clear();call('hook_fruit_menu_rows',menu,0);assert (0xf7,0x25) not in rows
put(0x021f7e18,1,1);put(0x021f7e1c,1,1);put(0x021f2c94,8,1)
for home in (0,1):
 for x,expected in ((12,17 if home else 0xffffffff),(38,16),(55,0)):
  put(0x021f2c98,x,1);assert call('hook_inventory_touch')==expected
 draws.clear();call('hook_inventory_draw',menu);assert len(draws)==(4 if home else 2)
 assert [xy[1:] for xy in draws]==[(125,81)]*2+([(126,81)]*2 if home else [])
 assert call('hook_inventory_next',6)==(17 if home else 16)
 assert call('hook_inventory_previous',16)==(17 if home else 6)
for x,y,expected in ((24,17,17),(26,17,16),(49,17,16),(25,8,0xffffffff),(50,8,0xffffffff),(55,17,0xffffffff),(38,0,0xffffffff)):
 put(0x021f2c98,x,1);put(0x021f2c94,y,1);assert call('hook_inventory_touch')==expected
put(0x021f2c94,8,1)
home=1;call('hook_home_menu_mode',0x22)
assert get(0x021ceb58,1)==0 and call('home_wardrobe_mode',0xffffffff)==1
call('hook_home_menu_request',9);assert requests[-1]==0
call('hook_home_menu_mode',0x3e);assert get(0x021ceb58,1)==0x3e
call('hook_home_menu_request',0x23);assert requests[-1]==0x23
print('PASS item-menu fish/bugs/fossils; swapped touch targets, hidden outdoor storage, tab cycles and native wardrobe routing.')

call('home_wardrobe_mode',0);put(menu+0x93,16,1);put(0x02295ee0,0,1)
sounds.clear();call('hook_inventory_request',menu);assert sounds==[3]
print('PASS extra-tab activation uses the native inventory tab sound (SE 3).')

# The actual furniture entry bypasses the inventory's mode setter.
home=1;call('home_wardrobe_mode',0)
call('hook_home_wardrobe_open',0x22);assert requests[-1]==0 and call('home_wardrobe_mode',0xffffffff)==1
call('hook_home_menu_start',9);assert requests[-1]==0
call('hook_home_menu_start',3);assert requests[-1]==3
home=0;call('home_wardrobe_mode',0)
call('hook_home_wardrobe_open',0x22);assert requests[-1]==0x22
call('hook_home_menu_start',9);assert requests[-1]==9
print('PASS direct furniture entry and startup routing; other menus and non-home fallback unchanged.')

# ARM9 LDR rotates an unaligned word; OAM templates must be 4-byte aligned.
icon_symbols=[(n,a) for n,a in s.items() if 'hook_inventory_draw' in n and 'icons' in n]
assert len(icon_symbols)==1 and icon_symbols[0][1]%4==0,icon_symbols
print('PASS: extra-tab OAM templates are word-aligned for native ARM9 reads.')
