/* ADMP: the attic has a temporary map rather than a HouseRoom. Keep its
 * decorations separate from the stock beds, which RoomPlayerBeds recreates. */
#include "acww.h"
#include "heap/eu_public_projects.h"
#include "heap/eu_ambassadors.h"
#include "heap/eu_home_storage.h"
#include "heap/eu_glowing_spot.h"
#include "heap/eu_crops.h"

#define AF_THUMB(addr, type) ((type)((addr) | 1))
#define AF_SCENE AF_THUMB(0x020B55BC, int (*)(void))
#define AF_HOUSE_ROOM AF_THUMB(0x020B57CC, int (*)(void))
#define AF_ATTIC AF_THUMB(0x020B57A4, int (*)(void))
#define AF_LINKED AF_THUMB(0x02073178, int (*)(void *))
#define AF_SESSION (*(void **)0x020CC0C8)
#define AF_TOWN ((u8 *)0x021DA9F8)
#define AF_CARD ((void *)0x021C7C70)
#define AF_READ AF_THUMB(0x02050130, int (*)(void *, void *, u32, u32))
#define AF_WRITE AF_THUMB(0x02050218, int (*)(void *, u32, const void *, u32))
#define AF_COPY_IN AF_THUMB(0x020A1508, int (*)(void *, int))
#define AF_LOAD_SAVE AF_THUMB(0x020A10F4, int (*)(void))

typedef struct {
    int model;
    u16 *floor;
    u16 *top;
    void *extra;
} AtticSource;

typedef struct {
    u32 magic;
    u16 floor[256];
    u16 top[256];
    u16 cells[0x48 / 2];
    PublicProjects projects;
    u8 exotic_trees[512];
    ProjectFunding funding;
    AmbassadorState ambassadors;
    HomeStorageMeta storage;
    u32 glowing_hash;
    u32 crop_day;
} AtticFurniture;

#define AF_SOURCES AF_THUMB(0x0204CB10, AtticSource *(*)(void *, int *, int, int))
#define AF_FREE AF_THUMB(0x0204CC64, void (*)(void *, void *))
#define AF_CELLS AF_THUMB(0x02052764, void *(*)(int))
#define AF_RESET_CELLS AF_THUMB(0x020528A8, void (*)(void *))
#define AF_CAN_PLACE_TILE AF_THUMB(0x02031348, int (*)(int, int))
#define AF_CAN_DROP AF_THUMB(0x0229A18C, int (*)(void *, unsigned))
#define AF_START_DROP AF_THUMB(0x0229A10C, int (*)(void *, int))
#define AF_TO_PLACED AF_THUMB(0x02061364, void (*)(u16 *, const u16 *, int))
#define AF_IS_FURNITURE AF_THUMB(0x0204B3FC, int (*)(const u16 *))
#define AF_FIND_AHEAD AF_THUMB(0x02237C80, int (*)(int *, int *, u16 *, u16 *))
#define AF_FIND_CELL AF_THUMB(0x0220A7BC, int (*)(void *, int *, int *, void *, int))

/* Two $15FE0 town copies and the letter block at $2E20C leave an unowned
 * gap in the ADMP cartridge. Three slots allow writing one without touching
 * either live copy's furniture. The new pointer is covered by the game's
 * own town checksum. Each of the five HouseRooms has one padding byte. */
#define AF_TOWN_LENGTH 0x15FE0
#define AF_MARK_AT (0xE558 + 0x44F)
#define AF_MARK_STRIDE 0x450
#define AF_MARK_FIRST 0xE0
#define AF_SLOTS 3
#define AF_SLOT_FIRST 0x2C000
#define AF_SLOT_STRIDE 0x800
#define AF_MAGIC 0x31465441u /* ATF1 */
#define AF_PROJECT_MAGIC 0x32465441u /* ATF2 */
#define AF_FRUIT_MAGIC 0x33465441u /* ATF3 */
#define AF_FUND_MAGIC 0x34465441u /* ATF4 */
#define AF_AMB_MAGIC 0x35465441u /* ATF5 */
#define AF_HISTORY_MAGIC 0x36465441u /* ATF6 */
#define AF_STORAGE_MAGIC 0x37465441u /* ATF7 */
#define AF_GLOW_MAGIC 0x38465441u /* ATF8 */
#define AF_CROP_MAGIC 0x39465441u /* ATF9 */
#define AF_GLOW_BYTES 0x7A0u
#define AF_STORAGE_BYTES 0x79Cu
#define AF_HISTORY_BYTES (AF_STORAGE_BYTES-sizeof(HomeStorageMeta))
#define AF_AMB_BYTES (AF_FUND_BYTES + 64)
#define AF_FUND_BYTES (AF_PROJECT_BYTES + 512 + sizeof(ProjectFunding))
#define AF_LEGACY_BYTES 0x44C
#define AF_PROJECT_BYTES (AF_LEGACY_BYTES + sizeof(PublicProjects))
typedef char AtticPayloadFits[(sizeof(AtticFurniture) <= AF_SLOT_STRIDE &&
    AF_SLOT_FIRST + (AF_SLOTS - 1) * AF_SLOT_STRIDE + sizeof(AtticFurniture) <= 0x2E20C) ? 1 : -1];

/* These sizes are also used by the legacy loader and save inspector. */
typedef char SnapshotLayoutFits[(sizeof(AtticFurniture)==0x7A4 &&
    sizeof(AtticFurniture)<=HS_DATA && HS_DATA+4*HS_ITEMS*2<=GLOW_DATA &&
    GLOW_DATA+sizeof(GlowingState)<=HS_STRIDE &&
    HS_FIRST+AF_SLOTS*HS_STRIDE<=0x80000 &&
    2*AF_TOWN_LENGTH<=AF_SLOT_FIRST) ? 1 : -1];
static AtticFurniture s_af;
static u16 *s_af_active_floor;
static int s_af_loaded;
static u32 s_af_identity;
static u8 s_af_fixed[32];
static int s_af_capture_fixed;

/* Both attic shells share a six-by-five usable floor. Native occupancy still
 * excludes resident beds and solid objects; the placement engine validates
 * the full footprint. Keep the stair landings outside the decoration area. */
static int attic_tile(int x, int z) {
    return x >= 5 && x <= 10 && z >= 9 && z <= 13;
}

static int attic_editable(int x, int z) {
    unsigned cell, i;
    if (!attic_tile(x,z)) return 0;
    /* RoomPlayerBeds adds beds after the source map is returned. Capture
     * those additions lazily, after room setup and before the first edit. */
    if (s_af_capture_fixed && s_af_active_floor) {
        for (i=0;i<256;i++)
            if (s_af_active_floor[i] != ITEM_EMPTY && s_af_active_floor[i] != s_af.floor[i])
                s_af_fixed[i>>3] |= 1u << (i&7);
        s_af_capture_fixed = 0;
    }
    cell = z*16+x;
    return !(s_af_fixed[cell>>3] & (1u << (cell&7)));
}

static int attic_offline(int scene) {
    void *session = AF_SESSION;
    return (scene == 6 || scene == 7) && (!session || !AF_LINKED(session));
}

static int af_slot(u8 marker) {
    return marker >= AF_MARK_FIRST && marker < AF_MARK_FIRST + 2*AF_SLOTS ?
        marker - AF_MARK_FIRST : -1;
}

static u32 af_address(int slot) {
    return slot<3 ? AF_SLOT_FIRST+slot*AF_SLOT_STRIDE : HS_FIRST+(slot-3)*HS_STRIDE;
}
static u32 af_mark_hash(const u8 *town) {
    u32 result = 0;
    int i;
    for (i = 1; i <= 4; i++)
        result |= (u32)town[AF_MARK_AT + AF_MARK_STRIDE * i] << ((i - 1) * 8);
    return result;
}

extern u32 dp_hash(const void *,unsigned,u32);

static u32 af_identity(void) {
    /* ID + eight-byte name. Offset 0x0C starts player one's first pattern! */
    return dp_hash(AF_TOWN + 2, 10, 2166136261u);
}

static u32 s_af_legacy;
static u32 af_stock_seed(u32 stable) {
    /* First four bytes of the stock first drawing in EUR and US1.
     * Accept only when the entire legacy checksum also matches. */
    const u32 first = 0x99449999u;
    return dp_hash(&first,4,stable);
}

static int af_valid(unsigned n) {
    u32 expected=af_mark_hash(AF_TOWN);
    return dp_hash(&s_af,n,s_af_identity)==expected ||
           dp_hash(&s_af,n,s_af_legacy)==expected ||
           dp_hash(&s_af,n,af_stock_seed(s_af_identity))==expected;
}

static int dp_before_save(void);

static u32 af_payload_hash(void) {
    return dp_hash(&s_af, sizeof(s_af), s_af_identity);
}

static void af_load(void) {
    u32 identity = af_identity();
    int slot, i;
    int old = 1;
    /* A missing/corrupt extension must stay read-only, but retrying its
     * synchronous card read from every field consumer stalls the whole game.
     * Cache failure too; hook_attic_load_town resets it for a fresh session. */
    if (s_af_loaded != 0 && s_af_identity == identity)
        return;
    s_af_identity = identity;
    s_af_legacy = dp_hash(AF_TOWN+12,4,identity);
    slot = af_slot(AF_TOWN[AF_MARK_AT]);
    if (slot >= 0) {
        s_af_loaded = -1; /* Don't let the player overwrite a failed read. */
        if (AF_READ(AF_CARD, &s_af, sizeof(s_af), af_address(slot)))
            return;
        if (s_af.magic == AF_CROP_MAGIC) {
            if (!af_valid(sizeof(s_af))) return;
            old=0;
        } else if (s_af.magic == AF_GLOW_MAGIC) {
            if (!af_valid(AF_GLOW_BYTES)) return;
            old=8;
        } else if (s_af.magic == AF_STORAGE_MAGIC) {
            if (!af_valid(AF_STORAGE_BYTES)) return;
            old=7;
        } else if (s_af.magic == AF_HISTORY_MAGIC) {
            if (!af_valid(AF_HISTORY_BYTES))
                return;
            old = 6;
        } else if (s_af.magic == AF_AMB_MAGIC) {
            if (!af_valid(AF_AMB_BYTES)) return;
            old=5;
        } else if (s_af.magic == AF_FUND_MAGIC) {
            if (!af_valid(AF_FUND_BYTES))
                return;
            old = 4;
        } else if (s_af.magic == AF_FRUIT_MAGIC) {
            if (!af_valid(AF_PROJECT_BYTES + sizeof(s_af.exotic_trees)))
                return;
            old = 3;
        } else if (s_af.magic == AF_PROJECT_MAGIC) {
            if (!af_valid(AF_PROJECT_BYTES))
                return;
            old = 2;
        } else if (s_af.magic != AF_MAGIC ||
                   !af_valid(AF_LEGACY_BYTES)) {
            return;
        }
    } else {
        s_af.magic = AF_MAGIC;
        for (i = 0; i < 256; i++)
            s_af.floor[i] = s_af.top[i] = ITEM_EMPTY;
        AF_RESET_CELLS(s_af.cells);
    }
    if (old == 1) {
        u8 *bytes = (u8 *)&s_af.projects;
        for (i = 0; i < sizeof(s_af.projects); i++)
            bytes[i] = 0;
    }
    if (old && old <= 2)
        for (i = 0; i < sizeof(s_af.exotic_trees); i++)
            s_af.exotic_trees[i] = 0;
    if (old && old <= 3) {
        u8 *bytes = (u8 *)&s_af.funding;
        for (i = 0; i < sizeof(s_af.funding); i++)
            bytes[i] = 0;
    }
    if (old && old<5) {
        u8 *bytes = (u8 *)&s_af.ambassadors;
        for (i=0;i<sizeof(s_af.ambassadors);i++) bytes[i]=0;
    }
    if (old && old<6) {
        u8 *bytes=(u8 *)&s_af.ambassadors+64;
        for(i=64;i<sizeof(s_af.ambassadors);i++) *bytes++=0;
    }
    if(old && old<7) {
        for(i=0;i<4;i++) s_af.storage.owner[i]=s_af.storage.hash[i]=0;
    }
    if(old && old<8) s_af.glowing_hash=0;
    if(old) s_af.crop_day=0;
    s_af_loaded = 1;
}

u32 *crop_day_record(void) {
    return project_save_record() ? &s_af.crop_day : 0;
}

u32 *glowing_meta(void) {
    return project_save_record() ? &s_af.glowing_hash : 0;
}

HomeStorageMeta *home_storage_meta(void) {
    af_load();return s_af_loaded==1 ? &s_af.storage : 0;
}
int home_storage_slot(void) {return af_slot(AF_TOWN[AF_MARK_AT]);}

ProjectFunding *project_funding_record(void) {
    return project_save_record() ? &s_af.funding : 0;
}

PublicProjects *project_save_record(void) {
    if (ambassador_travel_active() || !AF_SESSION || AF_LINKED(AF_SESSION))
        return 0;
    af_load();
    return s_af_loaded == 1 ? &s_af.projects : 0;
}

/* Town-wide settings use the previously unused final halfword of the
 * extension's history record. The layout, hash and save size stay unchanged. */
u16 *town_ordinance_record(void) {
    return project_save_record() ? &s_af.ambassadors.reserved : 0;
}

AmbassadorState *ambassador_save_record(void) {
    return project_save_record() ? &s_af.ambassadors : 0;
}
const AmbassadorState *ambassador_history_view(void) {
    if(!ambassador_travel_active()) af_load();
    return s_af_loaded==1 ? &s_af.ambassadors : 0;
}

u8 *exotic_tree_record(void) {
    return project_save_record() ? s_af.exotic_trees : 0;
}

static int af_has_exotic_trees(void) {
    int i;
    for (i = 0; i < sizeof(s_af.exotic_trees); i++)
        if (s_af.exotic_trees[i])
            return 1;
    return 0;
}

int hook_attic_load_town(void) {
    home_storage_reset();
    glowing_reset();
    s_af_active_floor = 0;
    s_af_capture_fixed = 0;
    s_af_loaded = 0;
    return AF_LOAD_SAVE();
}

static int af_snapshot(void) {
    int has_items = 0;
    int i;
    for (i = 0; i < 256; i++) {
        if (s_af_active_floor)
            s_af.floor[i] = attic_editable(i & 15, i >> 4) ? s_af_active_floor[i] : ITEM_EMPTY;
        if (s_af.floor[i] != ITEM_EMPTY || s_af.top[i] != ITEM_EMPTY)
            has_items = 1;
    }
    return has_items;
}

/* Verify the new bank before the native town copy can reference it. */
static int af_verify(u32 address, unsigned size, u32 seed, u32 expected) {
    u32 chunk[64];
    while (size) {
        unsigned n = size > sizeof(chunk) ? sizeof(chunk) : size;
        if (AF_READ(AF_CARD,chunk,n,address)) return 0;
        seed = dp_hash(chunk,n,seed);
        size -= n;
        address += n;
    }
    return seed==expected;
}

int hook_attic_write_town(void *activity, int part) {
    int slot = -1;
    u32 hash = 0;
    int result, i;
    if (ambassador_travel_active()) return 1;
    if ((unsigned)part<2 && (!glowing_prepare() || !dp_before_save())) return 1;
    if ((unsigned)part < 2 && s_af_loaded == 1 && s_af_identity == af_identity() &&
        (af_snapshot() || af_slot(AF_TOWN[AF_MARK_AT]) >= 0 ||
         s_af.projects.kind || s_af.projects.bridge.tag || s_af.projects.camp.phase ||
         s_af.funding.active || af_has_exotic_trees() ||
         s_af.ambassadors.player[0].identity || s_af.ambassadors.player[1].identity ||
         s_af.ambassadors.player[2].identity || s_af.ambassadors.player[3].identity ||
         (s_af.ambassadors.reserved & 0xFFE0u) == 0xA700u ||
         s_af.ambassadors.total || s_af.storage.hash[0] || s_af.storage.hash[1] ||
         s_af.storage.hash[2] || s_af.storage.hash[3] || s_af.glowing_hash || s_af.crop_day)) {
        s_af.magic = AF_CROP_MAGIC;
        hash = af_payload_hash();
        if (af_slot(AF_TOWN[AF_MARK_AT]) < 0 || hash != af_mark_hash(AF_TOWN)) {
            unsigned occupied = 0;
            int copy;
            for (copy = 0; copy < 2; copy++) {
                u32 marker = 0;
                int used;
                if (AF_READ(AF_CARD, &marker, 1, copy * AF_TOWN_LENGTH + AF_MARK_AT))
                    return 1; /* ACTIVITY_CARD_FAILED; leave the stock write step unchanged. */
                used = af_slot((u8)marker);
                if (used >= 0)
                    occupied |= 1u << used;
            }
            for (slot = 3; slot<6 && (occupied & (1u << slot)); slot++) {}
            if(slot>=6 || !home_storage_snapshot(slot) || !glowing_snapshot(slot)) return 1;
            for (i=0;i<4;i++) if (s_af.storage.hash[i] &&
                !af_verify(af_address(slot)+HS_DATA+i*HS_ITEMS*2,HS_ITEMS*2,
                           s_af.storage.owner[i],s_af.storage.hash[i])) return 1;
            if (s_af.glowing_hash && !af_verify(af_address(slot)+GLOW_DATA,
                sizeof(GlowingState),2166136261u,s_af.glowing_hash)) return 1;
            if (AF_WRITE(AF_CARD, af_address(slot), &s_af, sizeof(s_af)) ||
                !af_verify(af_address(slot),sizeof(s_af),s_af_identity,hash))
                return 1;
        }
    }
    result = AF_COPY_IN(activity, part);
    if (slot >= 0 && result == 3) { /* ACTIVITY_CARD_BUSY: the native copy is ready for checksumming. */
        u8 *image = *(u8 **)((u8 *)activity + 0xAC);
        image[AF_MARK_AT] = AF_MARK_FIRST + slot;
        for (i = 1; i <= 4; i++)
            image[AF_MARK_AT + AF_MARK_STRIDE * i] = (u8)(hash >> ((i - 1) * 8));
    }
    return result;
}

AtticSource *hook_attic_map_sources(void *scene_map, int *models, int count, int heap) {
    AtticSource *sources = AF_SOURCES(scene_map, models, count, heap);
    int i;
    s_af_active_floor = 0;
    if (!sources || count != 1 || !sources->floor || !attic_offline(AF_SCENE()) ||
        (sources->model != 0x1003 && sources->model != 0x1008))
        return sources;
    af_load();
    /* Remember native beds and footprint markers before adding decorations.
     * They must never become movable objects or be copied into our save. */
    for (i = 0; i < 32; i++) s_af_fixed[i] = 0;
    for (i = 0; i < 256; i++)
        if (sources->floor[i] != ITEM_EMPTY)
            s_af_fixed[i>>3] |= 1u << (i&7);
    if (s_af_loaded == 1) {
        for (i = 0; i < 256; i++)
            if (attic_editable(i & 15, i >> 4) && sources->floor[i] == ITEM_EMPTY)
                sources->floor[i] = s_af.floor[i];
        sources->top = s_af.top;
        s_af_active_floor = sources->floor;
        s_af_capture_fixed = 1;
    }
    return sources;
}

void tool_swap_reset(void);
void hook_attic_map_free(void *scene_map, void *heap) {
    tool_swap_reset();
    if (s_af_active_floor) {
        af_snapshot();
        s_af_active_floor = 0;
    }
    AF_FREE(scene_map, heap);
}

static int af_active(void) {
    return s_af_active_floor && attic_offline(AF_SCENE());
}

void *hook_attic_room_cells(int scene) {
    return s_af_active_floor && attic_offline(scene) ? s_af.cells : AF_CELLS(scene);
}

int hook_attic_house_room(void) {
    return AF_HOUSE_ROOM() || af_active();
}

int hook_attic_floor_tile(int x, int z) {
    /* The attic uses a different ground type from the other house rooms.
     * Its usable floor fails the vanilla furniture-ground check, so use the
     * attic footprint here. The placement engine still checks occupancy. */
    return af_active() ? attic_editable(x, z) : AF_CAN_PLACE_TILE(x, z);
}

static int af_drop_item(u16 item) {
    u16 placed = ITEM_EMPTY;
    AF_TO_PLACED(&placed, &item, 0);
    return AF_IS_FURNITURE(&placed);
}

int hook_attic_can_drop(void *pockets, unsigned item) {
    return af_active() ? af_drop_item((u16)item) : AF_CAN_DROP(pockets, item);
}

int hook_attic_start_drop(void *pockets, int item) {
    if (af_active() && !af_drop_item((u16)item))
        return 0;
    return AF_START_DROP(pockets, item);
}

/* The stock pickup query is also used by the phone/bed interactions. Only
 * restrict its result for the B-button furniture action. */
int hook_attic_find_pickup(int *x, int *z, u16 *item, u16 *copy) {
    int index = AF_FIND_AHEAD(x, z, item, copy);
    if (index >= 0 && af_active() && !attic_editable(*x, *z)) {
        *item = *copy = ITEM_EMPTY;
        return -1;
    }
    return index;
}

static int af_custom_object(void *obj) {
    int x, z;
    return AF_FIND_CELL(obj, &x, &z, 0, 0) && attic_editable(x, z);
}

int hook_attic_can_move_object(void *obj) {
    return AF_HOUSE_ROOM() || (af_active() && af_custom_object(obj));
}

int hook_attic_special_object(void *obj) {
    return AF_ATTIC() && (!af_active() || !af_custom_object(obj));
}

/* The original beds own the save dialogue; decorative beds must keep the
 * ordinary sideways dismount, even though their scene is the attic. */
int hook_attic_bed_locked(u8 *actor) {
    return AF_ATTIC() && (!af_active() ||
        !attic_editable(*(int *)(actor+0x5C)>>13, *(int *)(actor+0x64)>>13));
}
