/* ADMP design bank. Page 1 is the live stock set; the three other pages
 * are town-wide copies and never change the indexes of a live use. */
#include "acww.h"
#include "heap/eu_ambassadors.h"
#include "ftr_shared.h"
#include "design_pages/archive.c"

#define DP_FN(a,t) ((t)((a)|1))
#define DP_TOWN ambassador_home_town()
#define DP_CARD ((void *)0x021C7C70)
#define DP_FIRST 0x3AA10u
#define DP_LAST 0x3FFFCu
#define DP_READ DP_FN(0x02050130, int (*)(void *, void *, u32, u32))
#define DP_WRITE DP_FN(0x02050218, int (*)(void *, u32, const void *, u32))
#define DP_LINKED DP_FN(0x02073178, int (*)(void *))
#define DP_LOAD DP_FN(0x02297D2C, void (*)(u8 *))
#define DP_IN_ORDER DP_FN(0x02071F9C, u8 *(*)(u8 *, unsigned))
#define DP_TOUCH DP_FN(0x02297CBC, void (*)(u8 *))
#define DP_KEYS DP_FN(0x022979DC, void (*)(u8 *))
#define DP_SOUND DP_FN(0x02004100, void (*)(int))
#define DP_HIDE DP_FN(0x02203D84, void (*)(void *, int))
#define DP_POPUP DP_FN(0x022969D8, void (*)(u8 *))
#define DP_PEN_X (*(volatile const u8 *)0x021F2C98)
#define DP_PEN_Y (*(volatile const u8 *)0x021F2C94)
#define DP_PEN_DOWN (*(volatile const u8 *)0x021F7E18 && *(volatile const u8 *)0x021F7E1C)
#define DP_ERROR DP_FN(0x022974D4, void (*)(u8 *, int, int))
#define DP_NATIVE_COPY DP_FN(0x02071CE4, void (*)(void *, const void *))
#define DP_RESIDENT DP_FN(0x02098BC4, int (*)(u8 *))
#define DP_UPDATE_TEX DP_FN(0x02070950, void (*)(int, int))
#define DP_ORDER 0x1074
#define DP_SCREEN 0x874
#define DP_FIRST_TILE 0xD6
#define DP_NAV_LEFT 1
#define DP_NAV_RIGHT 29
#define DP_NAV_ROW 10
#define DP_BANK_OWNER 0
#define DP_SHOP_FIRST_TILE 0x16a /* directly after the shop background tiles */
#define DP_BACKDROP_FIRST 0x15C0
#define DP_BACKDROP_TARGET 8

typedef struct {
    DpArchive archive;
    u32 scratch[DP_DESIGN_BYTES/4], clipboard[DP_DESIGN_BYTES/4];
    u8 page, has_clipboard, touched, confirm;
} DesignPageMenu;

static DesignPageMenu *s_dp_menu;
static u8 *s_dp_owner;
void dp_refresh_extra(unsigned key, const void *image);

static int dp_card_read(void *unused, void *data, u32 offset, u32 size) {
    (void)unused;
    return DP_READ(DP_CARD,data,size,DP_FIRST+offset);
}

static int dp_card_write(void *unused, const void *data, u32 offset, u32 size) {
    /* A driver can acknowledge a write without persisting it. Verify the
     * payload before publishing its index, then verify the index itself. */
    u32 check[DP_DESIGN_BYTES/4];
    unsigned i;
    (void)unused;
    if (size>sizeof(check) || DP_WRITE(DP_CARD,DP_FIRST+offset,data,size) ||
        DP_READ(DP_CARD,check,size,DP_FIRST+offset)) return 1;
    for (i=0;i<size;i++) if (((u8 *)check)[i]!=((const u8 *)data)[i]) return 1;
    return 0;
}

static int dp_open_local(DpArchive *archive) {
    DpStorage io = {0, DP_LAST-DP_FIRST, dp_card_read, dp_card_write};
    void *session = *(void **)0x020CC0C8;
    u32 town=dp_hash(DP_TOWN+2,10,2166136261u);
    int i, newest=-1;
    if (!session || DP_LINKED(session) || *(const u32 *)DP_CARD < 0x40000 ||
        dp_open(archive,&io,town)!=DP_OK) return 0;
    if (archive->active>=0) return 1;
    /* Retain the old record checksum seed until the next town save. */
    for (i=0;i<2;i++) if (archive->valid[i] && (newest<0 ||
        dp_newer(archive->copy[i].serial,archive->copy[newest].serial))) newest=i;
    if (newest>=0) {
        u32 seed=archive->copy[newest].town;
        if (seed==dp_hash(DP_TOWN+12,4,town) || seed==af_stock_seed(town) ||
            (s_af_loaded && s_af_identity==town && seed==s_af_legacy)) {
            archive->town=seed;
            archive->active=newest;
        }
    }
    return 1;
}

static void dp_menu_dispose(void) {
    if (s_dp_menu) {
        FN_HEAP_FREE(*ROOT_HEAP_PTR_ADDR,s_dp_menu);
        s_dp_menu = 0;
    }
    s_dp_owner = 0;
}

void hook_dp_menu_end(u8 *menu) {
    dp_menu_dispose();
    DP_FN(0x02297F54, void (*)(u8 *))(menu);
    /* A virtual tool is equipped from designs rather than the pocket doll.
     * Release its item-selected pose when the design child closes. */
    if(*(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM)==ITEM_BRUSH)
        DP_FN(0x0200CF6C,int (*)(u32,int,int,int))(FN_GET_PLAYER_ACTOR(4),3,5,-1);
}

static void dp_icon(u16 *screen, unsigned x, unsigned y, unsigned first, unsigned palette) {
    screen[y*32+x] = first | palette;
    screen[y*32+x+1] = (first+1) | palette;
    screen[(y+1)*32+x] = (first+2) | palette;
    screen[(y+1)*32+x+1] = (first+3) | palette;
}

static void dp_toolbar(u8 *menu) {
    u16 *screen = (u16 *)(menu + DP_SCREEN);
    dp_icon(screen,DP_NAV_LEFT,DP_NAV_ROW,DP_FIRST_TILE,0x3000);
    dp_icon(screen,DP_NAV_RIGHT,DP_NAV_ROW,DP_FIRST_TILE+4,0x3000);
    *(u16 *)(menu+0xa2) |= 2;
}

void hook_dp_menu_start(u8 *menu) {
    void *session = *(void **)0x020CC0C8;
    dp_menu_dispose();
    if (session && !DP_LINKED(session) && *(const u32 *)DP_CARD >= 0x40000 &&
            FN_HEAP_ALLOCATABLE(*ROOT_HEAP_PTR_ADDR,4) >= sizeof(DesignPageMenu)+0x1100) {
        s_dp_menu = FN_HEAP_ALLOC(*ROOT_HEAP_PTR_ADDR,sizeof(DesignPageMenu));
        if (s_dp_menu && dp_open_local(&s_dp_menu->archive)) {
            s_dp_menu->page = 0;
            s_dp_menu->has_clipboard = 0;
            s_dp_menu->touched = s_dp_menu->confirm = 0xff;
            s_dp_owner = menu;
            dp_toolbar(menu);
        } else {
            dp_menu_dispose();
        }
    }
    DP_LOAD(menu);
}

static int dp_archived_read(unsigned index, void *out) {
    return dp_read(&s_dp_menu->archive,DP_BANK_OWNER,s_dp_menu->page,index,out);
}

int dp_can_equip(unsigned design) {
    return s_dp_menu && s_dp_menu->page == design/8 &&
           dp_archived_read(design&7,s_dp_menu->scratch)==DP_OK;
}

/* This item ID lives only in the player's backdrop field. The archive
 * index survives closing the menu or saving, without touching slot 1. */
static u16 s_dp_backdrop;

static int dp_read_extra(unsigned key, void *image) {
    DpArchive archive;
    if (key >= 24) return 0;
    if (s_dp_menu)
        return dp_read(&s_dp_menu->archive,DP_BANK_OWNER,1+key/8,key%8,image) == DP_OK;
    return dp_open_local(&archive) &&
           dp_read(&archive,DP_BANK_OWNER,1+key/8,key%8,image) == DP_OK;
}

static int dp_cloth_from_archive(void *model, unsigned key) {
    u32 image[DP_DESIGN_BYTES/4];
    int ok = dp_read_extra(key,image);
    return DP_FN(0x0203C7BC, int (*)(void *, void *))(model,ok ? image : 0);
}

int hook_dp_load_backdrop(void *model, const u16 *item, void *player) {
    unsigned key = (unsigned)*item-DP_BACKDROP_FIRST;
    if (key < 24)
        return dp_cloth_from_archive(model,key);
    return DP_FN(0x0203C828, int (*)(void *, const u16 *, void *))(model,item,player);
}

int hook_dp_queue_backdrop_texture(void *model, const u16 *item, void *player) {
    return hook_dp_load_backdrop(model,s_dp_backdrop ? &s_dp_backdrop : item,player);
}

void hook_dp_save_backdrop(void *player, const u16 *item) {
    DP_FN(0x0209870C, void (*)(void *, const u16 *))(player,s_dp_backdrop ? &s_dp_backdrop : item);
}

u8 *hook_dp_in_order(u8 *live, unsigned index) {
    u32 *image;
    int i;
    if (!s_dp_menu || !s_dp_menu->page)
        return DP_IN_ORDER(live,index);
    image = s_dp_menu->scratch;
    if (dp_archived_read(index,image) != DP_OK)
        for (i=0;i<DP_DESIGN_BYTES/4;i++) image[i] = 0;
    return (u8 *)image;
}

void hook_dp_popup(u8 *menu) {
    DpArchive *archive;
    unsigned key;
    if (!s_dp_menu || !s_dp_menu->page) {
        DP_POPUP(menu);
        return;
    }
    archive = &s_dp_menu->archive;
    key = (s_dp_menu->page-1)*8+menu[0xad];
    if (menu[0xad] < 8 && archive->active >= 0 && archive->copy[archive->active].record[key])
        DP_POPUP(menu);
}

static void dp_refresh(u8 *menu) {
    unsigned i;
    for (i=0;i<8;i++) menu[DP_ORDER+i] = i;
    DP_HIDE(menu+0x2d8,1);
    DP_LOAD(menu);
    dp_toolbar(menu);
}

static void dp_turn(u8 *menu, int step) {
    s_dp_menu->page = (s_dp_menu->page+step+4) & 3;
    s_dp_menu->touched = s_dp_menu->confirm = 0xff;
    dp_refresh(menu);
    DP_SOUND(0xc);
}

static void dp_copy(u8 *menu, unsigned place) {
    unsigned i;
    const u32 *from;
    s_dp_menu->confirm = 0xff;
    if (place >= 8) {
        DP_SOUND(0x73);
        return;
    }
    if (s_dp_menu->page) {
        if (dp_archived_read(place,s_dp_menu->clipboard) != DP_OK) {
            s_dp_menu->has_clipboard = 0;
            dp_toolbar(menu);
            DP_SOUND(0x73);
            return;
        }
    } else {
        u8 *record = FN_PLAYER_RECORD_CURRENT();
        if (!record)
            return;
        from = (const u32 *)DP_IN_ORDER(record,place);
        for (i=0;i<DP_DESIGN_BYTES/4;i++) s_dp_menu->clipboard[i] = from[i];
    }
    s_dp_menu->has_clipboard = 1;
    dp_toolbar(menu);
    DP_SOUND(0xe);
}

/* Dispatch an archived drag using its independent persistent reference. */
int dp_gallery_use(u8 *menu, unsigned place) {
    if (place >= 8) {
        DP_FN(0x02297510, void (*)(u8 *))(menu);
        return 1;
    }
    /* A drag between archived cells must never reach the native eight-slot
     * order array. These pages use fixed persistent slots, so keep their order. */
    if (menu[0xAF] < 8) {
        DP_FN(0x02297510, void (*)(u8 *))(menu);
        return 1;
    }
    if (menu[0xAF] == DP_BACKDROP_TARGET) {
        if (dp_archived_read(place,s_dp_menu->scratch) == DP_OK) {
            s_dp_backdrop = DP_BACKDROP_FIRST+(s_dp_menu->page-1)*8+place;
            DP_FN(0x0229700C, void (*)(u8 *))(menu);
            s_dp_backdrop = 0;
        } else {
            DP_FN(0x02297510, void (*)(u8 *))(menu);
            DP_SOUND(0x73);
        }
        return 1;
    }
    return DP_FN(0x02297158, int (*)(u8 *))(menu);
}

int hook_dp_selected(u8 *menu, unsigned place) {
    if (s_dp_menu && menu == s_dp_owner && s_dp_menu->page && place < 8)
        return s_dp_menu->page*8+place;
    return DP_FN(0x02297104, int (*)(u8 *,unsigned))(menu,place);
}

static void dp_paste(u8 *menu, unsigned place) {
    if (place >= 8 || !s_dp_menu->has_clipboard) {
        DP_SOUND(0x73);
        return;
    }
    if (s_dp_menu->page) {
        if (dp_write(&s_dp_menu->archive,DP_BANK_OWNER,s_dp_menu->page,place,
                     s_dp_menu->clipboard) != DP_OK) {
            DP_ERROR(menu,0x21,0);
            DP_SOUND(0x73);
            return;
        }
        dp_refresh_extra((s_dp_menu->page-1)*8+place,s_dp_menu->clipboard);
    } else {
        unsigned id;
        u8 *record, *target;
        int player;
        if (s_dp_menu->confirm != place) {
            s_dp_menu->confirm = place;
            DP_ERROR(menu,0x20,0);
            return;
        }
        s_dp_menu->confirm = 0xff;
        record = FN_PLAYER_RECORD_CURRENT();
        if (!record || (unsigned)(player=DP_RESIDENT(record)) >= 4)
            return;
        id = record[0x1140+place];
        if (id >= 8)
            return;
        target = DP_IN_ORDER(record,place);
        DP_NATIVE_COPY(target,s_dp_menu->clipboard);
        DP_UPDATE_TEX(player,id);
    }
    dp_refresh(menu);
    DP_SOUND(0xe);
}

void hook_dp_keys(u8 *menu) {
    if (s_dp_menu && menu == s_dp_owner) {
        if ((PAD_HELD & KEY_SELECT) && (PAD_PRESSED & (KEY_LEFT|KEY_RIGHT))) {
            dp_turn(menu,PAD_PRESSED & KEY_LEFT ? -1 : 1);
            return;
        }
        if (PAD_PRESSED & KEY_SELECT) {
            dp_copy(menu,menu[0xb1]);
            return;
        }
        if (PAD_PRESSED & KEY_Y) {
            dp_paste(menu,menu[0xb1]);
            return;
        }
    }
    if (s_dp_menu && (PAD_PRESSED & (KEY_A|KEY_B|KEY_DPAD)))
        s_dp_menu->confirm = 0xff;
    DP_KEYS(menu);
}

void hook_dp_touch(u8 *menu) {
    if (s_dp_menu && menu == s_dp_owner && DP_PEN_DOWN) {
        unsigned x = DP_PEN_X, y = DP_PEN_Y, i;
        if (y >= DP_NAV_ROW*8 && y < (DP_NAV_ROW+2)*8) {
            if ((unsigned)(x-DP_NAV_LEFT*8) < 16) {
                dp_turn(menu,-1);
                return;
            }
            if ((unsigned)(x-DP_NAV_RIGHT*8) < 16) {
                dp_turn(menu,1);
                return;
            }
        }
        for (i=0;i<8;i++)
            if ((unsigned)(x-(24+56*(i&3)+16*(i>>2))) < 32 && (unsigned)(y-(108+40*(i>>2))) < 32) {
                if (s_dp_menu->touched != i)
                    s_dp_menu->confirm = 0xff;
                s_dp_menu->touched = i;
                break;
            }
    }
    DP_TOUCH(menu);
}

int dp_gallery_page(u8 *menu) {
    return s_dp_menu && menu == s_dp_owner && s_dp_menu->page;
}

/* Able Sisters' selector and editor live in different overlays. Keep only
   the archive and the selected page/slot across that transition. */
static DpArchive s_shop_archive;
static u32 s_shop_image[DP_DESIGN_BYTES/4];
static u8 s_shop_page, s_shop_slot, s_shop_cache, s_shop_enabled;
static u8 s_shop_name_slot;
static u8 s_shop_loading_map, s_shop_has_arrows, s_shop_arrow_held;

void hook_dp_shop_background(u8 *menu) {
    /* 0x6b9 is the result of the selector's confirmation dialogue, not its
       type. Native initialization does not clear it; recycled menu memory
       can contain a nonzero result before the first input. */
    s_shop_enabled = dp_open_local(&s_shop_archive);
    s_shop_has_arrows = s_shop_arrow_held = 0;
    s_shop_loading_map = s_shop_enabled;
    DP_FN(0x0229B9B8, void (*)(u8 *))(menu);
    s_shop_loading_map = 0;
}

int hook_dp_shop_screen(const char *path, void *heap, unsigned layer) {
    u16 *screen;
    u8 *tiles, *arrows;
    unsigned screen_size, tile_size, i;
    int result;
    if (!s_shop_loading_map)
        return DP_FN(0x02002654, int (*)(const char *, void *, unsigned))(path,heap,layer);
    screen = DP_FN(0x02064490, u16 *(*)(const char *, void *, int, unsigned *))(path,heap,-4,&screen_size);
    if (!screen)
        return 0;
    tiles = DP_FN(0x02064490, u8 *(*)(const char *, void *, int, unsigned *))(
        "menu/desi/b_myd_bg.bch",heap,-4,&tile_size);
    if (tiles && tile_size >= (DP_FIRST_TILE-16+8)*32 && screen_size == 2048) {
        arrows = tiles + (DP_FIRST_TILE-16)*32;
        /* Use the shop palette's brown outline and cream background. */
        for (i=0;i<8*32;i++) {
            unsigned a = arrows[i] & 15, b = arrows[i] >> 4;
            arrows[i] = (a == 5 ? 15 : a) | ((b == 5 ? 15 : b) << 4);
        }
        DP_FN(0x02002438, int (*)(u8 *, unsigned, unsigned, unsigned, unsigned))(
            arrows,layer,DP_SHOP_FIRST_TILE,DP_SHOP_FIRST_TILE,DP_SHOP_FIRST_TILE+7);
        dp_icon(screen,DP_NAV_LEFT,DP_NAV_ROW,DP_SHOP_FIRST_TILE,0x1000);
        dp_icon(screen,DP_NAV_RIGHT,DP_NAV_ROW,DP_SHOP_FIRST_TILE+4,0x1000);
        s_shop_has_arrows = 1;
    }
    if (tiles)
        FN_HEAP_FREE((u32)heap,tiles);
    result = DP_FN(0x020024F0, int (*)(u16 *, unsigned, unsigned, unsigned))(screen,layer,screen_size,0);
    FN_HEAP_FREE((u32)heap,screen);
    return result;
}

/* Migrate just the inactive index. A dropped write leaves the old index
 * and every drawing intact. Never re-sign a drawing that failed validation.
 * The selector is closed during native town saves, so reuse its workspace. */
static int dp_before_save(void) {
    DpArchive *a=&s_shop_archive;
    DpIndex *next;
    unsigned i, owner, local;
    int dest;
    if (!s_af_loaded || s_af_identity!=af_identity() ||
        !*(void **)0x020CC0C8 ||
        *(const u32 *)DP_CARD<0x40000 || DP_LINKED(*(void **)0x020CC0C8)) return 1;
    s_shop_cache=0xff;
    if (!dp_open_local(a))
        return s_af_legacy==dp_hash(DP_TOWN+12,4,s_af_identity);
    if (a->active<0 || a->town==s_af_identity) return 1;
    dest=a->active^1;
    next=&a->copy[dest];
    *next=a->copy[a->active];
    for (i=0;i<DP_EXTRA;i++) if (next->record[i]) {
        local=i;
        for (owner=0;local>=24;owner++) local-=24;
        if (dp_read(a,owner,1+(local>>3),local&7,s_shop_image)!=DP_OK)
            return s_af_legacy==dp_hash(DP_TOWN+12,4,s_af_identity);
        next->fingerprint[i]=dp_hash(s_shop_image,DP_DESIGN_BYTES,s_af_identity^i);
    }
    next->town=s_af_identity;
    next->serial++;
    next->checksum=dp_checksum(next);
    return !dp_card_write(0,next,dest*DP_HEADER_BYTES,DP_HEADER_BYTES);
}

static u8 *dp_shop_image(unsigned page, unsigned slot) {
    unsigned i;
    if (s_shop_cache != page*8+slot) {
        if (dp_read(&s_shop_archive,DP_BANK_OWNER,page,slot,s_shop_image) != DP_OK)
            for (i=0;i<DP_DESIGN_BYTES/4;i++) s_shop_image[i] = 0;
        s_shop_cache = page*8+slot;
    }
    return (u8 *)s_shop_image;
}

void hook_dp_shop_start(u8 *menu) {
    s_shop_slot = s_shop_page = 0;
    s_shop_name_slot = 0;
    s_shop_cache = 0xff;
    DP_FN(0x0229B8D4, void (*)(u8 *))(menu);
}

static void dp_shop_turn(u8 *menu, int step) {
    s_shop_page = (s_shop_page+step+4) & 3;
    s_shop_cache = 0xff;
    DP_FN(0x0229B8F8, void (*)(u8 *))(menu);
    DP_SOUND(1);
}

static int dp_shop_arrow(u8 *menu) {
    int x, y, step;
    if (!DP_PEN_DOWN) {
        s_shop_arrow_held = 0;
        return 0;
    }
    if (!s_shop_enabled || !s_shop_has_arrows)
        return 0;
    if (s_shop_arrow_held)
        return 1;
    x = DP_PEN_X;
    y = DP_PEN_Y;
    if ((unsigned)(y-DP_NAV_ROW*8) >= 16)
        return 0;
    if ((unsigned)(x-DP_NAV_LEFT*8) < 16)
        step = -1;
    else if ((unsigned)(x-DP_NAV_RIGHT*8) < 16)
        step = 1;
    else
        return 0;
    s_shop_arrow_held = 1;
    dp_shop_turn(menu,step);
    return 1;
}

static int dp_shop_keys(u8 *menu) {
    unsigned keys = PAD_PRESSED & (KEY_L|KEY_R);
    if (s_shop_enabled && !DP_FN(0x02204074, int (*)(u8 *))(menu)) {
        if (dp_shop_arrow(menu))
            return 1;
        if (keys == KEY_L || keys == KEY_R) {
            dp_shop_turn(menu,keys == KEY_L ? -1 : 1);
            return 1;
        }
    }
    return 0;
}

void hook_dp_shop_keys(u8 *menu) {
    if (!dp_shop_keys(menu))
        DP_FN(0x0229B6CC, void (*)(u8 *))(menu);
}

void hook_dp_shop_keys_alt(u8 *menu) {
    if (!dp_shop_keys(menu))
        DP_FN(0x0229B64C, void (*)(u8 *))(menu);
}

void hook_dp_shop_touch(u8 *menu) {
    if (!dp_shop_arrow(menu))
        DP_FN(0x0229B7B4, void (*)(u8 *))(menu);
}

void hook_dp_shop_touch_alt(u8 *menu) {
    if (!dp_shop_arrow(menu))
        DP_FN(0x0229B854, void (*)(u8 *))(menu);
}

u8 *hook_dp_shop_pattern(u8 *live, unsigned slot) {
    if (s_shop_page && slot < 8)
        return dp_shop_image(s_shop_page,slot);
    return DP_IN_ORDER(live,slot);
}

void hook_dp_shop_select(unsigned slot) {
    s_shop_slot = s_shop_page && slot < 8 ? s_shop_page*8+slot : 0;
    DP_FN(0x0206F054, void (*)(unsigned))(slot);
}

void hook_dp_shop_select_native(unsigned slot) {
    s_shop_slot = s_shop_name_slot = 0;
    DP_FN(0x0206F054, void (*)(unsigned))(slot);
}

/* The gate uses the same selector as the tailor, but resolves only a
 * three-bit native index. Never write the archived drawing into that index. */
static int dp_flag(unsigned index, int swap) {
    unsigned slot = s_shop_slot;
    u8 *flag;
    s_shop_slot = 0;
    if (!slot)
        return DP_FN(swap ? 0x02070E90 : 0x02071174,
                     int (*)(int,unsigned,int,int,int))(9,index,5,0,1);
    s_shop_cache = 0xff;
    flag = DP_FN(0x020709EC,u8 *(*)(int,int))(5,0);
    if (!flag || !dp_open_local(&s_shop_archive) ||
        dp_read(&s_shop_archive,DP_BANK_OWNER,slot>>3,slot&7,s_shop_image)!=DP_OK ||
        (swap && dp_write(&s_shop_archive,DP_BANK_OWNER,slot>>3,slot&7,flag)!=DP_OK)) {
        DP_SOUND(0x73);
        return 0;
    }
    if (swap) dp_refresh_extra(slot-8,flag);
    DP_NATIVE_COPY(flag,s_shop_image);
    return 1;
}

int hook_dp_flag_copy(int kind, unsigned index) {
    (void)kind;
    return dp_flag(index,0);
}

int hook_dp_flag_swap(int kind, unsigned index) {
    (void)kind;
    return dp_flag(index,1);
}

u8 *hook_dp_editor_pattern(u8 *live, unsigned slot) {
    if (s_shop_slot && slot == (s_shop_slot & 7) &&
            DP_FN(0x0206F078, unsigned (*)(void))() == 2)
        return dp_shop_image(s_shop_slot >> 3,slot);
    return DP_IN_ORDER(live,slot);
}

int hook_dp_editor_commit(unsigned mode, u8 *editor) {
    u8 *record, *pattern;
    void *canvas;
    int status;
    if (mode == 3) {
        DP_FN(0x0229791C, void (*)(u8 *))(editor);
        return DP_OK;
    }
    if (mode != 2)
        return DP_OK;
    if (!s_shop_slot) {
        DP_FN(0x022979B4, void (*)(u8 *))(editor);
        return DP_OK;
    }
    record = dp_shop_image(s_shop_slot >> 3,s_shop_slot & 7);
    canvas = DP_FN(0x0229631C, void *(*)(u8 *))(editor);
    DP_FN(0x02072170, void (*)(void *, void *))(record,canvas);
    pattern = DP_FN(0x02072138, u8 *(*)(void *))(record);
    DP_FN(0x02072324, void (*)(void *))(pattern);
    DP_FN(0x02072340, void (*)(void *, unsigned))(pattern,editor[0xa1]);
    status = dp_write(&s_shop_archive,DP_BANK_OWNER,s_shop_slot >> 3,s_shop_slot & 7,record);
    if (status == DP_OK) dp_refresh_extra(s_shop_slot-8,record);
    s_shop_name_slot = status == DP_OK ? s_shop_slot : 0;
    s_shop_cache = 0xff;
    s_shop_slot = 0;
    return status;
}

u8 *hook_dp_name_read(u8 *live, unsigned slot) {
    if (s_shop_name_slot && slot == (s_shop_name_slot & 7) &&
            DP_FN(0x0206F078, unsigned (*)(void))() == 11)
        return dp_shop_image(s_shop_name_slot >> 3,slot);
    return DP_IN_ORDER(live,slot);
}

void hook_dp_name_write(void *pattern, const void *name) {
    unsigned slot = s_shop_name_slot;
    if (slot && DP_FN(0x0206F078, unsigned (*)(void))() == 11 &&
            DP_FN(0x0206F060, unsigned (*)(void))() == (slot & 7)) {
        u8 *record = dp_shop_image(slot >> 3,slot & 7);
        DP_FN(0x02072228, void (*)(void *, const void *))(record+0x200,name);
        if (dp_write(&s_shop_archive,DP_BANK_OWNER,slot >> 3,slot & 7,record) != DP_OK)
            DP_SOUND(0x73);
        s_shop_cache = 0xff;
        s_shop_name_slot = 0;
        return;
    }
    DP_FN(0x02072228, void (*)(void *, const void *))(pattern,name);
}


