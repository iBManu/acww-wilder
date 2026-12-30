"""Localized selector labels and the base game's small bitmap font."""
from pathlib import Path
import struct
from PIL import Image
from calendar_files import native_font,ascii_text
from region_resources import languages,table_path,item_name_offset
LABELS={'ENG':('A: Equip','B: Cancel','Seeds'),'SPN':('A: Equipar','B: Volver','Semillas'),
'FRN':('A: Equiper','B: Retour','Graines'),'GER':('A: Ausruesten','B: Zurueck','Samen'),
'ITA':('A: Equipaggia','B: Indietro','Semi')}
def wheel_graphics(src):
    """Use the supplied slot and the native item/hand art, without a resident UI scene."""
    rgb=lambda v:tuple(((v>>s)&31)*255//31 for s in (0,5,10))+(255,)
    palette=struct.unpack('<128H',(src/'menu/icon/b_obj_itm.bpl').read_bytes())
    banks={13:0,14:1,15:0,16:0,17:0,18:1,19:2,20:1,21:0,22:1,23:0,24:1,25:5,26:1,179:1}
    data=(src/table_path(src,'item_info','ENG','always.bin')).read_bytes()
    images=[Image.open(Path(__file__).resolve().parents[1]/'assets/toolwheel/wheel-slot.png').convert('RGBA')]
    # The inventory's neutral pointing hand: native 16x16 OBJ cell at tile 8.
    raw=(src/'ab_all/ab_all_obj_ncg.bin').read_bytes()
    handpal=struct.unpack('<64H',(src/'ab_all/ab_all_obj_ncl.bin').read_bytes())
    hand=Image.new('RGBA',(32,32))
    for tile,ox,oy in ((8,2,0),):
        for y in range(16):
            for x in range(16):
                at=(tile+(y//8)*32+x//8)*32+y%8*4+x%8//2
                c=(raw[at]>>(4*(x%2)))&15
                if c:hand.putpixel((ox+x,oy+y),rgb(handpal[c]))
    images.append(hand)
    icons=[struct.unpack_from('<H',data,i*12+2)[0] for i in range(0x369,0x37c)]+[179,13]
    for icon in icons:
        raw=(src/f'menu/icon/icon{icon//16:02d}.bch').read_bytes()
        im=Image.new('RGBA',(16,16));bank=banks[icon]
        for y in range(16):
            for x in range(16):
                at=((y//8)*32+(icon%16)*2+x//8)*32+y%8*4+x%8//2
                c=(raw[at]>>(4*(x%2)))&15
                if c:im.putpixel((x,y),rgb(palette[bank*16+c]))
        images.append(im)
    atlas=Image.new('RGBA',(32,len(images)*32))
    for i,im in enumerate(images):atlas.alpha_composite(im,(0,i*32))
    # Reserve transparency, exact slot white and the outline/text colour.
    q=atlas.convert('RGB').quantize(colors=13);colors=q.getpalette()
    colors=[(255,255,255),(49,49,49)]+[tuple(colors[i*3:i*3+3]) for i in range(13)]
    pal=struct.pack('<16H',0,*[sum((c[k]>>3)<<(k*5) for k in range(3)) for c in colors])
    def pack(im):
        pixels=[]
        for r,g,b,a in im.getdata():
            pixels.append(0 if a<128 else 1+min(range(15),key=lambda j:sum((v-w)**2 for v,w in zip((r,g,b),colors[j]))))
        return bytes(pixels[i]|pixels[i+1]<<4 for i in range(0,len(pixels),2))
    return pal+b''.join(pack(im) for im in images)

def toolwheel_files(src,dst):
    graphics=wheel_graphics(src)
    for lang in languages(src):
        data=(src/table_path(src,'item_info',lang,'dma.bin')).read_bytes()
        offset=item_name_offset(src);labels=LABELS[lang]
        names=[data[i*20+offset:(i+1)*20].split(b'\0',1)[0].decode('latin1') for i in range(0x369,0x37C)]+[labels[2],'Brush']
        out=bytearray(native_font(src,'fontB'))
        for name in names:out.extend(ascii_text(name).encode('ascii')[:19].ljust(20,b'\0'))
        for label in labels:out.extend(ascii_text(label).encode('ascii')[:23].ljust(24,b'\0'))
        assert len(out)==1356
        out.extend(graphics)
        assert len(out)==5100
        rel=Path(f'menu/toolwheel/{lang}.bin');(dst/rel).parent.mkdir(parents=True,exist_ok=True);(dst/rel).write_bytes(out)
        yield rel
