/* One resident's working storage; snapshots follow the native town-copy commit. */
#include "heap/eu_home_storage.h"
#include "ftr_shared.h"
#define HS_FN(a,t) ((t)((a)|1))
#define HS_CARD ((void *)0x021C7C70)
#define HS_READ HS_FN(0x02050130,int (*)(void *,void *,u32,u32))
#define HS_WRITE HS_FN(0x02050218,int (*)(void *,u32,const void *,u32))
static u16 *s_hs_items;
static u32 s_hs_heap;
static int s_hs_player=-1;
unsigned home_storage_capacity(unsigned stage) {
    static const u16 capacities[8]={100,200,400,800,1200,1600,2000,2000};
    return capacities[stage<8 ? stage : 7];
}
extern u32 dp_hash(const void *,unsigned,u32);
void home_storage_reset(void) {
    if(s_hs_items) FN_HEAP_FREE(s_hs_heap,s_hs_items);
    s_hs_items=0;s_hs_player=-1;
}
int home_storage_is_home(void) {
    return HS_FN(0x020B57CC,int (*)(void))() || HS_FN(0x020B57A4,int (*)(void))();
}
int home_storage_open(void) {
    u8 *rec;int player,slot;HomeStorageMeta *meta;u32 owner;unsigned i;u16 *legacy;
    if(!home_storage_is_home()) return 0;
    rec=FN_PLAYER_RECORD_CURRENT();
    if(!rec) return 0;
    player=HS_FN(0x02098BC4,int (*)(u8 *))(rec);slot=home_storage_slot();
    meta=home_storage_meta();
    if(!meta || (unsigned)player>=4 || *(u32 *)HS_CARD<0x80000) return 0;
    owner=dp_hash(HS_FN(0x02098BD8,void *(*)(u8 *))(rec),20,2166136261u);
    if(s_hs_items && player==s_hs_player) return meta->owner[player]==owner;
    if(s_hs_items) return 0; /* Player switching requires the native save/reload. */
    s_hs_heap=*ROOT_HEAP_PTR_ADDR;
    if(FN_HEAP_ALLOCATABLE(s_hs_heap,4)<HS_ITEMS*2+0x4000) return 0;
    s_hs_items=FN_HEAP_ALLOC(s_hs_heap,HS_ITEMS*2);
    if(!s_hs_items) return 0;
    if(meta->owner[player]==owner && meta->hash[player] && slot>=3) {
        if(HS_READ(HS_CARD,s_hs_items,HS_ITEMS*2,HS_FIRST+(slot-3)*HS_STRIDE+HS_DATA+player*HS_ITEMS*2) ||
           dp_hash(s_hs_items,HS_ITEMS*2,owner)!=meta->hash[player]) {home_storage_reset();return 0;}
    } else {
        for(i=0;i<HS_ITEMS;i++) s_hs_items[i]=ITEM_EMPTY;
        legacy=HS_FN(0x02097CFC,u16 *(*)(u8 *))(rec);
        if(!legacy) {home_storage_reset();return 0;}
        for(i=0;i<90;i++) s_hs_items[i]=legacy[i];
        meta->owner[player]=owner;
    }
    meta->hash[player]=dp_hash(s_hs_items,HS_ITEMS*2,owner);
    s_hs_player=player;return 1;
}
static void hs_changed(void) {
    HomeStorageMeta *meta=home_storage_meta();
    meta->hash[s_hs_player]=dp_hash(s_hs_items,HS_ITEMS*2,meta->owner[s_hs_player]);
}
int home_storage_deposit(u16 *item,unsigned stage) {
    unsigned i;if(!item || *item==ITEM_EMPTY || !home_storage_open()) return 0;
    for(i=0;i<home_storage_capacity(stage);i++) if(s_hs_items[i]==ITEM_EMPTY) {
        s_hs_items[i]=*item;*item=ITEM_EMPTY;hs_changed();return 1;
    }
    return 0;
}
int home_storage_withdraw(unsigned place,u16 *pocket) {
    if(!pocket || *pocket!=ITEM_EMPTY || place>=HS_ITEMS || !home_storage_open() || s_hs_items[place]==ITEM_EMPTY) return 0;
    *pocket=s_hs_items[place];s_hs_items[place]=ITEM_EMPTY;hs_changed();return 1;
}
int home_storage_snapshot(int target) {
    HomeStorageMeta *meta=home_storage_meta();
    u16 scratch[128];unsigned player,off;int old=home_storage_slot();
    if(!meta || target<3 || target>=6) return 0;
    for(player=0;player<4;player++) if(meta->hash[player]) {
        for(off=0;off<HS_ITEMS*2;off+=sizeof(scratch)) {
            unsigned size=HS_ITEMS*2-off;const void *data=scratch;
            u32 address=HS_DATA+player*HS_ITEMS*2+off;
            if(size>sizeof(scratch)) size=sizeof(scratch);
            if(s_hs_items && player==s_hs_player) data=(u8 *)s_hs_items+off;
            else if(old<3 || HS_READ(HS_CARD,scratch,size,HS_FIRST+(old-3)*HS_STRIDE+address)) return 0;
            if(HS_WRITE(HS_CARD,HS_FIRST+(target-3)*HS_STRIDE+address,data,size)) return 0;
        }
    }
    return 1;
}

/* Validate a whole outfit before moving anything. 0xFFFF keeps that slot. */
int home_wardrobe_apply(const u16 *selected,u16 *outfit,unsigned stage) {
    unsigned i,j,free=0,needed=0,limit=home_storage_capacity(stage);
    u8 *record=FN_PLAYER_RECORD_CURRENT();
    u16 next[3],*pockets;
    if(!record || !selected || !outfit || !home_storage_open()) return 0;
    pockets=(u16 *)(record+PREC_POCKET_ITEMS);
    for(i=0;i<limit;i++) if(s_hs_items[i]==ITEM_EMPTY) free++;
    for(i=0;i<3;i++) {
        if(selected[i]==0xFFFF) {next[i]=outfit[i];continue;}
        if(selected[i]==0xFFFE) {
            if(i==0) return 0;
            next[i]=ITEM_EMPTY;if(outfit[i]!=ITEM_EMPTY) needed++;
            continue;
        }
        if(selected[i]>=HS_ITEMS+POCKET_SLOTS) return 0;
        if(selected[i]<HS_ITEMS ? selected[i]>=limit :
           ((*(u32 *)(record+PREC_POCKET_FLAGS)>>(2*(selected[i]-HS_ITEMS)))&3)) return 0;
        if((selected[i]<HS_ITEMS ? s_hs_items[selected[i]] : pockets[selected[i]-HS_ITEMS])==ITEM_EMPTY) return 0;
        {
            unsigned code=selected[i]<HS_ITEMS ? s_hs_items[selected[i]] : pockets[selected[i]-HS_ITEMS];
            if((i==0 && (code<0x11A8 || code>0x12A7)) ||
               (i==1 && (code<0x1431 || code>0x1491)) ||
               (i==2 && (code<0x13A8 || code>0x1428))) return 0;
        }
        for(j=0;j<i;j++) if(selected[j]==selected[i]) return 0;
        next[i]=selected[i]<HS_ITEMS ? s_hs_items[selected[i]] : pockets[selected[i]-HS_ITEMS];
        if(selected[i]<limit) free++;
        if(outfit[i]!=ITEM_EMPTY) needed++;
    }
    if(free<needed) return 0;
    for(i=0;i<3;i++) if(selected[i]<HS_ITEMS) s_hs_items[selected[i]]=ITEM_EMPTY;
    else if(selected[i]<HS_ITEMS+15) pockets[selected[i]-HS_ITEMS]=ITEM_EMPTY;
    for(i=0;i<3;i++) if(selected[i]!=0xFFFF && outfit[i]!=ITEM_EMPTY) {
        for(j=0;j<limit;j++) if(s_hs_items[j]==ITEM_EMPTY) {s_hs_items[j]=outfit[i];break;}
    }
    for(i=0;i<3;i++) outfit[i]=next[i];
    hs_changed();return 1;
}

u16 *home_storage_items(void) {return s_hs_items;}
void home_storage_changed(void) {hs_changed();}

