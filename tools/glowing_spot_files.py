"""Build the golden mark and open-hole atlas from the supplied PNG sprites."""
from pathlib import Path
import struct
from analysis.nitro_tex import find_tex0,dict_names
from PIL import Image

def glowing_spot_files(src:Path,dst:Path):
 donor=(dst/'npc_sp/model/worksgyroid.nsbmd').read_bytes()
 u16=lambda b,a:struct.unpack_from('<H',b,a)[0]
 u32=lambda b,a:struct.unpack_from('<I',b,a)[0]
 def mdl0(b):
  at=u32(b,16);return bytearray(b[at:at+u32(b,at+4)])
 def model_at(d):return u32(d,u16(d,14)+12)
 mdl=mdl0(donor)
 a=model_at(mdl)
 start,end=u32(mdl,a+4),u32(mdl,a+8)
 # Draw only the root node, rather than the gyroid's articulated bones.
 sbc=bytes.fromhex('0600000002000103000400050001')
 assert len(sbc)<=end-start
 mdl[a+start:a+end]=sbc+bytes(end-start-len(sbc))
 atlas=Image.new('RGBA',(64,32))
 for i,name in enumerate(('glowing_mark.png','glowing_hole.png')):
  image=Image.open(Path(__file__).resolve().parent/'glowing_sprites'/name).convert('RGBA')
  assert image.size==(32,32)
  atlas.alpha_composite(image,(i*32,0))
 tex=atlas_texture(donor,atlas)
 header=bytearray(donor[:16]);struct.pack_into('<IHH',header,8,24+len(mdl)+len(tex),16,2)
 path=Path('fg/glowing.nsbmd')
 (dst/path).write_bytes(header+struct.pack('<II',24,24+len(mdl))+mdl+tex)
 return [path]


def atlas_texture(donor,atlas):
 """Retain the native binding dictionary while replacing texture and palette."""
 width,height=atlas.size
 assert width>=8 and height>=8 and width&(width-1)==0 and height&(height-1)==0
 q=atlas.convert('RGB').quantize(colors=15);pal=q.getpalette()
 pixels=[0 if atlas.getpixel((x,y))[3]<128 else q.getpixel((x,y))+1 for y in range(height) for x in range(width)]
 texels=bytes(pixels[i]|pixels[i+1]<<4 for i in range(0,len(pixels),2))
 palette=struct.pack('<16H',0,*[sum((pal[n*3+c]>>3)<<(5*c) for c in range(3)) for n in range(15)])
 u16=lambda b,a:struct.unpack_from('<H',b,a)[0]
 u32=lambda b,a:struct.unpack_from('<I',b,a)[0]
 tx=find_tex0(donor);tex=bytearray(donor[tx:tx+u32(donor,tx+4)])
 end=max(u16(tex,14)+u16(tex,u16(tex,14)+2),u32(tex,52)+u16(tex,u32(tex,52)+2))
 header=tex[:end];header.extend(bytes(-len(header)%8));data_at=len(header)
 for _,off in dict_names(header,u16(header,14)):
  struct.pack_into('<II',header,off,((width.bit_length()-4)<<20)|((height.bit_length()-4)<<23)|(3<<26)|(1<<29),0)
 for _,off in dict_names(header,u32(header,52)):struct.pack_into('<HH',header,off,0,0)
 struct.pack_into('<H',header,12,len(texels)//8);struct.pack_into('<I',header,20,data_at)
 struct.pack_into('<H',header,28,0);struct.pack_into('<II',header,36,data_at+len(texels),data_at+len(texels))
 struct.pack_into('<H',header,48,len(palette)//8);struct.pack_into('<I',header,56,data_at+len(texels))
 tex=header+texels+palette;struct.pack_into('<I',tex,4,len(tex));return tex
