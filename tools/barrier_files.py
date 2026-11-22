"""Native design-button circles with small construction glyphs."""
from pathlib import Path
import struct

def barrier_files(src,dst):
 rel=Path('menu/desi/barriers.bch');out=bytearray()
 chars=(src/'menu/desi/b_myd_bg.bch').read_bytes()
 screen=(src/'menu/desi/b_myd_a_bg.bsc').read_bytes()
 base=[]
 for y in range(32):
  row=[]
  for x in range(32):
   cell=struct.unpack_from('<H',screen,((8+y//8)*32+5+x//8)*2)[0]
   tx=7-x%8 if cell&0x400 else x%8;ty=7-y%8 if cell&0x800 else y%8
   off=((cell&1023)-16)*32+ty*4+tx//2
   row.append(chars[off]>>((tx&1)*4)&15)
  # Retain the exact native ring; erase only the hat inside its pink field.
  inner=[x for x,c in enumerate(row) if c==7]
  if inner:
   for x in range(min(inner),max(inner)+1):row[x]=7
  base.append(row)
 for kind in range(3):
  p=[row[:] for row in base]
  def line(a,b,color=1):
   dx=b[0]-a[0];dy=b[1]-a[1];n=max(abs(dx),abs(dy))
   for i in range(n+1):p[a[1]+(dy*i//n if n else 0)][a[0]+(dx*i//n if n else 0)]=color
  def poly(points,color):
   for y in range(min(a[1] for a in points),max(a[1] for a in points)+1):
    for x in range(min(a[0] for a in points),max(a[0] for a in points)+1):
     inside=False
     for a,b in zip(points,points[1:]+points[:1]):
      if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
     if inside:p[y][x]=color
   for a,b in zip(points,points[1:]+points[:1]):line(a,b)
  if kind==0:
   poly([(8,14),(21,7),(23,8),(10,15)],4)
   poly([(6,24),(8,14),(10,15),(12,26)],5)
   poly([(10,15),(23,8),(26,20),(12,26)],4)
   line((23,10),(25,20),5)
  elif kind==1:
   poly([(8,14),(10,12),(12,13),(12,25),(9,26),(8,25)],5)
   poly([(20,9),(22,7),(24,8),(24,22),(22,23),(20,22)],5)
   line((22,10),(22,21),4);line((10,20),(10,24),4)
   poly([(8,17),(24,9),(24,12),(8,20)],4)
  else:
   for x in (7,12,17,22):
    y=14-(x-7)//2;bottom=26-(x-7)//3
    poly([(x,y),(x+1,y-2),(x+2,y),(x+2,bottom),(x,bottom+1)],4)
    line((x+2,y+1),(x+2,bottom),5)
  out.extend(p[y][x]|p[y][x+1]<<4 for ty in range(0,32,8) for tx in range(0,32,8) for y in range(ty,ty+8) for x in range(tx,tx+8,2))
 (dst/rel).write_bytes(out)
 return [rel]
