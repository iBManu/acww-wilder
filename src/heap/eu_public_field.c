#include "heap/eu_glowing_spot.h"
#include "heap/eu_crops.h"
#include "heap/eu_public_projects.h"
#include "heap/eu_barriers.h"
#include "heap/eu_ambassadors.h"
#include "heap/eu_camp_residents.h"
#include "ftr_shared.h"

#define PF_FN(a,t) ((t)((a) | 1))
#define PF_TALK PF_FN(0x02067BF4, u8 *(*)(int))
#define PF_SHOW PF_FN(0x020A0DAC, int (*)(u8 *, const char *, int))
#define PF_RECEIVER_INIT PF_FN(0x020A19CC, void (*)(void *))
#define PF_RELEASE PF_FN(0x02067D48, void (*)(void *))
#define PF_SAY PF_FN(0x02067D60, void (*)(void *, const u8 *, const char *))
#define PF_ANSWERS PF_FN(0x02067C90, void *(*)(void *))
#define PF_PICK PF_FN(0x020AA930, int (*)(void *))
#define PF_POS PF_FN(0x0204EF38, void (*)(int *, int *, const void *))
#define PF_SET PF_FN(0x02220304, void (*)(int, int, u16, int))
#define PF_CAN_PLACE PF_FN(0x02031348, int (*)(int, int))
#define PF_CLOCK PF_FN(0x0209D7E4, void (*)(u8 *))
#define PF_NPC_ID PF_FN(0x0200309C, void (*)(u8 *, unsigned, unsigned, void *))
#define PF_NPC_NAME PF_FN(0x0201588C, void (*)(u8 *, const u8 *, int))
#define PF_NUMBER PF_FN(0x02015A2C, void (*)(u8 *, int, int, int, int, int))
#define PF_WALLET 0x1B40
#define PF_RECEIVER_OFF 0x54
#define PF_RECEIVER_TALK 0x3C
#define PF_TALK_VOICE 0x16DC
#define PF_BG PF_FN(0x02036D1C, void *(*)(void))
#define PF_BG_LOAD PF_FN(0x02036E18, u8 *(*)(void *, int))
#define PF_BG_TEXTURE PF_FN(0x02036DA4, void *(*)(void *))
#define PF_MODEL_INIT PF_FN(0x02055038, void (*)(void *))
#define PF_MODEL_BIND PF_FN(0x020557FC, void (*)(void *, void *, void *))
#define PF_MODEL_DROP PF_FN(0x020557D8, void (*)(void *))
#define PF_MODEL_DRAW PF_FN(0x02055738, void (*)(void *, void *))
#define PF_WORLD_BEND PF_FN(0x0203F060, int (*)(s32 *, const s32 *))
#define PF_TRANSLATE ((void (*)(s32 *, s32, s32, s32))0x020E9008)
#define PF_ROTATE_X ((void (*)(s32 *, int))0x020E90B4)
#define PF_EXIT_TO PF_FN(0x020B53EC, int (*)(void *, int, const s32 *, u32, s16, int, int))
#define PF_MARK_EXIT PF_FN(0x020B4E98, int (*)(int, int, const s32 *, u32, s16, int, int))
#define PF_TENT_ROOM 0x10
#define PF_GUEST_X 9
#define PF_GUEST_Z 12

static const char public_field_file[] = "sp_etc_sequence2";
static u32 public_field_vtable[30];
static u32 s_pf_owner[0xA0/4];
static const u32 *s_pf_original;
static int s_pf_work_voice;
static u8 *s_pf_receiver;
static ProjectPreview s_pf_preview;
static u32 s_pf_model[0x9C/4];
static int s_pf_model_active;
static u8 s_pf_view, s_pf_fade, s_pf_fade_enter;
static void public_visual_reset(void);
static void public_work_unlock(void);
typedef struct {
    u32 model[39], request[7];
    void *file;
} CampMesh;
static CampMesh s_camp_tent, s_camp_person;
static CampMesh s_seed_mesh;
static u16 s_seed_yaw;
static u8 s_seed_talking;
int seed_visitor_purchase(u16 *,unsigned,u32 *,unsigned);
static void seed_visitor_reset(void);
static void seed_visitor_tick(u32);
static void seed_visitor_draw(int,int);
static int seed_visitor_tile(int,int);
static int seed_visitor_available(void);
static int seed_visitor_try(u32);
static int seed_visitor_voice(void *);
static void seed_visitor_answer(u8 *,unsigned,int);
static CampMesh s_crop_mesh;
static u8 s_crop_attempted;
static CampMesh s_work_clerk, s_work_fence, s_work_gyroid;
static u32 s_camp_mesh_heap;
static u8 s_camp_tent_attempted, s_camp_person_id;
static u8 s_camp_inside;
static u8 s_work_assets;
/* Sample the actual path in world space, including its height on ramps. */
typedef struct { s32 x,y,z; } WorksPoint;
#define WORK_TRAIL 64
static WorksPoint s_work_trail[WORK_TRAIL];
static u8 s_work_head, s_work_count;
static int s_work_ready, s_work_cancel_return, s_work_camera, s_work_moving;
static int s_work_stride, s_work_anim_hold;
static u8 s_work_return_talk, s_work_fade_in;
static u32 s_work_locked_actor;
static s32 s_work_hall_front[3], s_work_plaza[3];
static u8 s_work_arrival, s_work_turnaround;
static s32 s_work_height, s_work_px, s_work_pz;
static u8 s_work_intro, s_work_motion, s_work_receipt;
extern u8 s_work_bank;
extern u8 *seed_delivery_anim;
extern void *seed_delivery_mesh;
extern unsigned seed_delivery_frame;
void seed_delivery_load(u32,void (*)(void *,const char *));
void seed_delivery_free(u32,void (*)(void *));
void seed_delivery_draw(void (*)(void *,int,int,int,int),int,int,int);
static u16 s_work_yaw;
static u32 s_work_anim[8];
static u8 *s_work_idle, *s_work_walk, *s_work_talk_anim;

int public_work_searching(void) {
    PublicProjects *p;
    return PF_FN(0x020B55BC, int (*)(void))() == 0 &&
           (p = project_save_record()) && p->kind;
}

int hook_public_save_request(void) {
    return !ambassador_travel_active() && !public_work_searching() && PF_FN(0x0203D9C4, int (*)(void))();
}

int hook_public_building_exit(void *exit, int id) {
    return !public_work_searching() && PF_FN(0x020B5090, int (*)(void *,int))(exit,id);
}

int hook_public_exit_commit(void *exit, int scene, const s32 *pos,
                            u32 param, s16 yaw, int change, int next) {
    if (ambassador_travel_exit(scene)) return 0;
    return !public_work_searching() && PF_EXIT_TO(exit,scene,pos,param,yaw,change,next);
}

static void public_work_pin_player(u32 actor) {
    s32 *pos = (s32 *)(actor+0x5C);
    pos[0]=s_work_plaza[0];
    pos[1]=s_work_plaza[1];
    pos[2]=s_work_plaza[2];
}

int home_wardrobe_mode(int);
int hook_public_preview_actor(u32 actor) {
    unsigned profile = *(const u16 *)(actor+0xC);
    if(home_wardrobe_mode(-1)==2 && profile>=0x2F && profile<=0x50) return 0;
    if (actor == FN_GET_PLAYER_ACTOR(4)) {
        seed_visitor_tick(actor);
    }
    if (s_work_arrival && actor == FN_GET_PLAYER_ACTOR(4)) {
        public_work_pin_player(actor);
        *(u16 *)(actor+0x8e)=s_work_px < s_work_plaza[0] && s_work_ready ? 0xc000 : 0x4000;
    }
    if (s_pf_view && (actor == FN_GET_PLAYER_ACTOR(4) || (unsigned)(profile-0x80) <= 7))
        return 0;
    return ((int (*)(u32))0x01FFD3E8)(actor);
}

static void public_work_free_animation(void) {
    if (s_work_idle)
        FN_HEAP_FREE(s_camp_mesh_heap, s_work_idle);
    if (s_work_walk)
        FN_HEAP_FREE(s_camp_mesh_heap, s_work_walk);
    if (s_work_talk_anim)
        FN_HEAP_FREE(s_camp_mesh_heap, s_work_talk_anim);
    if (s_work_anim[6])
        FN_HEAP_FREE(s_camp_mesh_heap, (void *)s_work_anim[6]);
    PF_FN(0x02055E84, void (*)(void *))(s_work_anim);
    s_work_idle = s_work_walk = s_work_talk_anim = 0;
    s_work_yaw = s_work_motion = 0;
}

static void public_work_clerk_joint(void *state) {
    /* Stock special characters restore their own skeleton's joint
     * positions after a generic animation supplies the rotations. */
    PF_FN(0x02054824, void (*)(void *, int))(state,0x800);
}

static void public_work_load_animation(void) {
    void *model = (void *)s_work_clerk.model[3];
    if (!s_work_clerk.file || !model ||
        !PF_FN(0x02055D8C, int (*)(void *, void *, u32))(s_work_anim, model, s_camp_mesh_heap))
        return;
    PF_FN(0x0205569C, void (*)(void *, void (*)(void *), int, int, void *, void *))
        (s_work_clerk.model,public_work_clerk_joint,6,2,0,0);
    s_work_idle = FN_FS_LOAD_DECOMPRESS("/anm/0/0.nsbca", s_camp_mesh_heap, 4, 0);
    s_work_walk = FN_FS_LOAD_DECOMPRESS("/anm/0/1.nsbca", s_camp_mesh_heap, 4, 0);
    s_work_talk_anim = FN_FS_LOAD_DECOMPRESS("/anm/0/workstalk.nsbca", s_camp_mesh_heap, 4, 0);
}
static unsigned s_camp_page, s_camp_slot, s_camp_id;

int public_camp_needs_vram(void) {
    PublicProjects *p = project_save_record();
    ProjectFunding *fund = project_funding_record();
    if (!p)
        return 0;
    /* Keep one texture allowance for the daily glow even after furniture claims its arenas. */
    return 2 + (seed_visitor_available() ? 1 : 0) + (p->kind || (fund && fund->active) ? 2 : 0) + (p->camp.phase >= CAMP_OPEN ? 1 : 0);
}

enum {
    PF_CAMP_EMPTY = 0xA8, PF_CAMP_HELLO, PF_CAMP_CHAT, PF_CAMP_INVITE,
    PF_CAMP_FULL, PF_CAMP_LIST, PF_CAMP_CONFIRM, PF_CAMP_MOVING,
    PF_CAMP_CHANGED, PF_CAMP_INVITED, PF_CAMP_LAST_PAGE,
    PF_WORK_LOCATE, PF_WORK_DEBT, PF_WORK_STAKED, PF_WORK_DONATED,
    PF_WORK_CANCELLED, PF_WORK_OBSTRUCTED, PF_WORK_PAID, PF_WORK_ESCORT,
    PF_WORK_CANCEL_FUND, PF_WORK_REFUNDED, PF_WORK_WALLET_FULL, PF_WORK_BACK_AT_COUNTER
};

static void public_camp_free_mesh(CampMesh *mesh) {
    if (mesh->file) {
        if (((const u8 *)mesh->request)[0xD] == 1)
            FN_VRAM_REQ_CANCEL(mesh->request);
        FN_HEAP_FREE(s_camp_mesh_heap, mesh->file);
        mesh->file = 0;
    }
}

static CampMesh s_glow_mesh;
static u8 s_glow_attempted;
static void public_camp_visual_reset(void) {
    seed_visitor_reset();
    public_camp_free_mesh(&s_glow_mesh);
    s_glow_attempted=0;
    public_camp_free_mesh(&s_camp_tent);
    public_camp_free_mesh(&s_camp_person);
    public_work_free_animation();
    public_camp_free_mesh(&s_work_clerk);
    public_camp_free_mesh(&s_work_fence);
    public_camp_free_mesh(&s_work_gyroid);
    s_work_assets = 0;
    s_work_ready = s_work_count = 0;
    s_camp_tent_attempted = 0;
    s_camp_person_id = CAMP_NO_VISITOR;
}

void public_camp_return_to_town(void) {
    s_camp_inside = 0;
    public_visual_reset();
    public_camp_visual_reset();
}

void hook_public_camp_room_init(void *exit, int scene, const void *pos, u32 param,
                                int yaw, int change, int next, int door_yaw, int door_kind) {
    PF_FN(0x020B5460, void (*)(void *, int, const void *, u32, int, int, int, int, int))
        (exit, scene, pos, param, yaw, change, next, door_yaw, door_kind);
    if (s_camp_inside) {
        /* Keep the second scene actor and skip Katrina in the shared room. */
        *(u8 *)0x0225C1E1 = 1;
        *(u32 *)0x0225C1E4 = 0x0225C214;
    }
}

/* The town renderer cannot upload textures synchronously. Queue the upload
 * for VBlank and keep the file alive with the model until the scene changes. */
static void public_camp_load_mesh(CampMesh *mesh, const char *path) {
    void *file = FN_FS_LOAD_DECOMPRESS(path, s_camp_mesh_heap, 4, 0);
    if (file) {
        void *tex = FN_NNS_G3D_GET_TEX(file);
        u8 *models = FN_NNS_G3D_GET_MDL_SET(file);
        if (tex && models) {
            u32 keys[5], tex_size = FN_NNS_G3D_TEX_REQ_SIZE(tex);
            u32 compressed = FN_NNS_G3D_TEX4X4_REQ_SIZE(tex);
            u32 pal_size = FN_NNS_G3D_PLTT_REQ_SIZE(tex);
            unsigned i;
            for (i = 0; i < 4; i++)
                if (VRAM_TEX_HI_ADDR[i] - VRAM_TEX_LO_ADDR[i] >= tex_size + VRAM_TEX_RESERVE)
                    break;
            if (i < 4 && !compressed &&
                    *VRAM_PAL_END_ADDR - *VRAM_PAL_CUR_ADDR >= pal_size + VRAM_PLTT_RESERVE) {
                FN_VRAM_SLOT_INIT(keys);
                FN_VRAM_SLOT_ALLOC(keys, tex_size, compressed, pal_size);
                if (keys[1] && keys[3]) {
                    void *mdl = models + *(u32 *)(models + *(u16 *)(models + 0x0E) + 0x0C);
                    FN_VRAMKEYS_APPLY(keys, tex);
                    PF_MODEL_INIT(mesh->model);
                    PF_MODEL_BIND(mesh->model, mdl, tex);
                    mesh->model[0x60/4] = 0;
                    FN_VRAM_REQ_CTOR(mesh->request);
                    if (FN_VRAM_REQ_SUBMIT_TEXLOAD(mesh->request, tex, 1)) {
                        mesh->file = file;
                        return;
                    }
                }
            }
        }
        FN_HEAP_FREE(s_camp_mesh_heap, file);
    }
}

static char *public_camp_decimal(char *p, unsigned n) {
    if (n >= 100) {
        *p++ = '1';
        n -= 100;
        *p++ = '0' + (n * 205 >> 11);
    } else if (n >= 10) {
        *p++ = '0' + (n * 205 >> 11);
    }
    *p++ = '0' + n - (n * 205 >> 11) * 10;
    return p;
}

static void public_camp_load_person(unsigned id) {
    char path[32] = "/npc/model/";
    char *p = public_camp_decimal(path+11, id & ~7u);
    const char *ext = ".nsbmd";
    *p++ = '/';
    p = public_camp_decimal(p, id);
    while ((*p++ = *ext++) != 0) {}
    public_camp_free_mesh(&s_camp_person);
    public_camp_load_mesh(&s_camp_person, path);
    s_camp_person_id = id;
}

static void public_draw_mesh_world(CampMesh *mesh, s32 x, s32 z, s32 height, s32 factor) {
    s32 point[3], bent[3], scale[3], *matrix = (s32 *)(mesh->model+0x64/4);
    int tilt;
    if (!mesh->file || ((const u8 *)mesh->request)[0xD] == 1)
        return;
    point[0] = x;
    point[1] = height;
    point[2] = z;
    tilt = PF_WORLD_BEND(bent, point);
    PF_TRANSLATE(matrix, bent[0], bent[1], bent[2]);
    PF_ROTATE_X(matrix, tilt);
    if (mesh == &s_work_clerk && s_work_yaw)
        FN_MTX_ROTATE_Y_MODEL(matrix, s_work_yaw);
    if (mesh == &s_seed_mesh) FN_MTX_ROTATE_Y_MODEL(matrix,s_seed_yaw);
    scale[0] = scale[1] = scale[2] = factor;
    if(mesh==&s_glow_mesh || mesh==&s_crop_mesh) PF_FN(0x0205574C,void (*)(void *,void *))(mesh->model,scale);
    else PF_MODEL_DRAW(mesh->model, scale);
}

static void public_draw_mesh(CampMesh *mesh, int x, int z, s32 height, s32 factor) {
    public_draw_mesh_world(mesh, (x << 13) + 0x1000, (z << 13) + 0x1000, height, factor);
}

static void public_camp_draw_mesh(CampMesh *mesh, int x, int z, s32 factor) {
    public_draw_mesh(mesh, x, z, 0, factor);
}

/* Supplied golden mark/open-hole atlas. No world actor is needed.
 * Reuse the native field world matrix, with an XZ decal slightly above the ground. */
static void public_glowing_draw(int ax,int az) {
 static unsigned frame,check;
 static u32 dl[32];
 int x,z;unsigned n=0,i,pulse,uv;
 static const s16 px[4]={-4096,4096,4096,-4096},pz[4]={-4096,-4096,4096,4096};
 u8 *model,*dict,*shape;u32 saved[2];
 if(PF_FN(0x020B55BC,int (*)(void))()!=0 || !FN_GET_PLAYER_ACTOR(4)) return;
 if(!(check++ & 63)) {glowing_daily();crops_tick();}
 if(!glowing_visible(&x,&z) || ax!=x>>4 || az!=z>>4 || s_pf_view) return;
 if(!s_glow_mesh.file) {
  if(s_glow_attempted) return;
  s_camp_mesh_heap=*ROOT_HEAP_PTR_ADDR;
  if(!s_camp_mesh_heap || FN_HEAP_ALLOCATABLE(s_camp_mesh_heap,4)<0x3c00) return;
  /* A failed asset/VRAM load must not retry card IO on every frame. */
  s_glow_attempted=1;
  public_camp_load_mesh(&s_glow_mesh,"/fg/glowing.nsbmd");
  if(!s_glow_mesh.file) return;
 }
 model=(u8 *)s_glow_mesh.model[0x5c/4];
 dict=model+*(u32 *)(model+12);
 if(dict[1]!=1) return;
 shape=dict+*(u32 *)(dict+*(u16 *)(dict+6)+4);
 pulse=(frame++ & 63);if(pulse>31) pulse=63-pulse;
 uv=glowing_record()->phase==2 ? 32 : 0;
 dl[n++]=0x29;dl[n++]=0x3b0000c0u | ((28+(pulse>>3))<<16);
 dl[n++]=0x20;dl[n++]=0x7fff;
 dl[n++]=0x40;dl[n++]=1; /* textured quad on the ground */
 for(i=0;i<4;i++) {
  dl[n++]=0x2322;
  dl[n++]=((uv+((i==1 || i==2)?32:0))*16)|((i>=2 ? 32*16 : 0)<<16);
  dl[n++]=(px[i]&65535u)|(512u<<16);dl[n++]=pz[i]&65535u;
 }
 dl[n++]=0x41;
 saved[0]=*(u32 *)(shape+8);saved[1]=*(u32 *)(shape+12);
 *(u32 *)(shape+8)=(u8 *)dl-shape;*(u32 *)(shape+12)=n*4;
 ((void (*)(void *,u32))0x02117994)(dl,n*4);
 public_draw_mesh(&s_glow_mesh,x,z,0,0x1000);
 *(u32 *)(shape+8)=saved[0];*(u32 *)(shape+12)=saved[1];
}


/* Every plant shares this atlas/model. One transparent quad per tile, with
 * no per-plant allocations and no pixel-by-pixel polygon expansion. */
void crops_free_models(void) {
 seed_visitor_reset();
 public_camp_free_mesh(&s_crop_mesh);s_crop_attempted=0;
}
int crops_mesh_ready(void) {
 if(!WW_CROPS_ENABLED) return 0;
 {
 if(!s_crop_mesh.file && !s_crop_attempted) {
  s_camp_mesh_heap=*ROOT_HEAP_PTR_ADDR;
  if(!s_camp_mesh_heap || FN_HEAP_ALLOCATABLE(s_camp_mesh_heap,4)<0x4800) return 0;
  s_crop_attempted=1;public_camp_load_mesh(&s_crop_mesh,"/fg/crops.nsbmd");
 }
 return s_crop_mesh.file && ((const u8 *)s_crop_mesh.request)[0xD]!=1;
}
}
static void crop_draw_world(unsigned item,s32 x,s32 z,s32 height,s32 scale) {
 static u32 dl[36];unsigned stage=crop_stage(item),icon=crop_icon(item),n=0,i;
 u8 *model,*dict,*shape;u32 saved[2];int sx,sy,uw,vh;
 static const s16 vx[4]={-4096,4096,4096,-4096},vy[4]={8192,8192,0,0};
 if(!stage && !icon) return;
 if(!crops_mesh_ready()) return;
 if(stage && scale==0x1000) scale=crops_appear_scale(x>>13,z>>13);
 sx=stage ? (stage-1)*32 : 224+((icon-1)&1)*16;
 sy=stage ? 0 : ((icon-1)>>1)*16;
 if(icon>=4){sx=(icon-4)*16;sy=32;}
 uw=stage ? 32 : 16;vh=stage ? 24 : 16;
 model=(u8 *)s_crop_mesh.model[0x5C/4];dict=model+*(u32 *)(model+12);
 if(dict[1]!=1) return;
 shape=dict+*(u32 *)(dict+*(u16 *)(dict+6)+4);
 dl[n++]=0x29;dl[n++]=0x1F00C0; /* opaque polygon; palette zero stays transparent */
 dl[n++]=0x20;dl[n++]=0x7FFF;
 dl[n++]=0x40;dl[n++]=1;
 for(i=0;i<4;i++) {
  unsigned u=(sx+((i==1 || i==2)?uw:0))*16;
  unsigned v=(sy+(i>=2?vh:0))*16;
  dl[n++]=0x2322;dl[n++]=u|(v<<16);
  dl[n++]=(vx[i]&65535u)|(((stage ? vy[i]*3/4 : vy[i])&65535u)<<16);dl[n++]=0;
 }
 dl[n++]=0x41;
 saved[0]=*(u32 *)(shape+8);saved[1]=*(u32 *)(shape+12);
 *(u32 *)(shape+8)=(u8 *)dl-shape;*(u32 *)(shape+12)=n*4;
 ((void (*)(void *,u32))0x02117994)(dl,n*4);
 public_draw_mesh_world(&s_crop_mesh,x,z,height,scale);
 *(u32 *)(shape+8)=saved[0];*(u32 *)(shape+12)=saved[1];
}
void crops_draw_item(unsigned item,const s32 *pos,const s32 *scale) {
 crop_draw_world(item,pos[0],pos[2],pos[1],scale ? scale[0] : 0x1000);
}
void crops_draw_acre(int ax,int az) {
 if(!WW_CROPS_ENABLED) return;
 {
 unsigned i;u16 *items;
 /* Read the live acre, not the layout snapshot exported by inventory/save.
  * A granted planting is visible here while the player is still sowing. */
 items=PF_FN(0x0204ED00,u16 *(*)(void *,int,int,int,int,int))(*(void **)0x021C7BA4,ax,az,0,0,0);
 if(!items || PF_FN(0x020B55BC,int (*)(void))()!=0) return;
 for(i=0;i<256;i++) if(crop_is(items[i]) || crop_icon(items[i]))
  crop_draw_world(items[i],((ax*16+(i&15))<<13)+0x1000,((az*16+(i>>4))<<13)+0x1000,0,0x1000);
}
}

static void public_funding_anchor(const ProjectFunding *fund, int *x, int *z) {
    *x = fund->site.x;
    *z = fund->site.z;
    if (fund->site.target == PROJECT_TARGET_BRIDGE) {
        unsigned a = fund->site.bridge.acre;
        unsigned row = (a * 43) >> 8;
        *x = (a - 6 * row) * 16 + (fund->site.bridge.tile & 15);
        *z = row * 16 + (fund->site.bridge.tile >> 4);
    }
}

static int public_fence_tile(const ProjectFunding *fund, int x, int z) {
    int cx, cz, dx, dz;
    if (!fund || !fund->active)
        return 0;
    public_funding_anchor(fund, &cx, &cz);
    dx = x-cx;
    dz = z-cz;
    return ((dx == -2 || dx == 2) && dz >= -2 && dz <= 1) ||
           (dz == -2 && dx >= -1 && dx <= 1) ||
           (dz == 1 && (dx == -1 || dx == 1));
}

static u16 *public_field_item(int,int);

static u16 public_work_heading(int dx,int dz) {
    return dx || dz ? ((u16 (*)(int,int))0x020E8818)(dx,dz) : s_work_yaw;
}

static int public_work_walkable(int x,int z) {
    const u16 *item = public_field_item(x>>13,z>>13);
    return item && (*item == ITEM_EMPTY || (unsigned)(*item-0xA7) <= 31) &&
           PF_CAN_PLACE(x>>13,z>>13);
}

s32 public_work_abs(s32 v);

static int public_work_fraction(int distance,int length) {
    int fraction=0,i;
    for(i=0;i<12;i++) {
        distance<<=1;fraction<<=1;
        if(distance>=length) {distance-=length;fraction|=1;}
    }
    return fraction;
}



/* Cheap length estimate, stable at the cardinal and diagonal headings. */
static int public_work_length(int dx, int dz) {
    int x = public_work_abs(dx), z = public_work_abs(dz);
    return x > z ? x + (z >> 1) : z + (x >> 1);
}

static void public_work_face_step(int dx, int dz) {
    int turn = (s16)(public_work_heading(dx,dz)-s_work_yaw);
    if (turn > 0x1800) turn=0x1800;
    if (turn < -0x1800) turn=-0x1800;
    s_work_yaw += turn;
}

static void public_work_follow(u32 actor) {
    const WorksPoint *player = (const WorksPoint *)(actor+0x5C);
    WorksPoint *tail, *next;
    s32 dx, dz, old_x=s_work_px, old_z=s_work_pz;
    int budget, separation, limit;
    s_work_moving = 0;
    if (!s_work_ready || public_work_length(player->x-s_work_px,player->z-s_work_pz) > 0x24000) {
        s_work_px = player->x + 0x2000;
        s_work_height = player->y;
        s_work_pz = player->z;
        if (!public_work_walkable(s_work_px,s_work_pz))
            s_work_px = player->x - 0x2000;
        if (!public_work_walkable(s_work_px,s_work_pz)) {
            s_work_px = player->x;
            s_work_pz = player->z + 0x2000;
        }
        s_work_yaw = public_work_heading(player->x-s_work_px,player->z-s_work_pz);
        s_work_head = 0;
        s_work_count = 1;
        s_work_stride = s_work_anim_hold = 0;
        s_work_trail[0] = *player;
        s_work_ready = 1;
        return;
    }
    if (s_pf_receiver || s_pf_fade) {
        s_work_stride = s_work_anim_hold = 0;
        return;
    }
    tail = &s_work_trail[(s_work_head+s_work_count-1)&(WORK_TRAIL-1)];
    if (s_work_count < WORK_TRAIL &&
            public_work_length(player->x-tail->x,player->z-tail->z) >= 0x500) {
        s_work_trail[(s_work_head+s_work_count)&(WORK_TRAIL-1)] = *player;
        s_work_count++;
    }
    {
        u16 held = PAD_HELD;
        int hx = !!(held&0x10) - !!(held&0x20);
        int hz = !!(held&0x80) - !!(held&0x40);
        int rx = s_work_px-player->x, rz = s_work_pz-player->z;
        if ((hx || hz) && rx*hx+rz*hz > 0 &&
                public_work_abs(rx) < 0x1800 && public_work_abs(rz) < 0x1800 &&
                public_work_walkable(s_work_px+hx*0x360,s_work_pz+hz*0x360)) {
            s_work_px += hx*0x360;
            s_work_pz += hz*0x360;
            s_work_head = 0;
            s_work_count = 1;
            s_work_trail[0] = *player;
            goto moved;
        }
    }
    /* Spend unused movement on the next breadcrumb in the same frame.
     * Leave about one tile of path behind the player, even after a turn. */
    separation = public_work_length(player->x-s_work_px,player->z-s_work_pz);
    limit = separation > 0x3800 ? 0x980 : 0x580;
    if (s_work_stride < limit) s_work_stride += 0x100;
    if (s_work_stride > limit) s_work_stride -= 0x100;
    budget = s_work_stride;
    while (budget > 0 && s_work_count > 6) {
        int length;
        next = &s_work_trail[s_work_head];
        dx = next->x-s_work_px;
        dz = next->z-s_work_pz;
        length = public_work_length(dx,dz);
        if (length <= budget) {
            s_work_px = next->x;
            s_work_pz = next->z;
            s_work_height = next->y;
            s_work_head = (s_work_head+1)&(WORK_TRAIL-1);
            s_work_count--;
            budget -= length;
        } else {
            int fraction=public_work_fraction(budget,length);
            s_work_px += (dx*fraction)>>12;
            s_work_pz += (dz*fraction)>>12;
            s_work_height += ((next->y-s_work_height)*fraction)>>12;
            budget = 0;
        }
    }
moved:
    dx = s_work_px-old_x;
    dz = s_work_pz-old_z;
    if (dx || dz) {
        s_work_moving = 1;
        s_work_anim_hold = 3;
        public_work_face_step(dx,dz);
    } else {
        if (s_work_anim_hold) s_work_anim_hold--;
        if (!s_work_anim_hold) s_work_stride=0;
    }
}

static void public_work_draw(int ax, int az) {
    PublicProjects *p = project_save_record();
    ProjectFunding *fund = project_funding_record();
    int x, z, cx, cz;
    u32 actor;
    if (!p || !fund || (!p->kind && !fund->active))
        return;
    s_camp_mesh_heap = *ROOT_HEAP_PTR_ADDR;
    if (p->kind && (actor = FN_GET_PLAYER_ACTOR(4)) != 0) {
        if (!s_work_ready)
            return;
        if (!(s_work_assets & 1) && s_camp_mesh_heap &&
                FN_HEAP_ALLOCATABLE(s_camp_mesh_heap, 4) >= 0x4800) {
            s_work_assets |= 1;
            public_camp_load_mesh(&s_work_clerk, fund->clerk ?
                                  "/npc_sp/model/worksnight.nsbmd" : "/npc_sp/model/worksday.nsbmd");
            public_work_load_animation();
        }
        if (ax == s_work_px >> 17 && az == s_work_pz >> 17) {
            int motion = s_work_anim_hold && !s_pf_receiver ? 2 : 1;
            const u8 *talk = s_pf_receiver ? *(const u8 **)(s_pf_receiver+PF_RECEIVER_TALK) : 0;
            const u8 *file;
            if (talk && *(const int *)(talk+4) == 3 && PF_FN(0x02067C84, int (*)(const void *))(talk) && s_work_talk_anim)
                motion = 3;
            file = motion == 3 ? s_work_talk_anim : motion == 2 ? s_work_walk : s_work_idle;
            if (file && s_work_anim[6]) {
                const u8 *joints = file + 0x44; /* first JNT0 record */
                void *render = s_work_clerk.model + 2;
                u32 *frame = (u32 *)s_work_anim[6];
                if (s_work_motion != motion) {
                    if (s_work_motion)
                        PF_FN(0x02055C88, void (*)(void *, void *))(s_work_anim, render);
                    PF_FN(0x02055D34, void (*)(void *, const void *, int, int, int))
                        (s_work_anim, joints, 1, 0x1000, 0);
                    PF_FN(0x02055C98, void (*)(void *, void *))(s_work_anim, render);
                    s_work_motion = motion;
                }
                *frame += 0x1000;
                if (*frame >= (u32)*(u16 *)(joints+4) << 12)
                    *frame = 0;
            }
            if (s_work_clerk.file && ((const u8 *)s_work_clerk.request)[0xD] != 1) {
                s32 ground[3];
                ground[0]=s_work_px; ground[1]=s_work_height; ground[2]=s_work_pz;
                /* Same shared ground shadow as other field characters. */
                PF_FN(0x020AC064, void (*)(const s32 *, int, int, int))
                    (ground,0x1000,0x4000,0x1000);
            }
            public_draw_mesh_world(&s_work_clerk, s_work_px, s_work_pz, s_work_height, 0x1000);
        }
    } else if (fund->active) {
        if (s_work_clerk.file) {
            public_work_free_animation();
            public_camp_free_mesh(&s_work_clerk);
            s_work_assets &= ~1;
            s_work_ready = s_work_count = 0;
        }
        if (!(s_work_assets & 2) && s_camp_mesh_heap &&
                FN_HEAP_ALLOCATABLE(s_camp_mesh_heap, 4) >= 0x4000) {
            s_work_assets |= 2;
            public_camp_load_mesh(&s_work_fence, "/npc_sp/model/worksfence.nsbmd");
            public_camp_load_mesh(&s_work_gyroid, "/npc_sp/model/worksgyroid.nsbmd");
        }
        public_funding_anchor(fund, &cx, &cz);
        for (z = cz-2; z <= cz+1; z++)
            for (x = cx-2; x <= cx+2; x++)
                if (ax == x >> 4 && az == z >> 4 && public_fence_tile(fund, x, z) && PF_CAN_PLACE(x,z))
                    public_draw_mesh(&s_work_fence, x, z, 0, 0xA00);
        if (ax == cx >> 4 && az == (cz+1) >> 4)
            public_draw_mesh(&s_work_gyroid, cx, cz+1, 0, 0xE00);
    }
}

static void public_camp_draw(int ax, int az) {
    PublicProjects *p = project_save_record();
    unsigned x, z;
    int preview;
    if (!p)
        return;
    preview = s_pf_view && s_pf_preview.target == PROJECT_TARGET_CAMP;
    if (preview && s_pf_preview.kind == PROJECT_DEMOLISH)
        return;
    if (preview) {
        x = s_pf_preview.x;
        z = s_pf_preview.z;
    } else {
        if (p->camp.phase != CAMP_OPEN && p->camp.phase != CAMP_CLOSING && p->kind != PROJECT_CAMP)
            return;
        x = p->camp.phase == CAMP_OPEN || p->camp.phase == CAMP_CLOSING ? p->camp.x : 0;
        z = p->camp.phase == CAMP_OPEN || p->camp.phase == CAMP_CLOSING ? p->camp.z : 0;
    }
    if (!s_camp_tent_attempted) {
        u8 now[8];
        s_camp_mesh_heap = *ROOT_HEAP_PTR_ADDR;
        if (!s_camp_mesh_heap || FN_HEAP_ALLOCATABLE(s_camp_mesh_heap, 4) < 0x1800)
            return;
        PF_CLOCK(now);
        public_camp_load_mesh(&s_camp_tent, now[4] <= 2 || now[4] == 12 ?
                              "/str/arc/18/campw.nsbmd" : "/str/arc/18/camps.nsbmd");
        s_camp_tent_attempted = 1;
        return;
    }
    if (!x || (int)(x >> 4) != ax || (int)(z >> 4) != az)
        return;
    public_camp_draw_mesh(&s_camp_tent, x, z, 0xC00);
}

static int public_camp_inside(void) {
    return s_camp_inside && *(volatile u8 *)0x020E4E04 == PF_TENT_ROOM;
}

void hook_public_camp_room_draw(void *model, void *scale) {
    PublicProjects *p;
    if(home_wardrobe_mode(-1)==2) return; /* Virtual dressing studio. */
    PF_FN(0x020549C8, void (*)(void *, void *))(model, scale);
    if (!public_camp_inside())
        return;
    p = project_save_record();
    if (p && p->camp.visitor < CAMP_VILLAGER_COUNT) {
        s_camp_mesh_heap = *ROOT_HEAP_PTR_ADDR;
        if (s_camp_person_id != p->camp.visitor && s_camp_mesh_heap &&
                FN_HEAP_ALLOCATABLE(s_camp_mesh_heap, 4) >= 0x3800)
            public_camp_load_person(p->camp.visitor);
        public_camp_draw_mesh(&s_camp_person, PF_GUEST_X, PF_GUEST_Z, 0x1000);
    }
}

static void public_visual_bind(const ProjectPreview *p) {
    void *bg = PF_BG();
    u8 *entry = bg && p->target == PROJECT_TARGET_BRIDGE
        ? PF_BG_LOAD(bg, p->bridge.replacement) : 0;
    if (entry && *(void **)(entry + 8)) {
        void *texture = *(void **)(entry + 0x20);
        PF_MODEL_INIT(s_pf_model);
        PF_MODEL_BIND(s_pf_model, *(void **)(entry + 8), texture ? texture : PF_BG_TEXTURE(bg));
        s_pf_model_active = 1;
    }
}

static void public_visual_unbind(void) {
    if (s_pf_model_active) {
        s_pf_model_active = 0;
        PF_MODEL_DROP(s_pf_model);
    }
}

static void public_visual_brightness(unsigned darkness) {
    u16 setting = darkness ? 0x8000 | darkness : 0;
    *(volatile u16 *)0x0400006C = setting;
    *(volatile u16 *)0x0400106C = setting;
}

static void public_visual_reset(void) {
    if (s_pf_fade)
        public_visual_brightness(0);
    s_pf_view = s_pf_fade = s_pf_fade_enter = 0;
    public_visual_unbind();
}

static void public_visual_stop(void) {
    if ((s_pf_view || s_pf_fade_enter) && (!s_pf_fade || s_pf_fade_enter)) {
        s_pf_fade_enter = 0;
        s_pf_fade = 1;
    }
}

static void public_visual_camera(void) {
    s32 point[3];
    int mx, mz;
    point[0] = (s_pf_preview.x << 13) + 0x1000;
    point[1] = 0;
    point[2] = (s_pf_preview.z << 13) + 0x1000;
    if (s_pf_preview.target == PROJECT_TARGET_BRIDGE &&
        (urban_bridge_center(s_pf_preview.bridge.replacement, &mx, &mz) ||
         urban_bridge_center(s_pf_preview.bridge.original, &mx, &mz))) {
        unsigned acre = s_pf_preview.bridge.acre;
        unsigned row = (acre * 43) >> 8;
        point[0] = (((acre - 6*row) << 5) + mx) << 12;
        point[2] = ((row << 5) + mz) << 12;
    }
    {
        u8 *camera = *(u8 **)0x021C6450;
        if (camera) {
            *(WorksPoint *)(camera+0x1CC) = *(const WorksPoint *)point;
            camera[0x1CA] = 0;
            PF_FN(0x0203B870, int (*)(void *,int))(camera,2);
        }
    }
}

int hook_public_preview_focus(const WorksPoint *player, const WorksPoint *focus,
                              WorksPoint *target, int *depth) {
    if (s_pf_view) {
        *target = *focus;
        *depth = 0x1800; /* Lift the structure clear of the dialogue box. */
        return 0x6500;
    }
    return PF_FN(0x0203A87C, int (*)(const WorksPoint *,const WorksPoint *,WorksPoint *,int *))
                 (player,focus,target,depth);
}

static void public_visual_tick(int ax, int az) {
    if (!s_pf_fade || ax != s_pf_preview.x >> 4 || az != s_pf_preview.z >> 4)
        return;
    if (s_pf_fade == 9) {
        s_pf_view = s_pf_fade_enter;
        if (s_pf_view) {
            public_visual_bind(&s_pf_preview);
            public_visual_camera();
        } else {
            public_visual_unbind();
            PF_FN(0x0203A908, int (*)(void))();
            s_work_camera = 0;
        }
    }
    public_visual_brightness(s_pf_fade <= 9 ? (s_pf_fade-1)*2 : (17-s_pf_fade)*2);
    if (++s_pf_fade == 18) {
        s_pf_fade = 0;
        s_pf_fade_enter = 0;
        if (!s_pf_view && !s_pf_receiver)
            public_work_unlock();
    }
}

/* Filter the renderer's lookup only: collision and save data keep the live
 * scenery until the order actually takes effect. */
const u16 *hook_public_preview_item(void *map, const s32 *point, int layer) {
    const u16 *item = PF_FN(0x0204ECC8, const u16 *(*)(void *,const s32 *,int))(map,point,layer);
    if(!layer && item && (crop_is(*item) || crop_icon(*item))) return 0;
    /* Keep the native hole in the grid for shovel/bury/save logic, but let
     * the custom open-hole decal supply its only visible surface. */
    if(!layer && item && (*item==0xfc || *item==0xfd)) {
        int x,z;
        if(glowing_visible(&x,&z) && glowing_record()->phase==2 &&
           x==(point[0]>>13) && z==(point[2]>>13)) return 0;
    }
    if(!layer && item && barrier_is(*item)) barrier_position(point[0]>>13,point[2]>>13);
    if (s_pf_view && !layer && item && urban_removable(*item)) {
        int x = point[0] >> 13, z = point[2] >> 13;
        if ((s_pf_preview.target == PROJECT_TARGET_CAMP &&
                s_pf_preview.kind == PROJECT_CAMP &&
                (unsigned)(x+1-s_pf_preview.x) <= 2 && (unsigned)(z+1-s_pf_preview.z) <= 2) ||
            (s_pf_preview.target == PROJECT_TARGET_BRIDGE &&
                urban_bridge_footprint(&s_pf_preview.bridge,x,z)))
            return 0;
    }
    return item;
}

typedef struct { s32 value[12]; } PublicTreeMatrix;
void hook_public_preview_tree(void *process, const u16 *code, int x, int z,
                              const s32 *pos, PublicTreeMatrix matrix) {
    xf_draw_tree_species = xf_species_at(*code, x, z);
    PF_FN(0x022218D8, void (*)(void *, const u16 *, int, int, const s32 *, PublicTreeMatrix))
        (process, code, x, z, pos, matrix);
    xf_draw_tree_species = -1;
}

/* Draw the proposed terrain on only the affected acre. The live item grid,
 * ground collision and persistent layout still belong to the original map. */
void hook_public_draw_acre(u8 *model, void *unused) {
    int ax = *(int *)(model + 0x9C), az = *(int *)(model + 0xA0);
    public_visual_tick(ax, az);
    if (s_pf_model_active && ax + 6 * az == s_pf_preview.bridge.acre) {
        const u32 *m = (const u32 *)(model + 0x64);
        int i;
        for (i = 0; i < 12; i++)
            s_pf_model[0x64/4+i] = m[i];
        PF_MODEL_DRAW(s_pf_model, unused);
    } else {
        PF_MODEL_DRAW(model, unused);
    }
    public_camp_draw(ax, az);
    public_glowing_draw(ax,az);
    if(!s_pf_view) {crops_draw_acre(ax,az);seed_visitor_draw(ax,az);}
    if (!s_pf_view)
        public_work_draw(ax, az);
}

static u16 *public_field_item(int x, int z) {
    unsigned inner, tile;
    if (x < 16 || x >= 80 || z < 16 || z >= 80)
        return 0;
    inner = ((z >> 4) - 1) * 4 + (x >> 4) - 1;
    tile = ((z & 15) << 4) | (x & 15);
    return &PROJECT_TOWN->items[inner][tile];
}

static int public_camp_clear(void *ctx, unsigned x, unsigned z) {
    int dx, dz;
    (void)ctx;
    for (dz=-1; dz<=1; dz++) for (dx=-1; dx<=1; dx++) {
        int ux=(int)x+dx, uz=(int)z+dz;
        u16 *item=public_field_item(ux, uz);
        if (!item || (*item != ITEM_EMPTY && !urban_removable(*item)) || !PF_CAN_PLACE(ux,uz))
            return 0;
    }
    return 1;
}

extern int hook_ov003_item_shape(u32, int *, int *, u32 *, int, int);

int hook_public_item_shape(u32 context, int *radius, int *height, u32 *kind, int x, int z) {
    PublicProjects *p = project_save_record();
    u16 *barrier=public_field_item(x,z);
    if(seed_visitor_tile(x,z)) {*radius=0xA00;*height=0x2000;*kind=6;return 1;}
    if(barrier && barrier_is(*barrier)) {*radius=0xE00;*height=0x1800;*kind=6;return 1;}
    if (p && p->kind && s_work_ready && !s_pf_receiver &&
            x == s_work_px >> 13 && z == s_work_pz >> 13) {
        *radius = 0xA00;
        *height = 0x2000;
        *kind = 6;
        return 1;
    }
    if (p && (p->camp.phase == CAMP_OPEN || p->camp.phase == CAMP_CLOSING) &&
            (unsigned)(x+1-p->camp.x) <= 2 &&
            (z == p->camp.z - 1 || (z == p->camp.z && x != p->camp.x))) {
        *radius = 0xF00;
        *height = 0x2000;
        *kind = 6;
        return 1;
    }
    if (public_fence_tile(project_funding_record(), x, z) && PF_CAN_PLACE(x,z)) {
        *radius = 0xE00;
        *height = 0x1800;
        *kind = 6;
        return 1;
    }
    return hook_ov003_item_shape(context, radius, height, kind, x, z);
}

static void public_field_say(u8 *receiver, u8 line) {
    PF_SAY(*(void **)(receiver+PF_RECEIVER_TALK), &line, public_field_file);
}

static void public_field_finish(u8 *receiver) {
    u8 last = 0xFE;
    void *talk = *(void **)(receiver+PF_RECEIVER_TALK);
    PF_SAY(talk, &last, 0);
    PF_RELEASE(talk);
}

static void public_camp_name(u8 *receiver, unsigned species, int part) {
    u32 id[3];
    PF_NPC_ID((u8 *)id, species, 0, 0);
    PF_NPC_NAME(receiver, (const u8 *)id, part);
}

static int public_field_has_answers(unsigned line) {
    return (line==0xC0 || line==0xC1 || line==0xC8) || line < 0xA4 || (line >= PF_CAMP_INVITE && line <= PF_CAMP_CONFIRM) ||
           line == PF_CAMP_LAST_PAGE || line == PF_WORK_LOCATE || line == PF_WORK_DEBT ||
           line == PF_WORK_CANCEL_FUND;
}

void hook_public_camp_choices(void *windows, void *answers) {
    if (s_pf_receiver && (s_pf_receiver[0x1E] == PF_CAMP_LIST ||
                          s_pf_receiver[0x1E] == PF_CAMP_LAST_PAGE) &&
            answers == PF_ANSWERS(*(void **)(s_pf_receiver + PF_RECEIVER_TALK))) {
        CampMoveContext ctx;
        CampResidents r;
        unsigned i, count = s_camp_page == 2 ? 2 : 3;
        ctx.villagers = CAMP_TOWN_ROSTER;
        ctx.now = 0;
        camp_native_residents(&r, &ctx);
        /* Inline tags do not expand inside choices. Fill the native labels
         * before the game measures the window and draws it. */
        for (i = 0; i < count; i++) {
            unsigned id = r.resident_at(r.context, s_camp_page * 3 + i);
            u8 *entry = PF_FN(0x020AA97C, u8 *(*)(void *, int))(answers, i);
            if (id < CAMP_VILLAGER_COUNT)
                PF_FN(0x02081890, int (*)(void *, int))(entry + 8, id);
        }
    }
    PF_FN(0x020A91FC, void (*)(void *, void *))(windows, answers);
}

static void public_camp_answer(u8 *receiver, unsigned line, int choice) {
    PublicProjects *p = project_save_record();
    CampMoveContext ctx;
    CampResidents r;
    int slot, list = line == PF_CAMP_LIST || line == PF_CAMP_LAST_PAGE;
    int entries = line == PF_CAMP_LAST_PAGE ? 2 : 3;
    if (!p || choice < 0)
        goto done;
    ctx.villagers = CAMP_TOWN_ROSTER;
    ctx.now = 0;
    camp_native_residents(&r, &ctx);
    if ((line == PF_CAMP_INVITE || line == PF_CAMP_CONFIRM) && choice == 0) {
        int ok = camp_invite(&p->camp, &r, line == PF_CAMP_INVITE ? CAMP_KEEP_RESIDENTS : s_camp_slot,
                             line == PF_CAMP_INVITE ? CAMP_NO_VISITOR : s_camp_id);
        public_field_say(receiver, ok ? PF_CAMP_INVITED : PF_CAMP_CHANGED);
        return;
    }
    if (line == PF_CAMP_FULL && choice == 1) {
        s_camp_page = 0;
        public_field_say(receiver, PF_CAMP_LIST);
        return;
    }
    if (list && choice == entries) {
        s_camp_page = s_camp_page == 2 ? 0 : s_camp_page + 1;
        public_field_say(receiver, s_camp_page == 2 ? PF_CAMP_LAST_PAGE : PF_CAMP_LIST);
        return;
    }
    if ((line == PF_CAMP_FULL && choice == 0) || (list && choice < entries)) {
        unsigned selection = line == PF_CAMP_FULL ? CAMP_RANDOM_RESIDENT : s_camp_page * 3 + choice;
        slot = camp_pick_replacement(&p->camp, &r, selection, *(const u32 *)0x021DA9FC);
        if (slot < 0) {
            public_field_say(receiver, PF_CAMP_CHANGED);
            return;
        }
        s_camp_slot = slot;
        s_camp_id = r.resident_at(r.context, slot);
        public_field_say(receiver, PF_CAMP_CONFIRM);
        public_camp_name(receiver, s_camp_id, 0);
        return;
    }
done:
    public_field_finish(receiver);
}

static void public_work_unlock(void) {
    if (s_work_locked_actor) {
        PF_FN(0x0200ECF0, void (*)(u32,int))(s_work_locked_actor, 0xB);
        s_work_locked_actor = 0;
    }
}

static void public_work_lock(void) {
    u32 actor = FN_GET_PLAYER_ACTOR(4);
    if (actor && !PF_FN(0x0200ED18, int (*)(u32,int))(actor, 0xB)) {
        PF_FN(0x0200ED04, void (*)(u32,int))(actor, 0xB);
        s_work_locked_actor = actor;
    }
}

static void public_field_close(u8 *receiver) {
    if (receiver == s_pf_receiver) {
        u8 *talk = *(u8 **)(receiver+PF_RECEIVER_TALK);
        if (s_pf_work_voice && talk)
            PF_FN(0x02068578, void (*)(void *))(talk+PF_TALK_VOICE);
        s_pf_work_voice = 0;
        s_seed_talking = 0;
        public_visual_stop();
        *(const u32 **)receiver = s_pf_original;
        s_pf_receiver = 0;
        if (!s_pf_fade && !s_work_cancel_return) {
            s_work_arrival = 0;
            public_work_unlock();
        }
        if (s_work_camera && !s_pf_fade && !s_work_cancel_return) {
            PF_FN(0x0203A908, int (*)(void))();
            s_work_camera = 0;
        }
    }
}

static void public_field_end(u8 *receiver) {
    /* Keep the confirmation dialogue open for its choices. Replies close normally. */
    if (!public_field_has_answers(receiver[0x1e])) {
        public_field_finish(receiver);
    }
}

static int s_pf_candidate_x, s_pf_candidate_z;

static void public_field_answer(u8 *receiver) {
    unsigned line = receiver[0x1e];
    PublicProjects *p = project_save_record();
    ProjectFunding *fund = project_funding_record();
    void *talk = *(void **)(receiver+PF_RECEIVER_TALK);
    u8 now[8];
    int choice, result;
    u32 *wallet;
    if (s_seed_talking && line>=0xC0) {
        seed_visitor_answer(receiver,line,PF_PICK(PF_ANSWERS(talk)));PF_RELEASE(talk);return;
    }
    if (!public_field_has_answers(line) || !p || !fund)
        return;
    choice = PF_PICK(PF_ANSWERS(talk));
    if (line == PF_WORK_LOCATE) {
        if (choice == 0 && p->kind) {
            p->placed = 0;
            project_put(p,s_pf_candidate_x,s_pf_candidate_z);
            result = project_preview(p,PROJECT_TOWN,s_pf_candidate_x,s_pf_candidate_z,
                                     public_camp_clear,0,&s_pf_preview);
            if (result == URBAN_OK) {
                public_field_say(receiver,p->kind==PROJECT_BRIDGE ? 0xA0 :
                                 p->kind==PROJECT_CAMP ? 0xA1 :
                                 s_pf_preview.target==PROJECT_TARGET_CAMP ? 0xA3 : 0xA2);
                s_pf_fade_enter = s_pf_fade = 1;
            } else {
                p->placed = 0;
                public_field_say(receiver,result==URBAN_KEEP_TWO ? 0xA7 :
                                 result==URBAN_OBSTRUCTED ? PF_WORK_OBSTRUCTED : 0xA4);
            }
        } else if (choice == 1) {
            /* Keep her in the scene until the lower screen is fully dark. */
            s_work_cancel_return = 1;
            public_field_say(receiver,PF_WORK_CANCELLED);
        } else {
            public_field_finish(receiver);
        }
    } else if (line == PF_WORK_DEBT) {
        if (s_work_bank || s_work_receipt) {
            public_field_finish(receiver);
            return;
        }
        if (choice == 0 && fund->active == 1) {
            if (*(u32 *)(FN_PLAYER_RECORD_CURRENT()+PF_WALLET))
                s_work_bank = 1;
            else {
                public_field_say(receiver, 0xA6);
                return;
            }
        }
        if (choice == 1 && fund->active == 1) {
            public_field_say(receiver, PF_WORK_CANCEL_FUND);
            return;
        }
        public_field_finish(receiver);
    } else if (line == PF_WORK_CANCEL_FUND) {
        if (choice == 0 && fund->active == 1) {
            wallet = (u32 *)(FN_PLAYER_RECORD_CURRENT()+PF_WALLET);
            if (*wallet <= 99999u-fund->paid) {
                *wallet += fund->paid;
                fund->paid = fund->active = 0;
                public_field_say(receiver,PF_WORK_REFUNDED);
            } else {
                public_field_say(receiver,PF_WORK_REFUNDED+1);
            }
            return;
        }
        public_field_finish(receiver);
    } else if (line >= PF_CAMP_INVITE) {
        public_camp_answer(receiver,line,choice);
    } else {
        public_visual_stop();
        if (choice != 0) {
            p->placed = 0;
            public_field_finish(receiver);
        } else {
            wallet = (u32 *)(FN_PLAYER_RECORD_CURRENT()+PF_WALLET);
            PF_CLOCK(now);
            if (p->kind == PROJECT_DEMOLISH) {
                result = project_confirm(p,PROJECT_TOWN,&s_pf_preview,public_camp_clear,0,
                                         project_day(now),wallet);
                public_field_say(receiver,result==URBAN_OK ? 0xA5 : 0xA4);
            } else if (p->kind == PROJECT_CAMP || p->kind == PROJECT_BRIDGE) {
                PublicProjects trial = *p;
                u32 credit = PROJECT_GOAL;
                result = project_confirm(&trial,PROJECT_TOWN,&s_pf_preview,public_camp_clear,0,
                                         project_day(now),&credit);
                if (result == URBAN_OK) {
                    fund->site = s_pf_preview;
                    fund->active = 1;
                    fund->paid = 0;
                    p->kind = PROJECT_NONE;
                    p->placed = 0;
                }
                public_field_say(receiver,result==URBAN_OK ? PF_WORK_STAKED : 0xA4);
            }
        }
    }
    PF_RELEASE(talk);
}

static u16 public_work_clerk_person(void) {
    const ProjectFunding *fund = project_funding_record();
    return fund && fund->clerk ? 0xD007 : 0xD006;
}

static int public_work_voice_mode(void *receiver) {
    u16 person = public_work_clerk_person();
    return PF_FN(0x020817DC, int (*)(const u16 *))(&person);
}

static int public_field_show(unsigned line) {
    u8 *activity = (u8 *)s_pf_owner;
    u8 *talk = PF_TALK(0), *receiver;
    int i;
    if (!talk || *(int *)(talk+4) || s_pf_receiver)
        return 0;
    receiver = activity+PF_RECEIVER_OFF;
    if (!*(u32 *)receiver)
        PF_RECEIVER_INIT(receiver);
    s_pf_original = *(const u32 **)receiver;
    for(i=0;i<30;i++)
        public_field_vtable[i]=s_pf_original[i];
    public_field_vtable[5]=(u32)public_field_end;
    public_field_vtable[6]=(u32)public_field_answer;
    public_field_vtable[28]=(u32)public_field_close;
    if (line == PF_WORK_ESCORT || line == PF_WORK_LOCATE)
        public_field_vtable[27]=(u32)public_work_voice_mode;
    if (line>=0xC0) public_field_vtable[27]=(u32)seed_visitor_voice;
    *(u32 **)receiver = public_field_vtable;
    if (!PF_SHOW(activity,public_field_file,line)) {
        *(const u32 **)receiver = s_pf_original;
        return 0;
    }
    if(line==0xC4) seed_delivery_frame=1;
    s_seed_talking = line>=0xC0;
    s_pf_work_voice = line == PF_WORK_ESCORT || line == PF_WORK_LOCATE || s_seed_talking;
    if (s_pf_work_voice) {
        u16 person = public_work_clerk_person();
        if(s_seed_talking) {
            u8 name=0;
            PF_FN(0x020B3AD8,void (*)(void *,const u8 *,const char *))(receiver+0x20,&name,"st_seed_visitor");
            *(int *)(receiver+0x2C)=1;receiver[0x40]=0;
        }
        /* Use the localized NPC name and the normal special-NPC bubble.
         * PF_SHOW resets the receiver, so set these before releasing it. */
        if (!s_seed_talking && PF_FN(0x0208182C, int (*)(void *, const u16 *))(receiver+0x20,&person)) {
            *(int *)(receiver+0x2C) = 1;
            receiver[0x40] = 0;
        }
        /* Use the counter dialogue's voice kind so Animalese passes
         * through the stock style check instead of becoming text beeps. */
        *(int *)(talk+PF_TALK_VOICE+0x14) = 7;
        *(int *)(talk+PF_TALK_VOICE+0x18) = 0;
    }
    PF_RELEASE(talk);
    s_pf_receiver = receiver;
    public_work_lock();
    return 1;
}

void hook_public_hall_departure(void) {
    /* The normal move path also starts a taxi sequence that ends the
     * session. The works escort only needs the native door transition. */
    if (!s_work_intro)
        PF_FN(0x020B139C, void (*)(void))();
}

int hook_public_escort_arrival(void *exit, int scene, const s32 *pos,
                               u32 param, s16 yaw, int change, int next) {
    if (s_work_intro && scene == 0) {
        s32 plaza[3];
        int i;
        for (i=0;i<3;i++) plaza[i]=s_work_hall_front[i]=pos[i];
        plaza[2]+=0x6000;
        if (PF_EXIT_TO(exit,scene,plaza,0,0,0,0)) {
            for (i=0;i<3;i++) s_work_plaza[i]=plaza[i];
            s_work_arrival=1;
            s_work_ready=0;
            s_work_intro=2;
            return 1;
        }
    }
    return PF_EXIT_TO(exit,scene,pos,param,yaw,change,next);
}

void public_field_queue_escort(void) {
    s_work_intro = 1;
}

static void public_work_lower_screen(unsigned darkness) {
    unsigned reg = (*(volatile u16 *)0x04000304 & 0x8000) ? 0x0400106C : 0x0400006C;
    *(volatile u16 *)reg = darkness ? 0x8000 | darkness : 0;
}

int public_field_hall_after_cancel(u32 actor) {
    if (!s_work_return_talk || PF_FN(0x020B55BC, int (*)(void))() != 9)
        return 0;
    if (s_work_fade_in) {
        public_work_lower_screen(--s_work_fade_in);
        return 1;
    }
    *(u16 *)(actor+0x8E)=0x8000;
    if (public_field_show(PF_WORK_BACK_AT_COUNTER)) {
        PF_FN(0x0203A65C, void (*)(void))();
        s_work_camera=1;
        s_work_return_talk=0;
    }
    return 1;
}

int public_field_escort_intro(u32 actor) {
    PublicProjects *p;
    if (actor != FN_GET_PLAYER_ACTOR(4))
        return 0;
    if (s_work_bank == 1 && !s_pf_receiver && PF_FN(0x0206EFCC, int (*)(int))(0x34)) {
        s_work_bank = 2;
        return 1;
    }
    if (s_work_receipt && PF_FN(0x0206EF94, int (*)(void))() &&
            public_field_show(s_work_receipt)) {
        ProjectFunding *fund = project_funding_record();
        if (fund && s_work_receipt == PF_WORK_DONATED)
            PF_NUMBER(s_pf_receiver, PROJECT_GOAL-fund->paid, 0, 10, 0, 0);
        s_work_receipt = 0;
        return 1;
    }
    if (s_work_cancel_return && !s_pf_receiver) {
        static const s32 hall_counter[3] = {0xFA66, 512, 0x17000};
        public_work_lock();
        if (s_work_cancel_return < 17) {
            public_work_lower_screen(s_work_cancel_return++);
            return 1;
        }
        if (PF_EXIT_TO((void *)0x021F2A20, 9, hall_counter, 0, -0x8000, 0, 0)) {
            p = project_save_record();
            if (p) p->kind = p->placed = 0;
            public_work_unlock();
            s_work_cancel_return = 0;
            /* No plaza-arrival or escort movement may survive cancellation. */
            s_work_intro=s_work_arrival=s_work_turnaround=0;
            s_work_ready=s_work_moving=s_work_anim_hold=0;
            s_work_camera = 0;
            s_work_return_talk = 1;
            s_work_fade_in = 16;
            /* Door arrival state 3C requires the building's anchor tile.
             * An empty plaza tile makes the native loader fall back to 6D
             * (faint/respawn), even with a valid landing position. */
            { int x,z,found=0;
              for(z=16;z<80 && !found;z++) for(x=16;x<80;x++)
                if(PROJECT_TOWN->items[((z>>4)-1)*4+(x>>4)-1][(z&15)*16+(x&15)]==0x5000) {
                    PF_MARK_EXIT(0,0,s_work_hall_front,0x0F000000,0,x,z);
                    found=1;break;
                }
              if(!found) PF_MARK_EXIT(0,0,s_work_hall_front,0x00800000,0,
                    s_work_hall_front[0]>>13,s_work_hall_front[2]>>13);
            }
            PF_FN(0x020B4E3C, void (*)(int, int))(0, 0);
            return 1;
        }
    }
    p = project_save_record();
    if (s_work_arrival && s_work_intro) {
        public_work_pin_player(actor);
        if (s_work_arrival == 1) {
            PF_FN(0x0200CF6C, int (*)(u32,int,int,int))(actor,3,1,-1);
            s_work_arrival=2;
        }
    }
    if (s_work_turnaround && p && p->kind) {
        const s32 *pos=(const s32 *)(actor+0x5C);
        u16 *player_yaw=(u16 *)(actor+0x8E);
        int dx=pos[0]-s_work_px, dz=pos[2]-s_work_pz;
        u16 target=public_work_heading(dx,dz);
        int turn=(s16)(public_work_heading(-dx,-dz)-*player_yaw);
        public_work_face_step(dx,dz);
        if (turn > 0x1000) turn=0x1000;
        if (turn < -0x1000) turn=-0x1000;
        *player_yaw+=turn;
        if (s_work_yaw != target || turn) {
            s_work_anim_hold=1;
            return 1;
        }
        if (public_field_show(PF_WORK_LOCATE)) {
            s_work_anim_hold=0;
            s_work_turnaround=0;
            PF_FN(0x0203A65C, void (*)(void))();
            s_work_camera=1;
        }
        return 1;
    }
    if (p && p->kind)
        public_work_follow(actor);
    if (!s_work_intro)
        return 0;
    if (!p || !p->kind) {
        s_work_intro = 0;
        return 0;
    }
    if (s_work_intro == 1) {
        s32 *pos = (s32 *)(actor+0x5C);
        int i;
        s_work_hall_front[0] = pos[0];
        s_work_hall_front[1] = pos[1];
        s_work_hall_front[2] = pos[2];
        /* The outdoor entry point sits against the door. Move out along
         * the plaza only while the ground and both destinations are clear. */
        for (i=3; i>=1; i--) {
            s32 z=pos[2]+i*0x2000;
            if (public_work_walkable(pos[0],z) &&
                    (public_work_walkable(pos[0]+0x2000,z) || public_work_walkable(pos[0]-0x2000,z))) {
                pos[2]=z;
                break;
            }
        }
        s_work_ready=0;
        public_work_follow(actor);
        s_work_intro=2;
    }
    if (!public_field_show(PF_WORK_ESCORT))
        return 0;
    *(u16 *)(actor+0x8E) = public_work_heading(s_work_px-*(s32 *)(actor+0x5C),
                                               s_work_pz-*(s32 *)(actor+0x64));
    PF_FN(0x0203A65C, void (*)(void))();
    s_work_camera=1;
    s_work_intro = 0;
    return 1;
}

int hook_public_bank_due(void *house) {
    ProjectFunding *fund;
    if (s_work_bank == 2 && (fund = project_funding_record()) && fund->active == 1)
        return PROJECT_GOAL - fund->paid;
    return PF_FN(0x02060584, int (*)(void *))(house);
}

void hook_public_bank_cancel(int outcome) {
    s_work_bank = 0;
    PF_FN(0x0206F020, void (*)(int))(outcome);
}

void hook_public_bank_pay(u8 *amount_screen) {
    if(s_work_bank==4) {
        u8 *rec=FN_PLAYER_RECORD_CURRENT();
        int result=seed_visitor_purchase((u16 *)(rec+PREC_POCKET_ITEMS),*(u32 *)(rec+PREC_POCKET_FLAGS),
            (u32 *)(rec+PF_WALLET),PF_FN(0x02296364,int (*)(void *))(amount_screen+0x25C));
        s_work_bank=0;s_work_receipt=result>0 ? 0xC4 : result<0 ? 0xC6 : 0xC5;
        return;
    }
    if (s_work_bank == 2) {
        PublicProjects *p = project_save_record();
        ProjectFunding *fund = project_funding_record();
        u32 *wallet = (u32 *)(FN_PLAYER_RECORD_CURRENT()+PF_WALLET);
        unsigned amount = PF_FN(0x02296364, int (*)(void *))(amount_screen+0x25C);
        u8 now[8];
        int result;
        s_work_bank = 0;
        if (!p || !fund)
            return;
        PF_CLOCK(now);
        result = project_contribute(p, fund, PROJECT_TOWN, public_camp_clear, 0,
                                    project_day(now), wallet, amount);
        s_work_receipt = result == URBAN_OK ? (fund->active == 2 ? PF_WORK_PAID : PF_WORK_DONATED) :
                         result == URBAN_INSUFFICIENT_BELLS ? 0xA6 : PF_WORK_OBSTRUCTED;
    } else {
        PF_FN(0x0229731C, void (*)(u8 *))(amount_screen);
    }
}

static int public_camp_talk(PublicProjects *p) {
    static const u8 lines[] = { PF_CAMP_HELLO, PF_CAMP_CHAT, PF_CAMP_INVITE,
                                PF_CAMP_FULL, PF_CAMP_MOVING };
    CampMoveContext ctx;
    CampResidents r;
    int stage;
    unsigned line, previous = p->camp.talks;
    ctx.villagers = CAMP_TOWN_ROSTER;
    ctx.now = 0;
    camp_native_residents(&r, &ctx);
    stage = camp_chat(&p->camp, &r);
    line = stage < 0 ? PF_CAMP_EMPTY : lines[stage];
    if (!public_field_show(line)) {
        p->camp.talks = previous;
        return 0;
    }
    if (line == PF_CAMP_HELLO)
        public_camp_name(s_pf_receiver, p->camp.visitor, 0);
    return 1;
}

static int public_camp_enter(PublicProjects *p, u32 actor) {
    static const s32 entrance[3] = {0x11000, 0, 0x19000};
    s32 back[3];
    if (s_pf_receiver || s_camp_inside ||
            !PF_EXIT_TO((void *)0x021F2A20, PF_TENT_ROOM, entrance, 0, -0x8000, 2, 2))
        return 0;
    back[0] = (p->camp.x << 13) + 0x1000;
    back[1] = *(s32 *)(actor+0x60);
    back[2] = ((p->camp.z + 2) << 13) + 0x1000;
    PF_MARK_EXIT(0, 0, back, 0x0F000000, 0, p->camp.x, p->camp.z + 2);
    public_camp_visual_reset();
    s_camp_inside = 1;
    PF_FN(0x020B4E3C, void (*)(int, int))(2, 2);
    return 1;
}

int public_camp_room_talk(u32 actor) {
    PublicProjects *p;
    s32 x, z;
    if (!public_camp_inside() || actor != FN_GET_PLAYER_ACTOR(4))
        return 0;
    x = *(s32 *)(actor+0x5C);
    z = *(s32 *)(actor+0x64);
    if ((unsigned)(x - (PF_GUEST_X << 13) + 0x2000) > 0x5000 ||
        (unsigned)(z - (PF_GUEST_Z << 13) + 0x1000) > 0x6000)
        return 0;
    p = project_save_record();
    return p && p->camp.visitor < CAMP_VILLAGER_COUNT && public_camp_talk(p);
}

int public_field_try(u32 actor) {
    int x, z, cx, cz;
    s32 dx, dz;
    PublicProjects *p;
    ProjectFunding *fund;
    if (actor != FN_GET_PLAYER_ACTOR(4))
        return 0;
    if(seed_visitor_try(actor)) return 1;
    PF_POS(&x,&z,(const void *)(actor+0x5C));
    p = project_save_record();
    fund = project_funding_record();
    if (!p || !fund)
        return 0;
    if (!p->kind && (p->camp.phase == CAMP_OPEN || p->camp.phase == CAMP_CLOSING)) {
        dx = *(const s32 *)(actor+0x5C) - (p->camp.x*0x2000+0x1000);
        dz = *(const s32 *)(actor+0x64) - (p->camp.z*0x2000+0x1000);
        if (dx >= -0x1a00 && dx <= 0x1a00 && dz >= 0x0a00 &&
                dz <= 0x5000 && public_camp_enter(p,actor))
            return 1;
    }
    if (fund->active) {
        public_funding_anchor(fund,&cx,&cz);
        if ((unsigned)(x+1-cx) <= 2 && (unsigned)(z-cz) <= 2) {
            if (!public_field_show(fund->active == 2 ? PF_WORK_PAID : PF_WORK_DEBT))
                return 0;
            if (fund->active == 1)
                PF_NUMBER(s_pf_receiver,PROJECT_GOAL-fund->paid,0,10,0,0);
            return 1;
        }
    }
    if (p->kind && (!s_work_ready ||
            ((unsigned)(x+2-(s_work_px >> 13)) <= 4 &&
             (unsigned)(z+2-(s_work_pz >> 13)) <= 4))) {
        s_pf_candidate_x = x;
        s_pf_candidate_z = z;
        if (!s_pf_receiver && s_work_ready) {
            public_work_lock();
            s_work_turnaround=1;
            return 1;
        }
    }
    return 0;
}

#include "heap/eu_seed_visitor.inc"
