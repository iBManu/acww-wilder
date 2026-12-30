#include "heap/eu_glowing_spot.h"
#include "heap/eu_crops.h"
/* Extra fruit species reuse the stock tree growth and map codes. A saved bit
 * per town tile distinguishes each species from its stock tree counterpart. */
#include "acww.h"
#include "ftr_shared.h"

#define EXOTIC_FIRST 0x1598
#define EXOTIC_KINDS 7
/* Let old items keep their own IDs, names and models while growth is paused. */
#define XF_GROWTH_ENABLED 0
#define XF_FN(a,t) ((t)((a) | 1))
#define XF_TOWN_MAP (*(void **)0x021C7BA8)
#define XF_OWN (*(const u32 *)0x021F0850)
#define XF_TILE XF_FN(0x0204ED00, u16 *(*)(void *, int, int, int, int, int))
#define XF_SET XF_FN(0x0204EC58, int (*)(void *, const u16 *, int, int, int))

u8 *exotic_tree_record(void);

/* Lemon, lychee, mango, durian, persimmon, banana. */
static const u16 xf_seed[EXOTIC_KINDS] = {0x47, 0x4f, 0x2f, 0x37, 0x3f, 0xc8, 0x4f};
static const u8 xf_stock[EXOTIC_KINDS] = {2, 4, 3, 0, 1, 0, 4};
static const s8 xf_tree_line[5] = {2, 3, 4, 0, 6};

static int exotic_ordinal(unsigned item) {
    unsigned offset = item - EXOTIC_FIRST;
    unsigned k = (offset * 57) >> 9;
    return offset < EXOTIC_KINDS * 9 && offset == k * 9 ? (int)k : -1;
}

u16 hook_exotic_fruit_id(unsigned ordinal) {
    if(!XF_GROWTH_ENABLED && ordinal>=5)
        ordinal=ordinal<5+EXOTIC_KINDS ? xf_stock[ordinal-5] : 0;
    if (ordinal < 5)
        return 0x1518 + ordinal;
    if (ordinal < 5 + EXOTIC_KINDS)
        return EXOTIC_FIRST + (ordinal - 5) * 9;
    return 0x1518;
}

int hook_exotic_is_fruit(const u16 *item) {
    return (unsigned)(*item - 0x1518) < 5 || exotic_ordinal(*item) >= 0;
}

static unsigned xf_bit(int x, int z) {
    return (x - 16) + (z - 16) * 64;
}

static void xf_mark(u8 *bits, int x, int z, int marked) {
    if ((unsigned)(x - 16) < 64 && (unsigned)(z - 16) < 64) {
        unsigned i = xf_bit(x, z);
        u8 flag = 1 << (i & 7);
        if (marked)
            bits[i >> 3] |= flag;
        else
            bits[i >> 3] &= ~flag;
    }
}

static int xf_species_at(unsigned code, int x, int z) {
    u8 *bits;
    unsigned i;
    if (!XF_GROWTH_ENABLED || (unsigned)(x - 16) >= 64 || (unsigned)(z - 16) >= 64 ||
            ((code < 0x2f || code > 0x56) && (code < 0xc8 || code > 0xcf)))
        return -1;
    bits = exotic_tree_record();
    i = xf_bit(x, z);
    if (!bits || !(bits[i >> 3] & (1 << (i & 7))))
        return -1;
    return code >= 0x47 && code <= 0x56 ? xf_tree_line[(code - 0x2f) >> 3] : -1;
}

/* Insert a fruit question just before the original destination prompt. */
static u8 s_taxi_fruit, s_taxi_resume;
static const char xf_taxi_file[] = "sp_etc_sequence3";

static void xf_taxi_say(void *talk, u8 line) {
    XF_FN(0x02067D60, void (*)(void *, const u8 *, const char *))(
        talk, &line, xf_taxi_file);
}

void hook_taxi_fruit_prompt(void *talk, const u8 *line, const char *file) {
    if ((*line == 0x0f || *line == 0x10) && XF_FN(0x020A0730, int (*)(void))()) {
        s_taxi_fruit = 0;
        s_taxi_resume = *line;
        xf_taxi_say(talk, 0x34);
    } else {
        XF_FN(0x02067D60, void (*)(void *, const u8 *, const char *))(talk,line,file);
    }
}

void hook_taxi_fruit_answer(u8 *receiver) {
    unsigned page = receiver[0x1e] - 0x34;
    int pick;
    void *talk;
    if (page >= 2 || !s_taxi_resume) {
        XF_FN(0x0225C5C8, void (*)(u8 *))(receiver);
        return;
    }
    talk = *(void **)(receiver + 0x3c);
    pick = XF_FN(0x020AA930, int (*)(void *))(
        XF_FN(0x02067C90, void *(*)(void *))(talk));
    if ((unsigned)pick >= (page ? 3u : 5u))
        return;
    if ((!page && pick == 4) || (page && pick == 2)) {
        xf_taxi_say(talk, page ? 0x34 : 0x35);
    } else {
        s_taxi_fruit = page ? 4+pick : pick;
        xf_taxi_say(talk, s_taxi_resume);
        s_taxi_resume = 0;
    }
}

void hook_exotic_town_trees(u32 *record) {
    unsigned chosen=s_taxi_fruit ? s_taxi_fruit-1 : record[1];
    unsigned x,z;int k;
    u8 *bits;
    if(!XF_GROWTH_ENABLED && chosen>=5) chosen=record[1]<5 ? record[1] : 0;
    k=XF_GROWTH_ENABLED ? (chosen==5 ? 0 : chosen==11 ? 6 : -1) : -1;
    record[1]=k<0 ? chosen : xf_stock[k];
    XF_FN(0x0204C440, void (*)(void *))(record);
    if(k>=0) {
        bits=exotic_tree_record();
        if(bits) for(z=16;z<80;z++) for(x=16;x<80;x++) {
            u16 *cell=XF_TILE((void *)*TOWN_MAP_PTR_ADDR,x>>4,z>>4,x&15,z&15,0);
            if(cell && *cell>=0x2f && *cell<=0x56) {
                *cell=xf_seed[k]+7;xf_mark(bits,x,z,1);
            }
        }
    }
    record[1]=chosen;s_taxi_fruit=0;s_taxi_resume=0;
}

void hook_exotic_sign_name(void *name, const u16 *fallback) {
    u16 item = hook_exotic_fruit_id(XF_OWN);
    (void)fallback;
    XF_FN(0x020628F4, void (*)(void *, const u16 *))(name, &item);
}

int hook_exotic_tile_put(int player, const int *tile, unsigned item, unsigned before,
                         int kind, int arg1, int arg2, int place, int layer, int token) {
    u8 *bits = 0;
    int k = -1, ok;
    if(!XF_GROWTH_ENABLED && kind==0x13 && (before==0xfc || before==0xfd) && exotic_ordinal(item)>=0) return 0;
    if (!layer && kind == 0x13 &&
            (before == 0xfc || before == 0xfd) && exotic_ordinal(item) >= 0 && exotic_ordinal(item) != 0 && exotic_ordinal(item) != 6)
        return 0;
    if (!layer && kind == 0x13 && (before == 0xfc || before == 0xfd) &&
            (unsigned)(tile[0] - 16) < 64 && (unsigned)(tile[1] - 16) < 64) {
        bits = exotic_tree_record();
        k = exotic_ordinal(item);
        if (bits && k >= 0)
            item = xf_seed[k];
    }
    ok = crops_commit
         (player, tile, item, before, kind, arg1, arg2, place, layer, token);
    if (ok && bits)
        xf_mark(bits, tile[0], tile[1], k >= 0);
    return ok;
}

u16 hook_exotic_drop_item(const u16 *answer, unsigned code) {
    unsigned tile = answer[1];
    int k = xf_species_at(code, tile >> 8, tile & 0xff);
    return k < 0 ? glowing_tree_drop(answer,code,XF_FN(0x02044E00, u16 (*)(const u16 *, unsigned))(answer, code)) :
                  hook_exotic_fruit_id(5 + k);
}

/* The stock outdoor icons are single-shaped models. Borrow their transform
 * and material for one draw, then restore the original shape. The custom GX
 * list sets its own colours and turns texturing off for that shape. */
static int xf_draw_tree_species = -1;
static u32 *xf_draw_lists[EXOTIC_KINDS];
static u32 xf_draw_sizes[EXOTIC_KINDS];
static u32 xf_draw_heap;
static int xf_draw_attempted;
extern void hook_ov003_draw_item(u8 *);
extern void hook_ov003_teardown(void);

static u32 *xf_override_shape(u32 *holder, int species, u32 *saved) {
    u8 *model, *dictionary, *shape;
    u32 *display;
    if (!holder || (unsigned)species >= EXOTIC_KINDS)
        return 0;
    model = (u8 *)holder[0x5c / 4];
    if (!model || model[0x19] != 1)
        return 0;
    if (!xf_draw_lists[species] && !(xf_draw_attempted & (1<<species))) {
        char path[]="/fg/icon/xfruit0.bin";path[15]=(char)('0'+species);
        xf_draw_heap=*ROOT_HEAP_PTR_ADDR;
        if(xf_draw_heap && FN_HEAP_ALLOCATABLE(xf_draw_heap,4)>=0x4000) {
            xf_draw_lists[species]=FN_FS_LOAD_DECOMPRESS(path,xf_draw_heap,4,&xf_draw_sizes[species]);
            if(xf_draw_lists[species]) xf_draw_attempted|=1<<species;
        }
    }
    if(!xf_draw_lists[species]) return 0;
    dictionary = model + *(u32 *)(model+0xC);
    if (dictionary[1] != 1)
        return 0;
    shape = dictionary + *(u32 *)(dictionary + *(u16 *)(dictionary+6) + 4);
    display = (u32 *)(shape + 8);
    saved[0] = display[0];
    saved[1] = display[1];
    display[0] = (u32)xf_draw_lists[species] - (u32)shape;
    display[1] = xf_draw_sizes[species];
    return display;
}

static void xf_restore_shape(u32 *display, const u32 *saved) {
    if (display) {
        display[0] = saved[0];
        display[1] = saved[1];
    }
}

void hook_exotic_ground_draw(u8 *frame) {
    u16 *item = *(u16 **)(frame+0x90);
    unsigned offset = *item - EXOTIC_FIRST;
    u32 saved[2], *display = 0;
    if (offset < EXOTIC_KINDS * 9) {
        u32 *ctx = *(u32 **)frame;
        unsigned icon = FN_ITEM_ICON_ID(item);
        if (icon < 0x49)
            display = xf_override_shape((u32 *)ctx[0x50/4+icon], (offset*57)>>9, saved);
    }
    hook_ov003_draw_item(frame);
    xf_restore_shape(display, saved);
}

/* Flying and picked-up items carry the same ID as the one on the ground.
 * Branches still pass the stock ID, whose species is scoped to that tree. */
int hook_exotic_draw_moving_fruit(void *process, unsigned fruit, const void *position,
                                 int alpha, const void *scale, int ax, int ay, int az) {
    u32 saved[2], *display = 0;
    u16 item = (u16)fruit;
    unsigned offset = fruit - EXOTIC_FIRST;
    int species = offset < EXOTIC_KINDS * 9 ? (int)((offset*57)>>9) : -1;
    int tree = xf_draw_tree_species, result;
    if(crop_icon(fruit) || crop_is(fruit)) {crops_draw_item(fruit,position,scale);return 1;}
    if (species < 0 && ((tree == 5 && fruit == 0x1548) ||
            ((unsigned)tree < 5 && fruit == 0x1518 + xf_stock[tree])))
        species = tree;
    if (species >= 0) {
        unsigned icon = FN_ITEM_ICON_ID(&item);
        if (icon < 0x49)
            display = xf_override_shape(((u32 **)process)[0x50/4+icon], species, saved);
    }
    result = XF_FN(0x02221F64, int (*)(void *, unsigned, const void *, int, const void *, int, int, int))
                   (process, fruit, position, alpha, scale, ax, ay, az);
    xf_restore_shape(display, saved);
    return result;
}

typedef struct { s32 value[12]; } ExoticTreeMatrix;
void hook_exotic_shaking_tree(void *process, const u16 *code, int x, int z,
                             const s32 *pos, ExoticTreeMatrix matrix) {
    int previous = xf_draw_tree_species;
    xf_draw_tree_species = xf_species_at(*code, x, z);
    XF_FN(0x0222192C, void (*)(void *, const u16 *, int, int, const s32 *, ExoticTreeMatrix))
        (process, code, x, z, pos, matrix);
    xf_draw_tree_species = previous;
}

/* The animation also derives an item ID independently of the pending
 * destination tile. Carry the source tree's species to that spawn call. */
static int xf_falling_species = -1;
void hook_exotic_drop_animation(const u16 *tree, int player, const int *tile) {
    int previous = xf_falling_species;
    xf_falling_species = xf_species_at(*tree, tile[0], tile[1]);
    XF_FN(0x0221F150, void (*)(const u16 *, int, const int *))(tree, player, tile);
    xf_falling_species = previous;
}

void hook_exotic_spawn_falling(int player, unsigned item, const void *tile,
                              const void *position, int drop_lost, int slot) {
    if (xf_falling_species >= 0)
        item = hook_exotic_fruit_id(5 + xf_falling_species);
    XF_FN(0x0221D298, void (*)(int, unsigned, const void *, const void *, int, int))
        (player, item, tile, position, drop_lost, slot);
}

void hook_exotic_pickup_draw(unsigned item, const void *pos, const void *scale,
                              int ax, int ay, int az) {
    unsigned address = item-EXOTIC_FIRST < EXOTIC_KINDS*9 ? 0x0222083C : 0x022207F0;
    if(crop_icon(item) || crop_is(item)) {crops_draw_item(item,pos,scale);return;}
    XF_FN(address, void (*)(unsigned,const void *,const void *,int,int,int))
        (item,pos,scale,ax,ay,az);
}

void tool_swap_reset(void);
void hook_exotic_field_teardown(void) {
    unsigned i;
    tool_swap_reset();
    for(i=0;i<EXOTIC_KINDS;i++) {
        if(xf_draw_lists[i]) FN_HEAP_FREE(xf_draw_heap,xf_draw_lists[i]);
        xf_draw_lists[i]=0;xf_draw_sizes[i]=0;
    }
    crops_free_models();
    xf_draw_attempted = 0;
    xf_draw_tree_species = -1;
    hook_ov003_teardown();
}
