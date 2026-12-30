/* Town-grid barriers: no separate save archive or per-segment allocation. */
#include "heap/eu_barriers.h"
#include "heap/eu_public_projects.h"
#define BF(a,t) ((t)((a)|1))
static int s_bx,s_bz;
static u32 *s_bdl;
static u32 s_bheap;
static unsigned s_bn;
static unsigned s_bstart,s_bcursor,s_bnext;
static struct {unsigned key,start,words;} s_bcache[8];
int barrier_is(unsigned code) {return code>=BARRIER_FIRST && code<BARRIER_FIRST+BARRIER_COUNT && (code-BARRIER_FIRST)%BARRIER_PATTERNS<56;}
u16 barrier_code(unsigned type,unsigned pattern,unsigned orientation) {
 return type<3 && pattern<56 && orientation<2 ?
  (u16)(BARRIER_FIRST+((type*2+orientation)*BARRIER_PATTERNS)+pattern) : ITEM_EMPTY;
}
static u16 *barrier_cell(int x,int z) {
 if(x<16 || x>=80 || z<16 || z>=80) return 0;
 return &PROJECT_TOWN->items[((z>>4)-1)*4+(x>>4)-1][(z&15)*16+(x&15)];
}
static int barrier_matches(unsigned a,unsigned b) {
 unsigned x=a-BARRIER_FIRST,y=b-BARRIER_FIRST;
 return barrier_is(a) && barrier_is(b) && x/(BARRIER_PATTERNS*2)==y/(BARRIER_PATTERNS*2) && x%BARRIER_PATTERNS==y%BARRIER_PATTERNS;
}
unsigned barrier_connections(unsigned code,int x,int z) {
 static const s8 dx[4]={0,1,0,-1},dz[4]={-1,0,1,0};
 unsigned i,mask=0;u16 *p;
 for(i=0;i<4;i++) {p=barrier_cell(x+dx[i],z+dz[i]);if(p && barrier_matches(code,*p)) mask|=1u<<i;}
 if(!mask) mask=((code-BARRIER_FIRST)/BARRIER_PATTERNS)&1 ? 10 : 5;
 return mask;
}
int barrier_change(int x,int z,unsigned next) {
 u16 *p=barrier_cell(x,z);unsigned i,n=0;
 if(!p || !barrier_is(next)) return 0;
 if(barrier_matches(*p,next)) next=ITEM_EMPTY;
 else if(!barrier_is(*p)) {
  /* Revalidate the native terrain and occupancy at the animation's impact. */
  int tile[2];tile[0]=x;tile[1]=z;
  if(*p!=ITEM_EMPTY && (unsigned)(*p-0xA7)>=32 && (unsigned)(*p-0xE00)>=24) return 0;
  if(!BF(0x02030FD4,int (*)(int,int,int,int,int))(x,z,x,z,1) ||
      BF(0x0204547C,int (*)(const int *,int))(tile,0)>=0) return 0;
  for(i=0;i<4096;i++) if(barrier_is(((u16 *)PROJECT_TOWN->items)[i])) n++;
  if(n>=BARRIER_LIMIT) return 0;
 }
 BF(0x02220304,void (*)(int,int,u16,int))(x,z,(u16)next,0);
 return 1;
}
void barrier_position(int x,int z) {s_bx=x;s_bz=z;}
void barrier_free(void) {unsigned i;if(s_bdl) FN_HEAP_FREE(s_bheap,s_bdl);s_bdl=0;s_bcursor=s_bnext=0;for(i=0;i<8;i++) s_bcache[i].words=0;}
static void bw(u32 w) {
 /* Never write past the reserved display list, even if a future shape
    emits more vertices than its estimate. Reject it at the final count. */
 if(s_bn<s_bcursor-s_bstart) s_bdl[s_bstart+s_bn]=w;
 s_bn++;
}
static int wall_cell(unsigned mask,int x,int z) {
 return (x==1 && z==1) || (x==1 && z==0 && (mask&1)) ||
  (x==2 && z==1 && (mask&2)) || (x==1 && z==2 && (mask&4)) ||
  (x==0 && z==1 && (mask&8));
}
/* Emit the boundary of a connected wall, rather than intersecting boxes.
   The matching bottom/top grids give bevelled sides without coplanar seams. */
static void wall_quad(unsigned f,int x0,int z0,int x1,int z1,int tx0,int tz0,int tx1,int tz1,unsigned height) {
 static const u8 face[6][4]={{0,1,3,2},{4,6,7,5},{0,4,5,1},{2,3,7,6},{0,2,6,4},{1,5,7,3}};
 static const u16 shade[6]={0x6F7B,0x6318,0x4210,0x7FFF,0x56B5,0x6B5A};
 unsigned v;bw(0x20);bw(shade[f]);
 for(v=0;v<4;v++) {
  /* The native path's front face winds -X,-Z -> -X,+Z -> +X,+Z.
     Walls need the same outward winding; inward faces are culled and make
     the camera see through to the opposite side. Keep fence UV/order intact. */
  unsigned c=face[f][height&0x80000000u?v:3-v];int bx=c&1?x1:x0,bz=c&4?z1:z0;
  int x=c&2?(c&1?tx1:tx0):bx,z=c&2?(c&4?tz1:tz0):bz,y=c&2?(height&65535):(height&0x80000000u?(height>>16)&32767:16);
  unsigned u=(unsigned)(((f==4 || f==5)?bz:bx)+4096)>>4;
  unsigned t=f==3?(unsigned)(bz+4096)>>4:(c&2?0:512);
  if(height&0x80000000u) {u=(v==1 || v==2)?512:0;t=v>=2?512:0;}
  if(!(v&1)) bw(0x23222322); /* Two TEXCOORD/VTX_16 pairs, no padding NOPs. */
  bw(u|(t<<16));bw((x&65535u)|((y&65535u)<<16));bw(z&65535u);
 }
}
static void wall_box(int x0,int z0,int x1,int z1,int tx0,int tz0,int tx1,int tz1,unsigned height) {
 unsigned f;for(f=0;f<6;f++) if(f!=2) wall_quad(f,x0,z0,x1,z1,tx0,tz0,tx1,tz1,height);
}
static void barrier_box(int x0,int y0,int z0,int x1,int y1,int z1) {
 wall_box(x0,z0,x1,z1,x0,z0,x1,z1,0x80000000u|((unsigned)y0<<16)|y1);
}
static void wall_body(unsigned mask,unsigned ends) {
 int b[4],t[4],x,z;
 if(mask==5) {wall_box(-900,ends&1?-2296:-4096,900,ends&4?2296:4096,-350,ends&1?-2296:-4096,350,ends&4?2296:4096,5000);return;}
 if(mask==10) {wall_box(ends&8?-2296:-4096,-900,ends&2?2296:4096,900,ends&8?-2296:-4096,-350,ends&2?2296:4096,350,5000);return;}
 b[0]=-4096;b[1]=-900;b[2]=900;b[3]=4096;
 t[0]=-4096;t[1]=-350;t[2]=350;t[3]=4096;
 for(z=0;z<3;z++) for(x=0;x<3;x++) if(wall_cell(mask,x,z)) {
  static const u8 sides[5]={3,0,1,4,5};
  static const s8 dx[5]={0,0,0,-1,1},dz[5]={0,-1,1,0,0};
  unsigned f;for(f=0;f<5;f++) if(!f || !wall_cell(mask,x+dx[f],z+dz[f]))
   wall_quad(sides[f],b[x],b[z],b[x+1],b[z+1],t[x],t[z],t[x+1],t[z+1],5000);
 }
}
static void barrier_arm(unsigned type,unsigned dir) {
 int x0=-400,x1=400,z0=-400,z1=400;unsigned j;
 if(dir==0) z0=-4096;else if(dir==1) x1=4096;else if(dir==2) z1=4096;else x0=-4096;
 if(type==1) {
  barrier_box(x0,2200,z0,x1,2800,z1);barrier_box(x0,4500,z0,x1,5100,z1);
 } else {
  for(j=1;j<=2;j++) {
   int p=(int)j*1800;if(dir==0 || dir==3) p=-p;
   if(dir&1) barrier_box(p-150,16,-150,p+150,6200,150);
   else barrier_box(-150,16,p-150,150,6200,p+150);
  }
  barrier_box(x0,4300,z0,x1,4550,z1);
 }
}
int barrier_prepare(void *model,unsigned code,void **saved_shape,u32 *saved) {
 u8 *shapes,*info,*shape,*materials,*material;unsigned type,mask,ends=0,key,i,faces,needed,slot;
 if(!model || !barrier_is(code)) return 0;
 /* The SDK's path model has one shape; reuse its texture binding and world matrix. */
 shapes=(u8 *)model+*(u32 *)((u8 *)model+12);
 if(shapes[1]!=1) return 0;
 info=shapes+*(u16 *)(shapes+6);shape=shapes+*(u32 *)(info+4);
 if(!s_bdl) {
  s_bheap=*FIELD_HEAP_PTR_ADDR;
  if(!s_bheap || FN_HEAP_ALLOCATABLE(s_bheap,4)<0x6000) return 0;
  s_bdl=FN_HEAP_ALLOC(s_bheap,0x2000);if(!s_bdl) return 0;
 }
 type=(code-BARRIER_FIRST)/(2*BARRIER_PATTERNS);mask=barrier_connections(code,s_bx,s_bz);
 if(!type) {
  if(mask==1 || mask==2 || mask==4 || mask==8) mask|=(mask<<2 | mask>>2)&15;
  for(i=0;i<4;i++) if(mask&(1u<<i)) {
   u16 *p=barrier_cell(s_bx+(i==1)-(i==3),s_bz+(i==2)-(i==0));
   if(!p || !barrier_matches(code,*p)) ends|=1u<<i;
  }
 }
 key=type|(mask<<2)|(ends<<6);
 /* Cache several variants inside the SAME 8 KiB buffer. A one-entry cache
    thrashes every frame when walls, fences and railings are mixed. */
 for(i=0;i<8;i++) if(s_bcache[i].words && s_bcache[i].key==key) {
  s_bstart=s_bcache[i].start;s_bn=s_bcache[i].words;goto ready;
 }
 faces=5;
 for(i=0;i<4;i++) {
  if(!type) {if(ends&(1u<<i)) faces+=5;if(mask!=5 && mask!=10 && (mask&(1u<<i))) faces+=3;}
  else if(mask&(1u<<i)) faces+=type==1 ? 10 : 15;
 }
 needed=faces*16+3;
 if(needed>0x800) return 0;
 if(s_bcursor+needed>0x800) s_bcursor=0;
 s_bstart=s_bcursor;s_bcursor+=needed;
 for(i=0;i<8;i++) if(s_bcache[i].words && s_bcache[i].start<s_bcursor &&
       s_bstart<s_bcache[i].start+s_bcache[i].words) s_bcache[i].words=0;
 s_bn=0;bw(0x40);bw(1);
 if(!type) {
  wall_body(mask,ends);
  for(i=0;i<4;i++) if(ends&(1u<<i)) {
    int a=i==1 ? 2296 : i==3 ? -4096 : -900;
    int b=i==0 ? -4096 : i==2 ? 2296 : -900;
    wall_box(a,b,a+1800,b+1800,a,b,a+1800,b+1800,5600);
  }
 } else barrier_box(-400,16,-400,400,6600,400);
 if(type) for(i=0;i<4;i++) if(mask&(1u<<i)) barrier_arm(type,i);
 bw(0x41);
 if(s_bn!=needed) return 0;
 ((void (*)(void *,u32))0x02117994)(s_bdl+s_bstart,s_bn*4);
 slot=s_bnext++&7;s_bcache[slot].key=key;s_bcache[slot].start=s_bstart;s_bcache[slot].words=s_bn;
ready:
 /* obj_myD is a translucent ground decal (alpha 30). Solid geometry must
    not inherit it: overlapping buttresses otherwise show through the body
    and every segment consumes translucent rasterization work. Texture
    colour-zero transparency is independent and remains enabled. */
 materials=(u8 *)model+*(u32 *)((u8 *)model+8);
 info=materials+4;info+=*(u16 *)(info+6);
 material=materials+*(u32 *)(info+4);
 saved[2]=(u32)(material+12);saved[3]=*(u32 *)(material+12);
 *(u32 *)(material+12)=(saved[3]&~0x1F0000u)|0x1F0000u;
 saved[0]=*(u32 *)(shape+8);saved[1]=*(u32 *)(shape+12);*saved_shape=shape;
 *(u32 *)(shape+8)=(u8 *)(s_bdl+s_bstart)-shape;*(u32 *)(shape+12)=s_bn*4;
 return 1;
}
void barrier_restore(void *shape,const u32 *saved) {((u32 *)shape)[2]=saved[0];((u32 *)shape)[3]=saved[1];*(u32 *)saved[2]=saved[3];}
