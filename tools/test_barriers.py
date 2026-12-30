"""Linked ARM tests for persistent grid references, edits, adjacency and native shape isolation."""
import sys,struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
s={n:int(a,16) for a,n in (l.split() for l in (root/'build/heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
u.mem_write(0x0229f9a0,(root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3];ret=0x023f1000
walk=1;changing=-1;alloc=0x02360000;flushes=0
field_heap=0x02310000;field_free=0x10000;released=[]

def put(a,v,n=4):u.mem_write(a,int(v&((1<<(n*8))-1)).to_bytes(n,'little'))
def get(a,n=4):return int.from_bytes(u.mem_read(a,n),'little')
def cell(x,z):return 0x021e6d28+36+2*(((z//16-1)*4+x//16-1)*256+(z%16)*16+x%16)
def setcell(x,z,v):put(cell(x,z),v,2)
def call(n,*args):
 for r,a in zip(regs,args):u.reg_write(r,a)
 for i,a in enumerate(args[4:]):put(0x023f0000+4*i,a)
 u.reg_write(UC_ARM_REG_SP,0x023f0000);u.reg_write(UC_ARM_REG_LR,ret|1)
 u.emu_start(s[n]|1,ret,count=1000000);assert u.reg_read(UC_ARM_REG_PC)==ret,n
 return u.reg_read(regs[0])
def native(uc,a,size,ctx):
 global flushes
 v=[uc.reg_read(r) for r in regs];result=None
 if a==0x02030fd4:result=walk
 elif a==0x0204547c:result=changing
 elif a==0x02220304:setcell(v[0],v[1],v[2]);result=0
 elif a==0x020e96a4:
  assert v[0]==field_heap, "Barrier buffer must not use parent heap"
  result=field_free
 elif a==0x020e9288:
  assert v[0]==field_heap
  result=alloc
 elif a in (0x020e927c,0x02117994):
  if a==0x02117994:flushes+=1
  else:
   assert v[0]==field_heap
   released.append(v[1])
  result=0
 if result is not None:uc.reg_write(regs[0],result&0xffffffff);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,native)
put(0x021C95F8,field_heap)
put(0x021F7ECC,0x02300000)
u.mem_write(0x021e6d28+36,struct.pack('<4096H',*([0xfff1]*4096)))
seen=set()
for k in range(3):
 for d in range(56):
  for o in range(2):
   c=call('barrier_code',k,d,o);assert c not in seen and call('barrier_is',c);seen.add(c)
assert len(seen)==336 and call('barrier_code',3,0,0)==0xfff1
c=call('barrier_code',0,0,0);e=call('barrier_code',0,0,1)
assert call('barrier_change',25,38,c) and get(cell(25,38),2)==c
assert call('barrier_change',25,38,e) and get(cell(25,38),2)==0xfff1
assert call('barrier_change',25,38,e) and get(cell(25,38),2)==e
other=call('barrier_code',1,0,0)
assert call('barrier_change',25,38,other) and get(cell(25,38),2)==other
for item in (0x70,0x1598,0x3004):setcell(25,38,item);assert not call('barrier_change',25,38,c) and get(cell(25,38),2)==item
setcell(25,38,0xfff1);walk=0;assert not call('barrier_change',25,38,c)
walk=1;changing=0;assert not call('barrier_change',25,38,c)
changing=-1
for x,z in ((15,38),(80,38),(25,15),(25,80)):assert not call('barrier_change',x,z,c)
for i in range(511):put(0x021e6d28+36+i*2,c,2)
setcell(25,38,0xfff1);assert call('barrier_change',25,38,c)
setcell(26,38,0xfff1);assert not call('barrier_change',26,38,c)
setcell(25,38,c);assert call('barrier_change',25,38,other) and get(cell(25,38),2)==other
assert call('barrier_change',25,38,call('barrier_code',1,0,1)) and get(cell(25,38),2)==0xfff1
u.mem_write(0x021e6d28+36,struct.pack('<4096H',*([0xfff1]*4096)))
for mask in range(16):
 for bit,(x,z) in enumerate(((25,37),(26,38),(25,39),(24,38))):setcell(x,z,e if mask&(1<<bit) else 0xfff1)
 assert call('barrier_connections',c,25,38)==(mask or 5)
setcell(26,38,call('barrier_code',1,0,0));setcell(25,37,0xfff1);setcell(25,39,0xfff1);setcell(24,38,0xfff1)
assert call('barrier_connections',c,25,38)==5
print('PASS 336 references, removal independent of orientation, type replacement, protected objects/terrain, capacity and all 16 connection masks.')
model=0x02340000;raw=(root.parent/'ADMP-extracted/files/fg/obj_myD.nsbmd').read_bytes()[0x44:]
u.mem_write(model,raw);saved=0x02350000;out=saved+16
shape=model+0x14c;original=bytes(u.mem_read(shape,16))
for typ in range(3):
 for mask in range(16):
  c=call('barrier_code',typ,0,0)
  for bit,(x,z) in enumerate(((25,37),(26,38),(25,39),(24,38))):setcell(x,z,c if mask&(1<<bit) else 0xfff1)
  call('barrier_position',25,38);put(alloc+8192,0xabcdef01)
  assert call('barrier_prepare',model,c,out,saved)
  material=get(saved+8);old_material=get(saved+12)
  assert ((old_material>>16)&31)==30 and ((get(material)>>16)&31)==31, 'Barrier inherits translucent path alpha'
  assert get(alloc+8192)==0xabcdef01 and get(shape+12)<=8192
  stream_address=shape+get(shape+8)
  assert alloc<=stream_address and stream_address+get(shape+12)<=alloc+8192, 'Cache exceeds shared buffer'
  stream=bytes(u.mem_read(stream_address,get(shape+12)));assert stream[:8]==struct.pack('<II',0x40,1)
  if typ==0:
   words=struct.unpack('<%dI'%(len(stream)//4),stream)
   shades=[words[q+1] for q in range(2,len(words)-1,16)]
   assert set(shades)<={0x6F7B,0x6318,0x7FFF,0x56B5,0x6B5A}, 'Hidden underside or invalid shading'
   assert all((v&31)==((v>>5)&31)==((v>>10)&31) for v in shades), 'Shading must not tint designs'
   assert 0x7FFF in shades and len(set(shades))>=3, 'Wall volume is not shaded'
   signed=lambda n:n-65536 if n&32768 else n
   vertices=[]
   for q in range(2,len(words)-1,16):
    assert words[q+2]==words[q+9]==0x23222322, 'Unpacked geometry commands'
    for v in range(4):
     offset=q+4+(v//2)*7+(v%2)*3
     xy,z=words[offset:offset+2]
     vertices.append((signed(xy&65535),signed(xy>>16),signed(z&65535)))
   assert any((abs(x)==900 or abs(z)==900) and y==16 for x,y,z in vertices), 'Wall has no wide base'
   assert any((abs(x)==350 or abs(z)==350) and y==5000 for x,y,z in vertices), 'Wall does not taper'
   if mask in (5,10):assert len(vertices)==20, 'Straight run should use five exposed faces'
   tops=[vertices[i:i+4] for i in range(0,len(vertices),4) if all(y==5000 for x,y,z in vertices[i:i+4])]
   for i in range(0,len(vertices),4):
    p0,p1,p2,p3=vertices[i:i+4]
    ab=tuple(p1[k]-p0[k] for k in range(3));ac=tuple(p2[k]-p0[k] for k in range(3))
    normal=(ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0])
    shade=shades[i//4]
    axis,sign={0x6F7B:(2,-1),0x6318:(2,1),0x7FFF:(1,1),0x56B5:(0,-1),0x6B5A:(0,1)}[shade]
    assert normal[axis]*sign>0, 'Wall face winds inward and is culled by native material'
   for i,a in enumerate(tops):
    for b in tops[i+1:]:
     overlap_x=min(max(p[0] for p in a),max(p[0] for p in b))-max(min(p[0] for p in a),min(p[0] for p in b))
     overlap_z=min(max(p[2] for p in a),max(p[2] for p in b))-max(min(p[2] for p in a),min(p[2] for p in b))
     assert overlap_x<=0 or overlap_z<=0, 'Wall has overlapping top faces'
   assert (max(y for x,y,z in vertices)==5600)==(mask in (0,1,2,4,8)), 'Raised ends do not follow connections'
  call('barrier_restore',get(out),saved);assert bytes(u.mem_read(shape,16))==original
  assert get(material)==old_material, 'Native path material was not restored'
  previous=flushes
  assert call('barrier_prepare',model,c,out,saved)
  assert flushes==previous, 'Unchanged geometry rebuilt or flushed again'
  call('barrier_restore',get(out),saved);assert bytes(u.mem_read(shape,16))==original
call('barrier_free');assert not get(s['s_bdl'])
variants=[]
for typ in range(3):
 c=call('barrier_code',typ,0,0)
 for bit,(x,z) in enumerate(((25,37),(26,38),(25,39),(24,38))):setcell(x,z,c if 5&(1<<bit) else 0xfff1)
 assert call('barrier_prepare',model,c,out,saved)
 a=shape+get(shape+8);variants.append((c,a,bytes(u.mem_read(a,get(shape+12)))))
 call('barrier_restore',get(out),saved)
previous=flushes
for repeat in range(3):
 for c,a,stream in variants:
  for bit,(x,z) in enumerate(((25,37),(26,38),(25,39),(24,38))):setcell(x,z,c if 5&(1<<bit) else 0xfff1)
  assert call('barrier_prepare',model,c,out,saved)
  assert shape+get(shape+8)==a and bytes(u.mem_read(a,get(shape+12)))==stream
  call('barrier_restore',get(out),saved)
assert flushes==previous, 'Mixed straight variants thrash the shared cache'
call('barrier_free');assert not get(s['s_bdl'])
print('PASS all three models and every connection variant fit the scratch buffer; native shape restored after each draw and RAM released.')

# A tight parent heap does not hide geometry backed by the scene heap.
assert released and all(p==alloc for p in released)
field_free=0x2000
assert not call('barrier_prepare',model,c,out,saved)
assert not get(s['s_bdl'])
field_free=0x10000
assert call('barrier_prepare',model,c,out,saved)
call('barrier_restore',get(out),saved)
call('barrier_free');before=len(released);call('barrier_free')
assert len(released)==before
put(0x021C95F8,0)
assert not call('barrier_prepare',model,c,out,saved)
print('PASS scene-owned barrier allocation/free, tight-parent isolation, real scene shortage refusal and repeated cleanup.')
