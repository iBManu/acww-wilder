"""EUR/USA linked ordinance flags, native flower ageing, shop deadlines and UI.

Native flower routines execute unchanged; block-map IO, clock, card and UI
entry points are simulated. This does not test rendering or hardware timing.
"""
import argparse,json,struct,sys,csv
from functools import lru_cache
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
import regions,bmg_tool
from features import CROPS_ENABLED
active_flags=(1,2,4,8,16) if CROPS_ENABLED else (1,2,4,16)
active_mask=sum(active_flags)
from remap_region import Remapper
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--region',choices=['eu','us1'],required=True)
region=p.parse_args().region
folder=root/('build' if region=='eu' else 'build/us1-port-compile')
syms={n:int(a,16) for a,n in (l.split() for l in (folder/'heap.map').read_text(encoding='utf-8').splitlines())}
mods=regions.vanilla_modules(region)
base=0x0229F9A0 if region=='eu' else json.loads((folder/'layout.json').read_text())['heap_base']
blob=(folder/('extracted/arm9/hx_autoload.bin' if region=='eu' else 'heap.bin')).read_bytes()
mapper=Remapper('us1') if region=='us1' else None
mapping=json.loads((root/'build/runtime-map-us1.json').read_text())['sources'] if region=='us1' else {}
@lru_cache(None)
def native(a,module='arm9'):
    if not mapper:return a
    result,detail=mapper.code(a,module);assert result is not None,(hex(a),detail)
    return result
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x01FF0000,0x10000);u.mem_map(0x02000000,0x400000);u.mem_map(0x027C0000,0x40000)
for mod in ('arm9','autoload2','itcm','dtcm'):
    addr,data,_=mods[mod];u.mem_write(addr,data)
u.mem_write(base,blob)
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
stop,stack,record,mapobj,cells,updater,clockbuf,talk,clerk,choices=0x023FF000,0x023F0000,0x023D0000,0x023C0000,0x023C1000,0x023D1000,0x023D2000,0x023D3000,0x023D4000,0x023D5000

def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def cell(ax,az,x,z):return cells+((az-1)*4+(ax-1))*512+(z*16+x)*2 if 1<=ax<=4 and 1<=az<=4 and 0<=x<16 and 0<=z<16 else 0
apis={native(0x0204ED00):'get',native(0x0204997C):'place',native(0x02063E30):'rng',native(0x0209D264):'clock',native(0x0209D7E4):'datetime',native(0x020480E4):'weeds',native(0x02015B30):'choices',native(0x020AA930):'picked',native(0x02067D60):'say'}
state={'rng':0,'hour':8,'minute':0,'weeds':0,'rng_calls':0,'pick':0,'said':None,'record':record,'use_accessor':False}

def api(uc,pc,size,ctx):
    a,b,c,d=[uc.reg_read(r) for r in regs];sp=uc.reg_read(UC_ARM_REG_SP);result=None
    if pc==syms['town_ordinance_record'] and not state['use_accessor']:result=state['record']
    elif state.get('resident_test') and pc in (native(0x0207B314),native(0x0207B380),native(0x0207B4CC)):
        state['resident_calls'].append((pc,a,b));result=2
    elif pc in apis:
        kind=apis[pc]
        if kind=='get':result=cell(b,c,d,get(sp))
        elif kind=='place':
            ptr=cell(b>>4,c>>4,b&15,c&15)
            if ptr:put(ptr,d,2)
            result=1
        elif kind=='rng':state['rng_calls']+=1;result=state['rng']%a
        elif kind=='clock':u.mem_write(a,bytes([state['minute'],state['hour'],0,0]));result=0
        elif kind=='datetime':u.mem_write(a,bytes([0,state['minute'],state['hour'],31,12,24,2,0]));result=0
        elif kind=='weeds':state['weeds']+=1;result=0
        elif kind=='choices':result=choices
        elif kind=='picked':result=state['pick']
        elif kind=='say':state['said']=get(b,1);result=0
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,api)
def call(name,*args):
    for r,v in zip(regs,args):u.reg_write(r,v)
    for i,v in enumerate(args[4:]):put(stack+4*i,v)
    u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(syms[name]|1,stop,count=6000000)
    assert u.reg_read(UC_ARM_REG_PC)==stop,(name,hex(u.reg_read(UC_ARM_REG_PC)))
    return u.reg_read(UC_ARM_REG_R0)

# Legacy zero/erased/unrecognized settings default off. Independent, idempotent.
for legacy in (0,0xFFFF,0x1234):
    put(record,legacy,2);assert call('town_ordinances')==0
put(record-4,0x12345678);put(record+2,0x87654321)
assert call('town_ordinance_set',1,1)==1 and call('town_ordinances')==1
assert call('town_ordinance_set',2,1)==1 and call('town_ordinances')==3
assert call('town_ordinance_set',1,0)==1 and call('town_ordinances')==2
assert call('town_ordinance_set',4,1)==1 and call('town_ordinances')==6
assert call('town_ordinance_set',32,1)==0 and call('town_ordinances')==6
assert call('town_ordinance_set',4,0)==1 and call('town_ordinances')==2
assert get(record-4)==0x12345678 and get(record+2)==0x87654321
state['record']=0;assert call('town_ordinance_set',1,1)==0 and call('town_ordinances')==0;state['record']=record

# Active closure consumes the session encounter only. No fabricated clean save
# or changes to reset history; turning it off restores the native boolean test.
for flags in range(32):
    put(record,0xA700|flags,2)
    for pending in (0,1,17,0xffffffff):
        put(record+16,pending)
        assert call('hook_ordinance_resetti',record+16)==int(bool(pending) and not(flags&4))
        assert get(record+16)==(0 if flags&4 else pending)
        assert get(record,2)==0xA700|flags
state['record']=0;put(record+16,1)
assert call('hook_ordinance_resetti',record+16)==1 and get(record+16)==1
state['record']=record
# Execute the actual patched BL instructions at both native callers. This
# verifies the region-specific patch addresses and linked hook destination.
patched=root/('build/extracted/arm9/arm9.bin' if region=='eu' else 'build/us1-port/extracted/arm9/arm9.bin')
arm9=patched.read_bytes()
for eu_site in (0x02040AC2,0x02083E80):
    site=native(eu_site)
    u.mem_write(site,arm9[site-0x02000000:site-0x02000000+4])
    for flags in range(32):
        for pending in (0,1):
            put(record,0xA700|flags,2);put(record+16,pending)
            u.reg_write(UC_ARM_REG_R0,record+16);u.reg_write(UC_ARM_REG_SP,stack)
            u.emu_start(site|1,site+4,count=100000)
            assert u.reg_read(UC_ARM_REG_PC)==site+4
            assert u.reg_read(UC_ARM_REG_R0)==int(bool(pending) and not(flags&4))
            assert get(record+16)==(0 if flags&4 else pending)
# Run native daily and skipped-day ageing on all native fresh/wilted forms.
put(mapobj+4,6);put(mapobj+8,6)
for routine in ('hook_ordinance_flowers','hook_ordinance_flowers_extra'):
    u.mem_write(cells,b'\xf1\xff'*4096)
    for i in range(27):put(cells+i*2,i,2);put(cells+64+i*2,0x6e+i,2)
    put(cells+150,0x305C,2) # furniture must not change
    put(record,0xA701,2)
    call(routine,updater,mapobj,7)
    for i in range(27):
        assert get(cells+i*2,2)==i,(routine,i,get(cells+i*2,2))
        assert get(cells+64+i*2,2)==i,(routine,i,get(cells+64+i*2,2))
    assert get(cells+150,2)==0x305C
# Disabled uses vanilla death; wilted flower disappears.
put(record,0xA700,2);put(cells,0x6e,2);call('hook_ordinance_flowers',updater,mapobj)
assert get(cells,2)==0xFFF1
# Exactly one allowed batch across each of the four RNG outcomes.
put(record,0xA701,2);state['weeds']=0
for i in range(4):state['rng']=i;call('hook_ordinance_weeds',updater,mapobj)
assert state['weeds']==1
put(record,0xA700,2);before=state['rng_calls'];call('hook_ordinance_weeds',updater,mapobj)
assert state['weeds']==2 and state['rng_calls']==before

# Whole-day boundary coverage. Native hour checks receive no fake date/time.
for enabled in (False,True):
    put(record,0xA702 if enabled else 0xA700,2)
    for hour in range(24):
        for minute in (0,59):
            state.update(hour=hour,minute=minute)
            assert call('hook_ordinance_shop_open')==int((hour>=7 or hour<1) if enabled else 8<=hour<23)
            call('hook_ordinance_shop_clock',clockbuf)
            assert get(clockbuf,1)==minute
    for hour in (0,7,12,23):
        state.update(hour=hour,minute=30);call('hook_ordinance_shop_closing',clockbuf)
        assert get(clockbuf+2,1)==(1 if enabled else 23)
        assert get(clockbuf+1,1)==0
        assert get(clockbuf+3,3)==(0x190101 if enabled and hour>=7 else 0x180C1F),(enabled,hour,bytes(u.mem_read(clockbuf,8)))

# Both clerks, descriptions, current state, toggles and back, including pending works.
put(talk+0xAC,clerk)
def choose(line,pick):
    put(talk+0x1E,line,1);state['pick']=pick;state['said']=None
    call('hook_public_hall_answer',talk,0);assert state['said'] is not None
    return state['said']
for who in (0,1):
    put(clerk+0x804,who);put(record,0xA700,2)
    assert choose(0xA1,2)==0xDA
    assert choose(0xA0,2)==52 and choose(0xA8,2)==52
    assert choose(0xA1,3)==52
    # All four live rules fit on one page. No, Back and errors go
    # straight to the counter regardless of the previous picker.
    options = [(0,0xDB,1),(1,0xDD,2),(2,0xE0,4),(3,0xE4,16)]
    for picker in (0xDA,0xE7,0xE8):
        assert choose(picker,4)==52
        for index,line,flag in options:
            if CROPS_ENABLED and index==3:
                assert choose(picker,index)==0xE6
                assert choose(0xE6,1)==line
            else:
                assert choose(picker,index)==line
            assert choose(line,1)==52 and call('town_ordinances')==0
            assert choose(line,0)==0xE7 and call('town_ordinances')==flag
            assert choose(line+1,1)==52 and call('town_ordinances')==flag
            assert choose(line+1,0)==0xE8 and call('town_ordinances')==0
    assert choose(0xDB,0)==0xE7 and choose(0xDD,0)==0xE7
    assert call('town_ordinances')==3
    assert choose(0xE7,0)==0xDC and choose(0xDC,0)==0xE8
    assert choose(0xE8,1)==0xDE and choose(0xDE,0)==0xE8
    if CROPS_ENABLED:
        assert choose(0xE6,0)==0xE2
        assert choose(0xE2,0)==0xE7 and call('town_ordinances')==8
        assert choose(0xE3,0)==0xE8 and call('town_ordinances')==0
    assert choose(0xE6,2 if CROPS_ENABLED else 1)==52
    state['record']=0
    assert choose(0xE0,0)==0xDF
    assert choose(0xDB,0)==0xDF and choose(0xDF,0)==52
    state['record']=record

# The native state-8 finish routine restores the ordinary schedule; it is
# executed unchanged, not mocked. State 9 is a packed resident, not state 11
# (a generic transition used by other daily activities).
state['resident_test']=True
resident_base=0x021DA9F8 if region=='eu' else int(mapping['src/heap/eu_attic_furniture.c']['0x021DA9F8']['target'],16)
residents=resident_base+0x8A3C;date=clockbuf+16
u.mem_write(date,bytes([0,0,12,27,11,26,0,0]))
def resident_fixture():
    u.mem_write(residents,b'\x35'*(8*0x700))
    put(residents+7*0x700+0x6C0,0,2) # native invalid/empty resident ID
    for i in range(8):
        e=residents+i*0x700+0x65C
        u.mem_write(e,b'\0'*0x24);put(e+0x13,127,1)
        put(e+0x10,9 if i in (0,7) else 11 if i==1 else 2,1)
for flags in range(32):
    resident_fixture();put(record,0xA700|flags,2);state['resident_calls']=[]
    before=bytes(u.mem_read(residents,8*0x700))
    call('hook_ordinance_resident_day',residents,date)
    assert state['resident_calls']==[(native(0x0207B314),residents,date)]
    assert get(residents+0x65C+0x10,1)==(2 if flags&16 else 9)
    assert bytes(u.mem_read(residents+0x700,7*0x700))==before[0x700:]
    assert bytes(u.mem_read(residents,0x65C))==before[:0x65C]
    assert bytes(u.mem_read(residents+0x680,0x80))==before[0x680:0x700]
    state['resident_calls']=[];call('hook_ordinance_move_plan',residents,date)
    assert bool(state['resident_calls'])==(not bool(flags&16))
    state['resident_calls']=[]
    assert call('hook_ordinance_move_ready',residents,date)==(0xffffffff if flags&16 else 2)
    assert bool(state['resident_calls'])==(not bool(flags&16))
resident_fixture();put(record,0xA70F,2)
assert call('town_ordinance_set',16,1)==1 and call('town_ordinances')==active_mask
assert get(residents+0x65C+0x10,1)==2,'enabling unpacks immediately'
assert call('town_ordinance_set',16,0)==1 and call('town_ordinances')==(15 if CROPS_ENABLED else 7)
# Verify the actual regional BL instructions, not only direct helper calls.
for eu_site,hook in ((0x0207B214,'hook_ordinance_resident_day'),(0x0207B224,'hook_ordinance_move_plan'),(0x0207B584,'hook_ordinance_move_ready')):
    site=native(eu_site);u.mem_write(site,arm9[site-0x02000000:site-0x02000000+4])
    for enabled in (0,1):
        resident_fixture();put(record,0xA700|enabled*16,2);state['resident_calls']=[]
        u.reg_write(UC_ARM_REG_R0,residents);u.reg_write(UC_ARM_REG_R1,date);u.reg_write(UC_ARM_REG_SP,stack)
        u.emu_start(site|1,site+4,count=500000)
        assert u.reg_read(UC_ARM_REG_PC)==site+4,(hex(site),hook)
        if hook=='hook_ordinance_move_ready':assert u.reg_read(UC_ARM_REG_R0)==(0xffffffff if enabled else 2)
state['resident_test']=False;put(record,0xA700,2)
print(f'PASS {region}: all 32 flag combinations; packed residents resume native schedules on enable and before daily update; new plans and outgoing selection blocked, native move-ins retained.')

# Native compiled accessor uses exactly the previously reserved history field.
# Session/offline guards are mocked by returning the existing project record.
state['use_accessor']=True;state['mock_project']=True
# Use a second hook on project_save_record; avoids native card IO for this test.
def project(uc,pc,size,ctx):
    if pc==syms['project_save_record'] and state['mock_project']:
        uc.reg_write(UC_ARM_REG_R0,syms['s_af']+0x44C);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,project)
ptr=call('town_ordinance_record');assert ptr==syms['s_af']+0x77A,hex(ptr-syms['s_af'])
put(ptr,0,2);assert call('town_ordinance_set',1,1)==1
assert get(ptr,2)==0xA701
# Real extension load/write/reload, starting from a town without any extension.
# This catches forgetting to allocate an extension when ordinances are its only use.
state['mock_project']=False
from remap_region import Remapper
rmapper=Remapper('us1') if region=='us1' else None
if region=='us1':
    afmap=mapping['src/heap/eu_attic_furniture.c']
    af=lambda a:int(afmap[f'0x{a:08X}']['target'],16)
else:af=lambda a:a
town=af(0x021DA9F8);mark=0xE9A7;activity=0x023A0000;image=0x023A1000
put(af(0x020CC0C8),0x023B8000)
u.mem_write(town,bytes(0x15FE0));u.mem_write(town+2,bytes(range(14)))
put(syms['s_af_loaded'],0)
card=bytearray(b'\xff'*0x80000);card[mark]=card[0x15FE0+mark]=0
writes=[];fail_read=False

def card_io(uc,pc,size,ctx):
    a,b,c,d=[uc.reg_read(reg) for reg in regs];result=None
    if pc==af(0x02073178):result=0
    elif pc==af(0x020528A8):uc.mem_write(a,bytes(0x48));result=0
    elif pc==af(0x02050130):
        if not fail_read:uc.mem_write(b,bytes(card[d:d+c]))
        result=int(fail_read)
    elif pc==af(0x02050218):
        data=bytes(uc.mem_read(c,d));card[b:b+d]=data;writes.append((b,data));result=0
    elif pc==syms['home_storage_snapshot']:result=1
    elif pc==af(0x020A1508):result=3
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,card_io)
assert call('town_ordinances')==0
assert all(call('town_ordinance_set',flag,1)==1 for flag in active_flags)
put(activity+0xAC,image);u.mem_write(image,bytes(u.mem_read(town,0x15FE0)))
assert call('hook_attic_write_town',activity,0)==3
assert len(writes)==1 and writes[0][0]==0x40000 and len(writes[0][1])==0x7A4
assert writes[0][1][0x77A:0x77C]==bytes((active_mask,0xa7))
saved=bytes(u.mem_read(image,0x15FE0));u.mem_write(town,saved)
card[:0x15FE0]=saved
put(syms['s_af_loaded'],0);u.mem_write(syms['s_af'],bytes(0x7A4))
assert call('town_ordinances')==active_mask
# Off is persistent as well; unrelated archive bytes stay identical.
assert all(call('town_ordinance_set',flag,0)==1 for flag in active_flags)
u.mem_write(image,saved);assert call('hook_attic_write_town',activity,0)==3
assert len(writes)==2
old,new=writes[0][1],writes[1][1]
assert old[:0x77A]==new[:0x77A] and old[0x77C:]==new[0x77C:]
u.mem_write(town,bytes(u.mem_read(image,0x15FE0)))
put(syms['s_af_loaded'],0);assert call('town_ordinances')==0
# A read error must not allow changing or overwriting the town extension.
fail_read=True;put(syms['s_af_loaded'],0)
assert call('town_ordinance_set',1,1)==0
before=len(writes);call('hook_attic_write_town',activity,0);assert len(writes)==before
print(f'PASS {region}: independent persistent flags/accessor, native daily/skipped flower ageing, 75% fewer weed batches, all 24 opening hours, midnight/year-end closing deadlines, both clerk menus and Reset Center closure (all 32 flag combinations, pending encounter and save/reload).')
