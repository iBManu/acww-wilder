/* Scenes 6â€“8 use the same attic in different entry/session states. They do not
 * have a HouseRoom. Use the three padding bytes after the house's song bitset
 * for two compact surface records, covered by the usual town save checksum. */
#include "acww.h"

#define ATTIC_DECOR ((u8 *)(0x021E8F50 + 0x159D))
#define ATTIC_DECOR_MARK 0xA6
#define ATTIC_WALL_FIRST 0x1100
#define ATTIC_FLOOR_FIRST 0x1144
#define ATTIC_DESIGN_FIRST 0x1188
#define ATTIC_SCENE ((int (*)(void))(0x020B55BC | 1))
#define ATTIC_HOUSE_ROOM ((int (*)(void))(0x020B57CC | 1))
#define ATTIC_SESSION (*(u8 **)0x020CC0C8)
#define ATTIC_LINKED ((int (*)(void *))(0x02073178 | 1))
#define ATTIC_SCENE_SURFACES ((void (*)(void *, u16 *, int *, u16 *, int *))(0x0222ECB0 | 1))
#define ATTIC_WALL_RECORD ((void (*)(void *, const u16 *, int))(0x0222E99C | 1))
#define ATTIC_FLOOR_RECORD ((void (*)(void *, const u16 *, int))(0x0222E710 | 1))

static u8 *s_attic_shell;

typedef struct {
    u16 offset;
    s16 vanilla_s, vanilla_t, wallpaper_s, wallpaper_t;
} AtticWallTexCoord;

static const AtticWallTexCoord s_attic_wall_uv[] = {
#include "heap/eu_attic_wall_uv.inc"
};

/* Vanilla uses an atlas on this shape; ordinary wallpaper uses the same
 * repeating 64x128 image everywhere. Update the display list in RAM rather
 * than changing the vanilla model asset, so both modes share the room. */
static void attic_wall_uv(void *surface, int wallpaper) {
    u8 *model = *(u8 **)((u8 *)surface + 0x10F4);
    u8 *display_list;
    unsigned i;
    if (!model)
        return;
    switch (*(u32 *)model) {
        case 0x11D8: display_list = model + 0xC14; break; /* 1003 */
        case 0x11D0: display_list = model + 0x988; break; /* 1008 */
        default: return;
    }
    for (i = 0; i < sizeof(s_attic_wall_uv) / sizeof(s_attic_wall_uv[0]); i++) {
        const AtticWallTexCoord *uv = &s_attic_wall_uv[i];
        s16 *point = (s16 *)(display_list + uv->offset);
        point[0] = wallpaper ? uv->wallpaper_s : uv->vanilla_s;
        point[1] = wallpaper ? uv->wallpaper_t : uv->vanilla_t;
    }
    ((void (*)(const void *, u32))0x02117994)(display_list, 788);
}

typedef struct {u16 offset; s16 s,t;} AtticFloorTexCoord;
static const AtticFloorTexCoord s_attic_floor_uv[] = {
#include "heap/eu_attic_floor_uv.inc"
};
static void attic_floor_uv(void *surface, int kind) {
    u8 *model=*(u8 **)((u8 *)surface+0x20F4), *display;
    unsigned i;
    if(!model || (*(u32 *)model!=0x11D8 && *(u32 *)model!=0x11D0)) return;
    display=model+0x77C;
    /* Native carpets compose their full image from mirrored 128px quarters.
     * Both attic models put the floor material TEXIMAGE_PARAM at 0x294.
     * Match the regular room's S mirror for carpets; restore attic wood's
     * original flags for designs/default. Keep the existing texture binding. */
    *(u32 *)(model+0x294)=(*(u32 *)(model+0x294)&~(1u<<18)) | (kind==1 ? 1u<<18 : 0);
    for(i=0;i<sizeof(s_attic_floor_uv)/sizeof(s_attic_floor_uv[0]);i++) {
        const AtticFloorTexCoord *uv=&s_attic_floor_uv[i];
        s16 *p=(s16 *)(display+uv->offset);
        p[0]=uv->s;
        p[1]=kind==2 ? ((uv->t*5u+3)*10923u)>>16 : uv->t;
    }
    ((void (*)(const void *,u32))0x02117994)(model,*(u32 *)model);
}

static int is_attic(void) {
    return (unsigned)(ATTIC_SCENE() - 6) < 3;
}

static int attic_is_guest(void) {
    u8 *session = ATTIC_SESSION;
    return session && ATTIC_LINKED(session) && session[0x64] != 0;
}

int hook_attic_can_decorate(void) {
    return ATTIC_HOUSE_ROOM() || (is_attic() && !attic_is_guest());
}

/* 1..68: wallpaper/carpet. 69..100: one of 32 town designs. Bit 7 is
 * the original room's tiling mode; zero leaves the model's built-in texture. */
static void attic_write_surface(const u16 *item, int mode, int floor) {
    int index, first = floor ? ATTIC_FLOOR_FIRST : ATTIC_WALL_FIRST;
    if (!is_attic() || attic_is_guest()) {
        return;
    }
    if ((unsigned)(*item - first) < 68) {
        index = *item - first + 1;
    } else if ((unsigned)(*item - ATTIC_DESIGN_FIRST) < 32) {
        index = *item - ATTIC_DESIGN_FIRST + 69;
    } else if ((unsigned)(*item - 0x1600) < 24) {
        index = *item - 0x1600 + 101;
    } else {
        return;
    }
    if (ATTIC_DECOR[0] != ATTIC_DECOR_MARK) {
        ATTIC_DECOR[1] = ATTIC_DECOR[2] = 0;
        ATTIC_DECOR[0] = ATTIC_DECOR_MARK;
    }
    ATTIC_DECOR[floor + 1] = index | ((mode & 1) << 7);
}

static void attic_read_surface(u16 *item, int *mode, int floor) {
    int code = ATTIC_DECOR[floor + 1], index = code & 127;
    if (index >= 101 && index <= 124) {
        *item = 0x1600 + index - 101;
        *mode = code >> 7;
    } else if (index > 0 && index <= 100) {
        *item = index <= 68 ? (floor ? ATTIC_FLOOR_FIRST : ATTIC_WALL_FIRST) + index - 1
                           : ATTIC_DESIGN_FIRST + index - 69;
        *mode = code >> 7;
    }
}

void hook_attic_surfaces(void *shell, u16 *wall, int *wall_mode, u16 *floor, int *floor_mode) {
    ATTIC_SCENE_SURFACES(shell, wall, wall_mode, floor, floor_mode);
    s_attic_shell = is_attic() ? shell : 0;
    if (is_attic() && !attic_is_guest() && ATTIC_DECOR[0] == ATTIC_DECOR_MARK) {
        attic_read_surface(wall, wall_mode, 0);
        attic_read_surface(floor, floor_mode, 1);
    }
}

void hook_attic_floor_record(void *surface, const u16 *item, int mode) {
    ATTIC_FLOOR_RECORD(surface, item, mode);
    if(is_attic() && !attic_is_guest())
        attic_floor_uv(surface,(unsigned)(*item-ATTIC_FLOOR_FIRST)<68 ? 1 :
            ((unsigned)(*item-ATTIC_DESIGN_FIRST)<32 || (unsigned)(*item-0x1600)<24) ? 2 : 0);
    attic_write_surface(item, mode, 1);
}

void hook_attic_wall_record(void *surface, const u16 *item, int mode) {
    ATTIC_WALL_RECORD(surface, item, mode);
    if (is_attic() && !attic_is_guest())
        attic_wall_uv(surface, (unsigned)(*item - ATTIC_WALL_FIRST) < 68);
    attic_write_surface(item, mode, 0);
}

/* The walking player's service menu has one unused answer slot. Keep the
 * five waking-up options as they were. */
#define PHONE_OFFER ((void (*)(void *, const void *, int))(0x0222D4BC | 1))
#define PHONE_ANSWER ((void (*)(void *))(0x0222D2C0 | 1))
#define PHONE_TALK_ANSWERS ((void *(*)(void *))(0x02067C90 | 1))
#define PHONE_PICKED ((unsigned (*)(void *))(0x020AA930 | 1))
#define PHONE_SET_MESSAGE ((void (*)(void *, const u8 *, const void *))(0x02067D60 | 1))
#define PHONE_MESSAGES ((const void *)0x02243988)
#define PHONE_ATTIC_MENU 0x49
#define PHONE_ATTIC_WALL_RESTORED 0x4A
#define PHONE_ATTIC_FLOOR_RESTORED 0x4B
#define PHONE_ATTIC_POCKETS_FULL 0x4C
#define PHONE_ATTIC_ALREADY_DEFAULT 0x4D
#define PHONE_ATTIC_UNAVAILABLE 0x4E
#define ATTIC_MAT_BIND ((int (*)(void *, void *, const char *, const char *))(0x02056CAC | 1))
#define ATTIC_COPY_END ((void (*)(void *))(0x020B8E04 | 1))
#define ATTIC_SET_SCENE_WALL ((int (*)(int, const u16 *))(0x02034210 | 1))
#define ATTIC_SET_SCENE_FLOOR ((int (*)(int, const u16 *))(0x020341E0 | 1))

static const u8 s_attic_phone_choices[] = {8, 22, 17, 25, 23};
static const u8 s_attic_sub_choices[] = {26, 27, 28};
/* Native PhoneAnswers stores the number of answers as a byte. */
const u32 g_attic_phone_choices[] = {(u32)s_attic_phone_choices, sizeof(s_attic_phone_choices)};
const u8 g_attic_phone_next[] = {0x1B, 0x43, 0x17, PHONE_ATTIC_MENU, 0x20};
static const u32 s_attic_sub_menu[] = {(u32)s_attic_sub_choices, sizeof(s_attic_sub_choices)};

static u8 attic_remove_surface(int floor) {
    int mode, slot;
    u16 item = ITEM_EMPTY;
    u8 *rec, *surface, *bind;
    u16 *pockets;
    if (ATTIC_SCENE() != 7 || attic_is_guest() || !s_attic_shell)
        return PHONE_ATTIC_UNAVAILABLE;
    if (ATTIC_DECOR[0] != ATTIC_DECOR_MARK)
        return PHONE_ATTIC_ALREADY_DEFAULT;
    attic_read_surface(&item, &mode, floor);
    if (item == ITEM_EMPTY)
        return PHONE_ATTIC_ALREADY_DEFAULT;

    rec = FN_PLAYER_RECORD_CURRENT();
    if (!rec)
        return PHONE_ATTIC_UNAVAILABLE;
    pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    for (slot = 0; slot < 15 && pockets[slot] != ITEM_EMPTY; slot++) {}
    if (slot == 15)
        return PHONE_ATTIC_POCKETS_FULL;

    surface = s_attic_shell + (floor ? 0x1228 : 0x128);
    bind = surface + (floor ? 0x20F4 : 0x10F4);
    if (!ATTIC_MAT_BIND(bind, *(void **)(bind + 8), floor ? "attic_floor" : "attic_wall",
                        floor ? "attic_floor_pl" : "attic_wall_pl"))
        return PHONE_ATTIC_UNAVAILABLE;
    ATTIC_COPY_END(surface + 4);
    *(u16 *)surface = ITEM_EMPTY;
    *(u16 *)(surface + 2) = ITEM_EMPTY;
    *(int *)(bind - 4) = 0;
    if (floor) {
        attic_floor_uv(surface,0);
        ATTIC_SET_SCENE_FLOOR(7, (u16 *)(surface + 2));
    }
    else {
        attic_wall_uv(surface, 0);
        ATTIC_SET_SCENE_WALL(7, (u16 *)(surface + 2));
    }

    /* A pattern is already in the design book; its internal rendering token
     * is not an item that can live in the player's pockets. */
    if (item < ATTIC_DESIGN_FIRST) {
        *(u32 *)(rec + PREC_POCKET_FLAGS) &= ~(3u << (2 * slot));
        pockets[slot] = item;
    }
    ATTIC_DECOR[floor + 1] = 0;
    return floor ? PHONE_ATTIC_FLOOR_RESTORED : PHONE_ATTIC_WALL_RESTORED;
}

extern void hook_phone_msg_open(u32 obj);

void hook_attic_phone_after(u8 *obj) {
    hook_phone_msg_open((u32)obj);
    if (obj[0x2AE] == PHONE_ATTIC_MENU)
        PHONE_OFFER(obj, s_attic_sub_menu, 2);
}

void hook_attic_phone_answer(u8 *obj) {
    if (obj[0x2AE] == PHONE_ATTIC_MENU) {
        void *talk = *(void **)(obj + 0x2CC);
        unsigned pick = PHONE_PICKED(PHONE_TALK_ANSWERS(talk));
        u8 msg = pick < 2 ? attic_remove_surface(pick) : 0x1F;
        PHONE_SET_MESSAGE(talk, &msg, PHONE_MESSAGES);
    } else {
        PHONE_ANSWER(obj);
    }
}
