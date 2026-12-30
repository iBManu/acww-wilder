"""Run the linked ADMP calendar with native festival rules in Unicorn.

Requires `pip install unicorn`; run after tools/build_rom.py --release.
Only the UI/heap/file APIs are mocked, not the game's date or festival code.
"""
from features import CROPS_ENABLED
import sys,struct,datetime,calendar
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
s={name:int(a,16) for a,name in (line.split() for line in (root/'build/heap.map').read_text().splitlines())}
s.update({n:int(a,16) for a,n in (l.split() for l in (root/'build/payload.map').read_text().splitlines())})
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
from arm_test_core import load_core
load_core(u,root,'eu')
u.mem_write(0x02000000,(root/'build/extracted/arm9/arm9.bin').read_bytes())
u.mem_write(0x020e8180,(root/'build/extracted/arm9/unk_autoload_2.bin').read_bytes())
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
ret=0x023f1000
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
def call(name,*args):
 for reg,a in zip(regs,args):u.reg_write(reg,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 u.emu_start(s[name]|1,ret,count=1000000)
 assert u.reg_read(UC_ARM_REG_PC)==ret,hex(u.reg_read(UC_ARM_REG_PC))
 return u.reg_read(UC_ARM_REG_R0)
for year in range(100):
 for month in range(1,13):
  assert call('calendar_month_days',year,month)==calendar.monthrange(2000+year,month)[1]
  for day in (1,calendar.monthrange(2000+year,month)[1]):
   assert call('calendar_weekday',year,month,day)==(datetime.date(2000+year,month,day).weekday()+1)%7
print('PASS: all months, leap years and weekdays in 2000..2099.',flush=True)
c,owner=0x0229A0E0,0x02340000
CAL_DATE=0x3550
resource=(root/'build/extracted/files/menu/bbs/calendar.bin').read_bytes()
language='ENG'
uploads=[]
freed=[]
fail_alloc=False
valid_npcs=set()
def native(uc,addr,size,ctx):
 a,b,d,e=[uc.reg_read(r) for r in regs]
 result=None
 if addr==0x020030b4:
  result=int(a in valid_npcs)
 elif addr==0x020e96a4: result=0 if fail_alloc else 0x30000
 elif addr==0x020e9288: result=c
 elif addr==0x020e927c: freed.append(b);result=0
 elif addr==0x0209d7e4:
  u.mem_write(a,bytes([0,0,12,19,11,26,0,0]));result=0
 elif addr==0x020661a0:
  u.mem_write(0x02360000,f'/script/{language}/message\0'.encode());result=0x02360000
 elif addr==0x02064458:
  assert bytes(u.mem_read(a,20))==f'menu/bbs/cal{language}.bin\0'.encode()
  assert d==len(resource)
  u.mem_write(b,resource);result=d
 elif addr==0x02002438:
  last=int.from_bytes(u.mem_read(uc.reg_read(UC_ARM_REG_SP),4),'little')
  assert b==2 and (d,e,last) in [(320,320,373),(17,17,256)]
  result=1
 elif addr==0x02002580: result=1
 elif addr==0x02299658:
  uploads.append(bytes(u.mem_read(a+0xa0,2048)));result=0
 elif addr in (0x022996A0,0x02004100,0x02298C00,0x022993F4,0x02299410,0x022040b4,0x02204074): result=0
 elif addr==0x02298C24: result=170
 elif addr==0x0220490c: result=int(bool(a&0x20))
 elif addr==0x022048fc: result=int(bool(a&0x10))
 elif addr==0x02299AB4: result=17
 elif addr in (0x02299C60,0x02299D94): result=1
 if result is not None:
  uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native,begin=0x02000000,end=0x0229f99f)

def date(year,month,day=1):
 u.mem_write(c+CAL_DATE,bytes([year,month,day,26,11,19,1,0]))
 call('calendar_collect',c)
 return struct.unpack('<32I',u.mem_read(c+0x808,128))

def marked(days,bit):return [i for i in range(1,32) if days[i]&(1<<bit)]

# Birthday information is independent of a resident's temporary sickness.
# Invalid / absent NPCs must never contribute a birthday or name index.
for i in range(8):
 ptr=0x021e3434+i*0x700+0x6c0
 u.mem_write(ptr+11,bytes([i]))
 valid_npcs.add(ptr)
town_before=bytes(u.mem_read(0x021daa04,0x16000))
for month in range(1,13):
 days=date(26,month)
 for i in range(8):
  bmonth,bday=u.mem_read(0x020cc9b8+i*0x4e+0x26,2)
  assert marked(days,i)==([bday] if bmonth==month else [])
valid_npcs.clear()
assert not any(d&255 for d in date(26,9))

# Native WW recurring festivals: weekly spans must end before Monday noon.
assert marked(date(26,2),16)==list(range(9,16)), 'Bright Nights'
assert marked(date(26,4),13)==list(range(6,13)), 'Flower Fest'
assert marked(date(26,10),15)==list(range(5,12)), 'Acorn Festival'
assert marked(date(26,12),8)==[20], 'Fishing Tourney'
assert marked(date(26,12),10)==[5], 'Flea Market'
assert marked(date(26,12),17)==[31], 'Countdown'
assert marked(date(26,1),18)==[1], 'New Year'
assert marked(date(26,10),19)==[31], 'Halloween'
assert marked(date(26,12),20)==[25], 'Christmas'
assert marked(date(26,11),21)==[7,14,21,28], 'Saturday concerts'
for year in (0,4,26,27,99):
 for month in range(1,13):
  days=date(year,month)
  expected=[day for day in range(1,calendar.monthrange(2000+year,month)[1]+1) if datetime.date(2000+year,month,day).weekday()==5]
  assert marked(days,22)==([day for day in range(1,calendar.monthrange(2000+year,month)[1]+1) if datetime.date(2000+year,month,day).weekday()==2] if CROPS_ENABLED else []), ('Verdina visits',year,month)
  assert marked(days,21)==expected, 'Saturday concerts must remain unchanged'
assert town_before==bytes(u.mem_read(0x021daa04,0x16000)), 'Calendar changed town/player data'
print('PASS: native festival spans, current residents, missing residents; no save data changed.',flush=True)

def put(a,v,size=4):u.mem_write(a,int(v).to_bytes(size,'little'))
def get(a,size=4):return int.from_bytes(u.mem_read(a,size),'little')
def key(k):
 put(0x021f7e82,k,2)
 result=call('hook_calendar_input',owner)
 put(0x021f7e82,0,2)
 return result
put(s['s_calendar'],0)
put(0x021f7ecc,0x02350000)
original=bytes((i%256 for i in range(2048)))
u.mem_write(owner+0xa0,original)
fail_alloc=True
assert key(0)==17 and get(s['s_calendar'])==c
fail_alloc=False
assert key(0)==17 and get(s['s_calendar'])==c
post_screen=bytes(u.mem_read(owner+0xa0,2048))
queued=len(uploads)
for _ in range(8):assert key(0)==17
assert len(uploads)==queued, 'Unchanged footer restarts the native DMA task'
assert key(0x400)==1
for _ in range(4): key(0)
assert get(c+CAL_DATE+6,1)==1 and get(c+CAL_DATE+1,1)==11
assert key(0x100)==1 and get(c+CAL_DATE+1,1)==12
assert key(0x200)==1 and get(c+CAL_DATE+1,1)==11
# Touch December arrow, choose Christmas and inspect its displayed label.
put(0x021f7e18,1,1);put(0x021f7e1c,1,1)
put(0x021f2c98,240,1);put(0x021f2c94,96,1)
key(0)
put(0x021f7e18,0,1)
assert get(c+CAL_DATE+1,1)==12
put(c+CAL_DATE+2,25,1)
key(0x10)
assert b'Christmas' in resource
assert key(2)==1
assert bytes(u.mem_read(owner+0xa0,20*32*2))==original[:20*32*2]
assert bytes(u.mem_read(owner+0xa0,2048))==post_screen
assert key(0x400)==1
for _ in range(4):key(0)
assert call('hook_calendar_draw',owner)==1
for index,(x,cursor,hand) in enumerate([(32,0,47),(80,1,95),(128,2,143),(176,21,191),(224,3,239)]):
 put(0x021f2c98,x,1);put(0x021f2c94,172,1)
 assert call('hook_calendar_touch',owner)==1
 assert get(owner+0x9b,1)==cursor
 assert call('hook_calendar_cursor_x',owner)==hand
 assert call('hook_calendar_cursor_y',owner)==170
 # Right/left must move over all five buttons, keeping the Calendar index distinct from post tabs.
 put(owner+0x9b,cursor,1)
 assert call('hook_calendar_move',owner,0x10)==1
 assert get(owner+0x9b,1)==[1,2,21,3,0][index]
 assert call('hook_calendar_move',owner,0x20)==1
 assert get(owner+0x9b,1)==cursor
assert call('hook_calendar_close',owner)==1
assert not get(s['s_calendar']) and not freed
print('PASS: overlay-owned memory independent of free heap, keys/touch, restoring posts, reopen, draw, cleanup.',flush=True)
for language in ('ENG','FRN','GER','ITA','SPN'):
 resource=(root/f'build/extracted/files/menu/bbs/cal{language}.bin').read_bytes()
 key(0);assert get(s['s_calendar'])==c
 key(0x400)
 for _ in range(4):key(0)
 date(26,12,5);call('calendar_render',c)
 assert get(c+0x808+5*4)&(1<<10) and get(c+0x808+5*4)&(1<<21)
 assert bytes(u.mem_read(owner+0xa0+3*64+16*2,4))==post_screen[3*64+16*2:3*64+18*2], 'Paper pin was erased'
 put(0x021f7e18,1,1);put(0x021f7e1c,1,1)
 put(0x021f2c98,175,1);put(0x021f2c94,125,1)
 key(0);assert get(c+CAL_DATE+7,1)==1
 put(0x021f7e18,0,1);key(1);assert get(c+CAL_DATE+7,1)==0
 key(0);key(1);assert get(c+CAL_DATE+7,1)==1
 call('hook_calendar_close',owner)
print('PASS: all five language resources, preserved paper pin and touch/A cycling of simultaneous events.',flush=True)
