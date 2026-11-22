"""Linked overlay checks: filters, real-slot mappings and wardrobe previews/commit."""
import test_home_storage as t
import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
u,s,put,get,call=t.u,t.s,t.put,t.get,t.call
u.mem_write(0x02298820,(t.root/'build/extracted/arm9_overlays/ov102.bin').read_bytes())
model_changes=[]
transfers=[]
closed=[]
native_frames=[]
expected_session=0
def native(uc,addr,size,ctx):
 a,b,c,d=[uc.reg_read(r) for r in t.regs];answer=None
 if addr in (0x020b8978,0x020b8acc,0x020b8ca4,0x02002580,0x02002438,0x020024f0,0x02239124,0x0223914c):answer=1
 elif addr==0x022390fc:answer=t.item+2000
 elif addr==0x02299b4c:answer=0
 elif addr==0x02299b6c:transfers.append((b,c));answer=1
 elif addr==0x02298b00:closed.append(a);answer=1
 elif addr==0x0229ac00:native_frames.append(a);answer=1
 elif addr==0x020661a0:answer=t.item+1000
 elif addr==0x02064458:answer=c
 elif addr==s['inventory_extra_mode']:answer=17
 elif addr==0x02095550:answer=0
 elif addr==0x02094988:
  assert c==expected_session,"Worn-item API needs a real session index, not the actor helper sentinel"
  model_changes.append((b,get(a,2)));put(t.rec+[0x220c,0x2210,0x220e][b],get(a,2),2);answer=1
 elif addr==0x02004100:answer=0
 if answer is not None:uc.reg_write(t.regs[0],answer);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
window=t.item+256
u.mem_write(t.item+1000,b'xxxxxxxxENG\0')
call('hook_home_storage_load',t.legacy,window,180)
assert get(s['s_hs_limit'])==100 and get(s['s_hs_ui'],1)==1 and get(s['s_hs_wardrobe'],1)==0
# Every upgraded slot must appear once, including the partial final bank.
put(s['s_hs_limit'],2000);put(s['s_hs_category'],0);put(s['s_hs_wardrobe'],0,1)
seen=[]
for bank in range(23):
 put(s['s_hs_bank'],bank);call('hs_window_load',window)
 seen.extend(i for i in struct.unpack('<90H',u.mem_read(s['s_hs_mapping'],180)) if i!=0xffff)
assert seen==list(range(2000))
u.mem_write(t.cache,struct.pack('<2000H',*([0xfff1]*2000)))
put(s['s_hs_limit'],100);put(s['s_hs_bank'],0);put(s['s_hs_category'],0);put(s['s_hs_wardrobe'],0,1)
call('hs_window_load',window)
assert list(struct.unpack('<90H',u.mem_read(s['s_hs_mapping'],180)))==list(range(90))
put(s['s_hs_bank'],1);call('hs_window_load',window)
assert list(struct.unpack('<90H',u.mem_read(s['s_hs_mapping'],180)))==list(range(90,100))+[0xffff]*80
before=bytes(u.mem_read(t.cache,4000));put(window+20,0x3000,2)
assert call('hs_window_flush',window)==0 and bytes(u.mem_read(t.cache,4000))==before
codes=[0x3000,0x11a8,0x1431,0x13c8,0x450c,0x1144,0x1100,0x12e8,0x12b0,0x1518,0x1320,0x1554]
for i,v in enumerate(codes):put(t.cache+i*2,v,2)
assert [call('home_storage_category',v) for v in codes]==[1,2,4,3,11,5,6,9,10,8,7,12]
for category,index in [(1,0),(2,1),(4,2),(3,3),(11,4),(5,5),(6,6),(9,7),(10,8),(8,9),(7,10),(12,11)]:
 put(s['s_hs_bank'],0);put(s['s_hs_category'],category);call('hs_window_load',window)
 assert get(window,2)==codes[index] and get(s['s_hs_mapping'],2)==index
 mapping=struct.unpack('<90H',u.mem_read(s['s_hs_mapping'],180));real=[x for x in mapping if x!=0xffff]
 assert len(set(real))==len(real),'Duplicate filtered destination'
 assert not (set(real)&(set(range(len(codes)))-{index})),'Filter exposes another occupied slot'
# Preview never replaces the player's actual outfit or consumes an item.
for part,off in enumerate([0x220c,0x2210,0x220e]):put(t.rec+off,[0x11a9,0x1432,0x13c9][part],2)
put(s['s_hs_wardrobe'],1,1);call('hs_wardrobe_begin')
for category in (2,3,4):
 put(s['s_hs_category'],category);call('hs_window_load',window);call('hs_try_on',0)
assert [get(t.rec+x,2) for x in [0x220c,0x2210,0x220e]]==[0x11a9,0x1432,0x13c9]
assert [get(t.cache+i*2,2) for i in range(len(codes))]==codes
assert call('hs_save_look')==1
assert [get(t.rec+x,2) for x in [0x220c,0x2210,0x220e]]==[0x11a8,0x1431,0x13c8]
values=struct.unpack('<2000H',u.mem_read(t.cache,4000))
for value in [0x11a9,0x1432,0x13c9]:assert values.count(value)==1
for value in [0x11a8,0x1431,0x13c8]:assert values.count(value)==0
print('PASS: 2000-slot views, boundary refusal, all 12 filters, no hidden-slot aliases, non-destructive outfit previews and exact atomic wardrobe commit.')

# Each session slot must be passed through the native worn-item API unchanged.
for expected_session in range(4):
 put(0x020cc0c8,t.item+3000);put(t.item+3000+0x68,expected_session)
 before=get(t.rec+0x220c,2)
 call('hs_show_worn',0,0x11aa)
 assert get(t.rec+0x220c,2)==before
expected_session=0;put(0x020cc0c8,0)
# A wardrobe shortcut must never reach the native item transfer handler.
scene=t.item+4096
u.mem_write(scene,bytes(0x2500))
put(s['s_hs_done'],0,1);put(s['s_hs_ui'],1,1);put(s['s_hs_category'],2)
put(0x021f7e82,0x800,2)
before=bytes(u.mem_read(t.cache,4000))
call('hook_home_storage_frame',scene)
assert not native_frames and not transfers and bytes(u.mem_read(t.cache,4000))==before
# Confirming a stored item targets the selected box slot and an available pocket.
put(s['s_hs_wardrobe'],0,1);put(s['s_hs_action'],1,1);put(scene+0x24d1,15,1)
put(0x021f7e82,1,2)
call('hook_home_storage_frame',scene)
assert transfers==[(15,0)] and get(s['s_hs_action'],1)==0
# Close remains available with the inline transfer action open.
put(s['s_hs_action'],1,1);put(0x021f7e82,0,2)
put(0x021f7e18,1,1);put(0x021f7e1c,1,1);put(0x021f2c98,224,1);put(0x021f2c94,112,1)
u.mem_write(scene+0x2414,struct.pack('<90H',*([0xfff1]*90)))
put(s['s_hs_limit'],100);put(s['s_hs_category'],0);put(s['s_hs_bank'],0)
call('hs_window_load',scene+0x2414)
call('hook_home_storage_frame',scene)
assert closed==[scene] and get(s['s_hs_done'],1)==1
print('PASS: wardrobe transfer lock, explicit pocket transfer and closure with a pending item action.')
