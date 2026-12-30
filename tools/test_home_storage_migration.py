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
picked=0;said=[];copies=[];card=bytearray(0x80000);read_fail=False;online=False;slot=0;file_fail=False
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
# Old archive formats are authenticated at their OLD lengths, then extended.
put(0x020cc0c8,0x02350000);u.mem_write(town+2,b'TownIdentity12')
identity=fnv(bytes(u.mem_read(town+2,14)))
for version,length in [(1,0x44c),(2,0x464),(3,0x664),(4,0x670),(5,0x6b0),(6,0x77c),(7,0x79c),(8,0x7a0)]:
 data=bytearray((i*7+3)&255 for i in range(length));struct.pack_into('<I',data,0,0x30465441+(version<<24))
 card[0x2c000:0x2c800]=bytes(data).ljust(0x800,b'\xa7')
 put(town+mark,0xe0,1);h=fnv(data,identity)
 for j in range(4):put(town+mark+stride*(j+1),(h>>(8*j))&255,1)
 put(s['s_af_loaded'],0)
 p=call('ambassador_save_record');assert p==s['s_af']+0x670
 assert bytes(u.mem_read(s['s_af'],length))==data
 assert bytes(u.mem_read(p,64))==(data[0x670:0x6b0] if version>=5 else b'\0'*64)
 assert bytes(u.mem_read(s['s_af']+0x6b0,204))==(data[0x6b0:0x77c] if version>=6 else bytes(204))
 assert bytes(u.mem_read(s['s_af']+0x77c,32))==(data[0x77c:0x79c] if version>=7 else bytes(32))
 if version==4:assert bytes(u.mem_read(s['s_af']+0x664,12))==data[0x664:]
put(s['s_af_loaded'],0);read_fail=True;assert not call('ambassador_save_record');read_fail=False
put(s['s_af_loaded'],0);card[0x2c010]^=1;assert not call('ambassador_save_record')
online=True;assert not call('ambassador_save_record');online=False
print('PASS ATF1..ATF8 migrations, history/funding preservation, checksum/read failures and online exclusion.')


# Commit to a new slot without touching either old custom archive.
card[0x2c010]^=1
put(s['s_af_loaded'],0);assert call('home_storage_meta')
card=bytearray(0x80000)
u.mem_write(s['s_af']+0x77c,bytes(32))
put(s['s_af']+0x79c,0)  # New-archive scenario, not the synthetic ATF8 hash fixture.
put(s['s_af']+0x7a0,0)
put(0x021c7c70,0x80000)
activity,image=0x02360000,0x02370000;put(activity+0xac,image)
# A small pending public-project value forces the archive snapshot.
put(s['s_af']+0x44c,1,1)
g=call('glowing_record');assert g
put(g,12345);put(g+4,0x2828,2);put(g+6,3,1)
u.mem_write(g+8,b'\x28\x28\x6c')
expected_glow=bytes(u.mem_read(g,1544))
card[mark]=0xe0;card[0x15fe0+mark]=0xe1
protected=bytes(card[:0x40000])
assert call('hook_attic_write_town',activity,0)==3
assert bytes(card[:0x40000])==protected
assert get(image+mark,1)==0xe3
assert bytes(card[0x44680:0x44680+1544])==expected_glow
payload=bytes(card[0x40000:0x407a4]);assert payload[:4]==b'ATF9'
h=sum(get(image+mark+stride*(j+1),1)<<(8*j) for j in range(4))
assert fnv(payload,fnv(bytes(u.mem_read(town+2,10))))==h
u.mem_write(town+mark,b'\xe3')
for j in range(4):put(town+mark+stride*(j+1),(h>>(8*j))&255,1)
put(s['s_af_loaded'],0);assert call('home_storage_meta')==s['s_af']+0x77c
assert get(s['s_af_loaded'])==1
call('glowing_reset');assert call('glowing_record')==g
assert bytes(u.mem_read(g,1544))==expected_glow
print('PASS ATF9 atomic town/storage/golden-tree commit/checksum/reload; all pre-existing 256 KiB data preserved byte for byte.')
