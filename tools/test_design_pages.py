"""Exercise the linked ARM shop hooks against a simulated 256 KiB save chip."""
import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'arm-test-deps'))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import *

build = root / 'build'
symbols = {name: int(addr, 16) for addr, name in
           (line.split() for line in (build / 'heap.map').read_text().splitlines())}
u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
u.mem_map(0x02000000, 0x400000)
u.mem_write(0x0229F9A0, (build / 'extracted/arm9/hx_autoload.bin').read_bytes())
card = bytearray(b'\xff' * 0x40000)
menu, editor, canvas, native, ret = (0x02300000 + i * 0x1000 for i in range(5))
registers = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
refreshes, selections, native_saves = [], [], []
screen, tiles, heap = 0x02310000, 0x02311000, 0x02315000
screen_path = 0x02316000
uploads, stock_touch = [], []
fail_write = False
drop_write = False
flag = 0x02319000
mode = 2
linked = False

def put(addr, value, size=4):
    u.mem_write(addr, value.to_bytes(size, 'little'))

def get(addr, size=1):
    return int.from_bytes(u.mem_read(addr, size), 'little')

put(0x020CC0C8, 0x02308000)
put(0x021C7C70, len(card))
u.mem_write(screen_path, b'menu/han/b_bg.bsc\0')
inventory_tiles = (build / 'extracted/files/menu/desi/b_myd_bg.bch').read_bytes()

def native_hook(uc, addr, size, ctx):
    a, b, c, d = [uc.reg_read(r) for r in registers]
    result = None
    if addr == 0x02050130:
        assert d >= 0x3AA10 and d + c <= 0x3FFFC
        u.mem_write(b, bytes(card[d:d+c]))
        result = 0
    elif addr == 0x02050218:
        assert b >= 0x3AA10 and b+d <= 0x3FFFC
        if not fail_write and not drop_write:
            card[b:b+d] = u.mem_read(c, d)
        result = int(fail_write)
    elif addr == 0x020709EC:
        assert (a,b)==(5,0)
        result=flag
    elif addr == 0x02071CE4:
        assert a==flag
        u.mem_write(a,bytes(u.mem_read(b,0x228)))
        result=0
    elif addr == 0x02073178:
        result = int(linked)
    elif addr in (0x02204074, 0x0229B8D4, 0x0229B6CC, 0x0229B64C,
                  0x02004100, 0x02072324, 0x020E927C):
        result = 0
    elif addr == 0x0229B9B8:
        for reg, value in zip(registers, (screen_path, heap, 4)):
            uc.reg_write(reg, value)
        uc.reg_write(UC_ARM_REG_PC, symbols['hook_dp_shop_screen'] | 1)
        return
    elif addr == 0x02064490:
        assert (b, c) == (heap, 0xFFFFFFFC)
        if a == screen_path:
            put(d, 2048)
            u.mem_write(screen, b'\0' * 2048)
            result = screen
        else:
            assert bytes(u.mem_read(a, 23)) == b'menu/desi/b_myd_bg.bch\0'
            put(d, len(inventory_tiles))
            u.mem_write(tiles, inventory_tiles)
            result = tiles
    elif addr == 0x02002438:
        last = get(uc.reg_read(UC_ARM_REG_SP), 4)
        assert (b, c, d, last) == (4, 0x16a, 0x16a, 0x171)
        uploads.append(bytes(u.mem_read(a, 8*32)))
        result = 1
    elif addr == 0x020024F0:
        assert (a, b, c, d) == (screen, 4, 2048, 0)
        result = 1
    elif addr == 0x02002654:
        assert (a, b, c) == (screen_path, heap, 4)
        result = 1
    elif addr in (0x0229B7B4, 0x0229B854):
        stock_touch.append(addr)
        result = 0
    elif addr == 0x0229B8F8:
        refreshes.append(get(symbols['s_shop_page']))
        result = 0
    elif addr == 0x0206F054:
        selections.append(a)
        result = 0
    elif addr == 0x02071F9C:
        result = native
    elif addr == 0x0206F078:
        result = mode
    elif addr == 0x0206F060:
        result = selections[-1]
    elif addr == 0x02072228:
        u.mem_write(a+0x16, bytes(u.mem_read(b, 16)))
        result = 0
    elif addr == 0x0229631C:
        result = canvas
    elif addr == 0x02072170:
        u.mem_write(a, bytes(u.mem_read(b, 0x228)))
        result = 0
    elif addr == 0x02072138:
        result = a
    elif addr == 0x02072340:
        put(a + 0x217, b, 1)
        result = 0
    elif addr in (0x022979B4, 0x0229791C):
        native_saves.append((addr, a))
        result = 0
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0, result)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

u.hook_add(UC_HOOK_CODE, native_hook, begin=0x02000000, end=0x0229F99F)

def call(name, *args):
    for r, a in zip(registers, args):
        u.reg_write(r, a)
    u.reg_write(UC_ARM_REG_SP, 0x023F0000)
    u.reg_write(UC_ARM_REG_LR, ret | 1)
    u.emu_start(symbols[name] | 1, ret, count=1500000)
    assert u.reg_read(UC_ARM_REG_PC) == ret, name
    return u.reg_read(UC_ARM_REG_R0)

def turn(button):
    put(0x021F7E82, button, 2)
    call('hook_dp_shop_keys', menu)

def open_shop():
    call('hook_dp_shop_background', menu)
    call('hook_dp_shop_start', menu)
    assert call('hook_dp_shop_pattern', native, 7) == native

open_shop()
turn(0x200)
assert refreshes == [3]
for page in (3, 1, 2):
    if page == 1:
        turn(0x100)
        turn(0x100)
    elif page == 2:
        turn(0x100)
    for slot in range(8):
        call('hook_dp_shop_select', slot)
        assert selections[-1] == slot
        record = call('hook_dp_editor_pattern', native, slot)
        assert record != native and get(record) == 0
        u.mem_write(canvas, bytes([page * 8 + slot]) * 0x228)
        put(editor + 0xa1, page + slot, 1)
        assert call('hook_dp_editor_commit', 2, editor) == 0
        assert get(call('hook_dp_shop_pattern', native, slot)) == page * 8 + slot
        mode = 11
        name = f'Design {page}-{slot}'.encode().ljust(16,b'\0')
        name_buffer = canvas+0x300
        u.mem_write(name_buffer, name)
        assert call('hook_dp_name_read', native, (slot+1)%8) == native
        assert call('hook_dp_name_read', native, slot) != native
        call('hook_dp_name_write', native+0x200, name_buffer)
        assert bytes(u.mem_read(native+0x216,16)) == bytes(16)
        mode = 2

open_shop()
for page in range(1, 4):
    turn(0x100)
    for slot in range(8):
        record = call('hook_dp_shop_pattern', native, slot)
        assert get(record) == page * 8 + slot
        assert bytes(u.mem_read(record+0x216, 16)) == f'Design {page}-{slot}'.encode().ljust(16,b'\0')
# The gate must use the chosen page even if the native order maps to zero.
snapshot=bytes(u.mem_read(native,0x1148))
for page in range(1,4):
    open_shop()
    for _ in range(page): turn(0x100)
    for slot in range(8):
        drawing=bytes(u.mem_read(call('hook_dp_shop_pattern',native,slot),0x228))
        assert drawing[0]==page*8+slot
        call('hook_dp_shop_select',slot)
        assert call('hook_dp_flag_copy',9,0)==1
        assert bytes(u.mem_read(flag,0x228))==drawing
assert bytes(u.mem_read(native,0x1148))==snapshot
other=bytes([0xab])*0x228
u.mem_write(flag,other)
drop_write=True
call('hook_dp_shop_select',7)
assert call('hook_dp_flag_swap',9,0)==0
assert bytes(u.mem_read(flag,0x228))==other
drop_write=False
open_shop()
turn(0x200)
for expected in (drawing,other):
    call('hook_dp_shop_select',7)
    assert call('hook_dp_flag_swap',9,0)==1
    assert bytes(u.mem_read(flag,0x228))==expected
assert bytes(u.mem_read(native,0x1148))==snapshot
print('PASS: 24 flag copies, silent write failure, swap and restore without touching native slots.')
call('hook_dp_shop_select', 7)
u.mem_write(canvas, b'\x99' * 0x228)
fail_write = True
assert call('hook_dp_editor_commit', 2, editor) != 0
fail_write = False
open_shop()
turn(0x200)
assert get(call('hook_dp_shop_pattern', native, 7)) == 31
call('hook_dp_shop_select_native', 7)
assert call('hook_dp_editor_pattern', native, 7) == native
assert call('hook_dp_editor_commit', 2, editor) == 0
assert call('hook_dp_editor_commit', 3, editor) == 0
assert native_saves == [(0x022979B4, editor), (0x0229791C, editor)]
open_shop()
source_arrows = inventory_tiles[(0xd6-16)*32:(0xd6-16+8)*32]
remap = lambda a: 15 if a == 5 else a
assert uploads[-1] == bytes(remap(a&15) | (remap(a>>4)<<4) for a in source_arrows)
for x, first in ((1, 0x16a), (29, 0x16e)):
    assert [get(screen+2*(y*32+x+dx), 2) for y in (10, 11) for dx in (0, 1)] == [
        0x1000 | (first+i) for i in range(4)]

def touch(x, y, handler='hook_dp_shop_touch'):
    put(0x021F7E18, int(x is not None), 1)
    put(0x021F7E1C, int(x is not None), 1)
    put(0x021F2C98, x or 0, 1)
    put(0x021F2C94, y or 0, 1)
    call(handler, menu)

prior = len(refreshes)
touch(15, 88)
touch(15, 88)
touch(239, 88)  # dragging without releasing must not turn another page
assert refreshes[prior:] == [3] and not stock_touch
touch(None, None)
touch(239, 88, 'hook_dp_shop_touch_alt')
assert refreshes[prior:] == [3, 0]
touch(None, None, 'hook_dp_shop_touch_alt')
touch(40, 109)
assert stock_touch == [0x0229B7B4, 0x0229B854, 0x0229B7B4]

# The native initializer leaves this dialogue-result byte untouched. It must
# not disable the personal design bank when recycled memory is nonzero.
for stale_result in (1,7,255):
    touch(None,None)
    put(menu+0x6b9, stale_result, 1)
    open_shop()
    turn(0x200)
    assert get(symbols['s_shop_page']) == 3
    turn(0x100)
    assert get(symbols['s_shop_page']) == 0
    touch(None,None)
    touch(239,88)
    assert get(symbols['s_shop_page']) == 1
    touch(None,None)
    touch(15,88)
    assert get(symbols['s_shop_page']) == 0
linked = True
n = len(uploads)
open_shop()
touch(15, 88)
assert len(uploads) == n and get(symbols['s_shop_page']) == 0
linked = False
print('Shop arrows: inventory pixels in both shop tiles; touch direction, wrap and release; normal touch and other selectors unaffected.')
print('Shop: 4 pages; all 24 extra designs persist; failed writes preserve the previous design; native editor paths intact.')

# Recreate a legacy index with the old first drawing in its key. Verify
# interrupted migration, both headers, and all 24 drawings after reload.
def fnv(data,h=2166136261):
    for v in data:h=((h^v)*16777619)&0xffffffff
    return h
town=0x021DA9F8
stable=fnv(bytes(u.mem_read(town+2,10)))
legacy=fnv(bytes(u.mem_read(town+2,14)))
oldcard=card[:]
for off in (0x3aa10,0x3ac10):
    struct.pack_into('<I',card,off+4,legacy)
    for k,r in enumerate(card[off+400:off+496]):
        if not r:continue
        pos=0x3ae10+(r-1)*552
        struct.pack_into('<I',card,off+16+4*k,fnv(card[pos:pos+552],legacy^k))
    struct.pack_into('<I',card,off+12,fnv(card[off+16:off+512],fnv(card[off:off+12])))
put(symbols['s_af_loaded'],1)
put(symbols['s_af_identity'],stable)
put(symbols['s_af_legacy'],legacy)
u.mem_write(town+12,b'EDIT')
before=card[:]
drop_write=True
assert call('dp_before_save')==0 and before==card
drop_write=False
assert call('dp_before_save')==1
put(symbols['s_af_loaded'],0)
touch(None,None)
open_shop()
for page in range(1,4):
    turn(0x100)
    for slot in range(8):
        assert get(call('hook_dp_shop_pattern',native,slot))==page*8+slot
assert card[0x3ae10:]==oldcard[0x3ae10:]
print('PASS: edited first design, interrupted migration, 24 archived drawings unchanged.')
print('Names: all 24 archived designs retain their own name without changing the live design.')
