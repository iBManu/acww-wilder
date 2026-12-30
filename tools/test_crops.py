"""Run compiled crop lifecycle, shared field encoding and seed transactions."""
import argparse,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
import regions
from remap_region import Remapper
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--region',choices=['eu','us1'],required=True)
region=p.parse_args().region
folder=root/('build' if region=='eu' else 'build/us1-port-compile')
symbols={n:int(a,16) for a,n in (l.split() for l in (folder/'heap.map').read_text().splitlines())}
if region=='eu':symbols.update({n:int(a,16) for a,n in (l.split() for l in (root/'build/payload.map').read_text().splitlines())})
else:symbols.update(json.loads((folder/'layout.json').read_text())['symbols'])
base=0x0229f9a0 if region=='eu' else json.loads((folder/'layout.json').read_text())['heap_base']
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
from arm_test_core import load_core
load_core(u,root,region);u.mem_map(0x027FF000,0x1000)
u.mem_write(base,(folder/('extracted/arm9/hx_autoload.bin' if region=='eu' else 'heap.bin')).read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
stop,stack,slots=0x023ff000,0x023f0000,0x023d0000
def call(name,*args):
    for r,v in zip(regs,args):u.reg_write(r,v)
    for i,v in enumerate(args[4:]):u.mem_write(stack+i*4,(v&0xffffffff).to_bytes(4,"little"))
    u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(symbols[name]|1,stop,count=5000000)
    assert u.reg_read(UC_ARM_REG_PC)==stop,name
    return u.reg_read(UC_ARM_REG_R0)
def put(items):u.mem_write(slots,b''.join(v.to_bytes(2,'little') for v in items))
def get():return [int.from_bytes(u.mem_read(slots+i*2,2),'little') for i in range(15)]
for month in range(1,13):assert call('crop_season',month)==int(9<=month<=11)
for state in range(64):
    phase=state&7
    assert call('crop_is',0xf00+state)==int(phase!=0)
    water=call('crop_water_state',state)
    assert call('crop_water_state',water)==water,'same-day watering must be idempotent'
    for days in (0,1,2,3,30,365):
        actual=call('crop_advance_state',state,days,1)
        if not phase or phase==7:expected=state
        elif not days:expected=state
        elif phase>=4:expected=phase
        elif phase+days>=4:expected=4+min(2,(state>>3)&3)
        else:expected=(phase+days)|(((state>>3)&3)<<3)
        assert actual==expected,(state,days,actual,expected)
    if phase and phase!=7:assert call('crop_advance_state',state,0,0)==7
for watered_days,expected in ((0,4),(1,5),(2,6),(3,6)):
    state=1
    for day in range(3):
        if day<watered_days:state=call('crop_water_state',state)
        state=call('crop_advance_state',state,1,1)
    assert state==expected,(watered_days,state)
    assert call('crop_advance_state',state,365,1)==expected
    state=call('crop_harvest_state',state);assert state==2
    assert call('crop_advance_state',state,1,1)==3
    assert call('crop_advance_state',state,2,1)==4
for item in range(0x1660,0x1669):assert call('crop_item_state',item)==1
for state in range(1,64):
    item=0x1672+state-1
    assert call('crop_item_state',item)==(state if state&7 else 0)
for code in range(0x16B1,0x16B8):
    assert call('crop_icon',code)==code-0x16B1+4
    assert call('crop_item_state',code)==0,'Preview products must not plant pumpkin plants'
assert call('crop_icon',0x16B8)==0
# Orders merge with existing stacks and commit only when the full order fits.
empty=0xfff1
for quantity in range(1,10):
    put([empty]*15);assert call('crop_seed_order',slots,0,quantity)==1
    assert get()==[0x1660+quantity-1]+[empty]*14
put([0x1667]+[0x3000]*14);before=get()
assert call('crop_seed_order',slots,0,2)==0 and get()==before
assert call('crop_seed_order',slots,0,1)==1 and get()[0]==0x1668
put([0x1667,empty]+[0x3000]*13);assert call('crop_seed_order',slots,0,9)==1
assert get()[:2]==[0x1668,0x1667]
put([empty]*15);before=get()
assert call('crop_seed_order',slots,0x3fffffff,9)==0 and get()==before
print(f'PASS {region}: all 64 encoded states, autumn season, three-day growth, two-day regrowth, 1/2/3 yield, daily watering cap, indefinite ripeness, dead plants, relocatable states and atomic free seed orders.')

# Field requests: simulated native IO, actual linked crop bridge code.
entries=json.loads((root/'build/runtime-map-us1.json').read_text())['sources'] if region=='us1' else {}
table={a:int(rec['target'],16) for source in ('src/heap/eu_fruit_menu.c','src/heap/bells_pickup.c','src/acww.h','src/ftr_shared.h','src/heap/eu_public_projects.h','src/heap/eu_crops.c','src/heap/eu_glowing_spot.c') for a,rec in entries.get(source,{}).items()}
def native(a):return table[f'0x{a:08X}'] if region=='us1' else a
def putn(a,v,n=4):u.mem_write(a,(v&((1<<(8*n))-1)).to_bytes(n,'little'))
def getn(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
town=native(0x021E6D28);record=0x023b0000;actor=0x023b8000;position=0x023d1000;last=0x023d1020
cell=town+36+5*512+8*16*2+8*2 # tile 40,40
putn(position,40);putn(position+4,40)
st={'flags':0,'grass':1,'shore':0,'dig':0,'ok':1,'month':11,'day':27,'hour':12,'rain':0,'previous':0,'tick_stub':True,'requests':[]}
def api(uc,pc,sz,ctx):
    a,b,c,d=[uc.reg_read(r) for r in regs];sp=uc.reg_read(UC_ARM_REG_SP);answer=None
    if pc==symbols['crops_mesh_ready']:answer=1
    elif pc==symbols['project_save_record']:answer=0x023c0000
    elif pc==symbols['town_ordinances']:answer=st['flags']
    elif pc==symbols['crops_tick'] and st['tick_stub']:answer=0
    elif pc==symbols['crop_day_record']:answer=last
    elif pc==native(0x020B94BC):answer=st['rain']
    elif pc==native(0x020C0594):answer=st['previous']
    elif pc==symbols['glowing_commit']:answer=st['ok']
    elif pc==native(0x02045698):answer=0
    elif pc==native(0x020B55BC):answer=st.get('scene',0)
    elif pc==native(0x02097858):answer=record
    elif pc==native(0x02095550):answer=actor
    elif pc==native(0x0204E518):answer=st['grass']
    elif pc==native(0x0204E4F0):answer=st['shore']
    elif pc==native(0x0204E4C8):answer=st['dig']
    elif pc==native(0x0209D7E4):uc.mem_write(a,bytes([0,0,st['hour'],st['day'],st['month'],26,0,0]));answer=0
    elif pc==native(0x02056850):answer=1
    elif pc==native(0x0200A900):st['flow_item']=getn(a+0x81c,2);answer=0
    elif pc==native(0x02099470):st['pocket_item']=getn(a,2);answer=1
    elif pc==native(0x02299624):answer=0
    elif pc==native(0x0229B77C):answer=getn(record+0x1b22+b*2,2)
    elif pc==native(0x0229B728):answer=0
    elif pc==symbols['home_storage_open']:answer=0
    elif pc==native(0x02295FD4):answer=0
    elif pc==native(0x02204DA0):st.setdefault('rows',[]).append((b,c));answer=1
    elif pc==native(0x020426B0):
        st['requests'].append([a,b,c,d]+[getn(sp+i*4) for i in range(6)]);answer=77
    elif pc==native(0x020432D0):answer=55
    if answer is not None:uc.reg_write(UC_ARM_REG_R0,answer);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,api)
u.mem_write(record+0x1b22,b'\xf1\xff'*15);putn(record+0x1b44,0)
for stage in (1,2,3):
    putn(cell,0xf00+stage,2);assert call('crops_request_pickup',0,position)==0xffffffff
for stage in (4,5,6,7):
    putn(cell,0xf00+stage,2);assert call('crops_request_pickup',0,position)==77
    req=st['requests'][-1];assert req[2]==(5 if stage==7 else 3)
    assert req[4]==(0xfff1 if stage==7 else 0xf02)
putn(cell,0xfff1,2);assert call('crops_request_pickup',0,position)==55
u.mem_write(record+0x1b22,b'\x00\x30'*15);putn(cell,0xf06,2)
assert call('crops_request_pickup',0,position)==0xffffffff
putn(record+0x1b22,0x166e,2);assert call('crops_request_pickup',0,position)==77 # six plus three
putn(record+0x1b22,0x166f,2);assert call('crops_request_pickup',0,position)==0xffffffff
putn(native(0x021C7BA4),0x023c0000)
# Bare soil is valid too: the native grass-mask must not gate crops.
st['grass']=0
assert call('crops_commit',0,position,0xf01,0xfff1,18,0,0,0,0,0xffffffff)==1
st['grass']=1
for key in ('shore','dig'):
    st[key]=1
    assert call('crops_commit',0,position,0xf01,0xfff1,18,0,0,0,0,0xffffffff)==0
    st[key]=0
st['month']=8;assert call('crops_commit',0,position,0xf01,0xfff1,18,0,0,0,0,0xffffffff)==0
st['flags']=8;assert call('crops_commit',0,position,0xf01,0xfff1,18,0,0,0,0,0xffffffff)==1
for stage in (4,5,6):
    putn(actor+0x81c,0x1234,2);st['ok']=0
    assert call('crops_commit',0,position,0xf02,0xf00+stage,3,0,0,0,0,0xffffffff)==0
    assert getn(actor+0x81c,2)==0x1234
    st['ok']=1;assert call('crops_commit',0,position,0xf02,0xf00+stage,3,0,0,0,0,0xffffffff)==1
    assert getn(actor+0x81c,2)==getn(actor+0x81e,2)==0x1669+stage-4
print(f'PASS {region}: immature/ripe/dead pickup, full pockets and stack capacity, rejected grants, grass and bare soil, rejected beach/paved terrain, seasonal planting and successful native actor rewards.')


# Daily coordinator: actual grid update with simulated clock/weather.
st.update(tick_stub=False,flags=0,month=11,day=27,hour=12,rain=0,previous=0)
u.mem_write(town+36,b'\xf1\xff'*4096);putn(last,0);putn(cell,0xf01,2)
call('crops_tick');assert getn(cell,2)==0xf01
st['rain']=1;call('crops_tick');assert getn(cell,2)==0xf29
call('crops_tick');assert getn(cell,2)==0xf29
st.update(day=28,rain=2,previous=1);call('crops_tick');assert getn(cell,2)==0xf32
st.update(day=29,rain=0,previous=1);call('crops_tick');assert getn(cell,2)==0xf13
st.update(day=30,previous=0);call('crops_tick');assert getn(cell,2)==0xf06
st.update(month=12,day=1,hour=5);call('crops_tick');assert getn(cell,2)==0xf06
st.update(hour=6);call('crops_tick');assert getn(cell,2)==0xf07
st.update(flags=8);putn(cell,0xf01,2);call('crops_tick');assert getn(cell,2)==0xf01
st.update(day=2);call('crops_tick');assert getn(cell,2)==0xf02
st.update(day=1,rain=1);call('crops_tick');assert getn(cell,2)==0xf02 # rewind cannot water/grow again
print(f'PASS {region}: rain and snow, previous-day rain, one watering per day, 06:00 season boundary, winter death, year-round ordinance and clock rewind.')

for phase in (4,5,6):
    putn(actor+0x81c,0xf00+phase,2);putn(position+20,1,1)
    call('hook_pick_up_flow',actor,position+20,0)
    assert st['flow_item']==0x1669+phase-4
for phase in (1,2,3,4,5,6):
    putn(position+24,0xf00+phase,2)
    assert call('hook_dig_pocket_put',position+24)==1
    assert st['pocket_item']==0x1672+phase-1
print(f'PASS {region}: native pickup snapshots converted before animation flow; shovel put-away converts live plants into portable items.')

for scene in (0,6):
    st['scene']=scene
    for item in (0x1660,0x1668,0x1672,0x1675,0x1669,0x166b):
        st['rows']=[];putn(record+0x1b22,item,2)
        call('hook_fruit_menu_rows',record,0)
        assert ((6,0x17) in st['rows'])==(scene==0 and (item<0x1669 or item>=0x1672)),(scene,hex(item),st['rows'])
print(f'PASS {region}: Plant menu for single/stacked seeds and relocated plants outdoors, excluded for harvested products and indoors.')
