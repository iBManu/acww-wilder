"""Check regional sound archives preserve native assets and add only two cues."""
import struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def archive(path):
 b=path.read_bytes();u=lambda p:struct.unpack_from('<I',b,p)[0];inf=u(24);fat=u(32)
 def record(t,i):return inf+u(inf+u(inf+8+t*4)+4+i*4)
 def fid(t,i):return u(record(t,i))&0xffffff
 files=[b[u(fat+12+i*16):u(fat+12+i*16)+u(fat+16+i*16)] for i in range(u(fat+8))]
 return b,files,fid,inf,u(inf+4)
def word(b,p):return struct.unpack_from('<I',b,p)[0]
for region,src,dst in [('eu','../ADMP-extracted/files','build/extracted/files'),('us1','../ADME1-extracted/files','build/us1-port/extracted/files')]:
 before=next((ROOT/src).glob('sound_data*.sdat'));after=ROOT/dst/before.name
 b,old,fid,info,infosize=archive(before);c,new,nfid,ni,ns=archive(after)
 assert b[info:info+infosize]==c[ni:ni+ns]
 assert word(c,word(c,40)+8)==word(b,word(b,40)+8)==len(old)
 arc,room=old[fid(1,0)],old[fid(1,1)]
 # All native banks, waves and other archives must remain byte-identical.
 # Growing the common bank's dependencies made native digging cues silent.
 changed={fid(1,0)}
 assert len(new)==len(old)
 assert all(o==n for i,(o,n) in enumerate(zip(old,new)) if i not in changed)
 a=new[fid(1,0)];n=word(arc,28)
 assert word(a,28)==n+2 and a[32:32+n*12]==arc[32:32+n*12]
 assert a[word(a,24):word(a,24)+len(arc)-word(arc,24)]==arc[word(arc,24):]
 for i,index in enumerate((217,220)):
  entry=a[32+(n+i)*12:44+(n+i)*12]
  original_entry=room[32+index*12:44+index*12]
  assert entry[4:9]==original_entry[4:9] and entry[10:]==original_entry[10:]
  assert entry[9]==11 # Existing field player with native transient heaps.
  off=word(entry,0);stream=a[word(a,24)+off:]
  original=room[word(room,24)+word(room,32+index*12):]
  length=6 if i==0 else 8
  assert stream[:length]==original[:length]
 growth=len(a)-len(arc)
 assert growth==40
 print(f'PASS {region}: native banks/waves unchanged; original furniture sequences on transient player 11; {growth} additional resident sequence bytes.')
