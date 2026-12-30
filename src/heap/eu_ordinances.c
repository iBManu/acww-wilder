/* Town-wide, independent ordinances. All native time and map updates retain
 * their normal ABI; only the specific shop/flower/weed call sites are wrapped. */
#include "heap/eu_public_projects.h"
#include "mod_features.h"
#define ORD_FN(a,t) ((t)((a)|1))
#define ORD_TAG 0xA700u
static void ordinance_keep_residents(u8 *);

unsigned town_ordinances(void) {
    const u16 *record = town_ordinance_record();
    return record && (*record & 0xFFE0u) == ORD_TAG ? *record & (WW_CROPS_ENABLED ? 31u : 23u) : 0;
}
int town_ordinance_set(unsigned flag, int active) {
    u16 *record;
    unsigned flags;
    if(!WW_CROPS_ENABLED && flag==ORDINANCE_CROPS) return 0;
    if (flag != ORDINANCE_BEAUTIFUL && flag != ORDINANCE_HOURS && flag != ORDINANCE_NO_RESETTI && flag != ORDINANCE_CROPS && flag != ORDINANCE_STAY) return 0;
    record = town_ordinance_record();
    if (!record) return 0;
    flags = (*record & 0xFFE0u)==ORD_TAG ? *record & 31u : 0;
    *record = (u16)(ORD_TAG | (active ? flags | flag : flags & ~flag));
    if(flag==ORDINANCE_STAY && active) ordinance_keep_residents((u8 *)0x021DA9F8+0x8A3C);
    return 1;
}

/* Mark native flower forms as watered before each ageing step. The map is
 * the town updater's live acre storage; no visible field actor exists here.
 * Native ageing still normalizes watered flowers and breeding still runs. */
static void ordinance_water_flowers(void *map, int water) {
    int x,z,i;
    for (z=1;z<=4;z++) for (x=1;x<=4;x++) {
        u16 *cells = ORD_FN(0x0204ED00, u16 *(*)(void *,int,int,int,int,int))(map,x,z,0,0,0);
        if (!cells) continue;
        for (i=0;i<256;i++) {
            unsigned item=cells[i];
            if (water) {
                if (item<=0x1A) cells[i]=(u16)(item+0x8A);
                else if (item>=0x6E && item<=0x88) cells[i]=(u16)(item+0x1C);
            } else if (item>=0x8A && item<=0xA4) cells[i]=(u16)(item-0x8A);
            else if (item==0xA5) cells[i]=0x1C;
        }
    }
}
void hook_ordinance_flowers(void *updater, void *map) {
    if (town_ordinances() & ORDINANCE_BEAUTIFUL) ordinance_water_flowers(map,1);
    ORD_FN(0x020491F0, void (*)(void *,void *))(updater,map);
}
void hook_ordinance_flowers_extra(void *updater, void *map, int day) {
    int beautiful = town_ordinances() & ORDINANCE_BEAUTIFUL;
    if (beautiful) ordinance_water_flowers(map,1);
    ORD_FN(0x020490EC, void (*)(void *,void *,int))(updater,map,day);
    /* Unlike the regular step, extra-day ageing leaves watered codes alone.
     * Normalize them so the following native breeding pass sees fresh flowers. */
    if (beautiful) ordinance_water_flowers(map,0);
}
void hook_ordinance_weeds(void *updater, void *map) {
    /* One native spawn batch in four, rather than all daily batches. */
    if ((town_ordinances() & ORDINANCE_BEAUTIFUL) &&
        ((int (*)(int))0x02063E30)(4) != 0) return;
    ORD_FN(0x020480E4, void (*)(void *,void *))(updater,map);
}

void hook_ordinance_shop_clock(u8 *minute_hour) {
    ORD_FN(0x0209D264, void (*)(u8 *))(minute_hour);
    if ((town_ordinances() & ORDINANCE_HOURS) &&
        (minute_hour[1] == 7 || minute_hour[1] == 23 || minute_hour[1] == 0))
        minute_hour[1] = 8;
}
/* Nook's opening-hour check also drives the town session's shop state. */
int hook_ordinance_shop_open(void) {
    u8 time[4];
    hook_ordinance_shop_clock(time);
    return time[1] >= 8 && time[1] < 23;
}
void hook_ordinance_shop_closing(u8 *time) {
    ORD_FN(0x02087308, void (*)(u8 *))(time);
    if (town_ordinances() & ORDINANCE_HOURS) {
        u8 now[4];
        ORD_FN(0x0209D264, void (*)(u8 *))(now);
        if (now[1] >= 7)
            ORD_FN(0x0209D60C, void (*)(u8 *,int))(time,1);
        time[0] = time[1] = 0;
        time[2] = 1;
    }
}

/* Suppress only the pending encounter, not the save system's dirty flag or
 * historical reset count. Both visitor selection and event priority query it. */
int hook_ordinance_resetti(u32 *pending) {
    if(town_ordinances() & ORDINANCE_NO_RESETTI) {
        *pending=0;
        return 0;
    }
    return *pending!=0;
}

/* Native state 9 is the packed-up resident eligible for removal after two
 * days. Resume its ordinary 0..7 schedule using the same native finish-event
 * routine (state 8), preserving identity, friendship, house and furniture. */
static void ordinance_keep_residents(u8 *villagers) {
    unsigned i;
    if(!villagers) return;
    for(i=0;i<8;i++) {
        u8 *v=villagers+i*0x700,*event;
        if(!ORD_FN(0x020030B4,int (*)(const u8 *))(v+0x6C0)) continue;
        event=ORD_FN(0x0207E5A8,u8 *(*)(u8 *))(v);
        if(event[0x10]==9) {
            event[0x10]=8;
            ORD_FN(0x0209B478,int (*)(u8 *))(event);
        }
    }
}
void hook_ordinance_resident_day(u8 *villagers,const u8 *now) {
    if(town_ordinances()&ORDINANCE_STAY) ordinance_keep_residents(villagers);
    ORD_FN(0x0207B314,void (*)(u8 *,const u8 *))(villagers,now);
}
void hook_ordinance_move_plan(u8 *villagers,const u8 *now) {
    if(!(town_ordinances()&ORDINANCE_STAY))
        ORD_FN(0x0207B380,void (*)(u8 *,const u8 *))(villagers,now);
}
int hook_ordinance_move_ready(u8 *villagers,const u8 *now) {
    if(town_ordinances()&ORDINANCE_STAY) return -1;
    return ORD_FN(0x0207B4CC,int (*)(u8 *,const u8 *))(villagers,now);
}
