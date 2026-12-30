"""Run the linked ADMP ambassador code, native mail and archive migration."""
import sys,struct,csv,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
from ambassador_files import catalog
import bmg_tool
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
for addr,path in [(0x02000000,'arm9.bin'),(0x020e8180,'unk_autoload_2.bin'),(0x0229f9a0,'hx_autoload.bin')]:
 u.mem_write(addr,(root/'build/extracted/arm9'/path).read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3];ret=0x023f1000

def call(name,*args):
 for reg,a in zip(regs,args):u.reg_write(reg,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 for i,a in enumerate(args[4:]):put(0x023f0000+i*4,a)
 u.emu_start((s[name] if isinstance(name,str) else name)|1,ret,count=100000000)
 assert u.reg_read(UC_ARM_REG_PC)==ret,hex(u.reg_read(UC_ARM_REG_PC))
 return u.reg_read(regs[0])
def put(a,v,n=4):u.mem_write(a,int(v).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def fnv(data,seed=2166136261):
 for b in data:seed=((seed^b)*16777619)&0xffffffff
 return seed
record=0x02320000;state=0x02330000;town=0x021da9f8;mark=0xE558+0x44F;stride=0x450
picked=0;said=[];copies=[];card=bytearray(0x40000);read_fail=False;online=False;slot=0;file_fail=False
resources={p.name:p.read_bytes() for p in (root/'build/extracted/files/menu/bbs').glob('amb*.bin')}
# Only storage/environment APIs are mocked. Party copying, Letter_State and
# Mail_PutInMailbox run the unmodified native code, including its real stride.
def native(uc,addr,size,ctx):
 a,b,c,d=[uc.reg_read(r) for r in regs];result=None
 if addr==0x020E96A4:result=0
 elif addr==0x020E927C:result=0
 elif addr==0x02064458:
  path=bytes(uc.mem_read(a,64)).split(b'\0')[0].decode();data=resources[path.rsplit('/',1)[-1]]
  if file_fail:result=0
  else:assert c==len(data);uc.mem_write(b,data);result=c
 elif addr==0x02050130:
  if read_fail:result=1
  else:uc.mem_write(b,bytes(card[d:d+c]));result=0
 elif addr==0x020A1508:copies.append((a,b));result=3
 elif addr==0x02050218:card[b:b+d]=bytes(uc.mem_read(c,d));result=0
 elif addr==0x02073178:result=int(online)
 elif addr==0x02097858:result=record
 elif addr==0x02015b30:result=a
 elif addr==0x020aa930:result=picked
 elif addr==0x02067d60:said.append(get(b,1));result=0
 elif addr==0x0225cd24:said.append('native');result=0
 elif addr==0x02098bc4:result=slot
 elif addr==0x0209d7e4:uc.mem_write(a,bytes([0,0,12,20,11,26,0,0]));result=0
 elif addr==0x020528a8:uc.mem_write(a,b'\0'*0x48);result=0
 if result is not None:uc.reg_write(regs[0],result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native,begin=0x02000000,end=0x0229f99f)

assert call('ambassador_bind',state,0,12,1)==0
assert call('ambassador_bind',state,4,12,2)==0
for i in range(4):
 p=call('ambassador_bind',state,i,100+i,2);assert p==state+i*16
 assert call('ambassador_enroll',p,100)==0
 put(p+14,1,1);assert call('ambassador_enroll',p,100)==1
 assert get(p+4)==100 and get(p+14,1)==3
 assert call('ambassador_enroll',p,150)==1 and get(p+4)==100
 assert call('ambassador_candidate',p,102,123)==0
 for day in range(103,200):
  call('ambassador_candidate',p,day,123)
  assert call('ambassador_candidate',p,day,123)==0
 assert call('ambassador_candidate',p,150,123)==0
before=bytes(u.mem_read(state+16,48))
assert call('ambassador_bind',state,0,999,2)==state
assert get(state+14,1)==0 and bytes(u.mem_read(state+16,48))==before
print('PASS four independent residents, replacement identity, eligibility, idempotent enrollment and daily rolls.')

blob=catalog(root/'translations/ambassador_towns.csv');assert blob==resources['ambtown.bin']
seen=set()
for i in range(50):
 entry=blob[8+i*20:28+i*20];ident,version,seed=struct.unpack('<HHI',entry[:8]);seen.add(ident)
 assert call('ambassador_catalog',state,ident)==1 and bytes(u.mem_read(state,20))==entry
 def mix(seed,stream):
  x=seed^((stream*0x9e3779b9)&0xffffffff);x^=x>>16;x=x*0x7feb352d&0xffffffff;x^=x>>15;x=x*0x846ca68b&0xffffffff
  return x^(x>>16)
 for stream in [1,2,3,0xffffffff]:assert call('ambassador_seed',seed,stream)==mix(seed,stream)
assert len(seen)==50 and not call('ambassador_catalog',state,0)
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'towns.csv';rows=list(csv.DictReader((root/'translations/ambassador_towns.csv').open(),delimiter=';'))
 rows.reverse()
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter=';');w.writeheader();w.writerows(rows)
 assert catalog(path)==blob
 rows[0]['id']=rows[1]['id']
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter=';');w.writeheader();w.writerows(rows)
 try:catalog(path);raise AssertionError('duplicate accepted')
 except ValueError:pass
print('PASS catalog validation, order-independent IDs, 50 lookups and independent deterministic seed streams.')

# Actual EU mailbox slots: native Letter is 0xF4 and each MailboxRecord 0x98C.
u.mem_write(record+0x2276,bytes(range(1,21))+b'\0\0')
for i in range(4):
 box=0x021eca04+i*0x98c;u.mem_write(box,b'\0'*0x98c)
 assert call('ambassador_letter',i,record,0)==1
 letter=bytes(u.mem_read(box,0xf4))
 assert letter[4:24]==bytes(range(1,21)) and letter[0x1a]==2 and letter[0x32]==4
 assert letter[0xee]==2 and letter[0xf0:0xf2]==b'\xf1\xff'
 assert letter[0x34:0x4c]==resources['ambmail.bin'][:24]
 assert letter[0xcc:0xec]==resources['ambmail.bin'][152:184]
 for j in range(10):put(box+j*0xf4+0xee,2,1)
 before=bytes(u.mem_read(box,0x98c))
 assert call('ambassador_letter',i,record,0)==0 and bytes(u.mem_read(box,0x98c))==before
print('PASS native mail insertion for all four mailboxes, addressee/sender/text/item format and full-box preservation.')

# Old archive formats are authenticated at their OLD lengths, then extended.
put(0x020cc0c8,0x02350000);u.mem_write(town+2,b'TownIdentity12')
identity=fnv(bytes(u.mem_read(town+2,14)))
for version,length in [(1,0x44c),(2,0x464),(3,0x664),(4,0x670),(5,0x6b0),(6,0x77c)]:
 data=bytearray((i*7+3)&255 for i in range(length));struct.pack_into('<I',data,0,0x30465441+(version<<24))
 card[0x2c000:0x2c800]=bytes(data).ljust(0x800,b'\xa7')
 put(town+mark,0xe0,1);h=fnv(data,identity)
 for j in range(4):put(town+mark+stride*(j+1),(h>>(8*j))&255,1)
 put(s['s_af_loaded'],0)
 p=call('ambassador_save_record');assert p==s['s_af']+0x670
 assert bytes(u.mem_read(s['s_af'],length))==data
 assert bytes(u.mem_read(p,64))==(data[0x670:0x6b0] if version>=5 else b'\0'*64)
 assert bytes(u.mem_read(s['s_af']+0x6b0,204))==(data[0x6b0:] if version==6 else bytes(204))
 if version==4:assert bytes(u.mem_read(s['s_af']+0x664,12))==data[0x664:]
put(s['s_af_loaded'],0);read_fail=True;assert not call('ambassador_save_record');read_fail=False
put(s['s_af_loaded'],0);card[0x2c010]^=1;assert not call('ambassador_save_record')
online=True;assert not call('ambassador_save_record');online=False
print('PASS ATF1..ATF6 migrations, history/funding preservation, checksum/read failures and online exclusion.')

# Native live flow: built house bits, one letter only, full mailbox retry,
# defer, enroll once and no actual destination letters yet.
u.mem_write(town+mark,b'\0');put(s['s_af_loaded'],0);slot=0
house=town+0xE558+0x15A0
put(house,1|(2<<3),2);assert call('ambassador_hall_entry')==0xb0
put(house,2,2);box=0x021eca04
for j in range(10):put(box+j*0xf4+0xee,2,1)
call('ambassador_native_tick');p=s['s_af']+0x670;assert get(p+14,1)==0
put(box+0xee,0,1);call('ambassador_native_tick');assert get(p+14,1)==1
before=bytes(u.mem_read(box,0x98c));call('ambassador_native_tick');assert bytes(u.mem_read(box,0x98c))==before
assert call('ambassador_hall_entry')==0xb1 and get(p+14,1)==1
assert call('ambassador_hall_join')==0xb2 and call('ambassador_hall_entry')==0xb4
for _ in range(10):call('ambassador_native_tick')
assert bytes(u.mem_read(box,0x98c))==before
file_fail=True;assert call('ambassador_letter',0,record,0)==0
print('PASS live unlock ignores pending upgrade, full mailbox retries, welcome delivered once and enrollment persists in the archive.')
for lang in ['ENG','FRN','GER','ITA','SPN']:
 for name in ['ypelican_','opelican_']:
  b=bmg_tool.Bmg(root/f'build/extracted/files/script/{lang}/message/sp/npc/{name}.bmg')
  assert '{2:7:1935b0c034}' in b.text(0xa1) and 'Town visits' in b.text(0xa1)
  assert '{2:4:b2b3}' in b.text(0xb1)
print('PASS both clerks and all five language files have the new native menu and dialogues.')

# New ambassador-only data must trigger the existing transactional save path.
file_fail=False
activity,image=0x02360000,0x02370000
put(activity+0xac,image);u.mem_write(image,b"\0"*0x15fe0)
card[mark]=0xe0;card[0x15fe0+mark]=0xe1
protected=bytes(card[0x2c000:0x2d000])
assert call('hook_attic_write_town',activity,0)==3
assert bytes(card[0x2c000:0x2d000])==protected
assert get(image+mark,1)==0xe2
payload=bytes(card[0x2d000:0x2d77c]);assert payload[:4]==b'ATF6'
h=sum(get(image+mark+stride*(j+1),1)<<(8*j) for j in range(4))
assert fnv(payload,fnv(bytes(u.mem_read(town+2,10))))==h
# Simulate the game's committed town marker and reload the custom archive.
u.mem_write(town+mark,bytes([0xe2]))
for j in range(4):put(town+mark+stride*(j+1),(h>>(8*j))&255,1)
put(s['s_af_loaded'],0);p=call('ambassador_save_record')
assert get(p+14,1)==3 and call('ambassador_hall_entry')==0xb4
read_fail=True;before=len(copies)
# Force a changed payload so it must inspect the two protected town copies.
put(p+8,get(p+8)+1)
assert call('hook_attic_write_town',activity,0)==1 and len(copies)==before
read_fail=False
print('PASS ambassador-only save writes an unused third slot, protects both old copies, reloads enrollment and aborts on card failure.')

# Execute the actual linked clerk callback, including defer/back routing.
read_fail=False;file_fail=False
clerk,talk=0x02380000,0x02382000
put(talk+0xac,clerk);put(clerk+0x804,0);put(talk+0x3c,0x02384000)
put(talk+0x1e,0xa1,1);picked=2
call('hook_public_hall_answer',talk,0);assert said[-1]==0xb4
put(p+14,1,1);call('hook_public_hall_answer',talk,0);assert said[-1]==0xb1
put(talk+0x1e,0xb1,1);picked=1
call('hook_public_hall_answer',talk,0);assert said[-1]==0xb3 and get(p+14,1)==1
picked=0;call('hook_public_hall_answer',talk,0);assert said[-1]==0xb2 and get(p+14,1)==3
put(talk+0x1e,0xa1,1);picked=4
call('hook_public_hall_answer',talk,0);assert said[-1]=='native'
print('PASS linked clerk callback routes program, decline, join and native back handling.')

# The temporary snapshot codec is bounded and lossless, including incompressible
# town data. It never writes to the save chip.
import random
rand=random.Random(20261120)
source,packed,decoded=0x02300000,0x02340000,0x02380000
for words in [0,1,2,3,127,128,129,1000,0x15fe0//2]:
 for mode in range(3):
  values=[rand.randrange(65536) for _ in range(words)] if mode==0 else [0xfff1]*words if mode==1 else [(i//32)&0xffff for i in range(words)]
  raw=struct.pack('<'+'H'*words,*values)
  if raw:u.mem_write(source,raw)
  count=call('ambassador_pack',0,source,words)
  assert call('ambassador_pack',packed,source,words)==count
  put(decoded+words*2,0xdeadbeef)
  assert call('ambassador_unpack',decoded,words,packed,count)==1
  assert bytes(u.mem_read(decoded,words*2))==raw and get(decoded+words*2)==0xdeadbeef
  if count:assert call('ambassador_unpack',decoded,words,packed,count-2)==0
u.mem_write(packed,b'\xff\xff\x12\x34')
assert call('ambassador_unpack',decoded,4,packed,4)==0
print('PASS compressed snapshots: empty, run, literal and random data through full town size; corrupt/truncated packets cannot overrun output.')



# Restore around the live player's record, including runs crossing both bounds.
raw=bytes((i*31)&255 for i in range(0x15fe0))
u.mem_write(0x02300000,raw)
size=call('ambassador_pack',0x02340000,0x02300000,len(raw)//2)
keep=12;kept=0x228c
u.mem_write(0x02300000,b'Z'*len(raw))
assert call('ambassador_unpack_keep',0x02300000,len(raw)//2,0x02340000,size,keep//2,kept//2)==1
assert bytes(u.mem_read(0x02300000,len(raw)))==raw[:keep]+b'Z'*kept+raw[keep+kept:]
print('PASS town restore preserves the live player record without a second record allocation.')

# Backreferences must read original history even inside the preserved record.
raw=(bytes(range(32))*3000)[:0x15fe0]
u.mem_write(0x02300000,raw)
size=call('ambassador_pack',0x02340000,0x02300000,len(raw)//2)
assert size<100
u.mem_write(0x02300000,b'Y'*len(raw))
assert call('ambassador_unpack_keep',0x02300000,len(raw)//2,0x02340000,size,6,0x1146)==1
assert bytes(u.mem_read(0x02300000,len(raw)))==raw[:12]+b'Y'*0x228c+raw[12+0x228c:]
u.mem_write(0x02340000,struct.pack('<HH',0x4003,0))
assert call('ambassador_unpack',0x02300000,4,0x02340000,4)==0
print('PASS short-history compression, overlapping copies and preserved-range backreferences.')

# An invitation is real EU mail; full mailboxes retry without duplicates.
p=call('ambassador_current');put(p+12,50,2);put(p+14,3,1)
record=0x02320000;box=0x021eca04
for i in range(10):put(box+i*0xf4+0xee,2,1)
old=bytes(u.mem_read(box,0x98c));call('ambassador_native_tick')
assert get(p+14,1)==3 and bytes(u.mem_read(box,0x98c))==old
put(box+0xf4+0xee,0,1);call('ambassador_native_tick')
letter=bytes(u.mem_read(box+0xf4,0xf4))
assert get(p+14,1)==7 and letter[0x1c:0x20]==struct.pack('<HH',50,0x4d41)
old=bytes(u.mem_read(box,0x98c));call('ambassador_reissue');assert bytes(u.mem_read(box,0x98c))==old
# Carrying the ticket (read/marked included) queues its exact destination.
u.mem_write(record+0x1148,letter);put(record+0x1148+0xee,0x83,1)
assert call('ambassador_gate_depart')==1 and get(s['s_amb_target'])==50
call('ambassador_gate_used')
assert get(p+12,2)==0 and get(p+14,1)==3 and get(record+0x1148+0xee,1)==0
put(s['s_amb_trip'],0)
print('PASS physical invitation, full-box retry, duplicate prevention, marked/read ticket and consume on arrival.')

# Neither native town writes nor public-work persistence may touch the home
# archive while the temporary town is active.
put(s['s_amb_home'],0x02330000);before=len(copies)
assert call('hook_public_save_request')==0
assert call('hook_attic_write_town',activity,0)==1 and len(copies)==before
assert call('project_save_record')==0
put(s['s_amb_home'],0)
print('PASS save UI, native writer and public-work archive are blocked while away.')

record=0x021daa04;put(0x021f7ecc,0x02360000)
before=bytes(u.mem_read(town,0x15fe0))
assert call('ambassador_make_destination',1)==0
assert get(s['g_ambassador_travel_debug']+24)==3
assert bytes(u.mem_read(town,0x15fe0))==before and get(s['s_amb_home'])==0
online=True;assert call('ambassador_travel_queue',1)==0;online=False
print('PASS insufficient-memory preflight and linked-session guard leave the home town untouched.')

# The debug picker wraps through all 25 pages and reaches both catalog ends.
put(talk+0xac,clerk);put(clerk+0x804,0);put(talk+0x3c,0x02384000)
record=0x02320000
for line,pick,expected in [(0xc0,2,0xc1),(0xc0,3,0xd8),(0xd8,2,0xc0),(0xd8,3,0xd7)]:
 put(talk+0x1e,line,1);picked=pick;call('hook_public_hall_answer',talk,0);assert said[-1]==expected
for line,pick,dest in [(0xc0,0,1),(0xd8,1,50)]:
 put(talk+0x1e,line,1);picked=pick;call('hook_public_hall_answer',talk,0)
 assert said[-1]==0xb6 and get(s['s_amb_target'])==dest
put(s['s_amb_home'],0x02330000);put(s['s_amb_trip'],3)
assert call('ambassador_travel_queue',0)==1 and get(s['s_amb_trip'])==4
put(s['s_amb_home'],0);put(s['s_amb_trip'],0)
print('PASS debug destination pages, wrap, both catalog ends and return request while visiting.')
history=call('ambassador_save_record');assert history
u.mem_write(history+64,bytes(204))
put(s['s_amb_home'],0x02330000);put(s['s_amb_trip'],5);put(s['s_amb_visited'],50)
call('ambassador_travel_loaded')
assert get(history+64+49*2,2)==1
assert get(history+164+49*2,2)==(26<<9)|(11<<5)|20
assert get(history+264,2)==1 and not get(s['s_amb_visited'])
call('ambassador_travel_loaded');assert get(history+64+49*2,2)==1
put(history+64+49*2,65535,2);put(history+264,65535,2)
put(s['s_amb_home'],0x02330000);put(s['s_amb_trip'],5);put(s['s_amb_visited'],50)
call('ambassador_travel_loaded')
assert get(history+64+49*2,2)==65535 and get(history+264,2)==65535
print('PASS visit history records a completed return once, dates and saturating counters; failed/duplicate callbacks do not add visits.')
