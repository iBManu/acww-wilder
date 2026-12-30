#ifndef EU_CROPS_H
#define EU_CROPS_H
#include "acww.h"
#include "mod_features.h"
#define CROP_RESERVED_ITEM(n) ((unsigned)((n)-0x1660u)<0x58u)
/* The town item itself stores stage, watering count and today's water bit.
 * No per-plant allocation, actor, auxiliary ledger or separate plant limit. */
#define CROP_FIELD 0x0F00u
#define CROP_SEED 0x1660u
#define CROP_PRODUCT 0x1669u
#define CROP_PLANT 0x1672u
#define CROP_ITEM_END 0x16B1u
#define CROP_ALL_YEAR 8u
enum {CROP_SPROUT=1,CROP_GROWING,CROP_BLOOMED,CROP_ONE,CROP_TWO,CROP_THREE,CROP_DEAD};
u32 *crop_day_record(void);
int crop_is(unsigned);
unsigned crop_stage(unsigned);
unsigned crop_item_state(unsigned);
unsigned crop_water_state(unsigned);
unsigned crop_advance_state(unsigned,unsigned,int);
unsigned crop_harvest_state(unsigned);
int crop_season(unsigned);
void crops_tick(void);
int crops_plant_ids(s16 *,s16 *,unsigned);
int crops_commit(int,const int *,unsigned,unsigned,int,int,int,int,int,int);
void crops_water(const int *);
int crops_request_pickup(int,const int *);
int crops_request_dig(int,void *,u16 *,const int *,unsigned,int);
void crops_draw_acre(int,int);
void crops_free_models(void);
void crops_draw_item(unsigned,const s32 *,const s32 *);
int crop_icon(unsigned);
int crop_seed_order(u16 *,unsigned,unsigned);
int seed_is(unsigned);
int seed_equip_request(u32,unsigned,int,int);
int crops_sow(u32,const int *);
int crops_sow_wait(void);
void crops_appear(int,int);
int crops_appear_scale(int,int);
#endif
