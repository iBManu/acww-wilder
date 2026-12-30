#ifndef EU_GLOWING_SPOT_H
#define EU_GLOWING_SPOT_H
#include "acww.h"
/* Stored after the four storage inventories, inside the existing save slot. */
#define GLOW_DATA 0x4680u
#define GLOW_TREES 512
#define GLOW_BYTES (8+GLOW_TREES*3)
typedef char GlowingArchiveFits[(GLOW_DATA+GLOW_BYTES<=0x5000u)?1:-1];
typedef struct {u32 day;u16 tile;u8 phase,reserved;u8 trees[GLOW_TREES][3];} GlowingState;
u32 *glowing_meta(void);
GlowingState *glowing_record(void);
void glowing_reset(void);
int glowing_prepare(void);
int glowing_snapshot(int);
void glowing_daily(void);
int glowing_visible(int *,int *);
int glowing_bury_override(s16 *,s16 *,unsigned);
unsigned glowing_payout(unsigned,unsigned);
int glowing_commit(int,const int *,unsigned,unsigned,int,int,int,int,int,int);
unsigned glowing_tree_drop(const u16 *,unsigned,unsigned);
#endif
