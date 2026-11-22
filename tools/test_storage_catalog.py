"""Linked ARM regressions for native catalog-backed home storage."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
u.mem_write(0x02298820,(root/'build/extracted/arm9_overlays/ov142.bin').read_bytes())
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
scene,cache,record,lang,ret=0x02300000,0x023d0000,0x023d2000,0x023d6000,0x023ff000
mode=17;changed=0;native_orders=0;capacity=2000
u.mem_write(lang,b'/script/ENG/\0')
def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def hook(uc,a,n,data):
 global changed,native_orders
 if a==ret:uc.emu_stop();return
 r0=uc.reg_read(UC_ARM_REG_R0);result=None
 if a==s['inventory_extra_mode']:result=mode
 elif a==s['home_storage_open']:result=1
 elif a==s['home_storage_capacity']:result=capacity
 elif a==s['home_storage_items']:result=cache
 elif a==s['home_storage_changed']:changed+=1;result=0
 elif a==0x02098a2c:result=record
 elif a==0x020661a0:result=lang
 elif a==0x02064458:result=864
 elif a==0x0229a3ec:native_orders+=1;result=0
 elif a in (0x0229ad18,0x020b8acc,0x020b8ca4,0x02239124,0x0223914c,0x02299864,0x0229976c,0x02004100):result=0
 elif a==0x022390fc:result=0x023d7000
 if result is not None:uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,hook)
def call(name,*args):
 u.reg_write(UC_ARM_REG_SP,0x023cf000);u.reg_write(UC_ARM_REG_LR,ret|1)
 for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args):u.reg_write(reg,value)
 u.emu_start(s[name]|1,ret,count=500000);assert u.reg_read(UC_ARM_REG_PC)==ret,name
 return u.reg_read(UC_ARM_REG_R0)
items=[0x3004]*1998+[0x11a8,0x159a];u.mem_write(cache,struct.pack('<2000H',*items))
# Current-player helper is an imported native address; derive it from the shared header.
import re
header=(root/'src/acww.h').read_text();address=int(re.search(r'FN_PLAYER_RECORD_CURRENT.*?0x([0-9A-Fa-f]+)',header).group(1),16)
# Its exact EU address is intercepted rather than duplicating its implementation.
def current_hook(uc,a,n,d):
 if a==address:uc.reg_write(UC_ARM_REG_R0,record);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,current_hook)
call('hook_storage_catalog_setup',scene)
assert get(scene+0xc4,2)==1998 and get(scene+0xca,2)==1 and get(scene+0xd0,2)==1
put(scene+0xbc,6,1);p=call('hook_storage_catalog_item',scene,0);assert get(p,2)==0x159a
# Full pockets: neither the stored stack nor the inventory can change.
u.mem_write(record+0x1b22,struct.pack('<15H',*([0x3000]*15)))
call('hook_storage_catalog_pick',scene,6,0);before=bytes(u.mem_read(cache,4000));call('hook_storage_catalog_order',scene)
assert bytes(u.mem_read(cache,4000))==before and changed==0
# Exactly one complete stack moves, without buying or mailing anything.
put(record+0x1b22+14*2,0xfff1,2);call('hook_storage_catalog_order',scene)
assert get(record+0x1b22+14*2,2)==0x159a and get(cache+1999*2,2)==0xfff1 and changed==1
assert native_orders==0 and get(scene+0xd0,2)==0
# Fish and bugs share the fossil category, rather than miscellaneous items.
u.mem_write(cache,struct.pack('<2000H',0x12b0,0x12e8,0x450c,*([0xfff1]*1997)))
call('hook_storage_catalog_setup',scene)
assert get(scene+0xd4,2)==3 and get(scene+0xd0,2)==0
put(scene+0xbc,8,1);p=call('hook_storage_catalog_item',scene,0)
assert list(struct.unpack('<3H',u.mem_read(p,6)))==[0x12b0,0x12e8,0x450c]
# The normal Nook catalog retains its purchase function.
mode=0;call('hook_storage_catalog_order',scene);assert native_orders==1
print('PASS: 2000 items, contiguous filtered rows, full-pocket refusal, exact stack withdrawal, no purchase/mail side effects and original Nook fallback.')
print('PASS fish and bugs appear alongside identified fossils, with matching category counts.')
