"""Verify EUR model cleanup using captured live RAM and the native heap allocator.

Requires matching build maps and .ram/.state snapshots. Heap mutex helpers are
stubbed because this isolated ARM replay has no scheduler; allocation/free code
is native. This is not a substitute for a console scene-transition test.
"""
import argparse,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import *
p=argparse.ArgumentParser(description=__doc__);p.add_argument('snapshot',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
ram=a.snapshot.with_suffix('.ram').read_bytes();state=a.snapshot.with_suffix('.state').read_bytes()
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
for base,size in ((0x2000000,0x400000),(0x1ff8000,0x8000),(0x27c0000,0x40000),(0x4000000,0x1000),(0x2500000,0x10000)):u.mem_map(base,size)
u.mem_write(0x2000000,ram)
for tag,base in ((b'ITCM',0x1ff8000),(b'DTCM',0x27c0000),(b'DTCM',0x27e0000)):
 at=state.index(tag);n=struct.unpack_from('<I',state,at+8)[0];u.mem_write(base,state[at+12:at+12+n])
syms={n:int(v,16) for file in ('payload.map','heap.map') for v,n in (line.split() for line in (root/'build'/file).read_text().splitlines())}
def stub(u,pc,size,data):
 if pc in (0x20e99e4,0x20e99c4,0x20454d4):u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,stub)
def call(pc,*args,thumb=True):
 for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args):u.reg_write(reg,value)
 u.reg_write(UC_ARM_REG_SP,0x2508000);u.reg_write(UC_ARM_REG_LR,0x250f001)
 u.emu_start(pc|int(thumb),0x250f000,count=1000000)
 assert u.reg_read(UC_ARM_REG_PC)==0x250f000,'Native cleanup did not return'
 return u.reg_read(UC_ARM_REG_R0)
word=lambda pc:struct.unpack('<I',u.mem_read(pc,4))[0]
exp=word(word(0x21f7ecc)+0x14)
assert word(exp)==0x45585048
free=lambda:call(0x2103a84,exp,thumb=False)
seed_heap=word(syms['s_seed_heap'])
seed_exp=word(seed_heap+0x14) if seed_heap else 0
seed_free=lambda:call(0x2103a84,seed_exp,thumb=False)
seed_before=seed_free() if seed_exp else None
field_exp=word(word(0x21c95f8)+0x14)
field_free=lambda:call(0x2103a84,field_exp,thumb=False)
rows=[dict(stage='before',free_total=free(),field_free=field_free())]
for name in ('barrier_free','crops_free_models','hook_ov003_teardown'):
 call(syms[name]);rows.append(dict(stage=name,free_total=free(),field_free=field_free()))
 assert rows[-1]['free_total']>=rows[-2]['free_total'] and rows[-1]['field_free']>=rows[-2]['field_free'],name+' lost memory'
assert rows[-1]['free_total']+rows[-1]['field_free']>rows[0]['free_total']+rows[0]['field_free'],'Reference snapshot has no loaded resources'
assert word(syms['s_cache'])==0 and word(syms['s_bdl'])==0
for name in ('barrier_free','crops_free_models','hook_ov003_teardown'):call(syms[name])
assert free()==rows[-1]['free_total'] and field_free()==rows[-1]['field_free'],'Repeated cleanup changed heaps'
if a.output:a.output.write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('PASS native allocator reclaims barrier, crop/visitor and furniture files in their owning heaps; repeated cleanup is safe.',rows)

if seed_exp:
 after=seed_free()
 assert after>seed_before and word(syms['s_seed_heap'])==0
 assert word(syms['s_seed_mesh']+184)==0 and word(syms['s_seed_idle'])==0
 assert word(syms['seed_delivery_mesh'])==0 and word(syms['seed_delivery_anim'])==0 and word(syms['seed_delivery_frame'])==0
 call(syms['crops_free_models']);assert seed_free()==after
 print('PASS: Verdina scene-heap assets reclaimed before native teardown; owner/pointers cleared; repeated cleanup safe.',seed_before,after)
