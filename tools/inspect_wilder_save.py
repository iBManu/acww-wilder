"""Read-only inspection of Wilder's expanded archive references (.sav/.dsv).
Never writes or repairs a save. Missing extension data cannot be recreated.
"""
import argparse,json,struct
from pathlib import Path
BLOCK=0x15FE0
MARK=0xE9A7
STRIDE=0x450
SLOTS=(0x2C000,0x2C800,0x2D000,0x40000,0x45000,0x4A000)
SIZES={b'ATF1':0x44C,b'ATF7':0x79C,b'ATF8':0x7A0,b'ATF9':0x7A4}
def fnv(data,seed=2166136261):
 for b in data:seed=((seed^b)*16777619)&0xFFFFFFFF
 return seed

def inspect(data):
 container='raw'
 if data.endswith(b'|-DESMUME SAVE-|'):
  pos=len(data)-len(b'|-DESMUME SAVE-|')-24
  size,padded,kind,address,memory,version=struct.unpack_from('<6I',data,pos)
  if size not in (0x40000,0x80000) or padded!=size or pos<padded:raise ValueError('Unsupported DSV footer')
  data=data[:size];container='DeSmuME'
 if len(data) not in (0x40000,0x80000):raise ValueError('Expected 256/512 KiB raw save or supported DSV')
 result={'container':container,'bytes':len(data),'copies':[]}
 for base in (0,BLOCK):
  town=data[base:base+BLOCK];marker=town[MARK];slot=marker-0xE0
  copy={'offset':hex(base),'native_checksum_ok':sum(struct.unpack('<%dH'%(BLOCK//2),town))&0xFFFF==0}
  if not 0<=slot<len(SLOTS):copy['archive']='not referenced'
  else:
   address=SLOTS[slot];copy['slot']=slot;copy['address']=hex(address)
   if address+0x800>len(data):copy['archive']='outside file'
   else:
    payload=data[address:address+0x800];tag=payload[:4];copy['tag']=tag.decode('ascii',errors='replace')
    if payload==b'\xff'*len(payload):copy['archive']='missing (all FF)'
    elif tag not in SIZES:copy['archive']='legacy or unrecognized; inspect manually'
    else:
     expected=sum(town[MARK+STRIDE*i]<<(8*(i-1))for i in range(1,5))
     stable=fnv(town[2:12])
     seeds={'stable':stable,'legacy':fnv(town[2:16]),'legacy stock drawing':fnv(bytes.fromhex('99994499'),stable)}
     match=next((k for k,h in seeds.items() if fnv(payload[:SIZES[tag]],h)==expected),None)
     copy['archive']='valid' if match else 'hash mismatch'
     if match:copy['identity']=match
  result['copies'].append(copy)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('save',type=Path);a=p.parse_args()
 print(json.dumps(inspect(a.save.read_bytes()),indent=2))
