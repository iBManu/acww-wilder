/* Pockets commands and icon badge for EU fruit stacks. */
#include "acww.h"
#include "heap/eu_home_storage.h"
#include "heap/eu_crops.h"

static int fruit_count(u16 item, int *kind);
static u16 fruit_item(int kind, int count);

#define FRUIT_EAT_ONE  0x23  /* 0x22 is the original Cancel action */
#define FRUIT_SPLIT_ONE 0x24
#define FRUIT_MENU_ADD ((void (*)(u8 *, int))(0x02299624 | 1))
#define FRUIT_ROW_ADD ((int (*)(void *, u8, u8))(0x02204DA0 | 1))
#define FRUIT_SLOT_ITEM ((u16 (*)(u8 *, int))(0x0229B77C | 1))
#define FRUIT_SLOT_STATE ((int (*)(u8 *, int))(0x0229B728 | 1))
#define FRUIT_SLOT_WRITE ((void (*)(u8 *, int, u16, int))(0x0229BC80 | 1))
#define FRUIT_RUN ((void (*)(u8 *))(0x02299908 | 1))
#define FRUIT_EAT ((void (*)(u8 *))(0x02299C74 | 1))
#define FRUIT_END ((void (*)(u8 *))(0x0229C23C | 1))
#define FRUIT_SOUND ((void (*)(int))(0x02004100 | 1))
#define FRUIT_MERGE ((int (*)(u8 *, u16 *, int, u16 *, u8))(0x0229A59C | 1))
#define FRUIT_ICON ((int (*)(void *, const u16 *, int))(0x02297308 | 1))
#define FRUIT_CHARS ((const u32 *(*)(void *, int))(0x022976E0 | 1))
#define FRUIT_PALETTE ((const u8 *)0x022982D0)

static int fruit_free_slot(u8 *pockets) {
    int i;
    for (i = 0; i < POCKET_SLOTS; i++) {
        if (FRUIT_SLOT_ITEM(pockets, i) == ITEM_EMPTY && FRUIT_SLOT_STATE(pockets, i) == 0) {
            return i;
        }
    }
    return -1;
}

int crops_mesh_ready(void);
void tools_menu(u8 *,unsigned);
void hook_fruit_menu_rows(u8 *pockets, int slot) {
    int kind;
    FRUIT_MENU_ADD(pockets, slot);
    if((unsigned)slot<POCKET_SLOTS && !FRUIT_SLOT_STATE(pockets,slot)) {
        u16 item=FRUIT_SLOT_ITEM(pockets,slot);
        if(item>=0x3000 && item<0x4BA4) tools_menu(pockets,item);
        if(WW_CROPS_ENABLED && seed_is(item)) FRUIT_ROW_ADD(pockets+0x27F0,0x28,0x26);
        if(crop_item_state(item) && ((int (*)(void))(0x020B55BC|1))()==0) {
            crops_mesh_ready();FRUIT_ROW_ADD(pockets+0x27F0,6,0x17);
        }
        if(item!=ITEM_EMPTY && item!=ITEM_BRUSH &&
           !((int (*)(unsigned))(0x02295FD4|1))(item) && home_storage_open())
            FRUIT_ROW_ADD(pockets+0x27F0,0xF7,0x25);
    }
    if ((unsigned)slot >= POCKET_SLOTS || FRUIT_SLOT_STATE(pockets, slot) != 0 ||
        fruit_count(FRUIT_SLOT_ITEM(pockets, slot), &kind) < 2) {
        return;
    }
    if (kind<12) FRUIT_ROW_ADD(pockets + 0x27F0, 0xF5, FRUIT_EAT_ONE);
    if (fruit_free_slot(pockets) >= 0) {
        FRUIT_ROW_ADD(pockets + 0x27F0, 0xF6, FRUIT_SPLIT_ONE);
    }
}

void hook_fruit_menu_run(u8 *pockets) {
    int kind, count, free_slot, action = pockets[0xBB], slot = pockets[0xB6];
    if(action==0x26) {
        if((unsigned)slot<POCKET_SLOTS && !FRUIT_SLOT_STATE(pockets,slot)) {
            u16 item=FRUIT_SLOT_ITEM(pockets,slot);
            u8 *rec=FN_PLAYER_RECORD_CURRENT();
            u16 old=*(u16 *)(rec+PREC_HELD_ITEM);
            if(seed_is(item) && ((int (*)(const u16 *))(0x02094EC4|1))(&item))
                FRUIT_SLOT_WRITE(pockets,slot,old==ITEM_BRUSH ? ITEM_EMPTY : old,0);
        }
        FRUIT_END(pockets);return;
    }
    if(action==0x25) {
        if((unsigned)slot<POCKET_SLOTS && !FRUIT_SLOT_STATE(pockets,slot)) {
            u16 item=FRUIT_SLOT_ITEM(pockets,slot);
            unsigned stage=*(u16 *)(0x021DA9F8+0xE558+0x15A0)&7;
            if(home_storage_deposit(&item,stage)) {
                FRUIT_SLOT_WRITE(pockets,slot,ITEM_EMPTY,0);FRUIT_SOUND(0x25);
            } else FRUIT_SOUND(0x2B);
        }
        FRUIT_END(pockets);return;
    }
    if (action != FRUIT_EAT_ONE && action != FRUIT_SPLIT_ONE) {
        FRUIT_RUN(pockets);
        return;
    }
    if (slot < POCKET_SLOTS && FRUIT_SLOT_STATE(pockets, slot) == 0) {
        count = fruit_count(FRUIT_SLOT_ITEM(pockets, slot), &kind);
        if (count >= 2 && (action!=FRUIT_EAT_ONE || kind<12)) {
            if (action == FRUIT_EAT_ONE && kind<12) {
                FRUIT_EAT(pockets);
                return;
            }
            free_slot = fruit_free_slot(pockets);
            if (free_slot >= 0) {
                FRUIT_SLOT_WRITE(pockets, slot, fruit_item(kind, count - 1), 0);
                FRUIT_SLOT_WRITE(pockets, free_slot, fruit_item(kind, 1), 0);
                FRUIT_SOUND(0x25);
            }
        }
    }
    FRUIT_END(pockets);
}

int hook_fruit_merge(u8 *pockets, u16 *held, int held_state, u16 *target, u8 target_state) {
    int a, b, na, nb, total;
    if (!held_state && !target_state) {
        na = fruit_count(*held, &a);
        nb = fruit_count(*target, &b);
        if (na && nb && a == b && nb < 9) {
            total = na + nb;
            *held = fruit_item(a, total > 9 ? 9 : total);
            *target = total > 9 ? fruit_item(a, total - 9) : ITEM_EMPTY;
            return 0; /* the caller places *held at the destination, as for turnips */
        }
    }
    return FRUIT_MERGE(pockets, held, held_state, target, target_state);
}

/* Both grid drawing paths consume the sheet immediately. Work on a scratch copy
 * so a single fruit or another stack using the same cached icon stays untouched. */
#include "heap/eu_exotic_icons.h"
#include "heap/eu_crops.h"


static u8 s_fruit_badge, s_fruit_species, s_crop_icon_bank;
static u32 s_fruit_icon_sheet[(0x400 + 64) / sizeof(u32)];

int hook_fruit_badge_icon(void *grid, const u16 *item, int state) {
    int kind = -1;
    s_crop_icon_bank=0;
    s_fruit_badge = state == 0 ? fruit_count(*item, &kind) : 0;
    s_fruit_species = s_fruit_badge && kind >= 5 && kind < 12 ? kind - 4 : 0;
    if(state==0 && crop_icon(*item)) s_fruit_species=7+crop_icon(*item);
    return FRUIT_ICON(grid, item, state);
}

const u32 *hook_fruit_badge_chars(void *icons, int icon) {
    static const u16 digits[] = {0x73E7, 0x79E7, 0x49ED, 0x79CF, 0x7BCF, 0x4927, 0x7BEF, 0x79EF};
    /* Pale fill and dark outline from each of menu/icon/b_obj_itm.bpl's OBJ palettes. */
    static const u8 colors[] = {0x9F, 0xDF, 0xDF, 0xDF, 0xDF, 0xDF, 0xDF, 0x9F};
    const u32 *chars = FRUIT_CHARS(icons, icon);
    u8 *tile = (u8 *)s_fruit_icon_sheet + 0x420;
    int n = s_fruit_badge, palette, x, y, c, col, addr, shift;
    int species = s_fruit_species;
    s_fruit_badge = s_fruit_species = 0;
    if (!species && (n < 2 || n > 9)) {
        return chars;
    }
    palette = FRUIT_PALETTE[icon];
    if (palette < 7 || palette > 14) {
        return chars;
    }
    c = colors[palette - 7];
    for (x = 0; x < 16; x++) {
        s_fruit_icon_sheet[x] = chars[x];
        s_fruit_icon_sheet[0x100 + x] = chars[0x100 + x];
    }
    if(species>=8 && species<=17) {
        u8 *sheet=(u8 *)s_fruit_icon_sheet;
        u8 sprite[132];char path[]="menu/crop/00.bin";
        path[11]+=(char)(species-8);
        if(((int (*)(const char *,void *,int))(0x02064458|1))(path,sprite,130)!=130)return chars;
        s_crop_icon_bank=sprite[128];c=sprite[129];
        for(y=0;y<16;y++) for(x=0;x<16;x+=2) {
            addr=(y&8 ? 0x400 : 0)+(x&8 ? 0x20 : 0)+(y&7)*4+((x&7)>>1);
            col=sprite[y*8+(x>>1)];
            sheet[addr]=col;
        }
    } else if (species && palette <= 14) {
        const u8 (*sprite)[8] = exotic_sprite[species - 1];
        const u8 *ink = exotic_sprite_colors[species - 1][palette - 7];
        u8 *sheet = (u8 *)s_fruit_icon_sheet;
        for (y = 0; y < 16; y++)
            for (x = 0; x < 16; x += 2) {
                addr = (y & 8 ? 0x400 : 0) + (x & 8 ? 0x20 : 0) +
                       (y & 7)*4 + ((x & 7) >> 1);
                col = sprite[y][x >> 1];
                sheet[addr] = ink[col & 15] | ink[col >> 4] << 4;
            }
    }
    if (n < 2 || n > 9)
        return s_fruit_icon_sheet;
    for (y = 1; y < 8; y++) {
        for (x = 3; x < 8; x++) {
            col = (x > 3 && x < 7 && y > 1 && y < 7 &&
                   ((digits[n - 2] >> ((y - 2) * 3 + x - 4)) & 1)) ? c >> 4 : c & 15;
            addr = y * 4 + (x >> 1);
            shift = (x & 1) * 4;
            tile[addr] = (tile[addr] & ~(15 << shift)) | (col << shift);
        }
    }
    return s_fruit_icon_sheet;
}


/* Planting directly (without a hole) clears the native grid, rather than
 * calling PocketMenu_ClearSlotItem. Consume only one seed there as well. */
void hook_crop_plant_clear(u8 *grid,int index) {
    u8 *pockets=grid-0x358;
    unsigned slot=pockets[0xB6];
    if(slot<POCKET_SLOTS) {
        u16 item=FRUIT_SLOT_ITEM(pockets,slot);
        if(WW_CROPS_ENABLED && item>CROP_SEED && item<CROP_SEED+9) {
            FRUIT_SLOT_WRITE(pockets,slot,(u16)(item-1),0);return;
        }
    }
    ((void (*)(void *,int))(0x022970B0|1))(grid,index);
}

/* Both native icon refresh paths choose the OAM palette immediately after
 * requesting its pixels. Wrapped presents keep their native palette. */
int hook_crop_icon_palette(void *icons,int icon) {
    unsigned bank=s_crop_icon_bank;
    s_crop_icon_bank=0;
    return bank ? bank : FRUIT_PALETTE[icon];
}
