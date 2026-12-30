"""A damaged/missing archive must not trigger synchronous card reads every frame.

Execute the compiled ARM loader; card IO is mocked and counted. Both native
save loading and town identity changes must permit a fresh attempt.
"""
import argparse
import json
import struct
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--region',choices=['eu','us1'],default='eu')
args=p.parse_args()
root=Path(__file__).resolve().parent.parent
if args.region=='us1':
    folder=root/'build/us1-port-compile'
    layout=json.loads((folder/'layout.json').read_text())
    report=json.loads((root/'build/runtime-map-us1.json').read_text())
    entries=report['sources']['src/heap/eu_attic_furniture.c']
    native=lambda a:int(entries[f'0x{a:08X}']['target'],16)
    base=layout['heap_base'];blob=(folder/'heap.bin').read_bytes()
else:
    folder=root/'build';base=0x0229F9A0
    blob=(folder/'extracted/arm9/hx_autoload.bin').read_bytes()
    native=lambda a:a
s={n:int(a,16) for a,n in (line.split() for line in (folder/'heap.map').read_text().splitlines())}
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000);u.mem_write(base,blob)
regs=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
end=0x023F1000;town=native(0x021DA9F8);mark=0xE9A7
reads=[];writes=[];fail=False
payload=bytearray(b'\xff'*0x79c)

def io(uc,pc,size,data):
    a,b,c,d=[uc.reg_read(r) for r in regs]
    result=None
    if pc==native(0x02050130):
        reads.append((d,c))
        if not fail:uc.mem_write(b,bytes(payload[:c]))
        result=int(fail)
    elif pc==native(0x02050218):writes.append((b,d));result=0
    elif pc==native(0x020A10F4):result=1
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
u.hook_add(UC_HOOK_CODE,io)

def put(a,v):u.mem_write(a,struct.pack('<I',v))
def call(name):
    u.reg_write(UC_ARM_REG_SP,0x023F0000);u.reg_write(UC_ARM_REG_LR,end|1)
    u.emu_start(s[name]|1,end,count=1000000)
    assert u.reg_read(UC_ARM_REG_PC)==end
    return u.reg_read(UC_ARM_REG_R0)
def fnv(data,seed=2166136261):
    for b in data:seed=((seed^b)*16777619)&0xffffffff
    return seed

u.mem_write(town+2,bytes(range(14)));u.mem_write(town+mark,b'\xe3')
for reason in ('missing','read error','bad hash'):
    put(s['s_af_loaded'],0);reads.clear();writes.clear()
    fail=reason=='read error'
    payload[:4]=b'ATF7' if reason=='bad hash' else b'\xff'*4
    for _ in range(40):assert call('home_storage_meta')==0
    assert len(reads)==1,(reason,len(reads),'repeated blocking card reads')
    assert not writes
    # Reloading the town explicitly resets the cache and permits one retry.
    assert call('hook_attic_load_town')==1
    assert call('home_storage_meta')==0 and len(reads)==2
    # A different town must never inherit the previous failure cache.
    u.mem_write(town+2,bytes([u.mem_read(town+2,1)[0]^1]))
    assert call('home_storage_meta')==0 and len(reads)==3
fail=False;reads.clear();put(s['s_af_loaded'],0)
payload[:4]=b'ATF7'
h=fnv(payload,fnv(bytes(u.mem_read(town+2,14))))
for i in range(4):u.mem_write(town+mark+0x450*(i+1),bytes([(h>>(8*i))&255]))
for _ in range(40):assert call('home_storage_meta')==s['s_af']+0x77c
assert len(reads)==1
# Regression: bytes 12..15 belong to player one's design, not the town.
u.mem_write(town+12,b'EDIT')
for _ in range(120):assert call('home_storage_meta')==s['s_af']+0x77c
assert len(reads)==1
for seed in (fnv(bytes(u.mem_read(town+2,10))),
             fnv(bytes(u.mem_read(town+2,10))+bytes.fromhex('99994499'))):
    put(s['s_af_loaded'],0)
    h=fnv(payload,seed)
    for i in range(4):u.mem_write(town+mark+0x450*(i+1),bytes([(h>>(8*i))&255]))
    assert call('home_storage_meta')==s['s_af']+0x77c
assert len(reads)==3
print(f'PASS {args.region}: design edits do not invalidate storage, stable and legacy stock checksums load.')
print(f'PASS {args.region}: damaged archive reads once, blocks writes, retries on reload/new town; valid archive loads normally.')
