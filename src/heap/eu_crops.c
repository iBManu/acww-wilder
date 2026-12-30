/* Pumpkin crops use the native town grid and granted field requests. */
#include "heap/eu_crops.h"
#include "heap/eu_public_projects.h"
#include "heap/eu_glowing_spot.h"
#define CP(a,t) ((t)((a)|1))

static u16 *crop_cell(int x,int z) {
 if((unsigned)(x-16)>=64 || (unsigned)(z-16)>=64) return 0;
 return &PROJECT_TOWN->items[((z>>4)-1)*4+(x>>4)-1][(z&15)*16+(x&15)];
}
static int crops_offline(void) {return WW_CROPS_ENABLED && project_save_record()!=0 && CP(0x020B55BC,int (*)(void))()==0;}
/* A town-day ordinal makes a clock rewind harmless: neither another growth
 * step nor another watering day can be earned by moving the clock backwards. */
void crops_tick(void) {
 if(!WW_CROPS_ENABLED) return;
 {
 u32 *last;u8 now[8],start[8];unsigned day,autumn,days,i,month;int alive,rain,previous;
 if(!crops_offline() || !(last=crop_day_record())) return;
 CP(0x0209D7E4,void (*)(u8 *))(now);day=project_day(now);
 if(!day || (*last && day<*last)) return;
 for(i=0;i<8;i++) start[i]=now[i];
 start[2]=6;start[3]=1;start[4]=9;autumn=project_day(start);
 days=*last ? day-*last : 0;
 month=now[4];if(now[2]<6 && now[3]==1) month=month==1 ? 12 : month-1;
 alive=(town_ordinances()&CROP_ALL_YEAR)!=0 ||
       (crop_season(month) && (!*last || *last>=autumn));
 rain=CP(0x020B94BC,int (*)(void))();
 previous=days ? CP(0x020C0594,int (*)(void))() : 0;
 for(i=0;i<4096;i++) {
  u16 *p=&((u16 *)PROJECT_TOWN->items)[i];unsigned state;
  if(!crop_is(*p)) continue;
  state=*p-CROP_FIELD;
  if(previous && (state&7)<CROP_ONE && days<=CROP_ONE-(state&7))
   state=crop_water_state(days>1 ? state&~32u : state);
  state=crop_advance_state(state,days,alive);
  if((unsigned)(rain-1)<2) state=crop_water_state(state);
  *p=(u16)(CROP_FIELD+state);
 }
 *last=day;
}
}
int crops_plant_ids(s16 *out,s16 *other,unsigned item) {
 unsigned state=crop_item_state(item);
 if(!state) return 0;
 *out=(s16)(CROP_FIELD+state);*other=(s16)item;return 1;
}

static int crop_room_for(unsigned item) {
 u8 *rec=FN_PLAYER_RECORD_CURRENT();u16 *slots=(u16 *)(rec+PREC_POCKET_ITEMS);
 unsigned flags=*(u32 *)(rec+PREC_POCKET_FLAGS),i;
 for(i=0;i<POCKET_SLOTS;i++) if(!((flags>>(i*2))&3)) {
  if(slots[i]==ITEM_EMPTY) return 1;
  if(item>=CROP_PRODUCT && item<CROP_PRODUCT+9 && slots[i]>=CROP_PRODUCT &&
     slots[i]<CROP_PRODUCT+9 && item-CROP_PRODUCT+slots[i]-CROP_PRODUCT+2<=9) return 1;
 }
 return 0;
}
int crops_request_pickup(int aid,const int *pos) {
 u16 *p=crop_cell(pos[0],pos[1]);unsigned stage=p ? crop_stage(*p) : 0,product;
 if(!stage) return CP(0x020432D0,int (*)(int,const int *))(aid,pos);
 if(!crops_offline()) return -1;
 if(stage!=CROP_DEAD && stage<CROP_ONE) return -1;
 product=CROP_PRODUCT+stage-CROP_ONE;
 if(stage!=CROP_DEAD && !crop_room_for(product)) return -1;
 return CP(0x020426B0,int (*)(void *,int,int,const int *,unsigned,unsigned,int,int,int,int))
  ((void *)0x021C7730,aid,stage==CROP_DEAD ? 5 : 3,pos,
   stage==CROP_DEAD ? ITEM_EMPTY : CROP_FIELD+CROP_GROWING,
   stage==CROP_DEAD ? *p : product,0,0,0,-1);
}
int crops_request_dig(int aid,void *map,u16 *p,const int *pos,unsigned held,int mode) {
 unsigned stage=crop_stage(*p),plant;
 if(!stage) return -2; /* Caller continues the native golden-spot/shovel path. */
 if(!crops_offline()) return -1;
 plant=CROP_PLANT+(*p-CROP_FIELD)-1;
 if(stage!=CROP_DEAD && !crop_room_for(plant)) return -1;
 return CP(0x020426B0,int (*)(void *,int,int,const int *,unsigned,unsigned,int,int,int,int))
  ((void *)0x021C7730,aid,stage==CROP_DEAD ? 8 : 9,pos,0xFC,plant,0,0,mode,-1);
}
void crops_water(const int *pos) {
 if(!WW_CROPS_ENABLED) return;
 {
 static const s8 dx[5]={0,-1,0,1,0},dz[5]={0,0,-1,0,1};int i;
 if(!crops_offline()) return;
 crops_tick();
 for(i=0;i<5;i++) {
  int x=pos[0]+dx[i],z=pos[1]+dz[i];u16 *p=crop_cell(x,z);
  if(p && crop_is(*p)) {
   unsigned next=CROP_FIELD+crop_water_state(*p-CROP_FIELD);
   if(next!=*p) CP(0x02220304,void (*)(int,int,u16,int))(x,z,(u16)next,0);
  }
 }
}
}
void hook_crops_water(unsigned aid,const int *pos) {
 crops_water(pos);
 CP(0x02042788,void (*)(unsigned,const int *))(aid,pos);
}
/* The ordinary flower transaction validates/serializes the placement. The
 * seed stack changes only after its matching grant succeeds. */
extern u16 s_sow_item,s_sow_tile;
extern int s_sow_token;
int crops_sow(u32 actor,const int *pos) {
 u16 item=*(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM);
 u16 *cell=crop_cell(pos[0],pos[1]);
 (void)actor;
 if(s_sow_token>=0 || !seed_is(item) || !cell || *cell!=ITEM_EMPTY || !crops_offline()) return 0;
 s_sow_item=item;s_sow_tile=(u16)((pos[0]<<8)|pos[1]);
 /* The inventory helper searches nine nearby squares. Submit the same
  * planting transaction directly so sowing cannot spill into a neighbour. */
 s_sow_token=CP(0x020426B0,int (*)(void *,int,int,const int *,unsigned,unsigned,int,int,int,int))
  ((void *)0x021C7730,0,24,pos,CROP_FIELD+CROP_SPROUT,item,0,0,0,-1);
 if(s_sow_token<0) {s_sow_item=0;return 0;}
 return 1;
}
int crops_commit(int aid,const int *pos,unsigned item,unsigned before,int kind,int a,int b,int c,int layer,int token) {
 unsigned stage=crop_stage(before),seed=0;u32 actor;int r;
 if(!WW_CROPS_ENABLED && (crop_is(item) || stage || CROP_RESERVED_ITEM(item))) return 0;
 if(!layer && crop_is(item) && !stage) {
  u8 now[8];void *map=(void *)*TOWN_MAP_PTR_ADDR;
  if(s_sow_item) {
   seed=s_sow_item;s_sow_item=0;
   if(s_sow_tile!=(unsigned)((pos[0]<<8)|pos[1])) return 0;
  }
  if(!crops_offline() || !map ||
    CP(0x0204E4F0,int (*)(void *,int,int))(map,pos[0],pos[1]) ||
    CP(0x0204E4C8,int (*)(void *,int,int))(map,pos[0],pos[1])!=0) return 0;
  CP(0x0209D7E4,void (*)(u8 *))(now);
  if(!(town_ordinances()&CROP_ALL_YEAR) &&
     !crop_season(now[2]<6 && now[3]==1 ? (now[4]==1 ? 12 : now[4]-1) : now[4])) return 0;
  crops_tick();
 }
 r=glowing_commit(aid,pos,item,before,kind,a,b,c,layer,token);
 if(r && !layer && crop_is(item) && !stage) {
  CP(0x02045698,void (*)(const int *,int))(pos,0);
  crops_appear(pos[0],pos[1]);
  if(seed) {
   u16 *hand=(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM);
   if(*hand==seed) *hand=seed==CROP_SEED ? ITEM_EMPTY : seed-1;
  }
 }
 if(r && !layer && stage && (actor=FN_GET_PLAYER_ACTOR(4))!=0) {
  unsigned picked=ITEM_EMPTY;
  if((kind==3 || kind==4) && stage>=CROP_ONE && stage<=CROP_THREE)
   picked=CROP_PRODUCT+stage-CROP_ONE;
  else if((kind==9 || kind==10) && stage!=CROP_DEAD)
   picked=CROP_PLANT+before-CROP_FIELD-1;
  if(picked!=ITEM_EMPTY) *(u16 *)(actor+0x81C)=*(u16 *)(actor+0x81E)=(u16)picked;
 }
 return r;
}

/* Native card/archive code and native renderer are deliberately separate
 * from the pure lifecycle functions above, which are run as linked ARM tests. */
