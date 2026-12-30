/* Seed stacks remain real items in the hand and in the save. Only the native
 * model/equip ordinal is borrowed; no shovel or brush is put in the pockets. */
#include "heap/eu_crops.h"
#define SD(a,t) ((t)((a)|1))
static u16 s_seed_equip;
int seed_is(unsigned item) {return item>=CROP_SEED && item<CROP_SEED+9;}
int hook_seed_lookup(const u16 *item) {
 u16 model=ITEM_BRUSH;
 return SD(0x02061990,int (*)(const u16 *))(seed_is(*item) ? &model : item);
}
int seed_equip_request(u32 actor,unsigned item,int priority,int next) {
 int r;
 if(!WW_CROPS_ENABLED && seed_is(item)) return 0;
 r=SD(0x020097BC,int (*)(u32,unsigned,int,int))(actor,
   seed_is(item) || item==ITEM_BRUSH ? 0x13A8 : item,priority,next);
 if(r) s_seed_equip=seed_is(item) ? (u16)item : 0;
 return r;
}
void hook_seed_set_held(u8 *record,u16 *item) {
 if(s_seed_equip && *item==ITEM_BRUSH && record==FN_PLAYER_RECORD_CURRENT()) {
  *item=s_seed_equip;s_seed_equip=0;
 }
 SD(0x02098A84,void (*)(u8 *,const u16 *))(record,item);
}

/* Four transient entries suffice for simultaneous native planting effects.
 * VBlank count is SDK shared work, common to both regions; no per-plant heap. */
static u16 s_crop_pop_tile[4];
static u32 s_crop_pop_time[4];
static unsigned s_crop_pop_next;
#define SEED_FRAME (*(volatile const u32 *)0x027FFC3C)
void crops_appear(int x,int z) {
 unsigned i=s_crop_pop_next++&3;
 s_crop_pop_tile[i]=(u16)((x<<8)|z);s_crop_pop_time[i]=0xFFFFFFFFu;
}
int crops_appear_scale(int x,int z) {
 unsigned i,tile=(x<<8)|z;
 for(i=0;i<4;i++) if(s_crop_pop_tile[i]==tile) {
  unsigned age;
  if(s_crop_pop_time[i]==0xFFFFFFFFu) s_crop_pop_time[i]=SEED_FRAME;
  age=SEED_FRAME-s_crop_pop_time[i];
  return age<11 ? (age+1)*372 : 4096;
 }
 return 4096;
}


u16 s_sow_item,s_sow_tile;
int s_sow_token=-1;
int crops_sow_wait(void) {
 int r;volatile int *request;
 if(s_sow_token<0) return 0;
 request=(volatile int *)(0x021C7730+s_sow_token*0x24);
 /* Answer(kind 24) starts a second native drop animation. Our gesture
  * already owns presentation; poll the grant without spawning that event. */
 r=request[2];
 if(r==1) return 1;
 request[2]=request[3]=0; /* release one of the three native request slots */
 s_sow_token=-1;s_sow_item=0;
 if(r!=2) SD(0x02004100,void (*)(int))(0x73);
 return 0;
}

void crops_sow_control(u32 actor) {
    if(s_sow_token==-2 && *(u32 *)(actor+0x7F0)==5) {
        *(u32 *)(actor+0x7F8)=0;
        if(SD(0x0200CF6C,int (*)(u32,int,int,int))(actor,3,1,-1)) s_sow_token=-1;
    }
}
