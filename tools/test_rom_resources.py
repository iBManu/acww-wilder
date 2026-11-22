"""Verify every modified NitroFS resource is physically present in the ROM."""
import struct
from pathlib import Path
root=Path(__file__).resolve().parent.parent
rom=(root/'build/acww_plus_release.nds').read_bytes()
fo,fs,fa,_=struct.unpack_from('<4I',rom,0x40)
fnt=rom[fo:fo+fs];files={}
def walk(directory,path):
 offset,file_id,_=struct.unpack_from('<IHH',fnt,(directory&4095)*8)
 while fnt[offset]:
  n=fnt[offset];offset+=1
  name=fnt[offset:offset+(n&127)].decode();offset+=n&127
  if n&128:
   child=struct.unpack_from('<H',fnt,offset)[0];offset+=2;walk(child,path+name+'/')
  else:
   start,end=struct.unpack_from('<II',rom,fa+8*file_id)
   files[path+name]=rom[start:end];file_id+=1
walk(0xf000,'')
modified=(root/'build/files_modified.txt').read_text().splitlines()
for name in modified:
 assert name in files,name+' missing from FNT'
 expected=(root/'build/extracted/files'/name).read_bytes()
 assert files[name]==expected,name+' missing or incorrect FAT contents'
print('PASS:',len(modified),'modified resources match ROM NitroFS byte for byte.')
