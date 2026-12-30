"""Repair preserves every byte except dangling markers and town checksums."""
import struct
from repair_missing_home_archive import repair,word_sum,BLOCK,CHECKSUM,MARK,STRIDE

original=bytearray(b'\xff'*0x40000)
for base in (0,BLOCK):
    original[base:base+BLOCK]=bytes((i*17+3)&255 for i in range(BLOCK))
    original[base]=0xC5;original[base+MARK]=0xE3
    struct.pack_into('<H',original,base+CHECKSUM,0)
    struct.pack_into('<H',original,base+CHECKSUM,(-word_sum(original[base:base+BLOCK]))&65535)
expected=bytes(original)
result=repair(original)
assert bytes(original)==expected and len(result)==0x80000
allowed={base+off for base in (0,BLOCK) for off in
         [MARK+STRIDE*i for i in range(5)]+[CHECKSUM,CHECKSUM+1]}
assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(original,result)))
assert result[0x40000:]==b'\xff'*0x40000
assert all(word_sum(result[b:b+BLOCK])==0 for b in (0,BLOCK))
assert repair(expected.ljust(0x80000,b'\xff'))==result
for pos in (0x2C000,0x2D700,0x40000,0x40800,0x4EFFF):
    damaged=bytearray(expected.ljust(0x80000,b'\xff'));damaged[pos]=0
    try:repair(damaged)
    except ValueError:pass
    else:raise AssertionError(f'Accepted nonempty archive at {pos:#x}')
damaged=bytearray(expected);damaged[20]^=1
try:repair(damaged)
except ValueError:pass
else:raise AssertionError('Accepted invalid native checksum')
try:repair(result)
except ValueError:pass
else:raise AssertionError('Accepted a town without a dangling archive')
print('PASS: repair scope, both town checksums, 256/512 equivalence, source preservation and refusal of nonempty/corrupt inputs.')
