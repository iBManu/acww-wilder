/* Daily golden digging spot. Field changes still go through native requests,
 * reservation, animations and pocket handling. Only offline home-town play. */
#include "heap/eu_glowing_spot.h"
#include "heap/eu_crops.h"
#include "heap/eu_public_projects.h"
#include "heap/eu_home_storage.h"
#include "ftr_shared.h"
#define GS_FN(a,t) ((t)((a)|1))
#define GS_CARD ((void *)0x021C7C70)
static GlowingState s_glow;
static int s_glow_loaded;
static int s_glow_restore;
static const int *s_glow_request;
static unsigned s_glow_bag;
extern u32 dp_hash(const void *,unsigned,u32);
void glowing_reset(void) {s_glow_restore=0;s_glow_loaded=0;s_glow_request=0;s_glow_bag=0;}
GlowingState *glowing_record(void) {
 u32 *meta=glowing_meta();int slot;unsigned i;
 if(!meta) return 0;
 if(s_glow_loaded) return s_glow_loaded>0 ? &s_glow : 0;
 s_glow_loaded=-1;
 if(*meta) {
  slot=home_storage_slot();
  if(slot<3 || GS_FN(0x02050130,int (*)(void *,void *,u32,u32))(GS_CARD,&s_glow,sizeof(s_glow),HS_FIRST+(slot-3)*HS_STRIDE+GLOW_DATA) ||
    dp_hash(&s_glow,sizeof(s_glow),2166136261u)!=*meta) return 0;
  s_glow_restore=1;
 } else for(i=0;i<sizeof(s_glow);i++) ((u8 *)&s_glow)[i]=0;
 s_glow_loaded=1;return &s_glow;
}
int glowing_prepare(void) {
 u32 *meta;
 /* An untouched/failed read must not destroy an older archive on save. */
 if(s_glow_loaded<0) return 0;
 if(s_glow_loaded>0 && (meta=glowing_meta())!=0)
  *meta=dp_hash(&s_glow,sizeof(s_glow),2166136261u);
 return 1;
}
int glowing_snapshot(int target) {
 u32 *meta=glowing_meta();unsigned off;u8 scratch[128];int old=home_storage_slot();
 if(!meta || !*meta) return 1;
 if(target<3 || target>=6) return 0;
 for(off=0;off<sizeof(s_glow);off+=sizeof(scratch)) {
  unsigned n=sizeof(s_glow)-off;const void *p=scratch;
  if(n>sizeof(scratch)) n=sizeof(scratch);
  if(s_glow_loaded==1) p=(const u8 *)&s_glow+off;
  else if(old<3 || GS_FN(0x02050130,int (*)(void *,void *,u32,u32))(GS_CARD,scratch,n,HS_FIRST+(old-3)*HS_STRIDE+GLOW_DATA+off)) return 0;
  if(GS_FN(0x02050218,int (*)(void *,u32,const void *,u32))(GS_CARD,HS_FIRST+(target-3)*HS_STRIDE+GLOW_DATA+off,p,n)) return 0;
 }
 return 1;
}
static u16 *gs_cell(int x,int z) {
 if((unsigned)(x-16)>=64 || (unsigned)(z-16)>=64) return 0;
 return &PROJECT_TOWN->items[((z>>4)-1)*4+(x>>4)-1][(z&15)*16+(x&15)];
}
static unsigned gs_tile(const int *p) {return ((unsigned)p[0]<<8)|(unsigned)p[1];}
static unsigned gs_bells(unsigned item) {
 unsigned n=item-0x1492;if(n>=108) return 0;
 return n<9 ? (n+1)*100 : (n-8)*1000;
}
unsigned glowing_payout(unsigned amount,unsigned roll) {
 if(amount<=1000) return 1000;
 return roll<30 ? amount : amount<10000 ? 1000 : 10000;
}
static unsigned gs_bag(unsigned amount) {
 unsigned n;for(n=0;n<108;n++) if(gs_bells(0x1492+n)==amount) return n+1;
 return 10; /* 1,000 Bells */
}
static int gs_tree_slot(GlowingState *s,unsigned tile,int create) {
 unsigned i;int free=-1;
 for(i=0;i<GLOW_TREES;i++) {
  unsigned t=s->trees[i][0]<<8|s->trees[i][1];u16 *p;
  if(s->trees[i][2]) {
   p=gs_cell(t>>8,t&255);
   if(!p || *p<0x57 || *p>0x5b) s->trees[i][2]=0;
  }
  if(s->trees[i][2] && t==tile) return i;
  if(!s->trees[i][2] && free<0) free=i;
 }
 return create ? free : -1;
}
void glowing_daily(void) {
 GlowingState *s=glowing_record();u8 now[8];unsigned day,start,i;
 void *map=(void *)*TOWN_MAP_PTR_ADDR;
 if(!s || !map) return;
 GS_FN(0x0209D7E4,void (*)(u8 *))(now);day=project_day(now);
 if(!day) return;
 if(s_glow_restore) {
  /* Native save/reload fills ordinary holes. Restore this one opportunity
   * once, without creating a second Bell reward or reopening filled holes. */
  if(day==s->day && s->phase==2) {
   int x=s->tile>>8,z=s->tile&255;u16 *p=gs_cell(x,z);
   if(p && *p==ITEM_EMPTY)
    GS_FN(0x02220304,void (*)(int,int,u16,int))(x,z,0xfc,0);
   else if(!p || (*p!=0xfc && *p!=0xfd)) s->phase=3;
  }
  s_glow_restore=0;
 }
 if(day<=s->day) return;
 s->day=day;s->tile=0;s->phase=3;s_glow_bag=0;
 start=((int (*)(int))0x02063E30)(4096);
 for(i=0;i<4096;i++) {
  unsigned n=(start+i*73)&4095;int x=16+(n&63),z=16+(n>>6),dx,dz,ok=1;
  for(dz=-1;dz<=1 && ok;dz++) for(dx=-1;dx<=1;dx++) {
   u16 *p=gs_cell(x+dx,z+dz);
   if(!p || *p!=ITEM_EMPTY) {ok=0;break;}
  }
  if(ok && GS_FN(0x0204E518,int (*)(void *,int,int))(map,x,z) &&
     !GS_FN(0x0204E4F0,int (*)(void *,int,int))(map,x,z) &&
     GS_FN(0x0204E4C8,int (*)(void *,int,int))(map,x,z)==0 &&
     GS_FN(0x02048574,int (*)(void *,int,int))(map,x,z) &&
     !GS_FN(0x0204E9B4,int (*)(void *,int,int))(map,x,z) &&
     GS_FN(0x02030FD4,int (*)(int,int,int,int,int))(x,z,x,z,1)) {
   s->tile=(u16)((x<<8)|z);s->phase=1;break;
  }
 }
}
int glowing_visible(int *x,int *z) {
 GlowingState *s=glowing_record();u16 *p;
 if(!s || (s->phase!=1 && s->phase!=2)) return 0;
 *x=s->tile>>8;*z=s->tile&255;p=gs_cell(*x,*z);
 return p && (s->phase==1 ? *p==ITEM_EMPTY : *p==0xfc || *p==0xfd);
}
int hook_glowing_request_dig(int player,void *map,u16 *item,const int *pos,unsigned held,int mode) {
 int r=crops_request_dig(player,map,item,pos,held,mode);
 if(r!=-2) return r;
 s_glow_request=pos;
 r=GS_FN(0x02043668,int (*)(int,void *,u16 *,const int *,unsigned,int))(player,map,item,pos,held,mode);
 s_glow_request=0;return r;
}
int glowing_bury_override(s16 *item,s16 *old,unsigned bag) {
 GlowingState *s;
 if(!s_glow_request || !gs_bells(bag)) return 0;
 s=glowing_record();
 if(!s || s->phase!=2 || gs_tile(s_glow_request)!=s->tile) return 0;
 *item=0x57;*old=(s16)bag;s_glow_bag=bag;return 1;
}
int hook_glowing_dig_add(void *list,unsigned aid,int kind,const int *pos,unsigned item,unsigned old,
                        int buried,int extra,int mode,int token) {
 GlowingState *s=glowing_record();
 if(s && s->phase==2 && gs_tile(pos)==s->tile && kind==0x13 && gs_bells(old) && gs_tree_slot(s,s->tile,1)<0) return -1;
 if(s && s->phase==1 && gs_tile(pos)==s->tile && kind==8 && old==ITEM_EMPTY) {
  kind=9;old=0x149b;buried=0; /* Native shovel pickup, 1,000 Bells. */
 }
 return GS_FN(0x020426B0,int (*)(void *,unsigned,int,const int *,unsigned,unsigned,int,int,int,int))
  (list,aid,kind,pos,item,old,buried,extra,mode,token);
}
int glowing_commit(int player,const int *pos,unsigned item,unsigned before,int kind,int arg1,int arg2,int place,int layer,int token) {
 GlowingState *s=0;unsigned tile=gs_tile(pos),bag=s_glow_bag;int tree=-1,r;
 if(GS_FN(0x020B55BC,int (*)(void))()==0 && FN_GET_PLAYER_ACTOR(4)) s=glowing_record();
 if(s && !layer && s->phase==2 && s->tile==tile && kind==0x13 && item==0x57 && gs_bells(bag)) {
  tree=gs_tree_slot(s,tile,1);if(tree<0) return 0;
 }
 r=GS_FN(0x020457B4,int (*)(int,const int *,unsigned,unsigned,int,int,int,int,int,int))
   (player,pos,item,before,kind,arg1,arg2,place,layer,token);
 if(!r || !s || layer || tile!=s->tile) return r;
 if(s->phase==1 && kind==9 && before==ITEM_EMPTY && (item==0xfc || item==0xfd)) {
  u32 actor=FN_GET_PLAYER_ACTOR(4);
  /* DigUpItem snapshots the original empty tile before the request grant.
   * Its shown/action item must agree with the successful golden excavation,
   * or the native message and pocket step would still receive ITEM_EMPTY. */
  if(actor) *(u16 *)(actor+0x81c)=*(u16 *)(actor+0x81e)=0x149b;
  s->phase=2;
 }
 else if(s->phase==2 && item!=0xfc && item!=0xfd) {
  if(tree>=0) {
   unsigned roll=((int (*)(int))0x02063E30)(100);
   s->trees[tree][0]=(u8)(tile>>8);s->trees[tree][1]=(u8)tile;
   s->trees[tree][2]=(u8)gs_bag(glowing_payout(gs_bells(bag),roll));
  }
  s->phase=3;s_glow_bag=0;
 }
 return r;
}
unsigned glowing_tree_drop(const u16 *answer,unsigned code,unsigned fallback) {
 GlowingState *s;int i;
 if(code!=0x5b) return fallback;
 s=glowing_record();if(!s) return fallback;
 i=gs_tree_slot(s,answer[1],0);
 return i<0 ? fallback : 0x1491+s->trees[i][2];
}
