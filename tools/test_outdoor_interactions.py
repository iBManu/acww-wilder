"""Verify native capsule imports and live action-table lifetime.
Animation/root-motion behaviour is tested in an emulator, not stubbed here.
"""
import runpy, json, struct
from pathlib import Path
g=runpy.run_path(str(Path(__file__).with_name('test_toolwheel.py')))
globals().update({k:v for k,v in g.items() if not k.startswith('__')})
def address(a):
 if region=='eu':return a
 return int(entries['src/toolwheel/native_furniture.inc'][f'0x{a:08X}']['target'],16)
for name in ('of_install_native','of_restore_native','of_stump'):
 symbols[name]=sym(name)
slots=[]
for j,base in enumerate((0x021C0ABC,0x021C018C,0x021BFCF4)):
 for i in range(16):
  at=address(base)+(0x1D+i)*8
  value=0x02010001+i*8+j*0x100
  put(at,value);put(at+4,0x1200+i+j)
  slots.append((at,value,0x1200+i+j,j))
call('of_install_native')
callbacks=[sym('of_state_'+s)|1 for s in ('start','tick','exit')]
for at,old,adjustment,j in slots:
 assert get(at)==callbacks[j] and get(at+4)==adjustment
# Repeated installation must not back up the hooks as the originals.
call('of_install_native');call('of_restore_native');call('of_restore_native')
for at,old,adjustment,j in slots:
 assert get(at)==old and get(at+4)==adjustment
for item in (0x25,0x5C,0xC7):
 call('of_stump',item);assert u.reg_read(UC_ARM_REG_R0)
for item in (0x26,0x5D,0xC8,0x300C):
 call('of_stump',item);assert not u.reg_read(UC_ARM_REG_R0)
spec=json.loads((root/'tools/native_furniture_manifest.json').read_text())[region]
assert len(spec['api'])==59
for i,target in enumerate(spec['api']):
 if target is not None:
  fn=get(sym('of_house')+4*i)
  assert fn&1 and module_base+32<=fn<module_base+32+image_size
print(f'PASS {region}: native imports relocated; 48 callbacks restored idempotently; adjustment words preserved; all stump IDs classified.')
# Exit queries must accept walkable pattern tiles and reject the other half
# of a rotated sofa. Collision, event occupancy and map boundaries still apply.
for name in ('of_exit','of_eat_input','of_state_tick','of_poll'):
 symbols[name]=sym(name)
map_pointer=N(0x021C7BA4)
put(map_pointer,0x02200000)
point=0x023D0000; square=point+32; cells=point+256
probe={'blocked':False,'event':False,'claims':[]}
def adapter(uc,pc,length,ctx):
 a,b,c,d=[uc.reg_read(r) for r in regs];result=None
 if pc==N(0x0204EF38):
  put(a,get(c)//8192);put(b,get(c+8)//8192);result=0
 elif pc==N(0x02052664):result=a
 elif pc==N(0x02052648):result=2
 elif pc==N(0x020525E8):
  # The fixture occupies its anchor and the tile immediately south.
  u.mem_write(square,struct.pack('<hh',0,b));result=square
 elif pc==N(0x0204ED00):result=cells+2*((b*16+d)-16)
 elif pc==N(0x0204E9B4):result=int(probe['event'])
 elif pc==N(0x02030FD4):result=int(not probe['blocked'] or probe.get('refuge')==(a,b,c,d))
 elif pc==N(0x02007CDC):result=1
 elif pc==stop-16:probe['claims'].append((a,b,c,d));result=1
 if result is not None:
  uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,adapter)
for n,v in (('of_x',25),('of_z',43),('of_item',0x3013)):
 put(sym(n),v,2 if n=='of_item' else 4)
put(point,25*8192+4096);put(point+8,43*8192+4096)
# Item IDs do not decide walkability: the native terrain query does.
for item in (0xFFF1,0xA7,0xE00,0x500):
 for off in range(0,512,2):put(cells+off,item,2)
 call('of_exit',point,0xC000);assert u.reg_read(UC_ARM_REG_R0)
call('of_exit',point,0);assert not u.reg_read(UC_ARM_REG_R0) # covered sofa tile
probe['blocked']=True
call('of_exit',point,0xC000);assert not u.reg_read(UC_ARM_REG_R0)
probe['blocked']=False;probe['event']=True
call('of_exit',point,0xC000);assert not u.reg_read(UC_ARM_REG_R0)
probe['event']=False
put(N(0x021F7E80),0x3FF,2);put(N(0x021F7E82),0x3FF,2)
call('of_eat_input')
assert get(N(0x021F7E80),2)==8 and get(N(0x021F7E82),2)==8
# Saving waits for an outstanding furniture transaction. Once seated and idle,
# it requests the original stand-up sequence; Start is replayed after that ends.
put(sym('of_house')+(0x28-0x1D)*12+4,0)
put(sym('of_house')+58*4,(stop-16)|1)
put(actor+0x7EC,0x28);put(actor+0x8E,0xC000,2)
u.mem_write(actor+0x5C,bytes(u.mem_read(point,12)))
put(sym('of_pending'),3) # no mover callback for this synthetic pending sentinel
put(N(0x021F7E82),8,2)
call('of_state_tick',actor)
assert get(sym('of_save_requested'))==1 and not probe['claims']
assert not get(N(0x021F7E82),2)&8
put(sym('of_pending'),0);call('of_state_tick',actor)
assert probe['claims']==[(actor,0,6,0xFFFFFFFF)]
put(sym('of_mode'),2);put(actor+0x7EC,2)
call('of_poll',actor)
assert get(sym('of_mode'))==0 and get(sym('of_save_requested'))==0
assert get(N(0x021F7E82),2)&8
print(f'PASS {region}: walkable exits, covered/blocked exits, Start preservation and transaction-safe native unseating.')


# When all three dismounts become obstructed, a validated pre-seat refuge is
# used only for the Start recovery; an obstructed refuge is never entered.
native_set.add(N(0x02007CDC))
for i,v in enumerate((24*8192+4096,512,43*8192+4096)):put(sym('of_back')+i*4,v)
put(sym('of_actor'),actor);put(sym('of_mode'),2);put(actor+0x7EC,0x28)
put(sym('of_save_requested'),1);probe['blocked']=True
before=bytes(u.mem_read(actor+0x5C,12))
call('of_state_tick',actor)
assert bytes(u.mem_read(actor+0x5C,12))==before and get(sym('of_mode'))==2
probe['refuge']=(24,43,24,43)
call('of_state_tick',actor)
assert bytes(u.mem_read(actor+0x5C,12))==bytes(u.mem_read(sym('of_back'),12))
assert bytes(u.mem_read(actor+0x68,12))==bytes(u.mem_read(sym('of_back'),12))
assert get(sym('of_mode'))==0 and get(sym('of_save_requested'))==1
print(f'PASS {region}: Start refuge recovery revalidates the last standing position.')
