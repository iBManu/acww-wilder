"""Give the seven crop preview products in a new EUR raw-save copy only.
Existing pocket items are preserved in free legacy-storage slots if necessary.
"""
import argparse,hashlib,json,struct
from collections import Counter
from pathlib import Path
BLOCK=0x15FE0
POCKET=0xC+0x1B22
FLAGS=0xC+0x1B44
STORAGE=0x15430 # EUR native PlayerRecord_Storage table, first resident.
PRODUCTS=tuple(range(0x16B1,0x16B8))
EMPTY=0xFFF1

def total(b):return sum(struct.unpack('<%dH'%(len(b)//2),b))&65535

def prepare(source):
 if len(source)!=0x80000:raise ValueError('Expected a 512 KiB EUR raw save')
 # A populated expanded archive needs its own hash/atomic-copy update. Never
 # relocate pocket objects into a legacy store that an expanded store shadows.
 if any(source[a:a+4].startswith(b'ATF') for a in (0x2C000,0x2C800,0x2D000,0x40000,0x45000,0x4A000)):
  raise ValueError('Expanded archive present: use a verified expanded-storage editor')
 result=bytearray(source);report=[]
 for base in (0,BLOCK):
  b=result[base:base+BLOCK]
  if b[0]!=0xC5 or total(b):raise ValueError('Invalid EUR town copy/checksum')
  pockets=list(struct.unpack_from('<15H',b,POCKET));storage=list(struct.unpack_from('<90H',b,STORAGE));flags=struct.unpack_from('<I',b,FLAGS)[0]
  before=Counter(pockets+storage);places=[i for i,v in enumerate(pockets) if v==EMPTY and not (flags>>(2*i)&3)]
  needed=len(PRODUCTS)-len(places)
  moved=[]
  if needed>0:
   free=[i for i,v in enumerate(storage) if v==EMPTY]
   victims=[i for i,v in enumerate(pockets) if v!=EMPTY and not (flags>>(2*i)&3)][:needed]
   if len(free)<needed or len(victims)<needed:raise ValueError('Insufficient safe pocket/storage space')
   for i,j in zip(victims,free):
    storage[j]=pockets[i];moved.append({'pocket':i+1,'legacy_storage':j+1,'item':hex(pockets[i])});pockets[i]=EMPTY;places.append(i)
  for i,item in zip(places,PRODUCTS):pockets[i]=item
  after=Counter(pockets+storage);after.subtract(PRODUCTS);after[EMPTY]+=len(PRODUCTS)
  assert +after==before,'Existing items must be preserved'
  struct.pack_into('<15H',b,POCKET,*pockets);struct.pack_into('<90H',b,STORAGE,*storage)
  struct.pack_into('<H',b,0x15FDC,0);struct.pack_into('<H',b,0x15FDC,(-total(b))&65535);assert total(b)==0
  result[base:base+BLOCK]=b;report.append({'copy':hex(base),'new_pocket_slots':[i+1 for i in places[:7]],'moved_to_storage':moved})
 assert result[BLOCK*2:]==source[BLOCK*2:],'Auxiliary/expanded data must remain unchanged'
 return bytes(result),report

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 if a.source.resolve()==a.output.resolve():p.error('Choose a new file')
 raw=a.source.read_bytes();data,report=prepare(raw)
 with a.output.open('xb') as f:f.write(data)
 assert a.source.read_bytes()==raw and a.output.read_bytes()==data
 a.output.with_suffix('.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'result_sha256':hashlib.sha256(data).hexdigest(),'copies':report},indent=2))
 print('Created test copy; original unchanged. Existing items preserved in legacy storage:',a.output)
