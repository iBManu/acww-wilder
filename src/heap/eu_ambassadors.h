#define ACWW_AMBASSADORS_ENABLED 0 /* Retained for future development; no visits or invitations. */
#ifndef EU_AMBASSADORS_H
#define EU_AMBASSADORS_H
#include "acww.h"
#define AMB_INVITED 1
#define AMB_ENROLLED 2
#define AMB_TOWN_COUNT 50
/* Append-only archive member; IDs do not depend on the catalog's row order. */
typedef struct {
    u32 identity;
    u32 enrolled_day;
    u32 checked_day;
    u16 destination;
    u8 flags;
    u8 reserved;
} AmbassadorPlayer;
typedef struct {
    AmbassadorPlayer player[4];
    u16 visits[AMB_TOWN_COUNT], last_visit[AMB_TOWN_COUNT];
    u16 total, reserved;
} AmbassadorState;
typedef struct { u16 id, version; u32 seed; char name[9]; u8 reserved[3]; } AmbassadorTown;
AmbassadorState *ambassador_save_record(void);
const AmbassadorState *ambassador_history_view(void);
AmbassadorPlayer *ambassador_bind(AmbassadorState *, unsigned, u32, unsigned);
int ambassador_enroll(AmbassadorPlayer *, u32);
u32 ambassador_seed(u32, u32);
int ambassador_candidate(AmbassadorPlayer *, u32, u32);
int ambassador_travel_active(void);
const u8 *ambassador_home_town(void);
int ambassador_travel_queue(unsigned);
int ambassador_travel_frame(u32);
void ambassador_travel_loaded(void);
int ambassador_travel_exit(int);
int ambassador_catalog(AmbassadorTown *, unsigned);
void ambassador_native_tick(void);
int ambassador_gate_depart(void);
void ambassador_gate_used(void);
unsigned ambassador_reissue(void);
unsigned ambassador_hall_entry(void);
unsigned ambassador_hall_join(void);
#endif
