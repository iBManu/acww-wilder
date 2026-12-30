"""Repair only the narrow case of an entirely missing Wilder home archive.

The original town/residents/design bank are preserved. Missing archive contents
cannot be recovered: public projects, attic furniture and expanded storage
metadata are reset. Refuses any nonempty archive slot or invalid town checksum.
Always writes a new file; keep the original and any flashcart backups.
"""
import argparse
import struct
from pathlib import Path
from expand_home_save import expand

BLOCK=0x15FE0
CHECKSUM=0x15FDC
MARK=0xE9A7
STRIDE=0x450
SLOTS=(0x2C000,0x2C800,0x2D000,0x40000,0x45000,0x4A000)

def word_sum(data):return sum(struct.unpack('<%dH'%(len(data)//2),data))&0xFFFF

def repair(data):
    if len(data) not in (0x40000,0x80000):
        raise ValueError('Expected a raw 256/512 KiB .sav.')
    result=bytearray(expand(data))
    for address in SLOTS:
        size=0x800 if address<0x40000 else 0x5000
        if result[address:address+size] != b'\xff'*size:
            raise ValueError('An archive slot contains data; recover it before resetting anything.')
    for base in (0,BLOCK):
        town=result[base:base+BLOCK]
        if town[0]!=0xC5 or word_sum(town):
            raise ValueError('Expected two valid EUR town copies; no repair performed.')
        if not 0xE3<=town[MARK]<=0xE5:
            raise ValueError('This town does not reference a missing expanded archive.')
    for base in (0,BLOCK):
        for i in range(5):result[base+MARK+STRIDE*i]=0
        struct.pack_into('<H',result,base+CHECKSUM,0)
        struct.pack_into('<H',result,base+CHECKSUM,(-word_sum(result[base:base+BLOCK]))&0xFFFF)
        assert word_sum(result[base:base+BLOCK])==0
    return bytes(result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    if a.source.resolve()==a.output.resolve():p.error('Choose a new output file.')
    result=repair(a.source.read_bytes())
    with a.output.open('xb') as f:f.write(result)
    assert a.output.read_bytes()==result
    print('Wrote repaired 512 KiB copy. Original unchanged. Missing archive contents were not recovered.')
