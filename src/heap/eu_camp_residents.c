/* ADMP native roster adapter. Only commit a move from the daily update,
 * before the town scene creates the villager actors for the new day. */
#include "heap/eu_camp_residents.h"

#define CAMP_VILLAGER_STRIDE 0x700
#define CAMP_VILLAGER_ID 0x6C0
#define CAMP_SPECIES ((const u8 *)0x020CC9B8)
#define CAMP_TRANSFER ((u8 *)0x021D0200)
#define CAMP_VALID_ID ((int (*)(const u8 *))0x020030B5)
#define CAMP_FREE_SLOT ((int (*)(u8 *))0x0207C11D)
#define CAMP_CLEAR ((void (*)(u8 *))0x02080A59)
#define CAMP_SETUP ((void (*)(u8 *, unsigned, unsigned, void *, u8))0x02080911)
#define CAMP_MOVE_OUT ((void (*)(u8 *, u8 *, u8 *, int, const u8 *))0x0207B70D)
#define CAMP_MOVE_IN ((void (*)(u8 *, u8 *, int, u8 *, u8, const u8 *))0x0207B78D)

static unsigned camp_native_resident_at(void *context, unsigned slot) {
    CampMoveContext *ctx = context;
    const u8 *id;
    if (slot >= CAMP_RESIDENT_SLOTS)
        return CAMP_NO_VISITOR;
    id = ctx->villagers + slot * CAMP_VILLAGER_STRIDE + CAMP_VILLAGER_ID;
    return CAMP_VALID_ID(id) ? id[11] : CAMP_NO_VISITOR;
}

static int camp_native_available(void *context, unsigned id) {
    unsigned slot;
    if (id >= CAMP_VILLAGER_COUNT || CAMP_SPECIES[id * 0x4E + 0x4B] >= 2)
        return 0;
    for (slot = 0; slot < CAMP_RESIDENT_SLOTS; slot++) {
        if (camp_native_resident_at(context, slot) == id)
            return 0;
    }
    return 1;
}

static int camp_native_vacancy(void *context) {
    CampMoveContext *ctx = context;
    return (unsigned)CAMP_FREE_SLOT(ctx->villagers) < CAMP_RESIDENT_SLOTS;
}

void camp_native_residents(CampResidents *residents, CampMoveContext *ctx) {
    residents->context = ctx;
    residents->available = camp_native_available;
    residents->vacancy = camp_native_vacancy;
    residents->resident_at = camp_native_resident_at;
}

int camp_native_move(void *context, unsigned species, unsigned outgoing) {
    CampMoveContext *ctx = context;
    u8 *place;
    int slot;
    if (!ctx->now || !camp_native_available(context, species))
        return 0;
    if (outgoing == CAMP_KEEP_RESIDENTS) {
        slot = CAMP_FREE_SLOT(ctx->villagers);
    } else if (camp_native_resident_at(context, outgoing) < CAMP_VILLAGER_COUNT) {
        slot = (int)outgoing;
    } else {
        return 0;
    }
    if ((unsigned)slot >= CAMP_RESIDENT_SLOTS)
        return 0;

    /* Use the same temporary record, history and house cleanup as a
     * regular move. Prepare the newcomer before removing any resident. */
    CAMP_CLEAR(CAMP_TRANSFER);
    CAMP_SETUP(CAMP_TRANSFER, species, 1, 0, 0);
    if (!CAMP_VALID_ID(CAMP_TRANSFER + CAMP_VILLAGER_ID) ||
            CAMP_TRANSFER[CAMP_VILLAGER_ID + 11] != species)
        return 0;
    place = ctx->villagers + slot * CAMP_VILLAGER_STRIDE;
    if (outgoing != CAMP_KEEP_RESIDENTS)
        CAMP_MOVE_OUT(ctx->villagers, 0, place, slot, ctx->now);
    CAMP_MOVE_IN(ctx->villagers, place, slot, CAMP_TRANSFER, 1, ctx->now);
    return camp_native_resident_at(context, (unsigned)slot) == species;
}
