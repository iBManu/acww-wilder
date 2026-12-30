"""Exercise the patched native wardrobe gate and attic placement bounds."""
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root.parent / 'arm-test-deps'))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import *

symbols = {n: int(a, 16) for a, n in
           (line.split() for line in (root/'build/heap.map').read_text().splitlines())}
u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
u.mem_map(0x02000000, 0x400000)
u.mem_write(0x0229f9a0, (root/'build/extracted/arm9/hx_autoload.bin').read_bytes())
u.mem_write(0x02207f60, (root/'build/extracted/arm9_overlays/ov004.bin').read_bytes())
regs = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
ret = 0x023f1000
scene, house, owner = 7, 0, 1
actions = []
pushes = []


def put(address, value, size=4):
    u.mem_write(address, value.to_bytes(size, 'little'))


def native(uc, address, size, context):
    result = None
    if address == 0x020b55bc:
        result = scene
    elif address == 0x020b57a4:
        result = int(scene in (6, 7, 8))
    elif address == 0x0200d714:
        pushes.append(uc.reg_read(regs[0]))
        result = 0
    elif address == 0x020b57cc:
        result = house
    elif address == 0x0220bf34:
        result = owner
    elif address == 0x02213188:
        actions.append(uc.reg_read(regs[1]))
        result = 0
    if result is not None:
        uc.reg_write(regs[0], result)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))


u.hook_add(UC_HOOK_CODE, native)


def call(name, *args):
    for reg, value in zip(regs, args):
        u.reg_write(reg, value)
    u.reg_write(UC_ARM_REG_SP, 0x023f0000)
    u.reg_write(UC_ARM_REG_LR, ret | 1)
    u.emu_start((symbols[name] if isinstance(name, str) else name) | 1, ret, count=100000)
    assert u.reg_read(UC_ARM_REG_PC) == ret
    return u.reg_read(regs[0])


put(symbols['s_af_active_floor'], 0x02350000)
assert sum(call('attic_tile', x, z) for x in range(16) for z in range(16)) == 30
cell = 9*16+6
put(symbols['s_af_fixed']+cell//8, 1 << (cell % 8), 1)
assert call('hook_attic_floor_tile', 5, 9) == 1
assert call('hook_attic_floor_tile', 6, 9) == 0
assert call('hook_attic_floor_tile', 4, 11) == 0
# Native beds appear after source-map loading. Preserve saved decorations,
# identify the late bed and its footprint, and never persist either as decor.
u.mem_write(symbols['s_af_fixed'], bytes(32))
u.mem_write(symbols['s_af']+4, struct.pack('<512H', *([0xfff1]*512)))
u.mem_write(0x02350000, struct.pack('<256H', *([0xfff1]*256)))
put(0x02350000+cell*2, 0x3887, 2)
put(0x02350000+(cell+16)*2, 0xf031, 2)
custom = 12*16+5
put(0x02350000+custom*2, 0x30ec, 2)
put(symbols['s_af']+4+custom*2, 0x30ec, 2)
put(symbols['s_af_capture_fixed'], 1)
assert call('hook_attic_floor_tile', 6, 9) == 0
assert call('hook_attic_floor_tile', 6, 10) == 0
assert call('hook_attic_floor_tile', 5, 12) == 1
call('af_snapshot')
assert bytes(u.mem_read(symbols['s_af']+4+cell*2, 2)) == b'\xf1\xff'
assert bytes(u.mem_read(symbols['s_af']+4+custom*2, 2)) == b'\xec\x30'
for scene, house, owner, expected in ((7, 0, 1, 1), (6, 0, 1, 1),
                                     (7, 0, 0, 6), (1, 1, 1, 1), (0, 0, 1, 6)):
    actions.clear()
    call(0x022132c8, 0x02360000, 1)
    assert actions == [expected], (scene, house, owner, actions)
print('PASS attic footprint, fixed-object exclusion and patched native wardrobe gate; owner and outdoor checks retained.')


# Run the actual native state-8 input handler with its patched predicate.
# Decorative beds read directional input; resident beds retain the save flow.
actor=0x02360000
for scene,x,z,active,expected in ((7,5,12,1,True),(7,6,9,1,False),
                                (6,5,12,1,True),(1,6,9,1,True),
                                (7,5,12,0,False)):
    put(symbols['s_af_active_floor'], 0x02350000 if active else 0)
    put(actor+0x5c,(x*8192)+4096)
    put(actor+0x64,(z*8192)+4096)
    pushes.clear()
    call(0x02227cc8,actor)
    assert bool(pushes)==expected,(scene,x,z,active,pushes)
# The shared checksum remains byte-identical for every persistence subsystem.
for data,seed in ((b'',2166136261),(b'Wild World',2166136261),(bytes(range(256)),0xffffffff)):
    u.mem_write(0x02370000,data or b'\0')
    expected=seed
    for byte in data: expected=((expected^byte)*16777619)&0xffffffff
    assert call('dp_hash',0x02370000,len(data),seed)==expected
print('PASS decorative attic beds accept dismount input; resident beds retain native save control; shared FNV hash unchanged.')
