#include "heap/eu_public_projects.h"

int project_issue(PublicProjects *p, const UrbanTown *town, unsigned kind) {
    if (p->kind != PROJECT_NONE || p->bridge.tag || p->camp.phase == CAMP_BUILDING ||
            p->camp.phase == CAMP_CLOSING)
        return URBAN_ALREADY_SCHEDULED;
    if (kind == PROJECT_DEMOLISH && urban_bridge_count(town) <= 2 &&
            (p->camp.phase != CAMP_OPEN || p->camp.invited))
        return URBAN_KEEP_TWO;
    if (kind == PROJECT_CAMP && p->camp.phase != CAMP_UNBUILT)
        return PROJECT_CAMP_EXISTS;
    if (kind < PROJECT_BRIDGE || kind > PROJECT_CAMP)
        return URBAN_INVALID_SITE;
    p->kind = (u8)kind;
    p->placed = 0;
    return URBAN_OK;
}

int project_put(PublicProjects *p, unsigned x, unsigned z) {
    if (!p->kind || p->placed || x < 16 || z < 16 || x >= 80 || z >= 80)
        return 0;
    p->x = (u8)x;
    p->z = (u8)z;
    p->placed = 1;
    return 1;
}

int project_pick_up(PublicProjects *p, unsigned x, unsigned z) {
    if (!p->placed || p->x != x || p->z != z)
        return 0;
    p->placed = 0;
    return 1;
}

int project_preview(const PublicProjects *p, const UrbanTown *town,
                    unsigned x, unsigned z, CampSiteClear clear, void *context,
                    ProjectPreview *preview) {
    if (!p->placed || !p->kind)
        return PROJECT_NO_MARKER;
    if (x != p->x || z != p->z)
        return PROJECT_WRONG_MARKER;
    preview->target = PROJECT_TARGET_BRIDGE;
    if (p->kind == PROJECT_CAMP) {
        if (p->camp.phase != CAMP_UNBUILT)
            return PROJECT_CAMP_EXISTS;
        if (x < 18 || x > 77 || z < 18 || z > 77)
            return URBAN_INVALID_SITE;
        if (!clear || !clear(context, x, z))
            return URBAN_OBSTRUCTED;
        preview->target = PROJECT_TARGET_CAMP;
    } else if (p->kind == PROJECT_DEMOLISH && p->camp.phase == CAMP_OPEN &&
            (unsigned)(x + 2 - p->camp.x) <= 4 &&
            (unsigned)(z + 2 - p->camp.z) <= 4) {
        /* Honor a confirmed move-in before allowing the campsite to close. */
        if (p->camp.invited)
            return URBAN_ALREADY_SCHEDULED;
        preview->target = PROJECT_TARGET_CAMP;
    } else {
        int result = urban_nearby_preview(town, x, z, p->kind == PROJECT_DEMOLISH, &preview->bridge);
        if (result != URBAN_OK)
            return result;
    }
    preview->kind = p->kind;
    preview->x = p->x;
    preview->z = p->z;
    return URBAN_OK;
}

int project_contribute(PublicProjects *p, ProjectFunding *fund, const UrbanTown *town,
                       CampSiteClear clear, void *context, u32 day, u32 *wallet, unsigned amount) {
    unsigned left;
    if (fund->active != 1 || fund->paid >= PROJECT_GOAL || !amount)
        return URBAN_LAYOUT_CHANGED;
    left = PROJECT_GOAL - fund->paid;
    if (amount > left)
        amount = left;
    if (amount > *wallet)
        return URBAN_INSUFFICIENT_BELLS;
    if (amount == left) {
        PublicProjects next = *p;
        u32 credit = PROJECT_GOAL;
        int result;
        next.kind = fund->site.kind;
        next.placed = 1;
        next.x = fund->site.x;
        next.z = fund->site.z;
        result = project_confirm(&next, town, &fund->site, clear, context, day, &credit);
        if (result != URBAN_OK)
            return result;
        *p = next;
        fund->active = 2; /* Keep the construction area until the next day. */
    }
    fund->paid += amount;
    *wallet -= amount;
    return URBAN_OK;
}

int project_confirm(PublicProjects *p, const UrbanTown *town,
                    const ProjectPreview *preview, CampSiteClear clear,
                    void *context, u32 day, u32 *wallet) {
    ProjectPreview current;
    int result;
    if (!day || day == 0xffffffffu || p->kind != preview->kind)
        return URBAN_LAYOUT_CHANGED;
    result = project_preview(p, town, preview->x, preview->z, clear, context, &current);
    if (result != URBAN_OK)
        return result;
    if (current.target != preview->target)
        return URBAN_LAYOUT_CHANGED;
    if (current.kind == PROJECT_DEMOLISH && current.target == PROJECT_TARGET_CAMP) {
        p->camp.phase = CAMP_CLOSING;
        p->camp.day = day;
        p->camp.visitor = CAMP_NO_VISITOR;
    } else if (current.kind == PROJECT_CAMP) {
        if (*wallet < CAMP_BELLS)
            return URBAN_INSUFFICIENT_BELLS;
        if (!camp_build(&p->camp, current.x, current.z, day, wallet))
            return URBAN_LAYOUT_CHANGED;
    } else {
        if (current.bridge.acre != preview->bridge.acre ||
                current.bridge.tile != preview->bridge.tile ||
                current.bridge.original != preview->bridge.original ||
                current.bridge.replacement != preview->bridge.replacement)
            return URBAN_LAYOUT_CHANGED;
        result = urban_schedule(town, &current.bridge, day, wallet, &p->bridge);
        if (result != URBAN_OK)
            return result;
    }
    p->kind = PROJECT_NONE;
    p->placed = 0;
    return URBAN_OK;
}
