/* Native indoor furniture actions, relocated into this outdoor scene module.
 * The adapter supplies the town grid in place of the indoor room manager. */
#include "ftr_shared.h"
extern int leaf_has(const u16 *);
extern int public_work_searching(void);
extern u16 s_lamp_tog[8];
extern s32 g_furniture_motion[3];
static int (* volatile of_leaf)(const u16 *)=leaf_has;
static int (* volatile of_escort)(void)=public_work_searching;
static u16 * volatile of_lamps=s_lamp_tog;
static s32 * volatile of_motion=g_furniture_motion;
#define OF(a,t) ((t)((a)|1))
static unsigned of_mode,of_ticks,of_moved,of_actor,of_direction;
static unsigned of_save_requested;
static unsigned of_previous,of_turn_pending,of_rotate_latch;
static int of_x,of_z,of_touch_x,of_touch_z;
static u16 of_item;
static s32 of_back[3],of_seat[3];
static int of_dx,of_dz;
static int of_newx,of_newz;static u16 of_newitem;
static int of_plan(u32,int,int,int,int);
static const s8 of_dir[4][2]={{0,1},{1,0},{0,-1},{-1,0}};
static const u16 of_seats[]={3,4,0xD,0xE,0xF,0x17,0x18,0x21,0x22,0x2B,0x2C,0x35,0x36,0x3F,0x40,
 0x49,0x4A,0x4B,0x53,0x54,0x5D,0x5E,0x67,0x68,0x71,0x72,0x7B,0x7C,0x85,0x86,0xC4,0xD6,
 0xF4,0xF9,0xFC,0x112,0x113,0x132,0x133,0x136,0x137,0x13C,0x13D,0x13F,0x141,0x143,0x16D,
 0x1B9,0x1BA,0x1DC,0x1DD,0x1DE,0x1DF,0x1EC,0x1F2,0x1F8,0x208,0x696,0x697};
static const u16 of_lights[]={7,0x24,0x31,0x38,0x43,0x59,0x6D,0x77,0x81,0x89,0x8A,0x17F,0x209,0x20A,0x20B,0x20C};
static int of_contains(const u16 *a,unsigned n,unsigned value) {
 unsigned i;for(i=0;i<n;i++)if(a[i]==value)return 1;return 0;
}
static u16 *of_cell(int x,int z) {
 if((unsigned)(x-16)>=64 || (unsigned)(z-16)>=64 || !*TOWN_MAP_PTR_ADDR)return 0;
 return FN_TOWN_ITEM_ON_TILE(*TOWN_MAP_PTR_ADDR,x>>4,z>>4,x&15,z&15,0);
}
static unsigned of_footprint(u32 *fp,const u16 *item) {
 unsigned n;FN_FTPRINT_CTOR(fp,item);n=FN_FTPRINT_COUNT(fp);return n<=4?n:0;
}
/* Native chopped hardwood / cedar / palm tiles, not seedlings or live trees. */
static int of_stump(u16 item) {return item==0x25 || item==0x5C || item==0xC7;}
static int of_is_seat(void) {
 return of_stump(of_item) || of_contains(of_seats,sizeof(of_seats)/2,(of_item-0x3000)>>2);
}
static int of_covers(int x,int z,int ax,int az,u16 item) {
 u32 fp[2];unsigned i,n=of_footprint(fp,&item);
 for(i=0;i<n;i++){const s16 *p=FN_FTPRINT_SQUARE(fp,i);if(x==ax+p[0] && z==az+p[1])return 1;}return 0;
}
static int of_offline(void) {
 void *s=*(void **)0x020CC0C8;
 return OF(0x020B55BC,int (*)(void))()==0 && s && !of_escort() && !OF(0x02073178,int (*)(void *))(s) && FN_OTHER_PLAYERS_COUNT()<=1;
}
static void of_eat_input(void) {
 *(volatile u16 *)0x021F7E80&=KEY_START;*(volatile u16 *)0x021F7E82&=KEY_START;*(volatile u8 *)0x021F7E1C=0;
 s_buf_key=0;s_r_ticks=0;
}
static void of_anim(u32 actor,int animation) {OF(0x0201042C,void (*)(u32,int,int,int))(actor,animation,3,0);}
static void of_finish(void);
static void of_remember(u32 actor) {
 unsigned i;for(i=0;i<3;i++)of_back[i]=*(s32 *)(actor+0x5C+i*4);
}
#include "toolwheel/native_furniture.inc"
static void of_finish(void) {
 of_motion[0]=of_motion[1]=of_motion[2]=0;
 if(of_mode==2 && of_actor==FN_GET_PLAYER_ACTOR(4)) {
  *(u32 *)(of_actor+0x7F8)=OF(0x02007CDC,u32 (*)(u32,u32))(of_actor,*(u32 *)(of_actor+0x7EC));
  FN_PLAYER_REQUEST_STAND(of_actor,0,1,-1);
 }
 of_pending=0;of_mode=0;
}
static void of_toggle(void) {
 u16 *p=of_cell(of_x,of_z);unsigned index,i,free=0;
 if(!p || !of_contains(of_lights,16,(of_item-0x3000)>>2))return;
 index=(unsigned)(p-(u16 *)TOWN_GRID_RAM)+1;
 for(i=0;i<8;i++){if(of_lamps[i]==index){of_lamps[i]=0;return;}if(!of_lamps[i])free=i;}
 of_lamps[free]=index;
}
/* Validate the whole old and new footprints before changing anything. Temporarily
 * remove just our own occupancy for the native placement/collision query, then
 * restore it even on failure. No callbacks or frames run with that scratch view. */
static int of_plan(u32 actor,int dx,int dz,int rotation,int commit) {
 u32 fp[2],nextfp[2];u16 *old[4],saved[4],next=(of_item&~3)|((of_item+rotation)&3);
 unsigned i,n=of_footprint(fp,&of_item),nn=of_footprint(nextfp,&next);int ok=1;
 int nx=of_x+dx,nz=of_z+dz,from[2],to[2];
 /* Native furniture rotation preserves its occupied bounding origin. The
  * encoded anchor may change when a rotated footprint has negative offsets. */
 if(rotation){
  int ox=0,oz=0,tx=0,tz=0;
  for(i=0;i<n;i++){const s16 *p=FN_FTPRINT_SQUARE(fp,i);if(p[0]<ox)ox=p[0];if(p[1]<oz)oz=p[1];}
  for(i=0;i<nn;i++){const s16 *p=FN_FTPRINT_SQUARE(nextfp,i);if(p[0]<tx)tx=p[0];if(p[1]<tz)tz=p[1];}
  nx+=ox-tx;nz+=oz-tz;
 }
 if(commit){nx=of_newx;nz=of_newz;next=of_newitem;goto apply;}
 FN_POS_TO_UNIT_XZ(&from[0],&from[1],(const void *)(actor+0x5C));
 to[0]=from[0]+dx;to[1]=from[1]+dz;
 if(!n || !nn)return 0;
 for(i=0;i<n;i++) {
  const s16 *p=FN_FTPRINT_SQUARE(fp,i);old[i]=of_cell(of_x+p[0],of_z+p[1]);
  if(!old[i] || (i==0 ? *old[i]!=of_item : *old[i]!=ITEM_FTR_COVERED && *old[i]!=ITEM_EMPTY))return 0;
  saved[i]=*old[i];
 }
 for(i=0;i<n;i++)*old[i]=ITEM_EMPTY;
 for(i=0;i<nn;i++) {
  const s16 *p=FN_FTPRINT_SQUARE(nextfp,i);int x=nx+p[0],z=nz+p[1],tile[2],origin[2];u16 *cell=of_cell(x,z);
  tile[0]=x;tile[1]=z;
  if(of_covers(x,z,of_x,of_z,of_item)){origin[0]=x;origin[1]=z;}
  else{origin[0]=rotation?of_x:x-dx;origin[1]=rotation?of_z:z-dz;}
  if(!cell || *cell!=ITEM_EMPTY || (x==to[0] && z==to[1]) ||
    OF(0x0204E9B4,int (*)(u32,int,int))(*TOWN_MAP_PTR_ADDR,x,z) ||
    OF(0x0204547C,int (*)(const int *,int))(tile,0)>=0 ||
    !FN_FIELD_PUT_SPOT_CHECK(0x10,*TOWN_MAP_PTR_ADDR,x,z,origin))ok=0;
 }
 /* Native collision queries only accept neighbouring cells. Leading edges
  * retain their ordinary path/obstacle test; overlap with our own old cached
  * collision uses the in-place terrain predicate instead. */
 if(!OF(0x02030FD4,int (*)(int,int,int,int,int))(
     of_covers(to[0],to[1],of_x,of_z,of_item)?to[0]:from[0],
     of_covers(to[0],to[1],of_x,of_z,of_item)?to[1]:from[1],to[0],to[1],1))ok=0;
 for(i=0;i<n;i++)*old[i]=saved[i];
 if(!ok)return 0;
 of_newx=nx;of_newz=nz;of_newitem=next;
 if(!commit)return 1;
apply:
 for(i=0;i<n;i++){const s16 *p=FN_FTPRINT_SQUARE(fp,i);OF(0x02220304,void (*)(int,int,u16,int))(of_x+p[0],of_z+p[1],ITEM_EMPTY,0);}
 for(i=0;i<nn;i++){const s16 *p=FN_FTPRINT_SQUARE(nextfp,i);OF(0x02220304,void (*)(int,int,u16,int))(nx+p[0],nz+p[1],i?ITEM_FTR_COVERED:next,0);}
 of_x=nx;of_z=nz;of_item=next;of_touch_x+=dx;of_touch_z+=dz;
 return 1;
}

static int of_start(u32 actor) {
 int x,z,ax,az;unsigned d;u16 *p;
 if(!(PAD_PRESSED&KEY_A) || !field_is_free() || !of_offline() ||
    *(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM)!=ITEM_EMPTY)return 0;
 d=((*(u16 *)(actor+0x8E)+0x2000)>>14)&3;
 FN_POS_TO_UNIT_XZ(&x,&z,(const void *)(actor+0x5C));x+=of_dir[d][0];z+=of_dir[d][1];
 p=of_cell(x,z);
 if(p && of_stump(*p)) {
  of_mode=1;of_ticks=0;of_actor=actor;of_x=of_touch_x=x;of_z=of_touch_z=z;
  of_direction=d;of_item=*p;of_remember(actor);of_install_native();return 1;
 }
 /* Resolve covered squares without relying on the renderer's previous frame. */
 for(az=z-2;az<=z+2;az++)for(ax=x-2;ax<=x+2;ax++) {
  p=of_cell(ax,az);
  if(p && *p>=0x3000 && *p<0x4BA4 && !of_leaf(p) && of_covers(x,z,ax,az,*p)) {
   int tile[2];tile[0]=ax;tile[1]=az;
   if(OF(0x0204547C,int (*)(const int *,int))(tile,0)>=0 ||
      OF(0x0204E9B4,int (*)(u32,int,int))(*TOWN_MAP_PTR_ADDR,ax,az))return 0;
   of_mode=1;of_ticks=of_moved=0;of_previous=KEY_A;of_turn_pending=of_rotate_latch=0;of_actor=actor;of_x=ax;of_z=az;of_item=*p;
   of_direction=d;of_touch_x=x;of_touch_z=z;of_remember(actor);of_install_native();return 1;
  }
 }
 return 0;
}
static int of_poll(u32 actor) {
 unsigned held=(~*REG_KEYINPUT)&0x3FF;
 if(of_save_requested && !of_mode && field_is_free()) {
  *(volatile u16 *)0x021F7E82|=KEY_START;of_save_requested=0;return 0;
 }
 if(!of_mode && !of_start(actor))return 0;
 if(of_mode==1 && (PAD_PRESSED&KEY_START)) {
  of_finish();return 0;
 }
 if(of_mode==2) {
  unsigned action=*(u32 *)(actor+0x7EC);
  if(action>=0x1D && action<=0x2C)return 0;
  if(of_pending)return 0;
  of_mode=0;of_motion[0]=of_motion[1]=of_motion[2]=0;
  if(of_save_requested && field_is_free()) {
   *(volatile u16 *)0x021F7E82|=KEY_START;of_save_requested=0;
  }
  return 0;
 }
 if(actor!=of_actor || !field_is_free() || !of_offline()){of_finish();return 0;}
 /* Only the tap/hold distinction is ours. Alignment, roots, animation events,
  * turning, walking, sitting and requests thereafter are native instructions. */
 OF(0x020109E8,void (*)(u32))(actor);
 if(!(held&KEY_A)) {
  if(of_is_seat()) {
   int x=of_touch_x*0x2000+0x1000,z=of_touch_z*0x2000+0x1000;
   of_mode=2;
   ((int (*)(u32,int,int,int,int,int,int))of_house[49])(
      actor,x,z,of_direction<<14,0,6,-1);
  } else {of_toggle();of_finish();}
 } else if(!of_stump(of_item) && (++of_ticks>=8 || (held&KEY_DPAD))) {
  int x,z;of_mode=2;
  FN_POS_TO_UNIT_XZ(&x,&z,(const void *)(actor+0x5C));
  ((int (*)(u32,int,int,int,int,int))of_house[48])(
     actor,x*0x2000+0x1000,z*0x2000+0x1000,of_direction<<14,5,-1);
 }
 of_eat_input();return 1;
}
static void of_menu(u8 *pockets,unsigned item) {
 unsigned i;u8 *rows=pockets+0x27F0;
 if(item<0x3000 || item>=0x4BA4 || !of_offline())return;
 /* Use the dedicated localised outdoor furniture label and native drop request.
  * Full footprint checks and pocket consumption stay with the existing hooks. */
 for(i=0;i<5;i++)if(rows[i]==1 && rows[i+5]==2)rows[i]=0xFA;
}
