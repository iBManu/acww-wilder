/* Bridge work orders for the ADMP town layout.
 * UI, save storage and scene lifecycle are kept outside this core. */
#include "heap/eu_urban_works.h"

#define URBAN_PRICE 40000u
#define URBAN_MIN_BRIDGES 2
#define URBAN_ORDER_TAG 0xB6

typedef struct {
    u8 without_bridge, with_bridge, map_tile, map_kind;
    u32 markers[8];
    u32 blocked[8];
} UrbanBridgeSite;

static const UrbanBridgeSite s_urban_sites[] = {
#include "heap/eu_bridge_acres.inc"
};

static const UrbanBridgeSite *urban_site(unsigned int model, int demolish) {
    unsigned int i;
    for (i = 0; i < sizeof(s_urban_sites) / sizeof(s_urban_sites[0]); i++) {
        const UrbanBridgeSite *site = &s_urban_sites[i];
        if ((demolish ? site->with_bridge : site->without_bridge) == model)
            return site;
    }
    return 0;
}

static int urban_bit(const u32 *bits, unsigned int tile) {
    return (bits[tile >> 5] >> (tile & 31)) & 1;
}

static int urban_inner_index(unsigned int acre) {
    unsigned int x, z;
    if (acre >= URBAN_ACRES)
        return -1;
    x = acre;
    for (z = 0; x >= 6; z++)
        x -= 6;
    if (x < 1 || x > 4 || z < 1 || z > 4)
        return -1;
    return (z - 1) * 4 + x - 1;
}

int urban_bridge_icon(unsigned model, unsigned *tile) {
    const UrbanBridgeSite *site=urban_site(model,1);
    if (!site) return -1;
    *tile=site->map_tile;
    return site->map_kind;
}

int urban_bridge_center(unsigned model, int *x, int *z) {
    const UrbanBridgeSite *site = urban_site(model, 1);
    int l = 15, r = 0, t = 15, b = 0;
    unsigned tile;
    if (!site)
        return 0;
    for (tile = 0; tile < URBAN_TILES; tile++) {
        if (urban_bit(site->blocked, tile)) {
            int tx = tile & 15, tz = tile >> 4;
            if (tx < l) l = tx;
            if (tx > r) r = tx;
            if (tz < t) t = tz;
            if (tz > b) b = tz;
        }
    }
    *x = l+r+1; /* two pixels per tile on the map */
    *z = t+b+1;
    return 1;
}

int urban_bridge_count(const UrbanTown *town) {
    int i, count = 0;
    for (i = 0; i < URBAN_ACRES; i++)
        if (urban_inner_index(i) >= 0 && urban_site(town->models[i], 1))
            count++;
    return count;
}

/* Vegetation and stumps, never buildings, boulders, buried items or drops. */
int urban_removable(u16 item) {
    return item <= 0x24 || (unsigned)(item-0x26) <= 0x47 ||
           (unsigned)(item-0x6e) <= 0x1a || (unsigned)(item-0x8a) <= 0x1b ||
           (unsigned)(item-0xc8) <= 0xb || (unsigned)(item-0xff) <= 3;
}

int urban_bridge_footprint(const UrbanPreview *p, int x, int z) {
    const UrbanBridgeSite *site;
    if ((unsigned)(x-16) >= 64 || (unsigned)(z-16) >= 64 ||
            (z>>4)*6+(x>>4) != p->acre)
        return 0;
    site = urban_site(p->original, 0);
    if (!site)
        site = urban_site(p->original, 1);
    return site && urban_bit(site->blocked, (z&15)*16+(x&15));
}

static int urban_is_clear(const UrbanBridgeSite *site, const u16 *items) {
    unsigned int tile;
    for (tile = 0; tile < URBAN_TILES; tile++) {
        if (urban_bit(site->blocked, tile) && items[tile] != ITEM_EMPTY && !urban_removable(items[tile]))
            return 0;
    }
    return 1;
}

/* acre is z * 6 + x in the town map; tile is z * 16 + x inside that acre. */
int urban_preview(const UrbanTown *town, unsigned int acre, unsigned int tile,
                  int demolish, UrbanPreview *preview) {
    int inner = urban_inner_index(acre);
    const UrbanBridgeSite *site;
    if (inner < 0 || tile >= URBAN_TILES)
        return URBAN_INVALID_SITE;
    site = urban_site(town->models[acre], demolish);
    if (!site || !urban_bit(site->markers, tile))
        return URBAN_INVALID_SITE;
    if (demolish && urban_bridge_count(town) <= URBAN_MIN_BRIDGES)
        return URBAN_KEEP_TWO;
    if (!urban_is_clear(site, town->items[inner]))
        return URBAN_OBSTRUCTED;
    preview->acre = (u8)acre;
    preview->original = town->models[acre];
    preview->replacement = demolish ? site->without_bridge : site->with_bridge;
    preview->tile = (u8)tile;
    return URBAN_OK;
}

/* A position on the bank can be a few squares from the stock bridge
 * entrance. Search by distance and keep the actual tile used by the terrain. */
int urban_nearby_preview(const UrbanTown *town, int x, int z, int demolish, UrbanPreview *preview) {
    int radius, dx, dz, failure = URBAN_INVALID_SITE;
    for (radius = 0; radius <= 9; radius++) {
        for (dx = -radius; dx <= radius; dx++) {
            for (dz = -radius; dz <= radius; dz++) {
                int xx = x + dx, zz = z + dz, result;
                if ((dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz) != radius ||
                        (unsigned)(xx - 16) >= 64 || (unsigned)(zz - 16) >= 64)
                    continue;
                result = urban_preview(town, (zz >> 4) * 6 + (xx >> 4),
                                       (zz & 15) * 16 + (xx & 15), demolish, preview);
                if (result == URBAN_OK || result == URBAN_KEEP_TWO)
                    return result;
                if (result == URBAN_OBSTRUCTED)
                    failure = result;
            }
        }
    }
    return failure;
}

int urban_schedule(const UrbanTown *town, const UrbanPreview *preview, u32 day,
                   u32 *wallet, UrbanWorkOrder *order) {
    UrbanPreview check;
    int demolish, result;
    u32 cost;
    if (order->tag == URBAN_ORDER_TAG)
        return URBAN_ALREADY_SCHEDULED;
    if (day == 0xffffffffu || preview->acre >= URBAN_ACRES ||
            town->models[preview->acre] != preview->original)
        return URBAN_LAYOUT_CHANGED;
    demolish = urban_site(preview->original, 1) != 0;
    result = urban_preview(town, preview->acre, preview->tile, demolish, &check);
    if (result != URBAN_OK)
        return result;
    if (check.replacement != preview->replacement)
        return URBAN_LAYOUT_CHANGED;
    cost = demolish ? 0 : URBAN_PRICE;
    if (*wallet < cost)
        return URBAN_INSUFFICIENT_BELLS;
    *wallet -= cost;
    order->acre = check.acre;
    order->original = check.original;
    order->replacement = check.replacement;
    order->finish_day = day + 1;
    order->tag = URBAN_ORDER_TAG;
    return URBAN_OK;
}

/* Call on the local town at a safe reload boundary, before its terrain and
 * collisions are built. A blocked project stays pending. Only plants are removed. */
int urban_finish(UrbanTown *town, UrbanWorkOrder *order, u32 day) {
    const UrbanBridgeSite *site;
    int inner, demolish;
    if (order->tag != URBAN_ORDER_TAG || day < order->finish_day)
        return URBAN_NOT_DUE;
    inner = urban_inner_index(order->acre);
    if (inner < 0 || town->models[order->acre] != order->original)
        return URBAN_LAYOUT_CHANGED;
    site = urban_site(order->original, 1);
    demolish = site != 0;
    if (!site)
        site = urban_site(order->original, 0);
    if (!site || order->replacement != (demolish ? site->without_bridge : site->with_bridge))
        return URBAN_LAYOUT_CHANGED;
    if (demolish && urban_bridge_count(town) <= URBAN_MIN_BRIDGES)
        return URBAN_KEEP_TWO;
    if (!urban_is_clear(site, town->items[inner]))
        return URBAN_OBSTRUCTED;
    {
        unsigned tile;
        for (tile = 0; tile < URBAN_TILES; tile++)
            if (urban_bit(site->blocked, tile) && urban_removable(town->items[inner][tile]))
                town->items[inner][tile] = ITEM_EMPTY;
    }
    town->models[order->acre] = order->replacement;
    order->tag = 0;
    return URBAN_OK;
}

