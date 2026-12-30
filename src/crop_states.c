/* Small pure state/date helpers in spare ITCM; no heap imports. */
#include "heap/eu_crops.h"
int crop_is(unsigned item) {
 return item>CROP_FIELD && item<CROP_FIELD+64 && (item&7)!=0;
}
unsigned crop_stage(unsigned item) {return crop_is(item) ? item&7 : 0;}
unsigned crop_item_state(unsigned item) {
 if(!WW_CROPS_ENABLED) return 0;
 {
 if(item>=CROP_SEED && item<CROP_SEED+9) return CROP_SPROUT;
 if(item>=CROP_PLANT && item<CROP_ITEM_END && ((item-CROP_PLANT+1)&7))
  return item-CROP_PLANT+1;
 return 0;
}
}
int crop_icon(unsigned item) {
 if(!WW_CROPS_ENABLED) return 0;
 {
 if(item>=0x16B1 && item<0x16B8)return item-0x16B1+4;
 return item>=CROP_PRODUCT && item<CROP_PRODUCT+9 ? 1 :
        item>=CROP_PLANT && item<CROP_ITEM_END ? 3 : 0;
}
}
unsigned crop_water_state(unsigned state) {
 unsigned stage=state&7,water=(state>>3)&3;
 if(!stage || stage>=CROP_ONE || (state&32)) return state;
 return (state&7)|((water<2 ? water+1 : 2)<<3)|32;
}
unsigned crop_advance_state(unsigned state,unsigned days,int alive) {
 unsigned stage=state&7,water=(state>>3)&3;
 if(!stage || stage==CROP_DEAD) return state;
 if(!alive) return CROP_DEAD;
 if(!days) return state;
 if(stage>=CROP_ONE) return stage; /* Ripe harvest remains indefinitely. */
 while(days-- && stage<CROP_ONE) stage++;
 return stage==CROP_ONE ? CROP_ONE+(water>2 ? 2 : water) : stage|(water<<3);
}
unsigned crop_harvest_state(unsigned state) {
 unsigned stage=state&7;
 return stage>=CROP_ONE && stage<=CROP_THREE ? CROP_GROWING : state;
}
int crop_season(unsigned month) {return month>=9 && month<=11;}
int calendar_month_days(unsigned year,unsigned month) {
    static const u8 days[12]={31,28,31,30,31,30,31,31,30,31,30,31};
    if (month<1 || month>12) return 0;
    return days[month-1]+(month==2 && (year&3)==0);
}
int calendar_weekday(unsigned year,unsigned month,unsigned day) {
    unsigned i,n=6+year+(year+3)/4+day-1;
    for (i=1;i<month;i++) n+=calendar_month_days(year,i);
    while (n>=7) n-=7;
    return n;
}

int crop_seed_order(u16 *items,unsigned flags,unsigned count) {
 if(!WW_CROPS_ENABLED) return 0;
 {
 u16 next[POCKET_SLOTS];unsigned i,n;
 if(!count || count>9) return 0;
 for(i=0;i<POCKET_SLOTS;i++) next[i]=items[i];
 for(i=0;i<POCKET_SLOTS && count;i++) if(!((flags>>(i*2))&3) &&
     next[i]>=CROP_SEED && next[i]<CROP_SEED+8) {
  n=CROP_SEED+8-next[i];if(n>count) n=count;
  next[i]=(u16)(next[i]+n);count-=n;
 }
 for(i=0;i<POCKET_SLOTS && count;i++) if(next[i]==ITEM_EMPTY && !((flags>>(i*2))&3)) {
  next[i]=(u16)(CROP_SEED+count-1);count=0;
 }
 if(count) return 0;
 for(i=0;i<POCKET_SLOTS;i++) items[i]=next[i];
 return 1;
}
}

int public_work_abs(int value) { return value<0 ? -value : value; }
