#ifndef EU_URBAN_WORKS_H
#define EU_URBAN_WORKS_H
#include "acww.h"
#define URBAN_ACRES 36
#define URBAN_TILES 256
/* Same first 0x2024 bytes as the native TownLayout in ADMP. A bridge changes
 * only one model byte, so the existing item grid and acre records survive. */
typedef struct {
    u8 models[URBAN_ACRES];
    u16 items[16][URBAN_TILES];
} UrbanTown;

typedef struct {
    u8 tag, acre, original, replacement;
    u32 finish_day;
} UrbanWorkOrder;

typedef struct {
    u8 acre, original, replacement, tile;
} UrbanPreview;

enum {
    URBAN_OK,
    URBAN_INVALID_SITE,
    URBAN_KEEP_TWO,
    URBAN_OBSTRUCTED,
    URBAN_INSUFFICIENT_BELLS,
    URBAN_ALREADY_SCHEDULED,
    URBAN_NOT_DUE,
    URBAN_LAYOUT_CHANGED
};

int urban_bridge_icon(unsigned model, unsigned *tile);
int urban_bridge_center(unsigned model, int *x, int *z);
int urban_removable(u16 item);
int urban_bridge_footprint(const UrbanPreview *, int, int);
int urban_bridge_count(const UrbanTown *);
int urban_preview(const UrbanTown *, unsigned, unsigned, int, UrbanPreview *);
int urban_nearby_preview(const UrbanTown *, int, int, int, UrbanPreview *);
int urban_schedule(const UrbanTown *, const UrbanPreview *, u32, u32 *, UrbanWorkOrder *);
int urban_finish(UrbanTown *, UrbanWorkOrder *, u32);
#endif
