#ifndef EU_PUBLIC_PROJECTS_H
#define EU_PUBLIC_PROJECTS_H
#include "heap/eu_urban_works.h"
#include "heap/eu_campsite.h"

#define PROJECT_MARKER_ITEM ITEM_WORKS_GYROID
#define PROJECT_TOWN ((UrbanTown *)0x021E6D28)

enum { PROJECT_NONE, PROJECT_BRIDGE, PROJECT_DEMOLISH, PROJECT_CAMP };
enum { PROJECT_TARGET_BRIDGE, PROJECT_TARGET_CAMP };
enum { PROJECT_NO_MARKER = 8, PROJECT_WRONG_MARKER, PROJECT_CAMP_EXISTS };

/* A single gyroid covers all three kinds of works. The UI only displays a
 * preview after validating this marker; the render never edits the saved map. */
typedef struct {
    UrbanWorkOrder bridge;
    CampState camp;
    u8 kind, placed, x, z;
} PublicProjects;

typedef struct {
    UrbanPreview bridge;
    u8 kind, x, z, target;
} ProjectPreview;

#define PROJECT_GOAL 40000u
typedef struct {
    ProjectPreview site;
    u16 paid;
    u8 active;
    u8 clerk;
} ProjectFunding;

typedef int (*CampSiteClear)(void *, unsigned, unsigned);

enum { ORDINANCE_BEAUTIFUL = 1, ORDINANCE_HOURS = 2, ORDINANCE_NO_RESETTI = 4, ORDINANCE_CROPS = 8, ORDINANCE_STAY = 16 };
u16 *town_ordinance_record(void);
unsigned town_ordinances(void);
int town_ordinance_set(unsigned, int);
PublicProjects *project_save_record(void);
ProjectFunding *project_funding_record(void);
u32 project_day(const u8 *date_time);
void public_field_queue_escort(void);
int public_field_escort_intro(u32 actor);
int public_work_searching(void);
int public_field_hall_after_cancel(u32);
int public_field_try(u32 actor);
void public_camp_return_to_town(void);
int public_camp_room_talk(u32 actor);
int project_issue(PublicProjects *, const UrbanTown *, unsigned);
int project_put(PublicProjects *, unsigned, unsigned);
int project_pick_up(PublicProjects *, unsigned, unsigned);
int project_preview(const PublicProjects *, const UrbanTown *, unsigned, unsigned,
                    CampSiteClear, void *, ProjectPreview *);
int project_confirm(PublicProjects *, const UrbanTown *, const ProjectPreview *,
                    CampSiteClear, void *, u32, u32 *);
int project_contribute(PublicProjects *, ProjectFunding *, const UrbanTown *,
                       CampSiteClear, void *, u32, u32 *, unsigned);

#endif
