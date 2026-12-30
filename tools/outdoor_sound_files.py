"""Expose original furniture effects through the resident sequence archive.
Original banks/waves stay untouched; native player 11 loads them on demand.
"""
from pathlib import Path
import struct

def u32(data,at):return struct.unpack_from('<I',data,at)[0]
def put(data,at,value):struct.pack_into('<I',data,at,value)
def finish(data):
    data.extend(bytes(-len(data)%4))
    put(data,8,len(data));put(data,20,len(data)-16)
    return bytes(data)

def outdoor_sound_files(src,dst):
    paths=list(src.glob('sound_data*.sdat'))
    if len(paths)!=1:raise ValueError('Expected one regional sound archive')
    path=paths[0];data=bytearray(path.read_bytes());info=u32(data,24);fat=u32(data,32)
    def record(kind,index):
        table=info+u32(data,info+8+kind*4)
        return info+u32(data,table+4+index*4)
    count=u32(data,fat+8)
    files=[bytes(data[u32(data,fat+12+i*16):u32(data,fat+12+i*16)+u32(data,fat+16+i*16)]) for i in range(count)]
    def get(kind,index):
        fid=u32(data,record(kind,index))&0xffffff
        return fid,bytearray(files[fid])
    arcid,arc=get(1,0);_,room=get(1,1)
    entries=u32(arc,28);assert entries in (210,469)
    start=u32(arc,24);newarc=arc[:32]+arc[32:32+entries*12]+bytearray(24)+arc[start:]
    put(newarc,24,start+24);put(newarc,28,entries+2)
    for i,(index,expected) in enumerate(((217,bytes.fromhex('8100395a32ff')),(220,bytes.fromhex('8102c9183c5028ff')))):
        entry=bytearray(room[32+index*12:44+index*12]);off=u32(entry,0)
        actual=room[u32(room,24)+off:u32(room,24)+off+len(expected)]
        if actual!=expected:raise ValueError('Unexpected native furniture sound sequence')
        sequence=bytearray(actual)
        # Player 11 already has native transient heaps outdoors. Let the SDK
        # load the original bank there, rather than enlarging the common bank
        # and its resident waveform dependencies (which silenced field cues).
        entry[9]=11
        put(entry,0,len(newarc)-(start+24))
        newarc[32+(entries+i)*12:44+(entries+i)*12]=entry;newarc.extend(sequence)
    files[arcid]=finish(newarc)
    # Repack the FILE block while keeping every original file ID/INFO record.
    block=u32(data,40);out=data[:block]+data[block:block+20]
    for i,blob in enumerate(files):
        out.extend(bytes(-len(out)%32));at=len(out);out.extend(blob)
        put(out,fat+12+i*16,at);put(out,fat+16+i*16,len(blob))
    out.extend(bytes(-len(out)%32));put(out,block+4,len(out)-block)
    put(out,44,len(out)-block);put(out,8,len(out))
    rel=Path(path.name);(dst/rel).write_bytes(out)
    yield rel
