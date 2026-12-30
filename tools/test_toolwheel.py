"""Linked scene-module relocation, selector input and VRAM/inventory transactions.
Native services are stubs; a screenshot/emulator check is required separately.
"""
import argparse,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
p=argparse.ArgumentParser();p.add_argument('--region',choices=['eu','us1'],required=True);region=p.parse_args().region
folder=root/('build' if region=='eu' else 'build/us1-port-compile')
extracted=root/('build/extracted' if region=='eu' else 'build/us1-port/extracted')
symbols={n:int(a,16) for a,n in (line.split() for line in (folder/('payload.map' if region=='eu' else 'heap.map')).read_text().splitlines())}
if region=='us1':symbols.update(json.loads((folder/'layout.json').read_text())['symbols'])
entries={} if region=='eu' else json.loads((root/'build/runtime-map-us1.json').read_text())['sources']
mp={a:int(v['target'],16) for source in entries.values() for a,v in source.items() if int(a,16)<0x02200000}
N=lambda a:mp[f'0x{a:08X}'] if region=='us1' else a
module=(extracted/'files/menu/toolwheel/module.bin').read_bytes()
magic,size,entry,_,image_size,nrel,_,_=struct.unpack_from('<8I',module)
assert magic==0x314C5754 and size==len(module) and image_size<0xc000
relocs=struct.unpack_from(f'<{nrel}I',module,32+image_size)
module_symbols={n:int(a,16)-0x100000 for a,n in (line.split() for line in (folder/'toolwheel.map').read_text().splitlines())}
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
for module_base in (0x02300000,0x02310000):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 for base,length in ((0x02000000,0x400000),(0x04000000,0x1000),(0x05000000,0x1000),(0x06000000,0x20000)):u.mem_map(base,length)
 from arm_test_core import load_core
 load_core(u,root,region)
 actor,record,language,stop=0x02380000,0x02390000,0x023A0000,0x023FF000
 def put(a,v,n=4):u.mem_write(a,(v&((1<<(8*n))-1)).to_bytes(n,'little'))
 def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
 def slot(k):return record+0x1B22+2*k
 def sym(name):return module_base+32+module_symbols[name]
 def call(name,*args):
  for r,v in zip(regs,args):u.reg_write(r,v)
  u.reg_write(UC_ARM_REG_SP,0x023F0000);u.reg_write(UC_ARM_REG_LR,stop|1)
  u.emu_start(symbols[name]|1,stop,count=2000000)
  assert u.reg_read(UC_ARM_REG_PC)==stop
 u.mem_write(language,b'message/ENG\0')
 state={'free':0x40000,'loads':0,'frees':0,'equips':[],'native':0,'accept':1,'event':0}
 native_set={N(v) for v in (0x020109E8,0x020E9288,0x020020B8,0x0200212C,0x020021FC,0x02095550,0x02097858,0x020E96A4,0x02064490,0x020E927C,0x021179B0,0x021179EC,0x0206F468,0x0203E434,0x020661A0,0x02064458,0x02004100,0x02094EC4,0x0200CF6C,0x0200CC68,0x0200C3D8,0x02009538,0x0200C470,0x0200C6C8)}
 def native(uc,pc,length,ctx):
  if pc not in native_set:return
  a,b,c,d=[uc.reg_read(r) for r in regs];result=None
  if pc==N(0x020109E8):state["animation"]=state.get("animation",0)+1;result=0
  elif pc==N(0x02095550):result=actor
  elif pc==N(0x02097858):result=record
  elif pc==N(0x020E96A4):result=state['free']
  elif pc==N(0x020E9288):result=module_base+0x10000
  elif pc==N(0x02064490):
   state['loads']+=1;u.mem_write(module_base,module);put(d,len(module));result=module_base
  elif pc==N(0x020E927C):state['frees']+=1;result=0
  elif pc in (N(0x021179B0),N(0x021179EC)):result=0
  elif pc==N(0x0206F468):result=1
  elif pc==N(0x0203E434):result=state['event']
  elif pc==N(0x020661A0):result=language
  elif pc==N(0x02064458):
   resource=(extracted/'files/menu/toolwheel/ENG.bin').read_bytes();assert c==len(resource)
   u.mem_write(b,resource);result=c
  elif pc in (N(0x020020B8),N(0x0200212C),N(0x020021FC)):result=0
  elif pc==N(0x02004100):state.setdefault('sounds',[]).append(a);result=0
  elif pc==N(0x02094EC4):
   item=get(a,2);state['equips'].append(item);result=state['accept']
   if result:put(record+0x220A,item,2)
  elif pc==N(0x0200CF6C):result=1
  elif pc in tuple(N(v) for v in (0x0200CC68,0x0200C3D8,0x02009538,0x0200C470,0x0200C6C8)):
   state['native']+=1;result=0
  if result is not None:uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
 u.hook_add(UC_HOOK_CODE,native)
 put(N(0x021C95F8),0x11110000);put(N(0x021C70A0),2,1);put(N(0x021DA914),0)
 for k in range(15):put(slot(k),0xFFF1,2)
 put(record+0x220A,0xFFF1,2);put(record+0x1B44,0)
 def frame(held=0,pressed=0,kind='hook_player_stand_tick',touch=None,keep_r=True):
  if keep_r and get(sym('s_wheel_active'),1):held|=256
  put(0x04000130,0x3FF^(held&0x3FF),2)
  put(N(0x021F7E80),held,2);put(N(0x021F7E82),pressed,2)
  put(N(0x021F7E18),int(touch is not None),1);put(N(0x021F7E1C),int(touch is not None),1)
  if touch:put(N(0x021F2C98),touch[0],1);put(N(0x021F2C94),touch[1],1)
  call(kind,actor,0,0,0)
 def hold():
  frame(256,256)
  for _ in range(17):frame(256)
 def reset():call('tool_swap_reset')
 # A tap equips once on release; walking retains the stock running inputs.
 put(slot(0),0x1369,2);put(slot(1),0x1376,2)
 frame(256,256);assert not state['equips'];frame();assert state['equips']==[0x1369]
 for off in relocs:
  expected=(struct.unpack_from('<I',module,32+off)[0]+module_base+32-0x100000)&0xFFFFFFFF
  assert get(module_base+32+off)==expected
 reset();assert state['frees']==1
 before=state['loads'];frame(272,256,kind='hook_player_walk_tick');assert state['loads']==before
 # Animation and transactions run while R is held; release cancels only.
 def settle():
  for _ in range(10):frame()
 def cancel():
  frame(2,2);assert get(sym('s_wheel_active'),1);settle()
  assert not get(sym('s_wheel_active'),1)
 vram=bytes((i*37+11)&255 for i in range(0x20000));palette=bytes((i*13)&255 for i in range(512))
 u.mem_write(0x06000000,vram);u.mem_write(0x05000000,palette)
 put(0x0400000A,0x1234,2);put(0x04000014,9,2);put(0x04000016,17,2);put(0x04000000,0x10800)
 for k in range(15):put(slot(k),0x1369+k%19,2)
 put(record+0x1B44,3<<4)
 inventory=bytes(u.mem_read(record+0x1B22,30));held=get(record+0x220A,2)
 hold();settle();assert get(sym('w_count'),1)==15
 before_animation=state.get("animation",0);before_native=state["native"];frame()
 assert state["animation"]==before_animation+1 and state["native"]==before_native
 # The centre stays transparent: no item label, controls or page number.
 pixels=bytes(u.mem_read(get(sym('w_buffers')),8192))
 for y in range(50,77):
  for x in range(50,79):
   offset=(y//8*16+x//8)*32+(y%8)*4+(x%8)//2
   assert (pixels[offset]>>((x&1)*4))&15==0
 selected=get(sym('w_selected'),1)
 assert get(sym('w_slots')+selected,1)==15 and get(sym('w_page'),1)==selected//8
 assert 2 not in u.mem_read(sym('w_slots'),15)
 # Preserve early-dispatch input and glide over intermediate positions.
 put(N(0x021F7E80),272,2);put(N(0x021F7E82),16,2);call('tools_action',actor)
 assert get(N(0x021F7E82),2)==16
 before=get(sym('w_cursor_x'));frame(16,16)
 assert get(sym('w_selected'),1)==(selected//8)*8+((selected+1)&7)
 assert get(sym('w_glide'),1)==3 and state['sounds'][-1]==0xB
 assert get(sym('w_cursor_x'))!=before and get(sym('w_cursor_x'))!=get(sym('w_cursor_tx'))
 settle();assert get(sym('w_cursor_x'))==get(sym('w_cursor_tx'))
 cancel()
 assert bytes(u.mem_read(0x06000000,0x20000))==vram
 assert bytes(u.mem_read(0x05000000,512))==palette
 assert get(0x0400000A,2)==0x1234 and get(0x04000014,2)==9 and get(0x04000016,2)==17 and get(0x04000000)==0x10800
 assert bytes(u.mem_read(record+0x1B22,30))==inventory and get(record+0x220A,2)==held
 # R release contracts the wheel without changing the equipped tool.
 hold();settle();frame(keep_r=False);assert get(sym('w_closing'),1)
 oldphase=get(sym('w_phase'),1);frame(keep_r=False)
 assert 0<get(sym('w_phase'),1)<oldphase
 settle();assert not get(sym('s_wheel_active'),1) and get(record+0x220A,2)==held
 # Choose a pocket tool, finish the closing animation, then commit exactly once.
 hold();settle();frame(512,512);assert get(sym('w_page'),1)==0
 selected=get(sym('w_selected'),1);place=get(sym('w_slots')+selected,1);item=get(slot(place),2)
 frame(1,1);assert get(record+0x220A,2)==held
 settle();assert get(record+0x220A,2)==item and get(slot(place),2)==held
 # Empty slot stores the held tool, leaving it once in the first free pocket.
 for k in range(15):put(slot(k),0xFFF1,2)
 put(record+0x1B44,0);put(slot(0),0x1369,2);put(record+0x220A,0x1376,2)
 hold();settle();assert get(sym('w_selected'),1)==1
 frame(16,16);assert get(sym('w_selected'),1)==2
 frame(1,1);assert get(record+0x220A,2)==0x1376
 settle();assert get(record+0x220A,2)==0xFFF1 and get(slot(1),2)==0x1376
 # With empty hands, first slot is selected. Rejected equip changes nothing.
 hold();settle();assert get(sym('w_selected'),1)==0
 state['accept']=0;before=bytes(u.mem_read(record+0x1B22,30))
 frame(1,1);settle();assert bytes(u.mem_read(record+0x1B22,30))==before and get(record+0x220A,2)==0xFFF1
 state['accept']=1
 # Full pockets: selecting an empty wheel slot must not discard the held tool.
 for k in range(15):put(slot(k),0x1400,2)
 put(record+0x220A,0x1376,2)
 hold();settle();frame(16,16);frame(1,1)
 assert not get(sym('w_closing'),1) and get(record+0x220A,2)==0x1376
 cancel()
 # Scene teardown bypasses the animation and restores/free resources once.
 hold();reset();n=state['frees'];reset();assert state['frees']==n
 state['free']=0x1000;before=state['loads'];frame(256,256);assert state['loads']==before
 state['free']=0x40000
 for mode,charbase,mapbase in ((0,0,0),(2,0,0),(2,1,0),(5,0,1),(5,1,1)):
  vr=bytes((i*19+mode)&255 for i in range(0x20000));u.mem_write(0x06000000,vr)
  display=0x10000|mode|(charbase<<24)|(mapbase<<27)
  put(0x04000000,display);put(0x0400000A,0x1357,2);put(0x0400000E,0xAC83,2)
  hold();settle();assert get(sym('s_wheel_active'),1)
  assert get(0x04000000)==display|0x200
  assert get(0x0400000A,2)==0x500 and get(0x0400000E,2)==0xAC83
  assert get(sym('w_chars'))==0x06000000+charbase*0x10000
  assert get(sym('w_map'))==0x06002800+mapbase*0x10000
  cancel();assert bytes(u.mem_read(0x06000000,0x20000))==vr
  assert get(0x04000000)==display and get(0x0400000A,2)==0x1357
 # Start closes the wheel synchronously without consuming the save request.
 hold();settle();before_equips=list(state['equips']);frame(8,8)
 assert not get(sym('s_wheel_active'),1) and get(N(0x021F7E82),2)&8
 assert state['equips']==before_equips
 print(f'PASS {region} at {module_base:#x}: animated opening/closing/cursor; held-tool selection; R release; empty-slot unequip/full pockets; native swaps; BG/VRAM restore.')

