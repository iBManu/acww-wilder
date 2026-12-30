"""Linked merchant calendar and atomic paid orders, EUR and USA Rev 1."""
import argparse,datetime,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root.parent/'arm-test-deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
p=argparse.ArgumentParser();p.add_argument('--region',choices=['eu','us1'],required=True)
region=p.parse_args().region
folder=root/('build' if region=='eu' else 'build/us1-port-compile')
symbols={n:int(a,16) for a,n in (l.split() for l in (folder/'heap.map').read_text().splitlines())}
if region=='eu':symbols.update({n:int(a,16) for a,n in (l.split() for l in (root/'build/payload.map').read_text().splitlines())})
else:symbols.update(json.loads((folder/'layout.json').read_text())['symbols'])
base=0x0229F9A0 if region=='eu' else json.loads((folder/'layout.json').read_text())['heap_base']
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000)
from arm_test_core import load_core
load_core(u,root,region)
u.mem_write(base,(folder/('extracted/arm9/hx_autoload.bin' if region=='eu' else 'heap.bin')).read_bytes())
stop,stack,clock,slots,wallet=0x023FF000,0x023F0000,0x023D0000,0x023D1000,0x023D2000
def call(name,*args):
    for r,v in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args):u.reg_write(r,v)
    u.reg_write(UC_ARM_REG_SP,stack);u.reg_write(UC_ARM_REG_LR,stop|1)
    u.emu_start(symbols[name]|1,stop,count=500000)
    assert u.reg_read(UC_ARM_REG_PC)==stop
    return u.reg_read(UC_ARM_REG_R0)
for year in (2000,2004,2024,2026,2027,2099):
    day=datetime.date(year,1,1)
    while day.year==year:
        for hour in (0,5,6,23):
            u.mem_write(clock,bytes((0,0,hour,day.day,day.month,year-2000,0,0)))
            effective=day-datetime.timedelta(days=hour<6)
            assert call('seed_visitor_wednesday',clock)==int(effective.weekday()==2),(day,hour)
        day+=datetime.timedelta(days=1)
print(f'PASS {region}: Wednesday visits, 06:00 rollover, leap days and year boundaries.')
def setup(items,money):
    u.mem_write(slots,b''.join(i.to_bytes(2,'little') for i in items));u.mem_write(wallet,money.to_bytes(4,'little'))
def items():return [int.from_bytes(u.mem_read(slots+i*2,2),'little') for i in range(15)]
def money():return int.from_bytes(u.mem_read(wallet,4),'little')
empty=0xFFF1
for count in range(1,10):
    for balance in (count*280-1,count*280,99999):
        setup([empty]*15,balance)
        answer=call('seed_visitor_purchase',slots,0,wallet,count)
        if balance<count*280:
            assert answer==0xFFFFFFFF and money()==balance and items()==[empty]*15
        else:
            assert answer==1 and money()==balance-count*280
            assert items()==[0x1660+count-1]+[empty]*14
setup([0x1667]+[0x1000]*14,99999);before=items()
assert call('seed_visitor_purchase',slots,0,wallet,2)==0 and items()==before and money()==99999
assert call('seed_visitor_purchase',slots,0,wallet,1)==1 and items()[0]==0x1668 and money()==99719
setup([empty]*15,99999)
assert call('seed_visitor_purchase',slots,0x3FFFFFFF,wallet,9)==0 and money()==99999 and items()==[empty]*15
for count in (0,10,0xFFFFFFFF):
    assert call('seed_visitor_purchase',slots,0,wallet,count)==0 and money()==99999
print(f'PASS {region}: exact 280-Bell prices, 1..9 quantities, insufficient money, full/locked pockets, stack merging and failure atomicity.')

# The quantity screen must preserve vanilla limits outside seed shopping.
import struct
pad=slots+0x100
bank=symbols['s_work_bank']
u.mem_write(bank,b'\0');u.mem_write(pad,b'\0'*32)
call('hook_public_bank_limits',pad,999,456,123)
assert struct.unpack('<3I',u.mem_read(pad+16,12))==(999,456,123)
u.mem_write(bank,b'\4')
call('hook_public_bank_limits',pad,999,456,123)
assert struct.unpack('<4I',u.mem_read(pad+12,16))==(1,9,9,0)
print(f'PASS {region}: seed keypad defaults to one, caps at nine, and leaves vanilla payments unchanged.')
