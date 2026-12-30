"""Run the linked seed equip/sow transaction and transient appearance code.
Native APIs are controlled stubs: this is not visual/hardware validation.
"""
import runpy,sys,struct
from pathlib import Path
ctx=runpy.run_path(str(Path(__file__).with_name('test_crops.py')))
globals().update({k:v for k,v in ctx.items() if not k.startswith('__')})
# New core native pointers are mapped in their own source context.
for source in ('src/seed_tools.c','src/heap/eu_design_brush.c'):
 for a,rec in entries.get(source,{}).items():table[a]=int(rec['target'],16)
st.update(scene=0,month=11,day=27,hour=12,flags=0,ok=1,tick_stub=True,queue_ok=1,status=0)
request=native(0x021C7730)+77*0x24
state={'request':None,'lookup':None,'sounds':[]}
def seed_api(uc,pc,size,ctx):
 a,b,c,d=[uc.reg_read(r) for r in regs];answer=None
 if pc==native(0x020097BC):state['request']=(a,b,c,d);answer=st['queue_ok']
 elif pc==native(0x02061990):state['lookup']=getn(a,2);answer=63
 elif pc==native(0x02098A84):putn(a+0x220a,getn(b,2),2);answer=0
 elif pc==native(0x0201042C):putn(a+0x700,b);state['animation']=b;answer=0
 elif pc==native(0x02004100):state['sounds'].append(a);answer=0
 elif pc==native(0x02094EC4):state['equip_item']=getn(a,2);answer=st['queue_ok']
 elif pc==native(0x0229BC80):putn(record+0x1b22+2*b,c,2);answer=0
 elif pc==native(0x0229C23C):answer=0
 elif pc in [symbols[n] for n in ('ambassador_travel_frame','public_field_escort_intro','public_field_try','public_camp_room_talk','public_work_searching','public_field_hall_after_cancel')]:answer=0
 elif pc==native(0x02073178):answer=0
 elif pc==native(0x0200F510):
  putn(a,(40+state.get('dx',0))*8192+4096);putn(a+4,0);putn(a+8,(40+state.get('dz',1))*8192+4096);answer=0
 elif pc==native(0x0204EF38):putn(a,getn(c)>>13);putn(b,getn(c+8)>>13);answer=0
 elif pc==native(0x0204ED00):answer=cell
 elif pc==native(0x0204E9B4):answer=0
 elif pc==native(0x0204547C):answer=0xffffffff
 elif pc==native(0x02030FD4):answer=0 if state.get('blocked') else 1
 elif pc==native(0x0200E3B4):uc.mem_write(a,bytes(32));answer=0
 elif pc==native(0x0200E394):putn(a,b);putn(a+4,c);putn(a+8,d);answer=0
 elif pc==native(0x0200E31C):state['swing']=list(struct.unpack('<8I',bytes(uc.mem_read(b,32))));answer=1
 elif pc in (native(0x0200E3A4),native(0x020109E8)):answer=0
 elif pc==native(0x0200ECF0):state['clear_flag']=b;answer=0
 elif pc==native(0x0200CF6C):state['stands']=state.get('stands',0)+1;answer=1
 elif pc==native(0x0200FFDC):state['normal']=state.get('normal',0)+1;answer=37
 elif pc==native(0x0200FAD4):state['delegated']=state.get('delegated',0)+1;answer=state.get('item_result',0)
 if answer is not None:
  uc.reg_write(UC_ARM_REG_R0,answer);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,seed_api)
itemptr=position+0x80
# Accepted equipment stores the real seed, including its stack quantity.
for seed in range(0x1660,0x1669):
 putn(itemptr,seed,2);assert call('hook_seed_lookup',itemptr)==63
 assert state['lookup']==0x1596
 assert call('seed_equip_request',actor,seed,6,0xffffffff)==1
 assert state['request']==(actor,0x13a8,6,0xffffffff)
 putn(itemptr,0x1596,2);call('hook_seed_set_held',record,itemptr)
 assert getn(record+0x220a,2)==getn(itemptr,2)==seed
# Other held items retain the vanilla ordinal lookup; a rejected equip cannot
# turn a later ordinary brush equip into a bag of seeds.
putn(itemptr,0x1369,2);call('hook_seed_lookup',itemptr);assert state['lookup']==0x1369
st['queue_ok']=0;call('seed_equip_request',actor,0x1668,6,0xffffffff)
putn(itemptr,0x1596,2);call('hook_seed_set_held',record,itemptr)
assert getn(record+0x220a,2)==0x1596
st['queue_ok']=1
# Spend exactly one only on a matching successful grant.
for quantity in range(1,10):
 seed=0x1660+quantity-1;putn(record+0x220a,seed,2)
 putn(cell,0xfff1,2);putn(position,40);putn(position+4,40)
 assert call('crops_sow',actor,position)==1
 req=st['requests'][-1]
 assert req[1:6]==[0,24,position,0xf01,seed]
 assert getn(req[3])==getn(req[3]+4)==40
 assert getn(record+0x220a,2)==seed
 putn(request+8,1);assert call('crops_sow_wait')==1
 assert call('crops_commit',0,position,0xf01,0xfff1,24,0,0,0,0,0xffffffff)==1
 assert getn(record+0x220a,2)==(seed-1 if quantity>1 else 0xfff1)
 # Repeated callbacks cannot spend the same seed twice.
 call('crops_commit',0,position,0xf01,0xfff1,24,0,0,0,0,0xffffffff)
 assert getn(record+0x220a,2)==(seed-1 if quantity>1 else 0xfff1)
 putn(request+8,2);assert call('crops_sow_wait')==0;assert getn(request+8)==getn(request+12)==0
for reject in ('ok','shore','dig','month'):
 putn(record+0x220a,0x1668,2);putn(cell,0xfff1,2)
 assert call('crops_sow',actor,position)==1
 old=st[reject];st[reject]=0 if reject=='ok' else 8 if reject=='month' else 1
 assert call('crops_commit',0,position,0xf01,0xfff1,24,0,0,0,0,0xffffffff)==0
 assert getn(record+0x220a,2)==0x1668
 st[reject]=old;putn(request+8,3);assert call('crops_sow_wait')==0;assert getn(request+8)==getn(request+12)==0
putn(cell,0xf01,2);assert call('crops_sow',actor,position)==0
putn(cell,0xfff1,2);putn(record+0x220a,0x1369,2);assert call('crops_sow',actor,position)==0
# The native menu Plant row is still present, alongside the equip command.
st['rows']=[];putn(record+0x1b22,0x1668,2);call('hook_fruit_menu_rows',record,0)
assert (6,0x17) in st['rows'] and (0x28,0x26) in st['rows']
# Appearance is based on elapsed VBlanks, not how many acres are rendered.
putn(0x027ffc3c,100);call('crops_appear',40,40)
for age in range(20):
 putn(0x027ffc3c,100+age)
 scale=call('crops_appear_scale',40,40)
 assert scale==(372*(age+1) if age<11 else 4096)
 assert call('crops_appear_scale',40,40)==scale
 assert call('crops_appear_scale',41,40)==4096
print(f'PASS {region}: seed stack equipment, rejected requests, one seed per grant, no spend on failure, native Plant preserved and frame-based pop-in scale.')

# Context-menu swaps a real held tool back into the seed slot; a rejected equip
# leaves both sides untouched. Virtual pattern tools produce no pocket item.
for old in (0x1369,0x1663,0x1596,0xfff1):
 for accepted in (0,1):
  putn(record+0x220a,old,2);putn(record+0x1b22,0x1668,2)
  putn(record+0xbb,0x26,1);putn(record+0xb6,0,1);st['queue_ok']=accepted
  call('hook_fruit_menu_run',record)
  assert state['equip_item']==0x1668
  assert getn(record+0x1b22,2)==((0xfff1 if old==0x1596 else old) if accepted else 0x1668)
print(f'PASS {region}: menu equipment swaps tools/seeds, dismisses virtual tools, and preserves the seed slot when rejected.')

# A cold/asynchronously loaded mesh must not use up the animation while hidden.
putn(0x027ffc3c,200);call('crops_appear',42,40)
putn(0x027ffc3c,1200);assert call('crops_appear_scale',42,40)==372
putn(0x027ffc3c,1211);assert call('crops_appear_scale',42,40)==4096
print(f'PASS {region}: cold model loading defers pop-in until the first visible draw.')

# Dragging an unwrapped pocket stack onto the doll uses the native tool route.
putn(record+0xac,0x1668,2);putn(record+0xb0,0,1);putn(record+0xb1,2,1)
assert call('hook_equip_kind',record)==5
print(f'PASS {region}: seed stacks use the native tool-equip route when dragged onto the doll.')

# The packet fits the original held-tool buffer; only its six box faces remain.
import tempfile
from crop_files import crop_seed_tool
with tempfile.TemporaryDirectory() as temp:
 dest=Path(temp);source=regions.REGIONS[region]['vanilla']/'files'
 paths=list(crop_seed_tool(source,dest));assert paths==[Path('PItm/Mdl1/50.nsbmd')]
 model=(dest/paths[0]).read_bytes();assert len(model)==3604 and model[:4]==b'BMD0'
 assert struct.unpack_from('<I',model,0x374)[0]==struct.unpack_from('<I',model,0x384)[0]==0
 for off,length in ((0x388,244),(0x47c,384)):
  words=struct.unpack_from('<'+str(length//4)+'I',model,off)
  assert words[:2]==(0x40,1) and words[50]==0x41
  assert all(v==0 for v in words[51:])
 assert model[0xbd4:0xcd4]==model[0xcd4:0xdd4]
print(f'PASS {region}: generated held seed packet, six faces, hidden shovel shaft and original 3,604-byte buffer size.')

# Exercise the actual input -> watering-gesture bridge. Looking in each cardinal
# direction must keep the seed target on the feet, rather than on the aim tile.
st.update(scene=0,queue_ok=1,status=0,month=11,flags=0,ok=1)
putn(native(0x020cc0c8),0x023c0000);putn(native(0x021f7e82),1,2)
putn(actor+0x5c,40*8192+4096);putn(actor+0x60,0);putn(actor+0x64,40*8192+4096)
putn(record+0x220a,0x1668,2);putn(cell,0xfff1,2)
for dx,dz in ((0,1),(1,0),(0,-1),(-1,0)):
 state.update(dx=dx,dz=dz);assert call('hook_brush_act',actor)==1
 assert state['swing'][0]==0x62
 assert state['swing'][3]==(0x4274|(40<<16)|(40<<24))
previous=state['swing'];state['blocked']=1
assert call('hook_brush_act',actor)==1 and state['swing'] is previous
state['blocked']=0
# One stroke queues one seed even when called repeatedly at the impact frame.
putn(actor+0x7d0,0x4274,2);putn(actor+0x700,0x51);putn(actor+0x2d4,5<<12)
putn(actor+0x7d4,40*8192+4096);putn(actor+0x7d8,0);putn(actor+0x7dc,40*8192+4096)
count=len(st['requests']);call('hook_brush_stroke',actor)
assert state['animation']==0x61, 'use native watering-can gesture, not shovel fill'
call('hook_brush_stroke',actor);call('hook_brush_stroke',actor)
assert len(st['requests'])==count+1 and state['clear_flag']==0x1c
assert getn(actor+0x7d0,2)==0x4275
assert getn(record+0x220a,2)==0x1668
putn(request+8,1);state['stands']=0;call('hook_brush_end',actor);assert state['stands']==0
call('crops_commit',0,position,0xf01,0xfff1,24,0,0,0,0,0xffffffff)
putn(request+8,2);call('hook_brush_end',actor);assert state['stands']==1
assert getn(record+0x220a,2)==0x1667
print(f'PASS {region}: four facing directions target the feet, blocked tiles are rejected, one stroke queues one seed, and control waits for the planting result.')

# Reuse the same native request slot beyond the original three-slot limit.
for quantity in range(9,0,-1):
 putn(cell,0xfff1,2);putn(record+0x220a,0x1660+quantity-1,2)
 assert call('crops_sow',actor,position)==1
 assert call('crops_sow',actor,position)==0, 'one outstanding request only'
 call('crops_commit',0,position,0xf01,0xfff1,24,0,0,0,0,0xffffffff)
 putn(request+8,2);putn(request+12,24)
 putn(actor+0x7d0,0x4275,2);putn(actor+0x700,0x61)
 state['equip_item']=None;state['stands']=0
 call('hook_brush_end',actor)
 assert getn(request+8)==getn(request+12)==0
 assert getn(record+0x220a,2)==(0x1660+quantity-2 if quantity>1 else 0xfff1)
 assert (state['equip_item']==0xfff1 and state['stands']==0) if quantity==1 else state['stands']==1
print(f'PASS {region}: nine consecutive sowings release requests, prevent re-entry and finish the last seed through one equipment transition.')

# Native equipment completion returns to state 5 (inventory thought pose).
# Only the last-seed hand-off is redirected to normal field control.
putn(actor+0x7f0,0x3f);state['stands']=0
call('crops_sow_control',actor);assert state['stands']==0
putn(actor+0x7f0,5);call('crops_sow_control',actor)
assert state['stands']==1 and getn(symbols['s_sow_token'])==0xffffffff
call('crops_sow_control',actor);assert state['stands']==1, 'ordinary inventory pose must not be changed'
print(f'PASS {region}: last-seed equipment completion exits the native inventory thought pose exactly once.')

# A must continue through the complete native dispatcher when no custom
# action handled it. That dispatcher includes NPCs, doors and service props.
for held in (0xfff1,0x1369):
 for pressed in (0,1):
  putn(record+0x220a,held,2);putn(native(0x021f7e82),pressed,2)
  state.update(normal=0,item_result=0)
  assert call('hook_public_player_action',actor)==37 and state['normal']==1
putn(native(0x021f7e82),1,2);state.update(normal=0,item_result=1)
assert call('hook_public_player_action',actor)==1 and state['normal']==0
state.update(normal=0,item_result=0);putn(record+0x220a,0x1661,2)
assert call('hook_public_player_action',actor)==1 and state['normal']==0
print(f'PASS {region}: unhandled A/touch input reaches full native interactions; handled items and seed tools remain exclusive.')
