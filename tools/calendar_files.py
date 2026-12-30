from region_resources import languages, table_path
"""Native bulletin-board buttons and fonts for the read-only calendar.

All artwork and glyphs are taken from the owner's ADMP ROM at build time.
Editable captions are in translations/calendar.csv.
"""
import csv,re,struct,unicodedata
from pathlib import Path
import bmg_tool

FONT_A=96*33
FONT_B=96*9
FONT_BYTES=FONT_A+FONT_B
TEXT_BYTES=150*16+42*32
BUTTON_FIRST=320
BUTTON_BYTES=6*18*32
RESOURCE_SIZE=FONT_BYTES+TEXT_BYTES+BUTTON_BYTES+6*32

def ascii_text(text):
    text=unicodedata.normalize('NFKD',text).encode('ascii','ignore').decode()
    if any(not 32<=ord(c)<127 for c in text):
        raise ValueError(f'Unsupported calendar text: {text!r}')
    return text

def native_font(src,name):
    p=src/'font'
    count,w,h=struct.unpack('<IHH',bmg_tool.unwrap((p/f'{name}_head.bin').read_bytes()))
    attrs=bmg_tool.unwrap((p/f'{name}_attr.bin').read_bytes())
    image=bmg_tool.unwrap((p/f'{name}_img.bin').read_bytes())
    glyphs={struct.unpack_from('<H',attrs,i*4)[0]:i for i in range(count)}
    out=bytearray()
    for code in range(32,128):
        i=glyphs.get(code,glyphs[ord('?')]);width=attrs[i*4+2]
        assert width<=w
        out.append(width)
        out.extend(image[i*w*h//8:(i+1)*w*h//8])
    assert len(out)==96*(1+w*h//8)
    return out

def native_button(src,font,caption):
    # The original Post button: retain every outline/shadow/gradient pixel,
    # remove only color 15 (its baked lettering), then add the native font.
    base=src/'menu/bbs'
    screen=bmg_tool.unwrap((base/'b_bbs.bsc').read_bytes())
    tiles=bmg_tool.unwrap((base/'b_bbs.bch').read_bytes())
    pixels=[]
    for y in range(24):
        row=[]
        for x in range(48):
            tx,ty=x%8,y%8
            tile=struct.unpack_from('<H',screen,2*((20+y//8)*32+16+x//8))[0]
            if tile&1024:tx=7-tx
            if tile&2048:ty=7-ty
            address=((tile&1023)-16)*32+ty*4+tx//2
            value=tiles[address]>>((tx&1)*4)&15
            row.append(10 if value==15 else value)
        pixels.append(row)
    width=sum(font[(ord(c)-32)*9] for c in caption)
    if width>36:raise ValueError(f'Calendar button caption is wider than 36px: {caption!r}')
    pen=(48-width)//2
    for c in caption:
        glyph=font[(ord(c)-32)*9:(ord(c)-31)*9]
        for y,row in enumerate(glyph[1:]):
            for x in range(glyph[0]):
                if row&(128>>x):pixels[y+9][pen+x]=15
        pen+=glyph[0]
    out=bytearray()
    for ty in range(3):
        for tx in range(6):
            for y in range(8):
                out.extend(pixels[ty*8+y][tx*8+x] | pixels[ty*8+y][tx*8+x+1]<<4 for x in range(0,8,2))
    return out

def calendar_files(src:Path,dst:Path):
    with (Path(__file__).resolve().parent.parent/'translations/calendar.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==42
    with (Path(__file__).resolve().parent.parent/'translations/visited_towns.csv').open(encoding='utf-8-sig',newline='') as f:
        towns=list(csv.DictReader(f))
    assert len(towns)==6
    with (Path(__file__).resolve().parent.parent/'translations/calendar_buttons.csv').open(encoding='utf-8-sig',newline='') as f:
        navigation=list(csv.DictReader(f))
    assert len(navigation)==3
    a=native_font(src,'fontA');b=native_font(src,'fontB')
    paths=[]
    for lang in languages(src):
        labels=bytearray();captions=[]
        for row in rows:
            text=ascii_text(row[lang]);limit=int(row['max_chars'])
            if not 0<len(text)<=limit<=31:raise ValueError(f"Calendar {lang} label {row['key']} exceeds {limit} characters")
            captions.append(text);labels.extend(text.encode('ascii').ljust(32,b'\0'))
        out=a+b
        names=bmg_tool.Bmg(src/f'script/{lang}/string/st_npc_name.bmg')
        assert len(names.msgs)==150
        for message,_ in names.msgs:
            text=ascii_text(re.sub(r'\{[^}]*\}', '', bmg_tool.render(message))).encode('ascii')
            assert len(text)<=15
            out.extend(text.ljust(16,b'\0'))
        out.extend(labels)
        for text in [captions[1],captions[7],captions[0]]+[ascii_text(row[lang]) for row in navigation]:
            out.extend(native_button(src,b,text))
        for row in towns:
            text=ascii_text(row[lang]);assert 0<len(text)<=31
            out.extend(text.encode('ascii').ljust(32,b'\0'))
        assert len(out)==RESOURCE_SIZE
        rel=Path(f'menu/bbs/cal{lang}.bin');(dst/rel).parent.mkdir(parents=True,exist_ok=True)
        (dst/rel).write_bytes(out);paths.append(rel)
        if lang=='ENG':
            rel=Path('menu/bbs/calendar.bin');(dst/rel).write_bytes(out);paths.append(rel)
    rel=Path('menu/tag/obj1.bch')
    bar=bytearray((src/rel).read_bytes())
    assert not any(bar[24*32:32*32]+bar[56*32:64*32])
    def pixel(x,y,color):
        address=((y//8)*32+24+x//8)*32+(y%8)*4+(x%8)//2
        shift=(x&1)*4;bar[address]=(bar[address]&~(15<<shift))|(color<<shift)
    # Preserve the supplied artwork in its own RGB555 palette; never quantize to vanilla colors.
    from PIL import Image
    artwork=Path(__file__).resolve().parent/'ui_sprites'
    colors=sorted({rgb[:3] for name in ('calendar','storage') for variant in (1,2)
                   for rgb in Image.open(artwork/f'{name}-{variant}.png').convert('RGBA').getdata() if rgb[3]>=128})
    assert len(colors)<=15
    native=[0]+[(r>>3)|((g>>3)<<5)|((b>>3)<<10) for r,g,b in colors]
    extra=Path('menu/tag/extra.bpl');(dst/extra).write_bytes(struct.pack('<16H',*(native+[0]*(16-len(native)))));paths.append(extra)
    for name,variant,offset in (("calendar",1,0),("calendar",2,0),("storage",1,32),("storage",2,32)):
        image=Image.open(Path(__file__).resolve().parent/f'ui_sprites/{name}-{variant}.png').convert('RGBA')
        assert image.size==(24,16)
        pixels=[]
        for y in range(16):
            row=[]
            for x in range(24):
                red,green,blue,alpha=image.getpixel((x,y))
                color=0 if alpha<128 else colors.index((red,green,blue))+1
                row.append(color)
                if variant==2:pixel(offset+x,y,color)
            pixels.append(row)
        tiles=bytes(pixels[y][x]|pixels[y][x+1]<<4 for ty in (0,8) for tx in (0,8,16)
                    for y in range(ty,ty+8) for x in range(tx,tx+8,2))
        extra=Path(f'menu/tag/{name}{variant}.bin');(dst/extra).write_bytes(tiles);paths.append(extra)
    (dst/rel).write_bytes(bar);paths.append(rel)
    return paths
