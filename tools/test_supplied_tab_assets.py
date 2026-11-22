from pathlib import Path
import struct,os
from PIL import Image
root=Path.cwd(); files=root/'build/extracted/files'; supplied=Path(os.environ.get('ACWW_TAB_SPRITES',str(root/'tools/ui_sprites')))
pal=struct.unpack('<16H',(files/'menu/tag/extra.bpl').read_bytes())
for name in ('calendar','storage'):
 for variant in (1,2):
  filename=f'{name}-{variant}.png';source=Image.open(supplied/filename).convert('RGBA');local=Image.open(root/'tools/ui_sprites'/filename).convert('RGBA')
  assert source.size==(24,16) and source.tobytes()==local.tobytes()
  tiles=(files/f'menu/tag/{name}{variant}.bin').read_bytes()
  for y in range(16):
   for x in range(24):
    tile=(y//8)*3+x//8;value=tiles[tile*32+(y%8)*4+(x%8)//2];index=(value>>((x&1)*4))&15
    r,g,b,a=source.getpixel((x,y));expected=(r>>3)|((g>>3)<<5)|((b>>3)<<10)
    assert (index==0) if a<128 else (index!=0 and pal[index]==expected)
print('PASS all four supplied 24x16 tab sprites retain every opaque RGB555 pixel and transparency.')
