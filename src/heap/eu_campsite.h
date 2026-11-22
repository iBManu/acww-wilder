#ifndef EU_CAMPSITE_H
#define EU_CAMPSITE_H

#include "acww.h"

#define CAMP_BELLS 40000u
#define CAMP_VISIT_CHANCE 20u
#define CAMP_VILLAGER_COUNT 150u
#define CAMP_NO_VISITOR 0xFF
#define CAMP_RESIDENT_SLOTS 8u
#define CAMP_RANDOM_RESIDENT CAMP_RESIDENT_SLOTS
#define CAMP_KEEP_RESIDENTS (CAMP_RESIDENT_SLOTS + 1)
#define CAMP_WARMUP_TALKS 2

enum { CAMP_UNBUILT, CAMP_BUILDING, CAMP_OPEN, CAMP_CLOSING };
enum { CAMP_HELLO, CAMP_CHATTING, CAMP_INVITE, CAMP_CHOOSE_RESIDENT, CAMP_MOVING_IN };

typedef struct {
    u32 day;
    u8 phase, x, z, visitor;
    u8 talks, invited, outgoing_slot, outgoing_id;
} CampState;

typedef struct {
    void *context;
    int (*available)(void *, unsigned);
    int (*vacancy)(void *);
    unsigned (*resident_at)(void *, unsigned);
} CampResidents;

int camp_build(CampState *, unsigned, unsigned, u32, u32 *);
void camp_update(CampState *, u32, u32, const CampResidents *);
int camp_chat(CampState *, const CampResidents *);
int camp_pick_replacement(const CampState *, const CampResidents *, unsigned, u32);
int camp_invite(CampState *, const CampResidents *, unsigned, unsigned);
int camp_move_in(CampState *, u32, const CampResidents *, int (*)(void *, unsigned, unsigned));

#endif
