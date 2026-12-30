"""Execute USA bridge funding and completion ARM code, without mocked APIs.

This checks the core transaction and terrain records, not the field UI/GPU.
"""
import json
import re
import struct
import sys
from datetime import date, timedelta
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root.parent / 'arm-test-deps'))
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

layout = json.loads((root/'build/us1-port-compile/layout.json').read_text(encoding='utf-8'))
symbols = {n: int(a,16) for a,n in (line.split() for line in
           (root/'build/us1-port-compile/heap.map').read_text().splitlines())}
u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
u.mem_map(0x02000000, 0x400000)
u.mem_write(layout['heap_base'], (root/'build/us1-port-compile/heap.bin').read_bytes())
regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
town, project, funding, preview, wallet = (0x02310000, 0x02313000, 0x02313100, 0x02313200, 0x02313300)
stack, stop = 0x023E0000, 0x023F0000

def put(address, value, size=4):
    u.mem_write(address, int(value).to_bytes(size, 'little'))

def get(address, size=4):
    return int.from_bytes(u.mem_read(address,size), 'little')

def call(name, *args):
    for reg,value in zip(regs,args): u.reg_write(reg,value)
    for i,value in enumerate(args[4:]): put(stack+4*i,value)
    u.reg_write(UC_ARM_REG_SP,stack)
    u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(symbols[name]|1, stop, count=1000000)
    assert u.reg_read(UC_ARM_REG_PC)==stop, (name,hex(u.reg_read(UC_ARM_REG_PC)))
    return u.reg_read(UC_ARM_REG_R0)

def reset(model):
    u.mem_write(town,bytes(36)+b'\xf1\xff'*4096)
    u.mem_write(project,bytes(24));u.mem_write(funding,bytes(12))
    put(town+7,model,1)
    put(wallet,50000)

def contribute(amount, day=100):
    return call('project_contribute',project,funding,town,0,0,day,wallet,amount)

source = (root/'src/heap/eu_bridge_acres.inc').read_text(encoding='utf-8')
source = re.sub(r'/\*.*?\*/', '', source, flags=re.S)
values = [int(x,0) for x in re.findall(r'0x[0-9A-Fa-f]+|\b\d+\b',source)]
assert len(values)%20==0
for offset in range(0,len(values),20):
    plain, bridge, icon, kind, *bits = values[offset:offset+20]
    marker = next(t for t in range(256) if bits[t//32]>>(t%32)&1)
    blocked = [t for t in range(256) if bits[8+t//32]>>(t%32)&1]
    reset(plain)
    assert call('project_issue',project,town,1)==0
    assert call('project_issue',project,town,1)==5
    x,z = 16+marker%16,16+marker//16
    assert call('project_put',project,x,z)==1
    assert call('project_preview',project,town,x,z,0,0,preview)==0
    u.mem_write(funding,bytes(u.mem_read(preview,8)))
    put(funding+10,1,1)
    original = bytes(u.mem_read(town,0x2024))
    assert contribute(12345)==0
    assert get(wallet)==37655 and get(funding+8,2)==12345
    assert bytes(u.mem_read(town,0x2024))==original and get(project,1)==0
    put(wallet,10)
    before = bytes(u.mem_read(project,24))+bytes(u.mem_read(funding,12))
    assert contribute(100)==4 and get(wallet)==10
    assert before==bytes(u.mem_read(project,24))+bytes(u.mem_read(funding,12))
    put(wallet,37655)
    # A newly placed immovable object must reject the final payment atomically.
    put(town+36+2*blocked[0],0x1518,2)
    assert contribute(40000)==3
    assert get(wallet)==37655 and get(funding+8,2)==12345 and get(funding+10,1)==1
    put(town+36+2*blocked[0],0xfff1,2)
    # An overpayment is capped to the remaining balance.
    assert contribute(40000)==0
    assert get(wallet)==10000 and get(funding+8,2)==40000 and get(funding+10,1)==2
    assert get(project,1)==0xb6 and get(project+4)==101
    assert call('urban_finish',town,project,100)==6 and get(town+7,1)==plain
    put(town+36+2*blocked[0],2,2)  # removable tree in the eventual footprint
    assert call('urban_finish',town,project,101)==0
    assert get(town+7,1)==bridge and get(project,1)==0
    assert get(town+36+2*blocked[0],2)==0xfff1
    assert call('urban_finish',town,project,102)==6
    # Demolition must retain at least two bridges and never charge Bells.
    assert call('urban_preview',town,7,marker,1,preview)==2
    put(town+8,bridge,1);put(town+9,bridge,1)
    assert call('urban_preview',town,7,marker,1,preview)==0
    assert call('urban_schedule',town,preview,110,wallet,project)==0
    assert get(wallet)==10000
    # Revalidate the minimum at completion too, even if another bridge vanished.
    put(town+9,plain,1)
    pending = bytes(u.mem_read(project,24))
    terrain = bytes(u.mem_read(town,0x2024))
    assert call('urban_finish',town,project,111)==2
    assert bytes(u.mem_read(project,24))==pending
    assert bytes(u.mem_read(town,0x2024))==terrain and get(wallet)==10000
    put(town+9,bridge,1)
    assert call('urban_finish',town,project,111)==0
    assert call('urban_bridge_count',town)==2
    assert call('project_issue',project,town,2)==2
clock = wallet+0x100
for stamp in (date(2023,12,31),date(2024,2,28),date(2024,2,29),
              date(2024,12,31),date(2025,2,28),date(2026,11,23),
              date(2026,12,31),date(2027,2,28),date(2028,2,28)):
    for current in (stamp,stamp+timedelta(days=1)):
        expected = (current-date(2000,1,1)).days+3
        for hour,ordinal in ((5,expected-1),(6,expected),(23,expected)):
            u.mem_write(clock,bytes((0,0,hour,current.day,current.month,current.year-2000,0,0)))
            assert call('project_day',clock)==ordinal,(current,hour)
u.mem_write(clock,bytes(8))
assert call('project_day',clock)==0
print(f'PASS: USA ARM bridge core, {len(values)//20} terrain variants; partial/capped payments, atomic refusal, next-day construction, vegetation clearing, free demolition/minimum two and 6am/month/year/leap-day boundaries.')
