/* Campsite rules, independent of scene actors and save serialization. */
#include "heap/eu_campsite.h"

/* Use a town/day seed, not the shared gameplay RNG: entering and leaving
 * the acre must not reroll the visitor or affect other town events. */
static u32 camp_mix(u32 v) {
    v ^= v >> 16;
    v *= 0x7FEB352Du;
    v ^= v >> 15;
    v *= 0x846CA68Bu;
    return v ^ (v >> 16);
}

static unsigned camp_remainder(u32 v, unsigned divisor) {
    unsigned i, rem = 0;
    for (i = 0; i < 32; i++) {
        rem = (rem << 1) | (v >> 31);
        if (rem >= divisor)
            rem -= divisor;
        v <<= 1;
    }
    return rem;
}

int camp_build(CampState *camp, unsigned x, unsigned z, u32 day, u32 *wallet) {
    /* Leave room for the footprint inside the four-by-four playable acres. */
    if (camp->phase != CAMP_UNBUILT || x < 18 || x > 77 || z < 18 || z > 77 ||
            !day || day == 0xFFFFFFFFu || *wallet < CAMP_BELLS)
        return 0;
    *wallet -= CAMP_BELLS;
    camp->phase = CAMP_BUILDING;
    camp->x = (u8)x;
    camp->z = (u8)z;
    camp->day = day;
    camp->visitor = CAMP_NO_VISITOR;
    camp->talks = 0;
    camp->invited = 0;
    camp->outgoing_slot = CAMP_KEEP_RESIDENTS;
    camp->outgoing_id = CAMP_NO_VISITOR;
    return 1;
}

void camp_update(CampState *camp, u32 day, u32 town, const CampResidents *residents) {
    u8 candidates[CAMP_VILLAGER_COUNT];
    unsigned count = 0, id;
    u32 seed;
    if (camp->phase == CAMP_CLOSING && day > camp->day) {
        camp->phase = CAMP_UNBUILT;
        camp->visitor = CAMP_NO_VISITOR;
        camp->talks = 0;
        return;
    }
    if (!day || day <= camp->day || camp->invited ||
            (camp->phase != CAMP_BUILDING && camp->phase != CAMP_OPEN))
        return;
    camp->phase = CAMP_OPEN;
    camp->day = day;
    camp->visitor = CAMP_NO_VISITOR;
    camp->talks = 0;
    seed = camp_mix(town ^ camp_mix(day));
    if (camp_remainder(seed, 100) >= CAMP_VISIT_CHANCE)
        return;
    for (id = 0; id < CAMP_VILLAGER_COUNT; id++) {
        if (residents->available(residents->context, id))
            candidates[count++] = (u8)id;
    }
    if (count)
        camp->visitor = candidates[camp_remainder(camp_mix(seed ^ 0xBC77217Du), count)];
}

int camp_chat(CampState *camp, const CampResidents *residents) {
    if (camp->phase != CAMP_OPEN || camp->visitor >= CAMP_VILLAGER_COUNT)
        return -1;
    if (camp->invited)
        return CAMP_MOVING_IN;
    if (camp->talks < CAMP_WARMUP_TALKS)
        return camp->talks++ == 0 ? CAMP_HELLO : CAMP_CHATTING;
    return residents->vacancy(residents->context) ? CAMP_INVITE : CAMP_CHOOSE_RESIDENT;
}

/* Return the slot for the confirmation dialogue. Picking is read-only. */
int camp_pick_replacement(const CampState *camp, const CampResidents *residents,
                          unsigned choice, u32 town) {
    u8 occupied[CAMP_RESIDENT_SLOTS];
    unsigned count = 0, slot;
    if (camp->visitor >= CAMP_VILLAGER_COUNT || camp->talks < CAMP_WARMUP_TALKS ||
            camp->invited || residents->vacancy(residents->context))
        return -1;
    if (choice < CAMP_RESIDENT_SLOTS)
        return residents->resident_at(residents->context, choice) < CAMP_VILLAGER_COUNT ? (int)choice : -1;
    if (choice != CAMP_RANDOM_RESIDENT)
        return -1;
    for (slot = 0; slot < CAMP_RESIDENT_SLOTS; slot++) {
        if (residents->resident_at(residents->context, slot) < CAMP_VILLAGER_COUNT)
            occupied[count++] = (u8)slot;
    }
    return count ? (int)occupied[camp_remainder(camp_mix(town ^ camp->day ^ camp->visitor), count)] : -1;
}

int camp_invite(CampState *camp, const CampResidents *residents,
                unsigned slot, unsigned confirmed_id) {
    if (camp->phase != CAMP_OPEN || camp->invited || camp->talks < CAMP_WARMUP_TALKS ||
            camp->visitor >= CAMP_VILLAGER_COUNT ||
            !residents->available(residents->context, camp->visitor))
        return 0;
    if (slot == CAMP_KEEP_RESIDENTS && residents->vacancy(residents->context)) {
        slot = CAMP_KEEP_RESIDENTS;
        confirmed_id = CAMP_NO_VISITOR;
    } else if (slot >= CAMP_RESIDENT_SLOTS || confirmed_id >= CAMP_VILLAGER_COUNT ||
               residents->resident_at(residents->context, slot) != confirmed_id) {
        return 0;
    }
    camp->outgoing_slot = (u8)slot;
    camp->outgoing_id = (u8)confirmed_id;
    camp->invited = 1;
    return 1;
}

/* Called before the game's normal random move-in on a later town day.
 * After an unsuccessful move, allow the daily roll to resume. */
int camp_move_in(CampState *camp, u32 day, const CampResidents *residents,
                 int (*move)(void *, unsigned, unsigned)) {
    int moved = 0;
    if (camp->phase != CAMP_OPEN || !camp->invited || day <= camp->day)
        return 0;
    if (camp->visitor < CAMP_VILLAGER_COUNT && residents->available(residents->context, camp->visitor)) {
        if (camp->outgoing_slot < CAMP_RESIDENT_SLOTS && camp->outgoing_id < CAMP_VILLAGER_COUNT &&
                   residents->resident_at(residents->context, camp->outgoing_slot) == camp->outgoing_id) {
            moved = move(residents->context, camp->visitor, camp->outgoing_slot);
        } else if (residents->vacancy(residents->context)) {
            moved = move(residents->context, camp->visitor, CAMP_KEEP_RESIDENTS);
        }
    }
    camp->invited = 0;
    camp->talks = 0;
    camp->visitor = CAMP_NO_VISITOR;
    camp->outgoing_slot = CAMP_KEEP_RESIDENTS;
    camp->outgoing_id = CAMP_NO_VISITOR;
    return moved;
}
