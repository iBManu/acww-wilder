"""Exercise compiled USA assessment branching; pocket/dialogue APIs are mocked.

Native identification/rendering is covered separately by the emulator check.
The single-item path must not request the vanilla picker's prepared hand-off.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root.parent / 'arm-test-deps'))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--region',choices=['eu','us1'],default='us1')
region=parser.parse_args().region
folder=root/('build/us1-port-compile' if region=='us1' else 'build')
layout = json.loads((folder/'layout.json').read_text(encoding='utf-8')) if region=='us1' else {'heap_base':0x0229F9A0}
report = json.loads((root/'build/runtime-map-us1.json').read_text(encoding='utf-8')) if region=='us1' else {'sources':{}}
symbols = {n:int(a,16) for a,n in (line.split() for line in
           (folder/'heap.map').read_text(encoding='utf-8').splitlines())}
entries = report['sources'].get('src/heap/eu_museum_batch.c',{})
def mapped(value):
    return int(entries[f'0x{value:08X}']['target'],16) if region=='us1' else value

u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
u.mem_map(0x02000000,0x400000)
native_folder=root/('build/us1-port/extracted' if region=='us1' else 'build/extracted')
u.mem_write(0x02000000,(native_folder/'arm9/arm9.bin').read_bytes())
u.mem_write(layout['heap_base'],(folder/('heap.bin' if region=='us1' else 'extracted/arm9/hx_autoload.bin')).read_bytes())
rec,talk,tray,stop = 0x02310000,0x02320000,0x02330000,0x023F1000
regs = [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
events = []
original = [0xFFF1]*15
original[5:8] = [0x1549]*3
record_fn = 0x02097858 if region=='eu' else None
if record_fn is None:
    record_fn = next(int(e['0x02097858']['target'],16) for e in report['sources'].values() if '0x02097858' in e)

def read(a,n=4): return int.from_bytes(u.mem_read(a,n),'little')
def put(a,v,n=4): u.mem_write(a,int(v).to_bytes(n,'little'))
def api(uc,address,size,context):
    args = [uc.reg_read(r) for r in regs]
    result = 0
    if address == record_fn:
        result = rec
    elif address == mapped(0x0206EEC4):
        result = tray
    elif address == mapped(0x0206EEE8):
        u.mem_write(rec+0x1B22,struct.pack('<15H',*original))
    elif address == mapped(0x0225D044):
        slot = read(talk+0xC4)
        assert read(talk+0xCA,2) == 0x1549
        put(rec+0x1B22+slot*2,0x4564,2)
        put(talk+0xCA,0x4564,2)
        events.append(('identify',slot))
    elif address in (mapped(0x02014DB8),mapped(0x020149EC)):
        events.append(('animation',address))
        result=1
    elif address == mapped(0x0201500C):
        assert args[1]==0
        events.append(('hold_comment',))
        result=1
    elif address == mapped(0x02015048):
        events.append(('resume',))
        put(talk+0x60,1)
        put(talk+0xA9,1,1)
    elif address == mapped(0x02067D60):
        events.append(('say',read(args[1],1)))
    elif address == mapped(0x0225DCA8):
        events.append(('vanilla_picker',))
    else:
        return
    uc.reg_write(UC_ARM_REG_R0,result)
    uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
# Native command 2 must wait for the bubble to close, not keep it open in
# mode 4 (that would never reach state 5). Check the actual ARM implementation.
from remap_region import Remapper
remapper = Remapper('us1') if region=='us1' else None
def native_address(address):
    return remapper.code(address,'arm9')[0] if remapper else address
bubble=0x02340000
put(talk+0x3C,bubble);put(talk+0xA4,0)
def native_call(address):
    u.reg_write(UC_ARM_REG_R0,talk);u.reg_write(UC_ARM_REG_SP,0x023F0000)
    u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(native_address(address)|1,stop,count=100000)
    assert u.reg_read(UC_ARM_REG_PC)==stop
    return u.reg_read(UC_ARM_REG_R0)
native_call(0x02014FF4)
assert read(bubble+0x14)==0
for state in range(6):
    put(bubble+4,state)
    assert native_call(0x02014FE0)==int(state==5)
u.hook_add(UC_HOOK_CODE,api)

for count,confirmed in ((1,True),(0,True),(0,False),(2,True),(3,True)):
    events.clear()
    u.mem_write(rec,bytes(0x2000))
    u.mem_write(rec+0x1B22,struct.pack('<15H',*original))
    u.mem_write(talk,bytes(0x100))
    put(talk+0x3C,bubble);put(bubble+8,6);put(bubble+0x14,4)
    u.mem_write(tray,struct.pack('<15H',*([0x1549]*count+[0xFFF1]*(15-count))))
    put(symbols['s_batch_talk'],talk)
    put(symbols['s_batch_mode'],1,1)
    put(mapped(0x021CEB54),int(confirmed),1)
    u.reg_write(UC_ARM_REG_R0,talk)
    u.reg_write(UC_ARM_REG_SP,0x023F0000)
    u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(symbols['hook_batch_assess']|1,stop,count=100000)
    assert u.reg_read(UC_ARM_REG_PC)==stop
    if count:
        assert not any(e[0]=='identify' for e in events)
        for fn in ('batch_finish_receive','batch_return_commented','batch_finish_handoff'):
            assert read(talk+0xBC)==symbols[fn]|1
            # The native action dispatcher enters the callback in its idle state.
            put(talk+0x60,12);put(talk+0xA9,0,1)
            u.reg_write(UC_ARM_REG_R0,talk)
            u.reg_write(UC_ARM_REG_LR,stop|1)
            u.emu_start(symbols[fn]|1,stop,count=100000)
            if fn in ('batch_finish_receive','batch_finish_handoff'):
                assert read(bubble+8)==1 and read(bubble+0x14)==0
                put(bubble+8,6);put(bubble+0x14,4)
        assert read(symbols['s_handoff_talk'])==0
        if count:
            # Exercise the real native request and busy guard. State 1 here
            # waits for conversation closure and would reject the next menu.
            u.reg_write(UC_ARM_REG_R0,talk);u.reg_write(UC_ARM_REG_R1,2)
            u.reg_write(UC_ARM_REG_LR,stop|1)
            u.emu_start(mapped(0x020152A4)|1,stop,count=100000)
            assert u.reg_read(UC_ARM_REG_R0)==1,'Next donation/assessment menu is still locked'
    assert ('vanilla_picker',) not in events, events
    assert [e for e in events if e[0]=='identify'] == [('identify',5+i) for i in range(count)]
    line=0x22 if not confirmed else 0x20 if count else 0xEF
    assert events[-1]==('say',line)
    if count:
        assert ('say',0xF0 if count==1 else 0xEB) in events
        assert events.index(('say',0xF0 if count==1 else 0xEB)) < events.index(('hold_comment',))
        assert events.index(('hold_comment',)) < max(i for i,e in enumerate(events) if e[0]=='animation')
    assert (('resume',) in events)==(line not in (0xF0,0x20))
    expected = original.copy()
    expected[5:5+count] = [0x4564]*count
    assert list(struct.unpack('<15H',u.mem_read(rec+0x1B22,30)))==expected
    assert read(symbols['s_batch_talk'])==0 and read(symbols['s_batch_mode'],1)==0
    assert read(talk+0xCA,2)==0xFFF1 and read(talk+0xC4)==0xFFFFFFFF
print(f'PASS {region}: single/empty/cancel/multiple assessment; exact pockets, no picker hand-off or stale item reference.')

