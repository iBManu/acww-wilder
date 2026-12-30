"""A/B regression of the published success-only guard versus failure caching.

Only the two Thumb guard instructions are changed in the private Unicorn copy;
no diagnostic patch is written to a ROM. Compare IO calls, not emulated FPS.
"""
import runpy,struct
from pathlib import Path
g=runpy.run_path(str(Path(__file__).with_name('test_archive_failure_cache.py')))
globals().update({k:v for k,v in g.items() if not k.startswith('__')})
# The test hook closes over its original module globals.
g=call.__globals__
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
code=bytes(u.mem_read(s['af_load'],48))
ins=list(Cs(CS_ARCH_ARM,CS_MODE_THUMB).disasm(code,s['af_load']))
found=[(a,b)for a,b in zip(ins,ins[1:]) if a.mnemonic=='cmp' and a.op_str.endswith('#0') and b.mnemonic=='beq']
assert len(found)==1
cmp,branch=found[0];original=bytes(u.mem_read(cmp.address,4))
# cmp Rn,#1; bne same_destination recreates v1.0.0's loaded == 1 guard.
reg=int(cmp.op_str.split(',')[0][1:]);old=struct.pack('<HH',0x2801|(reg<<8),struct.unpack('<H',original[2:])[0]^0x100)
g['fail']=False;payload[:4]=b'\xff'*4
result={}
for label,guard in [('published_guard',old),('current_guard',original)]:
 u.mem_write(cmp.address,guard);u.ctl_remove_cache(cmp.address,cmp.address+4);put(s['s_af_loaded'],0);reads.clear();writes.clear()
 for _ in range(120):assert call('home_storage_meta')==0
 result[label]=len(reads);assert not writes
assert result=={'published_guard':120,'current_guard':1},result
u.mem_write(cmp.address,original)
print(f'PASS {args.region}: identical missing-archive fixture, 120 consultations: {result}; no writes.')

