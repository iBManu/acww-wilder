"""Read heap/VRAM budgets from a 4 MiB EUR emulator RAM snapshot.

No ROM code is run and no save/RAM data is modified. This measures the
root heap used by mod model loaders, not the sum of free memory in child heaps. EXP heap free lists
are validated; the largest block is not the same as total free memory.
"""
import argparse,json,struct
from pathlib import Path

def measure(path):
 data=Path(path).read_bytes()
 if len(data)!=0x400000: raise ValueError('Expected a 4 MiB main-RAM snapshot')
 def word(address):
  if not 0x02000000<=address<=0x023ffffc: raise ValueError(f'Pointer outside RAM: {address:#x}')
  return struct.unpack_from('<I',data,address-0x02000000)[0]
 root=word(0x021f7ecc);heap=word(root+0x14)
 if word(heap)!=0x45585048:raise ValueError('Root is not an EXP heap')
 start,end=word(heap+0x18),word(heap+0x1c)
 node=word(heap+0x24);seen=set();free=[]
 while node:
  if node in seen or not start<=node<end-16:raise ValueError('Invalid/cyclic free list')
  seen.add(node);size=word(node+4)
  if node+16+size>end:raise ValueError('Free block exceeds heap')
  free.append(size);node=word(node+12)
 return dict(snapshot=str(path),heap=hex(heap),heap_span=end-start,free_total=sum(free),largest_free=max(free,default=0),free_blocks=len(free),texture_free=[word(0x021f2cb4+i*4)-word(0x021f2cc4+i*4) for i in range(4)],palette_free=word(0x021f2cd4)-word(0x021f2cb0))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('snapshots',nargs='+',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
 results=[measure(path) for path in a.snapshots];text=json.dumps(results,indent=2)
 if a.output:a.output.write_text(text+'\n',encoding='utf8')
 print(text)
