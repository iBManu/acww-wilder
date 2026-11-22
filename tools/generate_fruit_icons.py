"""Regenerate supplied lemon/fig icons in all eight native item palettes."""
from pathlib import Path
import re,ast,struct,os
from PIL import Image
root=Path(__file__).resolve().parent.parent
p=root/'src/heap/eu_exotic_icons.h';source=p.read_text();arrays=[]
for part in source.split('=')[1:]:
 body=re.sub(r'/\*.*?\*/','',part[:part.index(';')],flags=re.S)
 arrays.append(ast.literal_eval(body.replace('{','[').replace('}',']')))
sprites,inks=arrays
vanilla=Path(os.environ.get('ACWW_VANILLA_EXTRACTED',str(root.parent/'ADMP-extracted')))
pal=struct.unpack('<128H',(vanilla/'files/menu/icon/b_obj_itm.bpl').read_bytes())
rgb=lambda v:((v&31)*255//31,((v>>5)&31)*255//31,((v>>10)&31)*255//31)
colors=[[rgb(v) for v in pal[bank*16:(bank+1)*16]] for bank in range(8)]
nearest=lambda value,bank:min(range(1,16),key=lambda i:sum((a-b)**2 for a,b in zip(value,colors[bank][i])))
for row in inks:
 if len(row)==7:row.append([0]+[nearest(colors[0][row[0][j]],7) for j in range(1,len(row[0]))])
for k,name in [(0,'lemon2-small.png'),(6,'fig-small.png')]:
 im=Image.open(root/'tools/ui_sprites'/name).convert('RGBA');assert im.size==(16,16)
 q=im.convert('RGB').quantize(colors=15);palette=q.getpalette()
 indexed=[[0 if im.getpixel((x,y))[3]<128 else q.getpixel((x,y))+1 for x in range(16)] for y in range(16)]
 sprites[k]=[[row[x]|row[x+1]<<4 for x in range(0,16,2)] for row in indexed]
 for bank in range(8):inks[k][bank]=[0]+[nearest(palette[j*3:j*3+3],bank) for j in range(15)]
def carray(a):return '{'+','.join(carray(v) if isinstance(v,list) else str(v) for v in a)+'}'
p.write_text('/* Native-palette sprites; lemon and fig from supplied artwork. */\nstatic const u8 exotic_sprite[7][16][8]='+carray(sprites)+';\nstatic const u8 exotic_sprite_colors[7][8][16]='+carray(inks)+';\n')
