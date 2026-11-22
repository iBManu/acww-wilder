#ifndef EU_CAMP_RESIDENTS_H
#define EU_CAMP_RESIDENTS_H

#include "heap/eu_campsite.h"
#define CAMP_TOWN_ROSTER ((u8 *)0x021E3434)

typedef struct {
    u8 *villagers;
    const u8 *now;
} CampMoveContext;

void camp_native_residents(CampResidents *, CampMoveContext *);
int camp_native_move(void *, unsigned, unsigned);

#endif
