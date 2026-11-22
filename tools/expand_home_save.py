"""Expand a raw .sav or standard DeSmuME .dsv without modifying the source."""
import argparse,struct
from pathlib import Path
OLD,NEW=0x40000,0x80000
COOKIE=b'|-DESMUME SAVE-|'
def expand(data):
    if len(data) in (OLD,NEW):
        return data.ljust(NEW,b'\xff')
    if not data.endswith(COOKIE):raise ValueError('Expected a 256/512 KiB raw save or a standard DeSmuME save.')
    pos=len(data)-len(COOKIE)-24
    size,padded,kind,address,memory,version=struct.unpack_from('<6I',data,pos)
    if pos<padded:raise ValueError('Truncated DeSmuME save data.')
    if (size,padded,memory,version) not in [(OLD,OLD,OLD,0),(NEW,NEW,NEW,0)] or address!=3:
        raise ValueError('Unsupported DeSmuME footer; export raw backup memory first.')
    footer=bytearray(data[padded:]);where=pos-padded
    struct.pack_into('<6I',footer,where,NEW,NEW,6,3,NEW,0)
    return data[:size].ljust(NEW,b'\xff')+footer
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    if args.source.resolve()==args.output.resolve():parser.error('Choose a new output path; in-place conversion is forbidden.')
    result=expand(args.source.read_bytes())
    with args.output.open('xb') as f:f.write(result)
    assert args.output.read_bytes()==result
    print('Expanded save written and verified. Original unchanged:',args.source)
