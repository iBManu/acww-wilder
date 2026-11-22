"""Move EU bulletin paper past MenuTabs so both can be loaded together.

Only this overlay moves; its original range overlaps the inventory parent's
last 960 bytes. The new range still ends before the normal inventory child.
"""
import re,struct
def relocate_calendar(extracted):
    path=extracted/'arm9_overlays/ov113.bin'
    data=bytearray(path.read_bytes())
    base,delta=0x02295B20,0x2D00
    end=base+len(data)+128
    assert end+delta<=0x0229F9A0
    branches=0;pointers=0
    # Thumb BL and BLX pairs. Internal relative calls move with their code;
    # calls outside the paper retain their original absolute destination.
    for i in range(0,len(data)-3,2):
        hi,lo=struct.unpack_from('<HH',data,i)
        if hi&0xF800!=0xF000 or lo&0xF800 not in (0xF800,0xE800):continue
        value=((hi&2047)<<11)|(lo&2047)
        signed=value-(1<<22) if value&(1<<21) else value
        pc=base+i+4
        if lo&0xF800==0xE800:pc&=~3
        target=pc+signed*2
        assert 0x01FF0000<=target<0x02400000,(hex(base+i),hex(target))
        if not base<=target<end:
            value=(value-delta//2)&((1<<22)-1)
            struct.pack_into('<HH',data,i,0xF000|(value>>11),(lo&0xF800)|(value&2047))
            branches+=1
    for i in range(0,len(data)-3,4):
        value=struct.unpack_from('<I',data,i)[0]
        if base<=value<end:
            struct.pack_into('<I',data,i,value+delta);pointers+=1
    path.write_bytes(data)
    # Process class 0xA7 points at the paper's Profile in the ARM9 factory
    # table. Other overlays share this address range, so relocate only this
    # verified class entry, never every matching ARM9 word.
    arm_path=extracted/'arm9/arm9.bin';arm=bytearray(arm_path.read_bytes())
    at=0x020E2BF8-0x02000000
    assert struct.unpack_from('<I',arm,at)[0]==0x02297188
    struct.pack_into('<I',arm,at,0x02297188+delta);arm_path.write_bytes(arm)
    manifest=extracted/'arm9_overlays/overlays.yaml'
    text=manifest.read_text()
    match=re.search(r'(?m)^  - id: 113\n(?:(?!  - id:).|\n)*',text)
    block=match[0]
    for key in ('base_address','ctor_start','ctor_end'):
        block=re.sub(r'('+key+r': )(\d+)',lambda m:m[1]+str(int(m[2])+delta),block)
    block=re.sub(r"bss_size: 128", "bss_size: "+str(128+0x5500),block)
    assert end+delta+0x5500<=0x0229F9A0
    manifest.write_text(text[:match.start()]+block+text[match.end():])
    print(f'      Calendar relocation +0x2D00: {branches} external calls, {pointers} internal pointers')
