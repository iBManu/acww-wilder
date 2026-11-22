"""Draft persistence and atomic confirmation in the linked catalog overlay."""
import test_storage_catalog as t
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
import struct
u,s,put,get,call=t.u,t.s,t.put,t.get,t.call
s.update({n:int(a,16) for a,n in (l.split() for l in (t.root/'build/payload.map').read_text().splitlines())})
u.mem_map(0x01ff0000,0x10000)
u.mem_map(0x04000000,0x1000)
put(0x04000350,0x001f1234)
record,cache,scene=t.record,t.cache,t.scene
meta=0x023db000
put(s['s_hs_items'],cache);put(s['s_hs_player'],0)
t.mode=17
actor_stub=0
preview=[0,0,0]

def native(uc,a,size,data):
 r0=uc.reg_read(UC_ARM_REG_R0);r1=uc.reg_read(UC_ARM_REG_R1);answer=None
 if a==0x02095550:answer=actor_stub
 elif a in (0x0203B870,0x0203ADDC,0x0203AD80):put(r0+0x100,0x6000);answer=0
 elif a==s['home_storage_meta']:answer=meta
 elif a==0x02094988:
  offsets=(0x220c,0x2210,0x220e);preview[r1]=get(r0,2);put(record+offsets[r1],get(r0,2),2);answer=1
 elif a==s['look_change']:
  preview[:]=[get(record+o,2) for o in (0x220c,0x2210,0x220e)]
  tone=(get(record+0x223d,1)>>3)&7
  if r0==4:tone=0
  elif r0==1:tone=min(7,tone+1)
  put(record+0x223d,tone<<3,1);answer=0
 elif a==s['body_colors_refresh']:answer=0
 elif a in (0x0229581c,):answer=0
 if answer is not None:uc.reg_write(UC_ARM_REG_R0,answer);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
u.mem_write(cache,struct.pack('<2000H',0x11a8,0x13c8,0x1431,*([0xfff1]*1997)))
u.mem_write(record+0x1b22,struct.pack('<15H',*([0xfff1]*15)))
for off,value in ((0x220c,0x11aa),(0x220e,0x13c9),(0x2210,0x1432)):put(record+off,value,2)
call('home_wardrobe_mode',1);call('hook_storage_catalog_setup',scene)
for cat,row,part,index in ((3,0,0,0),(5,1,2,1),(6,1,1,2)):
 put(scene+0xbc,cat,1);call('hook_storage_catalog_item',scene,row);call('hook_storage_catalog_pick',scene,cat,row)
 assert get(s['wc_selected']+part*2,2)==index,(cat,get(s['wc_selected']+part*2,2))
assert get(record+0x220c,2)==0x11aa
assert list(struct.unpack('<3H',u.mem_read(s['wc_selected'],6)))==[0,2,1]
# Color/skin reloads may rebuild models from the unchanged save record.
# Keep every drafted garment visible across those reloads.
for category,row in ((7,2),(4,3),(8,4)):
 put(scene+0xbc,category,1);call('hook_storage_catalog_item',scene,row);call('hook_storage_catalog_pick',scene,category,row)
 assert preview==[0x11a8,0x1431,0x13c8],preview
 assert [get(record+o,2) for o in (0x220c,0x2210,0x220e)]==[0x11aa,0x1432,0x13c9]
 assert list(struct.unpack('<3H',u.mem_read(s['wc_selected'],6)))==[0,2,1]
print('PASS skin, shoe and sock changes preserve all provisional clothing models without committing items.')

call('hook_storage_catalog_order',scene)
assert get(record+0x220c,2)==0x11a8 and get(record+0x220e,2)==0x13c8 and get(record+0x2210,2)==0x1431
assert list(struct.unpack('<3H',u.mem_read(cache,6)))==[0x11aa,0x1432,0x13c9]
assert get(s['wc_ready'],1)==1
# Quit after confirming keeps the applied outfit.
call('hook_storage_catalog_closed',0x023dc000)
assert get(record+0x220c,2)==0x11a8 and get(s['wc_ready'],1)==0
assert get(0x04000350)==0x001f1234, 'Wardrobe did not restore scene clear color'
# New selections are discarded on Quit and never consume storage items.
call('home_wardrobe_mode',1);call('hook_storage_catalog_setup',scene)
put(scene+0xbc,3,1);call('hook_storage_catalog_item',scene,0);call('hook_storage_catalog_pick',scene,3,0)
before=bytes(u.mem_read(cache,4000));call('hook_storage_catalog_closed',0x023dc000)
assert bytes(u.mem_read(cache,4000))==before and get(record+0x220c,2)==0x11a8
print('PASS catalog wardrobe: cross-category drafts, atomic Confirm, continued editing, Quit rollback and confirmed outfit preserved.')

# A full wardrobe may also list the fifteen pocket items and a remove entry.
u.mem_write(cache,struct.pack('<2000H',*([0x13c8]*2000)))
u.mem_write(record+0x1b22,struct.pack('<15H',*([0x13c8]*15)))
call('home_wardrobe_mode',1);call('hook_storage_catalog_setup',scene)
assert get(scene+0xce,2)==2016
put(scene+0xbc,5,1);boundary=s['list']+2024*2;before=get(boundary)
p=call('hook_storage_catalog_item',scene,2015)
assert get(p,2)==0x13c8 and get(s['list'],2)==0xf090
assert get(boundary)==before
print('PASS full 2000-slot wardrobe plus 15 pocket garments and remove entry without overflowing its list.')

# The studio must restore the full native framing, including matrices and mode.
actor_stub=0x023e0000;camera=0x023e1000
put(0x021c6450,camera)
original=bytes((i*13+7)&255 for i in range(512))
u.mem_write(camera,original);put(camera+0x1f8,0)
original=bytes(u.mem_read(camera,512));put(actor_stub+0x8e,0x1234,2)
call('wc_begin');call('wc_frame')
assert get(0x04000350)==0x001f7bde
call('wc_end',0)
assert bytes(u.mem_read(camera,512))==original
assert get(actor_stub+0x8e,2)==0x1234 and get(0x04000350)==0x001f1234
print('PASS studio restores camera matrices/mode, background and player facing after preview.')
