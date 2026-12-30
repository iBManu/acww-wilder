/* ADMP: use a design as a brush and paint the town tile the player is facing. */
#include "acww.h"
#include "heap/eu_crops.h"
#include "heap/eu_ambassadors.h"
#include "heap/eu_public_projects.h"
#include "heap/eu_barriers.h"
unsigned s_barrier_kind;
static void brush_mesh(u8 *,int);
extern int s_sow_token;

#define BR_THUMB(a, t) ((t)((a) | 1))
#define BR_SCENE BR_THUMB(0x020B55BC, int (*)(void))
#define BR_SESSION (*(void **)0x020CC0C8)
#define BR_LINKED BR_THUMB(0x02073178, int (*)(void *))
#define BR_MAP (*(void **)0x021C7BA4)
#define BR_OPTIONS BR_THUMB(0x020989B4, u8 *(*)(u8 *))
#define BR_RESIDENT BR_THUMB(0x02098BC4, int (*)(u8 *))
#define BR_EQUIP BR_THUMB(0x02094EC4, int (*)(const u16 *))
#define BR_EQUIP_REQUEST BR_THUMB(0x020097BC, int (*)(u32, unsigned, int, int))
#define BR_SOUND BR_THUMB(0x02004100, void (*)(int))

#define BR_LOAD_BUTTONS BR_THUMB(0x02297E18, void (*)(u8 *))
#define BR_USE_TARGET BR_THUMB(0x02297158, int (*)(u8 *))
#define BR_DESIGN_AT BR_THUMB(0x02297104, int (*)(u8 *, unsigned))
#define BR_SET_STATE BR_THUMB(0x022040F8, void (*)(u8 *, int))
#define BR_BACK_TO_IDLE BR_THUMB(0x02297510, void (*)(u8 *))
#define BR_ERROR BR_THUMB(0x022974D4, void (*)(u8 *, int, int))
#define BR_DESIGN_WORN BR_THUMB(0x02296154, u16 (*)(void *, int))
#define BR_POCKET_WORN BR_THUMB(0x0229AB44, u16 (*)(void *, int))

#define BR_ACT_TARGET BR_THUMB(0x0200FAD4, int (*)(u32))
#define BR_POS_TILE BR_THUMB(0x0204EF38, void (*)(int *, int *, const void *))
#define BR_TILE_CENTER BR_THUMB(0x0204EEB4, void (*)(int *, int, int))
#define BR_REFILL_EFFECT BR_THUMB(0x0209067C, void (*)(int, const int *, const s16 *, int))
#define BR_ITEM_IN_ACRE BR_THUMB(0x0204ED00, const u16 *(*)(void *, int, int, int, int, int))
#define BR_MARKED BR_THUMB(0x0204E9B4, int (*)(void *, int, int))
#define BR_CAN_STEP BR_THUMB(0x02030FD4, int (*)(int, int, int, int, int))
#define BR_CHANGING BR_THUMB(0x0204547C, int (*)(const int *, int))
#define BR_SET_TOWN_ITEM BR_THUMB(0x02220304, void (*)(int, int, u16, int))
#define BR_REQ_CTOR BR_THUMB(0x0200E3B4, void (*)(u32 *))
#define BR_REQ_SET BR_THUMB(0x0200E394, void (*)(u32 *, int, int, int))
#define BR_REQ_SUBMIT BR_THUMB(0x0200E31C, int (*)(u32, u32 *))
#define BR_REQ_END BR_THUMB(0x0200E3A4, void (*)(u32 *))
#define BR_WATER_END BR_THUMB(0x0220C748, void (*)(u32))
#define BR_ANIM_DONE BR_THUMB(0x02056850, int (*)(const void *))
#define BR_STAND BR_THUMB(0x0200CF6C, int (*)(u32, int, int, int))
#define BR_CLEAR_FLAG BR_THUMB(0x0200ECF0, void (*)(u32, int))
#define BR_WATER_EFFECT BR_THUMB(0x0220C810, void (*)(u32))
#define BR_BODY_UPDATE BR_THUMB(0x020109E8, void (*)(u32))
#define BR_FOLLOW_POSITION BR_THUMB(0x0200EEBC, void (*)(u32, const void *))
#define BR_WATER_FACE BR_THUMB(0x0220C914, void (*)(u32))
#define BR_LOAD_MODEL BR_THUMB(0x0205E950, int (*)(void *, int, int))
#define BR_MODEL_BUFFER BR_THUMB(0x0205EBAC, u8 *(*)(void *, int))
#define BR_FLUSH ((void (*)(void *, u32))0x02117994)

#define BR_USE_BUTTON 15
#define BR_BUTTON_FIRST_TILE 0xC6
#define BR_MODEL 50
#define BR_REQUEST_CODE 0x13A8  /* state 3F's ordinal for held model #64, never written as an item */
#define BR_SWING 0x62         /* native shovel/refill state; seeds override its gesture */
#define BR_STROKE 0x51
#define BR_MARKER 0x4272
#define BR_PATH_FIRST 0xA7
#define BR_PATH_COUNT 32

static int brush_offline_town(void) {
    return BR_SCENE() == 0 && BR_SESSION && !BR_LINKED(BR_SESSION);
}

static int brush_button(u8 *menu) {
    return menu[0xAC] == 0 && brush_offline_town();
}

void hook_brush_buttons(u8 *menu) {
    int active = brush_button(menu);
    u16 *screen = (u16 *)(menu + 0x874);
    int x, y;
    if(active) *(u32 *)(menu+0x9C)&=~(7u<<9);
    BR_LOAD_BUTTONS(menu);
    if (!active) {
        return;
    }
    BR_THUMB(0x0200261C,void (*)(const char *,u32,int,int,int,int))(
        "menu/desi/barriers.bch",*ROOT_HEAP_PTR_ADDR,6,0xFA,0xFA,0x129);
    {int k;for(k=0;k<3;k++) for(y=0;y<4;y++) for(x=0;x<4;x++)
      screen[(4+y)*32+8+6*k+x]=(u16)(0x2000+0xFA+16*k+4*y+x);}
    for (y = 0; y < 4; y++) {
        for (x = 0; x < 4; x++) {
            u16 *tile = &screen[(8 + y) * 32 + 23 + x];
            *tile = (u16)((*tile & 0xF000) | (BR_BUTTON_FIRST_TILE + y * 4 + x));
        }
    }
}

/* Only these checks use the existing disposable design-umbrella path. The
 * actual equipped ID remains available to draw the brush and paint with it. */
u16 hook_brush_takeoff_worn(void *menu, int part) {
    u16 item = BR_POCKET_WORN(menu, part);
    return item == ITEM_BRUSH ? 0x13A0 : item;
}

u16 hook_brush_design_worn(void *menu, int part) {
    u16 item = BR_DESIGN_WORN(menu, part);
    return part == 2 && item == ITEM_BRUSH ? 0x13A0 : item;
}

/* Put the old physical tool in a pocket, reusing an existing brush's slot when possible.
 * As with an original umbrella, an equipped design umbrella has no pocket item. */
int dp_gallery_page(u8 *menu);
int dp_can_equip(unsigned design);
int dp_gallery_use(u8 *menu, unsigned place);
int hook_dp_selected(u8 *menu, unsigned place);
int dp_use_select(u8 *record, unsigned kind, unsigned design);
int dp_brush_code(u8 *record);

int hook_brush_design(u8 *menu) {
    u8 *rec, *options;
    u16 *pockets;
    u32 *flags;
    u16 old, brush = ITEM_BRUSH;
    int selected, seen = -1, free = -1, i;
    int build=brush_button(menu) && menu[0xAF]>=9 && menu[0xAF]<=11;
    if (dp_gallery_page(menu) && menu[0xAF] != BR_USE_BUTTON && !build) {
        return dp_gallery_use(menu, menu[0xAE]);
    }
    if ((!build && menu[0xAF] != BR_USE_BUTTON) || !brush_button(menu)) {
        return BR_USE_TARGET(menu);
    }
    rec = FN_PLAYER_RECORD_CURRENT();
    if (!rec || menu[0xAE] >= 8) {
        BR_BACK_TO_IDLE(menu);
        return 1;
    }
    selected = hook_dp_selected(menu, menu[0xAE]);
    if ((unsigned)selected >= 32) {
        BR_BACK_TO_IDLE(menu);
        return 1;
    }

    /* Empty, unreadable and corrupt records cannot become path IDs. */
    if (selected >= 8 && !dp_can_equip(selected)) {
        BR_BACK_TO_IDLE(menu);
        BR_SOUND(0x73);
        return 1;
    }
    old = *(u16 *)(rec + PREC_HELD_ITEM);
    if (old == ITEM_BRUSH) {
        if (!dp_use_select(rec,3,selected)) { BR_SOUND(0x73); return 1; }
        s_barrier_kind=build ? menu[0xAF]-8 : 0;
        options = BR_OPTIONS(rec);
        *options = (u8)((*options & 0x8F) | ((selected & 7) << 4));
        BR_SOUND(0xE);
        /* Rebuild the native held model and its uploaded texture, even though
         * brush and hammer deliberately share a virtual item ID. */
        BR_EQUIP(&brush);
        menu[0xB7]=2;
        BR_SET_STATE(menu,18);
        return 1;
    }
    if (old >= 0x13A0 && old <= 0x13A7) {
        old = ITEM_EMPTY;
    }
    pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    flags = (u32 *)(rec + PREC_POCKET_FLAGS);
    for (i = 0; i < POCKET_SLOTS; i++) {
        if (((*flags >> (i * 2)) & 3) == 0) {
            if (seen < 0 && pockets[i] == ITEM_BRUSH) {
                seen = i;
            }
            if (free < 0 && pockets[i] == ITEM_EMPTY) {
                free = i;
            }
        }
    }
    if (old != ITEM_EMPTY && seen < 0 && free < 0) {
        BR_ERROR(menu, 4, 1);
        BR_SOUND(0x73);
        return 1;
    }
    s_barrier_kind=build ? menu[0xAF]-8 : 0;
    if (!dp_use_select(rec,3,selected) || !BR_EQUIP(&brush)) {
        BR_ERROR(menu, 3, 1);
        BR_SOUND(0x73);
        return 1;
    }
    if (seen >= 0) {
        pockets[seen] = old;
    } else if (old != ITEM_EMPTY) {
        pockets[free] = old;
    }

    /* The native phone options occupy bits 0..3 and preserve bits 4..7. */
    options = BR_OPTIONS(rec);
    *options = (u8)((*options & 0x8F) | ((selected & 7) << 4));
    menu[0xB7] = 2; /* native wait for an umbrella/held item to finish equipping */
    BR_SET_STATE(menu, 18);
    BR_SOUND(0xE);
    return 1;
}

int hook_brush_equip_request(u32 actor, unsigned item, int priority, int next) {
    return seed_equip_request(actor,item,priority,next);
}

static int brush_pattern(u32 actor) {
    u8 *record;
    int resident;
    if (actor != FN_GET_PLAYER_ACTOR(4) || !brush_offline_town()) {
        return -1;
    }
    record = FN_PLAYER_RECORD_CURRENT();
    if (!record || *(const u16 *)(record + PREC_HELD_ITEM) != ITEM_BRUSH) {
        return -1;
    }
    resident = BR_RESIDENT(record);
    if ((unsigned)resident >= 4) {
        return -1;
    }
    { int code=dp_brush_code(record); if (code >= 0) return code; }
    return BR_PATH_FIRST + resident * 8 + ((*BR_OPTIONS(record) >> 4) & 7);
}

static const u16 *brush_paintable_cell(const int *tile) {
    void *map = BR_MAP;
    int x = tile[0], z = tile[1];
    const u16 *item;
    if (!map || (unsigned)x >= 0x100 || (unsigned)z >= 0x100) {
        return 0;
    }
    item = BR_ITEM_IN_ACRE(map, x >> 4, z >> 4, x & 15, z & 15, 0);
    return item && (barrier_is(*item) || ((*item == ITEM_EMPTY || (unsigned)(*item - BR_PATH_FIRST) < BR_PATH_COUNT || (unsigned)(*item-0xE00) < 24)
        && !BR_MARKED(map, x, z) && BR_CHANGING(tile, 0) < 0
        && BR_CAN_STEP(x, z, x, z, 1))) ? item : 0;
}

/* These three native states dispatch interaction requests before the older
 * item-only hook. Give the escort first refusal, including screen taps. */
int hook_brush_act(u32 actor);
int tools_action(u32 actor);
int hook_public_player_action(u32 actor) {
    if (actor == FN_GET_PLAYER_ACTOR(4)) {
        if (ambassador_travel_frame(actor)) return 1;
        if (public_work_searching()) return hook_brush_act(actor);
        if (tools_action(actor)) return 1;
        if ((PAD_PRESSED & KEY_A) && hook_brush_act(actor)) return 1;
        if (public_field_hall_after_cancel(actor))
            return 1;
    }
    return BR_THUMB(0x0200FFDC, int (*)(u32))(actor);
}

int hook_brush_act(u32 actor) {
    int tile[2], feet[2], aim[3];
    u32 req[8];
    int accepted, sow=WW_CROPS_ENABLED && seed_is(*(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM));
    if (ambassador_travel_frame(actor)) return 1;
    if (brush_offline_town() && public_field_escort_intro(actor))
        return 1;
    if ((PAD_PRESSED & KEY_A) &&
            ((brush_offline_town() && public_field_try(actor)) || public_camp_room_talk(actor)))
        return 1;
    if (actor == FN_GET_PLAYER_ACTOR(4) && public_work_searching())
        return 0;
    if (actor!=FN_GET_PLAYER_ACTOR(4) || !(PAD_PRESSED & KEY_A) || (!sow && brush_pattern(actor) < 0) || !brush_offline_town()) {
        return BR_ACT_TARGET(actor);
    }
    /* The native short-range field aim uses the player's actual yaw. The
     * interaction ray at actor+0x154 goes much farther than the tool strike. */
    BR_THUMB(0x0200F510, void (*)(int *, u32))(aim,actor);
    BR_POS_TILE(&tile[0], &tile[1], aim);
    BR_POS_TILE(&feet[0], &feet[1], (const void *)(actor + 0x5C));
    if (tile[0] == feet[0] && tile[1] == feet[1]) {
        /* At the inner corner of a diagonal, project from the tile's center
         * so a strike always lands in front of the player's tile. */
        aim[0] += (feet[0] << 13) + 0x1000 - *(const int *)(actor+0x5C);
        aim[2] += (feet[1] << 13) + 0x1000 - *(const int *)(actor+0x64);
        BR_POS_TILE(&tile[0], &tile[1], aim);
    }
    if(sow) {tile[0]=feet[0];tile[1]=feet[1];}
    if (!brush_paintable_cell(tile) || (!s_barrier_kind && barrier_is(*brush_paintable_cell(tile)))) {
        if(sow) {BR_SOUND(0x73);return 1;}
        return BR_ACT_TARGET(actor);
    }
    BR_REQ_CTOR(req);
    BR_REQ_SET(req, BR_SWING, 6, -1);
    req[3] = (sow ? BR_MARKER+2 : BR_MARKER) | ((u32)tile[0] << 16) | ((u32)tile[1] << 24);
    req[4] = 0; /* return to the ordinary field control state */
    accepted = BR_REQ_SUBMIT(actor, req);
    BR_REQ_END(req);
    return accepted;
}

static int brush_swing(u32 actor) {
    return (unsigned)(*(const u16 *)(actor + 0x7D0) - BR_MARKER) <= 3 && actor == FN_GET_PLAYER_ACTOR(4);
}

void hook_brush_face(u32 actor) {
    if (!brush_swing(actor)) {
        BR_WATER_FACE(actor);
    }
}

void hook_brush_follow(u32 actor, const void *position) {
    if (!brush_swing(actor)) {
        BR_FOLLOW_POSITION(actor, position);
    }
}

void hook_brush_stroke(u32 actor) {
    int tile[2], pattern;
    const u16 *cell;
    u16 *stamp = (u16 *)(actor + 0x7D0);
    u32 anim = *(const u32 *)(actor + 0x700);
    if (!brush_swing(actor)) {
        BR_WATER_EFFECT(actor);
        return;
    }
    if(*stamp==BR_MARKER+2 && (anim==0x49 || anim==BR_STROKE)) {
        BR_THUMB(0x0201042C,void (*)(u32,int,int,int))(actor,0x61,3,0);
        BR_BODY_UPDATE(actor);return;
    }
    if(*stamp==BR_MARKER+2 && anim==0x61 &&
       ((*(const u32 *)(actor+0x2D4)>>12)&65535)>=5) {
        *stamp=BR_MARKER+3;BR_CLEAR_FLAG(actor,0x1C);
        BR_POS_TILE(&tile[0],&tile[1],(const void *)(actor+0x7D4));
        if(!crops_sow(actor,tile)) BR_SOUND(0x73);
    }
    if (*stamp == BR_MARKER && anim == BR_STROKE &&
        ((*(const u32 *)(actor + 0x2D4) >> 12) & 0xFFFF) >= 5) {
        *stamp = BR_MARKER + 1; /* exactly one stroke; state 62 still advances normally */
        BR_CLEAR_FLAG(actor, 0x1C);
        pattern = brush_pattern(actor);
        BR_POS_TILE(&tile[0], &tile[1], (const void *)(actor + 0x7D4));
        cell = pattern >= 0 ? brush_paintable_cell(tile) : 0;
        if (cell) {
            int pos[3];
            s16 yaw = *(const s16 *)(actor + 0x8e);
            u16 next = *cell == (u16)pattern ? ITEM_EMPTY : (u16)pattern;
            if(s_barrier_kind) {
                unsigned key=pattern>=0xE00 ? pattern-0xE00+32 : pattern-0xA7;
                unsigned orientation=1u ^ ((((unsigned)(u16)yaw+0x2000)>>14)&1);
                next=barrier_code(s_barrier_kind-1,key,orientation);
                if(!barrier_change(tile[0],tile[1],next)) {BR_SOUND(0x73);BR_BODY_UPDATE(actor);return;}
            } else BR_SET_TOWN_ITEM(tile[0], tile[1], next, 0);
            BR_TILE_CENTER(pos,tile[0],tile[1]);
            BR_REFILL_EFFECT(7,pos,&yaw,0);
            /* State 5E's refill animation plays 0x841 through the actor's
             * sound emitter. TileEvent_StartUnitKind1 is a map event, not
             * an audio function; the brush must never call it here. */
            BR_THUMB(0x0200EDB0, int (*)(u32, int))(actor,0x841);
        }
    }
    BR_BODY_UPDATE(actor);
}

void hook_brush_end(u32 actor) {
    if (brush_swing(actor) && (*(const u32 *)(actor + 0x700) == BR_STROKE || *(const u32 *)(actor+0x700)==0x61)) {
        if (BR_ANIM_DONE((const void *)(actor + 0x2CC)) ||
            ((*(const u32 *)(actor + 0x2D4) >> 12) & 0xFFFF) >= 21) {
            if(crops_sow_wait()) return;
            *(u32 *)(actor + 0x7F8) = 0; /* admit the normal idle request */
            if(*(u16 *)(actor+0x7D0)==BR_MARKER+3 &&
               *(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM)==ITEM_EMPTY) {
                u16 empty=ITEM_EMPTY;
                if(BR_EQUIP(&empty)) s_sow_token=-2;
            } else {
                BR_STAND(actor,3,1,-1);
            }
        }
    } else {
        BR_WATER_END(actor);
    }
}

/* Replace the shovel scoop's two Nitro display lists with the six sides of a
 * flattened, flared brush head. The third and fourth lists hold the shaft. */
static const s8 brush_head[8][3] = {
    {-4, -2, 39}, {4, -2, 39}, {4, 5, 39}, {-4, 5, 39},
    {-14, -5, 96}, {14, -5, 96}, {14, 8, 96}, {-14, 8, 96}
};
static const s8 hammer_head[8][3] = {
    {-23,-9,70},{23,-9,70},{23,11,70},{-23,11,70},
    {-23,-9,96},{23,-9,96},{23,11,96},{-23,11,96}
};
static const u8 brush_faces[6][4] = {
    {0, 1, 5, 4}, {0, 4, 7, 3}, {1, 2, 6, 5},
    {3, 7, 6, 2}, {4, 5, 6, 7}, {0, 3, 2, 1}
};
static const s16 brush_normals[6][3] = {
    {0, -511, 0}, {-511, 0, -80}, {511, 0, -80},
    {0, 511, 0}, {0, 0, 511}, {0, 0, -511}
};
static const u16 brush_palette[16] = {
    0x1126, 0x1A36, 0x2594, 0x2E37, 0x3EDC, 0x4F7F, 0x3DEF, 0x6318,
    0x7BDD, 0x2595, 0x1970, 0x150D, 0x110A, 0x0D08, 0x0CC6, 0x0844
};

static u32 brush_xyz(int x, int y, int z) {
    return (x & 1023u) | ((y & 1023u) << 10) | ((z & 1023u) << 20);
}

static void brush_shape(u32 *display, unsigned words, int first) {
    unsigned i;
    int face, v;
    for (i = 0; i < words; i++) {
        display[i] = 0; /* NOP padding: the original shape offsets remain valid */
    }
    *display++ = 0x40; /* BEGIN */
    *display++ = 1;    /* quads */
    for (face = first; face < first + 3; face++) {
        for (v = 0; v < 4; v++) {
            const s8 *p = s_barrier_kind ? hammer_head[brush_faces[face][v]] : brush_head[brush_faces[face][v]];
            const s16 *normal = brush_normals[face];
            u32 u = (v == 0 || v == 3) ? 0 : 240;
            u32 t = p[2] > 39 ? 496 : 0;
            if (face >= 4) {
                t = face == 4 ? 496 : 0;
            }
            *display++ = 0x242221; /* NORMAL, TEXCOORD, VTX_10, NOP */
            *display++ = brush_xyz(normal[0], normal[1], normal[2]);
            *display++ = u | (t << 16);
            *display++ = brush_xyz(p[0], p[1], p[2]);
        }
    }
    *display = 0x41; /* END */
}

static void brush_mesh(u8 *mesh, int size) {
    int i, x, y, color;
    /* The ADMP scoop has two 16x32 blade materials. Keep its wood-textured
     * shaft and give the new blade a ferrule and parallel bristle stripes. */
    if (size != 3604 || *(const u32 *)mesh != 0x30444D42) {
        return;
    }
    brush_shape((u32 *)(mesh + 0x388), 244 / 4, 0);
    brush_shape((u32 *)(mesh + 0x47C), 384 / 4, 3);
    for (i = 0; i < 16; i++) {
        ((u16 *)(mesh + 0xDF4))[i] = brush_palette[i];
    }
    for (y = 0; y < 32; y++) {
        for (x = 0; x < 8; x++) {
            if (s_barrier_kind) {color=6+(x&1);color|=color<<4;} else if (y < 6) {
                color = y == 0 ? 6 : y == 1 ? 8 : y == 5 ? 6 : 7;
                color |= color << 4;
            } else {
                int a = 2 + ((x ^ (y >> 3)) & 3);
                color = (a + 1) << 4 | a;
            }
            mesh[0xBD4 + y * 8 + x] = (u8)color; /* scoop1 */
            mesh[0xCD4 + y * 8 + x] = (u8)color; /* scoop2 */
        }
    }
}

int hook_brush_load_model(void *pool, int index, int model) {
    /* Uses a separate copy of the shovel's mesh, then reshapes it before uploading. */
    if (model == BR_MODEL) {
        int size;
        if(WW_CROPS_ENABLED && seed_is(*(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM)))
            return BR_LOAD_MODEL(pool,index,50);
        size = BR_LOAD_MODEL(pool, index, 16);
        if (size > 0) {
            u8 *mesh = BR_MODEL_BUFFER(pool, index);
            brush_mesh(mesh, size);
            BR_FLUSH(mesh, size);
        }
        return size;
    }
    return BR_LOAD_MODEL(pool, index, model);
}
