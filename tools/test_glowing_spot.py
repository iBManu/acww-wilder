"""Execute linked EUR/USA golden-spot logic; native IO/terrain are simulated.
Native rendering and shovel actor state require the separate emulator check.
"""
import argparse,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(root.parent/'arm-test-deps'),str(root/'tools')]
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
p=argparse.ArgumentParser();p.add_argument('--region',choices=['eu','us1'],required=True);region=p.parse_args().region
folder=root/('build' if region=='eu' else 'build/us1-port-compile')
s={n:int(a,16) for a,n in (line.split() for line in (folder/'heap.map').read_text().splitlines())}
if region=='eu':
 base=0x0229F9A0;blob=(folder/'extracted/arm9/hx_autoload.bin').read_bytes();native=lambda a:a
else:
 base=json.loads((folder/'layout.json').read_text())['heap_base'];blob=(folder/'heap.bin').read_bytes()
 entries=json.loads((root/'build/runtime-map-us1.json').read_text())['sources'];mapping={a:v for name in ('src/acww.h','src/heap/eu_public_projects.h','src/ftr_shared.h','src/heap/eu_glowing_spot.c') for a,v in entries[name].items()}
 native=lambda a:int(mapping[f'0x{a:08X}']['target'],16)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000);u.mem_write(base,blob)
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
meta,pos,item,old,stack,stop=0x023D0000,0x023D0010,0x023D0020,0x023D0024,0x023F0000,0x023FF000
card=bytearray(b'\xff'*0x80000);state={'slot':3,'meta':True,'rng':0,'calls':0,'put':1,'dig':0,'can':1,'read_fail':False,'write_fail':False,'requests':[],'date':bytes([0,0,12,27,11,26,0,0])}
town=native(0x021E6D28);size=1544

def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def cell(x,z):return town+36+(((z>>4)-1)*4+(x>>4)-1)*512+((z&15)*16+(x&15))*2

def api(uc,pc,sz,ctx):
 a,b,c,d=[uc.reg_read(r) for r in regs];sp=uc.reg_read(UC_ARM_REG_SP);r=None
 if pc==s['glowing_meta']:r=meta if state['meta'] else 0
 elif pc==s['home_storage_slot']:r=state['slot']
 elif pc==native(0x020B55BC):r=0
 elif pc==native(0x02095550):r=0x023C5000
 elif pc==native(0x02050130):
  if not state['read_fail']:uc.mem_write(b,bytes(card[d:d+c]))
  r=int(state['read_fail'])
 elif pc==native(0x02050218):
  if not state['write_fail']:card[b:b+d]=bytes(uc.mem_read(c,d))
  r=int(state['write_fail'])
 elif pc==native(0x0209D7E4):uc.mem_write(a,state['date']);r=0
 elif pc==native(0x02063E30):state['calls']+=1;r=state['rng']%a
 elif pc==native(0x0204E518):r=state['grass']
 elif pc==native(0x0204E4F0):r=state['shore']
 elif pc==native(0x0204E4C8):r=state['dig']
 elif pc==native(0x02048574):r=state['can']
 elif pc==native(0x0204E9B4):r=state.get('buried',0)
 elif pc==native(0x02030FD4):r=state['can']
 elif pc==native(0x020457B4):
  args=[a,b,c,d]+[get(sp+i*4) for i in range(6)]
  if state['put']:put(cell(get(b),get(b+4)),c,2)
  r=state['put']
 elif pc==native(0x02220304):put(cell(a,b),c,2);state['restored']=state.get('restored',0)+1;r=0
 elif pc==native(0x020426B0):state['requests'].append([a,b,c,d]+[get(sp+i*4) for i in range(6)]);r=state.get('request_ok',1)
 if r is not None:uc.reg_write(UC_ARM_REG_R0,r);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
# Do not nest emu_start inside a native hook: the request scope is set explicitly below.
u.hook_add(UC_HOOK_CODE,api)
def call(name,*args):
 for reg,v in zip(regs,args):u.reg_write(reg,v)
 u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
 for i,v in enumerate(args[4:]):put(stack+i*4,v)
 u.emu_start(s[name]|1,stop,count=10000000)
 assert u.reg_read(UC_ARM_REG_PC)==stop,(name,hex(u.reg_read(UC_ARM_REG_PC)))
 return u.reg_read(UC_ARM_REG_R0)
def reset():
 call('glowing_reset');put(meta,0);state.update(meta=True,rng=0,calls=0,put=1,dig=0,can=1,grass=1,shore=0,read_fail=False,write_fail=False,slot=3)
 u.mem_write(town+36,b'\xf1\xff'*4096);put(native(0x021C7BA4),0x023C0000)
 put(pos,40);put(pos+4,40)
reset();g=call('glowing_record');assert g==s['s_glow']
for amount in list(range(100,1000,100))+list(range(1000,100000,1000)):
 values=[call('glowing_payout',amount,roll) for roll in range(100)]
 if amount<=1000:assert values==[1000]*100
 else:
  assert values[:30]==[amount]*30
  assert values[30:]==[1000 if amount<10000 else 10000]*70
print('PASS',region,'all 108 Bell bag denominations; exact 30/70 split and payout thresholds.')
# Spawn valid empty 3x3 grass, no sand/water, once per game day including clock rewind.
call('glowing_daily');day=get(g);tile=get(g+4,2);assert day and get(g+6,1)==1
x,z=tile>>8,tile&255;assert 17<=x<=78 and 17<=z<=78
calls=state['calls'];call('glowing_daily');assert state['calls']==calls
state['date']=bytes([0,0,12,26,11,26,0,0]);call('glowing_daily');assert get(g)==day
state['date']=bytes([0,0,12,27,11,26,0,0]);put(pos,x);put(pos+4,z)
assert call('glowing_visible',item,old)==1 and (get(item),get(old))==(x,z)
# A full pocket does not change the request: native shovel pickup decides its normal overflow handling.
call('hook_glowing_dig_add',0x023C1000,0,8,pos,0xfc,0xfff1,0,0,0,0xffffffff)
a=state['requests'][-1];assert a[2]==9 and a[4:7]==[0xfc,0x149b,0]
# Failed/rejected field grants never consume the daily spot.
state['put']=0;assert call('glowing_commit',0,pos,0xfc,0xfff1,9,0,0,0,0,0xffffffff)==0
assert get(g+6,1)==1
state['put']=1;assert call('glowing_commit',0,pos,0xfc,0xfff1,9,0,0,0,0,0xffffffff)==1
assert get(g+6,1)==2
assert get(0x023C5000+0x81c,2)==get(0x023C5000+0x81e,2)==0x149b
# All shovel types use the same golden hole; ordinary holes and non-Bell items stay native.
put(s['s_glow_request'],pos)
assert not call('glowing_bury_override',item,old,0x1518)
put(pos,x+1);assert not call('glowing_bury_override',item,old,0x14fd);put(pos,x)
assert call('glowing_bury_override',item,old,0x14fd)==1
assert get(item,2)==0x57 and get(old,2)==0x14fd
calls=state['calls'];state['put']=0
call('glowing_commit',0,pos,0x57,0xfc,0x13,0,0,0,0,0xffffffff)
assert get(g+6,1)==2 and state['calls']==calls
state['put']=1;state['rng']=29
call('glowing_commit',0,pos,0x57,0xfc,0x13,0,0,0,0,0xffffffff)
assert get(g+6,1)==3 and state['calls']==calls+1
# Native growth stages retain the payout. A shaken tree loses it after its native form changes.
put(old+2,tile,2)
for stage in range(0x57,0x5c):
 put(cell(x,z),stage,2)
 assert call('glowing_tree_drop',old,0x5b,0x14b8)==0x14fd
assert call('glowing_tree_drop',old,0x3b,0x1518)==0x1518
assert call('glowing_prepare')==1;h=get(meta);assert h
assert call('glowing_snapshot',4)==1
saved=bytes(card[0x49680:0x49680+size]);assert saved==bytes(u.mem_read(g,size))
# Reload uses the stored payout; no RNG call and no reroll.
call('glowing_reset');state['slot']=4;calls=state['calls'];assert call('glowing_record')==g
assert get(meta)==h and state['calls']==calls and call('glowing_tree_drop',old,0x5b,0x14b8)==0x14fd
put(cell(x,z),0x2a,2);assert call('glowing_tree_drop',old,0x5b,0x14b8)==0x14b8
# Cancel/fill the golden hole uses the opportunity without adding a tree.
reset();g=call('glowing_record');put(g+4,0x2828,2);put(g+6,2,1)
call('glowing_commit',0,pos,0xfff1,0xfc,0x13,0,0,0,0,0xffffffff)
assert get(g+6,1)==3 and bytes(u.mem_read(g+8,1536))==bytes(1536)
# Saving an open golden hole keeps the opportunity across native hole cleanup.
reset();state['date']=bytes([0,0,12,27,11,26,0,0]);call('glowing_daily')
tile=get(g+4,2);x,z=tile>>8,tile&255;put(g+6,2,1)
call('glowing_prepare');assert call('glowing_snapshot',3)==1
call('glowing_reset');assert call('glowing_record')==g
calls=state['calls'];call('glowing_daily')
assert get(cell(x,z),2)==0xfc and get(g+6,1)==2 and state['calls']==calls
restored=state['restored'];call('glowing_daily');assert state['restored']==restored
# A full tree ledger rejects before creating a native request or consuming Bells.
reset();g=call('glowing_record');put(g+4,0x2828,2);put(g+6,2,1)
entries=bytearray()
for i in range(512):
 tx,tz=16+i%64,16+i//64
 entries.extend((tx,tz,10));put(cell(tx,tz),0x57,2)
u.mem_write(g+8,bytes(entries));requests=len(state['requests']);put(pos,40);put(pos+4,40)
assert call('hook_glowing_dig_add',0x023C1000,0,0x13,pos,0x57,0x149b,0,0,0,0xffffffff)==0xffffffff
assert len(state['requests'])==requests and get(g+6,1)==2
put(cell(16,16),0xfff1,2)
assert call('hook_glowing_dig_add',0x023C1000,0,0x13,pos,0x57,0x149b,0,0,0,0xffffffff)==1
assert len(state['requests'])==requests+1
# Missing or damaged state blocks saves, and never repeats a synchronous read every frame.
put(meta,123);call('glowing_reset');state['read_fail']=True
for _ in range(20):assert call('glowing_record')==0
assert call('glowing_prepare')==0
# Offline exclusion, no valid site, next-day expiry; no destructive map changes.
reset();state['meta']=False;assert call('glowing_record')==0
reset();state['can']=0;call('glowing_daily');assert get(g+6,1)==3
assert bytes(u.mem_read(town+36,8192))==b'\xf1\xff'*4096
# Reject shore and paved/stone ground even if an API otherwise allows digging.
for terrain in ({'grass':0}, {'shore':1}, {'dig':1}):
 reset();state.update(terrain);call('glowing_daily')
 assert get(g+6,1)==3
 assert bytes(u.mem_read(town+36,8192))==b'\xf1\xff'*4096
print('PASS',region,'explicit grass-only placement; beach, shore, stone/paving excluded without editing terrain.')
print('PASS',region,'daily/rewind rules, native shovel requests, successful-only grants, golden-hole planting, persistent tree rewards, cancel/fill, native fallback and failed storage.')
