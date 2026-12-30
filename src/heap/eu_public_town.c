#include "heap/eu_public_projects.h"
#include "mod_features.h"
#include "heap/eu_camp_residents.h"
#include "heap/eu_ambassadors.h"

#define PW_THUMB(a, t) ((t)((a) | 1))
#define PW_HALL_ORIGINAL PW_THUMB(0x0225CD24, void (*)(u8 *, u32))
#define PW_CHOICES PW_THUMB(0x02015B30, void *(*)(u8 *))
#define PW_PICKED PW_THUMB(0x020AA930, int (*)(void *))
#define PW_SAY PW_THUMB(0x02067D60, void (*)(void *, const u8 *, const char *))
#define PW_FILE_TABLE ((const char *const *)0x0225F0CC)
#define PW_CLOCK PW_THUMB(0x0209D7E4, void (*)(u8 *))
#define PW_TOWN_SOURCES PW_THUMB(0x0204DFE4, void *(*)(UrbanTown *, int))
#define PW_RANDOM_MOVE PW_THUMB(0x0207B8C4, void (*)(u8 *, const u8 *))

static int public_camp_advance(PublicProjects *p, u8 *villagers, const u8 *now) {
    CampMoveContext ctx;
    CampResidents residents;
    u32 day = project_day(now);
    int moved;
    if (!p || p->camp.phase == CAMP_UNBUILT || day <= p->camp.day)
        return 0;
    ctx.villagers = villagers;
    ctx.now = now;
    camp_native_residents(&residents, &ctx);
    if (p->camp.phase == CAMP_BUILDING) {
        int dx, dz;
        for (dz = -1; dz <= 1; dz++) for (dx = -1; dx <= 1; dx++) {
            int x = p->camp.x+dx, z = p->camp.z+dz;
            if ((unsigned)(x-16) < 64 && (unsigned)(z-16) < 64) {
                u16 *item = &PROJECT_TOWN->items[((z>>4)-1)*4+(x>>4)-1][(z&15)*16+(x&15)];
                if (urban_removable(*item)) {
                    if (exotic_tree_record())
                        xf_mark(exotic_tree_record(),x,z,0);
                    *item = ITEM_EMPTY;
                }
            }
        }
    }
    moved = camp_move_in(&p->camp, day, &residents, camp_native_move);
    camp_update(&p->camp, day, *(const u32 *)0x021DA9FC, &residents);
    return moved;
}

static const char *public_hall_file(u8 *talk) {
    u8 *clerk = *(u8 **)(talk + 0xAC);
    return PW_FILE_TABLE[3 * *(int *)(clerk + 0x804)];
}

static void public_hall_say(u8 *talk, u8 line) {
    PW_SAY(*(void **)(talk + 0x3C), &line, public_hall_file(talk));
}

static void public_discard_old_markers(void) {
    u8 *rec = FN_PLAYER_RECORD_CURRENT();
    u16 *pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    u32 *flags = (u32 *)(rec + PREC_POCKET_FLAGS);
    int i, j;
    for (i = 0; i < POCKET_SLOTS; i++) {
        if (pockets[i] == PROJECT_MARKER_ITEM) {
            pockets[i] = ITEM_EMPTY;
            *flags &= ~(3u << (2*i));
        }
    }
    for (i = 0; i < 16; i++)
        for (j = 0; j < URBAN_TILES; j++)
            if (PROJECT_TOWN->items[i][j] == PROJECT_MARKER_ITEM)
                PROJECT_TOWN->items[i][j] = ITEM_EMPTY;
}

static unsigned public_clerk(u8 *talk) {
    return *(unsigned *)(*(u8 **)(talk + 0xAC) + 0x804) & 1;
}

void hook_public_hall_line_end(u8 *talk, u32 arg) {
    u8 line = talk[0x1E];
    if (line == 0xB7) ambassador_travel_queue(s_amb_target);
    if (line == 0xA2) {
        /* Reuse the end of the native successful move conversation. It
         * schedules a fade and sends the player out the correct entrance. */
        public_field_queue_escort();
        talk[0x1E] = 0x3C;
    }
    PW_THUMB(0x0225D020, void (*)(u8 *, u32))(talk, arg);
    if (line == 0xA2 && talk[0x1E] == 0x3C)
        talk[0x1E] = line;
}

static unsigned public_hall_menu(void) {
    PublicProjects *p = project_save_record();
    return p && p->kind ? 0xA8 : 0xA0;
}

void hook_public_hall_answer(u8 *talk, u32 arg) {
    unsigned line = talk[0x1E];
    unsigned pick = PW_PICKED(PW_CHOICES(talk));
    if (line == 0xA1 && pick == 2) {
        public_hall_say(talk, 0xDA);
    } else if ((line == 0xDA || line == 0xE7 || line == 0xE8) && pick < 5) {
        unsigned flags = town_ordinances();
        public_hall_say(talk, pick == 4 ? 52 :
            pick == 0 ? ((flags & ORDINANCE_BEAUTIFUL) ? 0xDC : 0xDB) :
                        pick == 1 ? ((flags & ORDINANCE_HOURS) ? 0xDE : 0xDD) :
                        pick == 2 ? ((flags & ORDINANCE_NO_RESETTI) ? 0xE1 : 0xE0) :
                        WW_CROPS_ENABLED ? 0xE6 : ((flags & ORDINANCE_STAY) ? 0xE5 : 0xE4));
    } else if(line==0xE6 && pick<3) {
        unsigned flags=town_ordinances();
        if(!WW_CROPS_ENABLED) {public_hall_say(talk,pick==0 ?
            ((flags&ORDINANCE_STAY) ? 0xE5 : 0xE4) : 52);return;}
        public_hall_say(talk,pick==2 ? 52 : pick==0 ?
            ((flags&ORDINANCE_CROPS) ? 0xE3 : 0xE2) :
            ((flags&ORDINANCE_STAY) ? 0xE5 : 0xE4));
    } else if (line == 0xDF && pick == 0) {
        public_hall_say(talk, 52);
    } else if (((line >= 0xDB && line <= 0xDE) || line == 0xE0 || line == 0xE1 || line == 0xE2 || line == 0xE3 || line == 0xE4 || line == 0xE5) && pick < 2) {
        if (pick == 1) public_hall_say(talk, 52);
        else {
            unsigned flag = line <= 0xDC ? ORDINANCE_BEAUTIFUL : line <= 0xDE ? ORDINANCE_HOURS : line <= 0xE1 ? ORDINANCE_NO_RESETTI : line <= 0xE3 ? ORDINANCE_CROPS : ORDINANCE_STAY;
            int active = line == 0xDB || line == 0xDD || line == 0xE0 || line == 0xE2 || line == 0xE4;
            public_hall_say(talk, town_ordinance_set(flag,active) ?
                (active ? 0xE7 : 0xE8) : 0xDF);
        }
    } else if ((line == 4 || line == 28 || line == 52 || line == 93 || line == 94) &&
            (pick == 2 || pick == 3)) {
        public_hall_say(talk, pick == 2 ? 0xA1 : public_hall_menu());
    } else if ((line == 8 || line == 99 || line == 100) && pick == 2) {
        public_hall_say(talk, public_hall_menu());
    } else if (line == 0xA1 && pick == 3) {
        public_hall_say(talk,52); /* Other services: Back. */
    } else if (line>=0xC0 && line<=0xD8 && pick<5) {
        unsigned page=line-0xC0;
        if(pick<2) {
            AmbassadorTown dest;
            struct { u32 magic;u16 count,version;AmbassadorTown towns[50]; } data;
            if(AMB_READ("menu/bbs/ambtown.bin",&data,sizeof(data))==sizeof(data)) {
                dest=data.towns[page*2+pick];s_amb_target=dest.id;
                public_hall_say(talk,0xB6);
            }
        } else public_hall_say(talk,pick==4 ? 0xA1 :
            0xC0+(pick==2 ? (page==24 ? 0 : page+1) : (page ? page-1 : 24)));
    } else if (line==0xB6 && pick<2) {
        public_hall_say(talk,pick ? 0xA1 : 0xB7);
    } else if (line==0xB8 && pick<2) {
        if(!pick) ambassador_travel_queue(0);
        public_hall_say(talk,pick ? 0xA1 : 0xB9);
    } else if(line==0xB4 && pick<2) {
        public_hall_say(talk,pick ? 0xA1 : ambassador_reissue());
    } else if ((line == 0xA0 || line == 0xA8) && pick == 2) {
        public_hall_say(talk,52);
    } else if (line == 0xB1 && pick < 2) {
        public_hall_say(talk, pick == 0 ? ambassador_hall_join() : 0xB3);
    } else if (line == 0xA1 && pick < 2) {
        {
            u8 *rec = FN_PLAYER_RECORD_CURRENT();
            int (*flag)(void *, int) = PW_THUMB(0x02098390, int (*)(void *, int));
            if (pick == 0) {
                int heard = flag(rec, 4);
                if (!heard)
                    PW_THUMB(0x02098368, void (*)(void *, int))(rec, 4);
                public_hall_say(talk, heard ? 0x19 : 0x1A);
            } else {
                public_hall_say(talk, flag(rec, 1) ? 0x60 : 0x35);
            }
        }
    } else if (line == 0xA0 && pick < 2) {
        PublicProjects *p = project_save_record();
        ProjectFunding *fund = project_funding_record();
        int result = p && fund && !fund->active ? project_issue(p, PROJECT_TOWN, pick + 1) :
                                                    URBAN_ALREADY_SCHEDULED;
        if (result == URBAN_OK) {
            public_discard_old_markers();
            fund->clerk = public_clerk(talk);
        }
        public_hall_say(talk, result == URBAN_OK ? 0xA2 :
                              result == URBAN_KEEP_TWO ? 0xA4 :
                              result == PROJECT_CAMP_EXISTS ? 0xA5 : 0xA3);
    } else if (line == 0xA8 && pick < 2) {
        PublicProjects *p = project_save_record();
        ProjectFunding *fund = project_funding_record();
        if (p && fund) {
            public_discard_old_markers();
            p->placed = 0;
            fund->clerk = public_clerk(talk);
            if (pick == 1)
                p->kind = PROJECT_NONE;
        }
        public_hall_say(talk, pick == 1 ? 0xA9 : 0xA2);
    } else {
        PW_HALL_ORIGINAL(talk, arg);
    }
}

/* A consecutive ordinal: the work queue uses day + 1 even at a
 * month or year boundary. Wild World's town day runs from 6 a.m. */
u32 project_day(const u8 *t) {
    static const u16 month_days[] = { 0,31,59,90,120,151,181,212,243,273,304,334 };
    unsigned year = t[5], month = t[4], day = t[3];
    if (month < 1 || month > 12 || day < 1 || day > 31)
        return 0;
    return 2 + year * 365 + ((year + 3) >> 2) + month_days[month-1] + day
             + (month > 2 && !(year & 3)) - (t[2] < 6);
}

void *hook_public_town_sources(UrbanTown *town, int heap) {
    PublicProjects *p = project_save_record();
    if (town == PROJECT_TOWN) {
        ProjectFunding *fund = project_funding_record();
        u8 now[8];
        ambassador_travel_loaded();
        public_camp_return_to_town();
        ambassador_native_tick();
        if (p && (p->bridge.tag || p->camp.phase != CAMP_UNBUILT)) {
            PW_CLOCK(now);
            if (p->bridge.tag)
                urban_finish(town, &p->bridge, project_day(now));
            public_camp_advance(p, CAMP_TOWN_ROSTER, now);
        }
        if (p && fund && fund->active == 2 && !p->bridge.tag && p->camp.phase != CAMP_BUILDING)
            fund->active = 0;
    }
    return PW_TOWN_SOURCES(town, heap);
}

void hook_public_camp_day(u8 *villagers, const u8 *now) {
    if (!public_camp_advance(project_save_record(), villagers, now))
        PW_RANDOM_MOVE(villagers, now);
}


/* Build the same icon records as the vanilla scanner, using the model
 * in the town layout immediately after a public work completes. */
void hook_public_map_bridges(void *icons) {
    static const u8 offsets[4][2] = {{1,3},{3,1},{0,4},{2,4}};
    void *session = *(void **)0x020CC0C8;
    unsigned x,z,n=0;
    if (!session || PW_THUMB(0x02073178, int (*)(void *))(session)) {
        PW_THUMB(0x02296714, void (*)(void *))(icons);
        return;
    }
    /* The game reserves the first three icon slots for bridges. */
    for (z=1;z<=4 && n<3;z++) for (x=1;x<=4 && n<3;x++) {
        unsigned tile;
        int k=urban_bridge_icon(PROJECT_TOWN->models[z*6+x],&tile);
        if (k>=0) {
            PW_THUMB(0x02296824, void (*)(void *,int,int,int,int))(
                icons,n++,(x*16+(tile&15))*2+1+offsets[k][0],
                          (z*16+(tile>>4))*2+1+offsets[k][1],k);
        }
    }
}

static void public_map_marker(u8 *pixels, int sx, int sz) {
    static const char sign[7][8] = {
        "0001000", "0012100", "0012100", "0122210", "0121210", "1211121", "1111111",
    };
    int dx, dz;
    for (dz = 0; dz < 7; dz++) {
        for (dx = 0; dx < 7; dx++) {
            int x = sx+dx-3, z = sz+dz-3;
            int ink = sign[dz][dx] - '0';
            if (ink && (unsigned)x < 128 && (unsigned)z < 128) {
                u8 *at = pixels + ((z>>5)*4+(x>>5))*512 +
                         (((z&31)>>3)*4+((x&31)>>3))*32 + (z&7)*4 + ((x&7)>>1);
                unsigned shift = (x&1)*4;
                *at = (*at & ~(15 << shift)) | ((ink == 1 ? 13 : 14) << shift);
            }
        }
    }
}

void hook_public_map_pixels(u8 *pixels, void *destination) {
    PublicProjects *p = project_save_record();
    /* The stock map paints bridge terrain from the loaded acre collision. */
    if (p && (p->camp.phase == CAMP_OPEN || p->camp.phase == CAMP_CLOSING))
        public_map_marker(pixels, (p->camp.x-16)*2+1, (p->camp.z-16)*2+1);
    PW_THUMB(0x02296014, void (*)(void *, void *))(pixels, destination);
}
