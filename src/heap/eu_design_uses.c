/* Persistent, independent uses of the three additional design pages (ADMP).
 * Worn items keep native IDs and a per-resident selector. Objects that can
 * coexist in the world carry a dedicated ID: no live drawing is borrowed. */
#include "acww.h"
#include "heap/eu_barriers.h"

#define DU_FN(a,t) ((t)((a)|1))
#define DU_GROUND 0x0E00
#define DU_SURFACE 0x1600
#define DU_FURNITURE 0x4C00
#define DU_NUMBER 0x700

u32 hook_design_tex_upload(void *tex_res, void *keys);

typedef struct { s32 m[12]; } DuMatrix;
typedef struct { u32 model[0xB1], upload[0xE]; } DuTexture;
static DuTexture *s_du_textures[24];
/* Do not retry failed cartridge reads or allocations every rendered frame. */
static u32 s_du_missing;
static u32 s_du_heap;
static unsigned s_du_context;
static u8 s_du_usage[16];
static u32 s_du_usage_town;
static int s_du_usage_ready;

static unsigned du_usage(u8 *record, unsigned kind) {
    unsigned resident;
    DpArchive archive;
    u32 town = dp_hash(DP_TOWN+2,10,2166136261u);
    int i;
    if (!record || kind >= 4) return 0;
    if (*(void **)0x020CC0C8 && DP_LINKED(*(void **)0x020CC0C8)) return 0;
    resident = DP_RESIDENT(record);
    if (resident >= 4) return 0;
    if (!s_du_usage_ready || town != s_du_usage_town) {
        for (i=0;i<16;i++) s_du_usage[i]=0;
        if (dp_open_local(&archive) && archive.active >= 0)
            for (i=0;i<16;i++) s_du_usage[i]=archive.copy[archive.active].reserved[i];
        s_du_usage_town=town;
        s_du_usage_ready=1;
    }
    return s_du_usage[resident*4+kind];
}

int dp_use_select(u8 *record, unsigned kind, unsigned design) {
    DpArchive archive;
    unsigned resident;
    if (!record || kind >= 4 || design >= 32) return 0;
    resident=DP_RESIDENT(record);
    if (resident >= 4) return 0;
    if (!dp_open_local(&archive)) {
        /* Keep the stock designs available on native cards and in linked
         * sessions, where the additional archive is intentionally closed. */
        if (design >= 8) return 0;
        du_usage(record,kind);
        s_du_usage[resident*4+kind]=0;
        return 1;
    }
    if (dp_usage_set(&archive,resident,kind,design < 8 ? 0 : design) != DP_OK) return 0;
    du_usage(record,kind);
    s_du_usage[resident*4+kind]=design < 8 ? 0 : design;
    if (s_dp_menu) s_dp_menu->archive=archive;
    return 1;
}

int dp_brush_code(u8 *record) {
    unsigned design=du_usage(record,3);
    return design >= 8 && design < 32 ? DU_GROUND+design-8 : -1;
}

int hook_dp_cloth(void *model, const u16 *item, u8 *player) {
    unsigned kind, selector, code=*item;
    if ((unsigned)(code-DP_BACKDROP_FIRST) < 24)
        return dp_cloth_from_archive(model,code-DP_BACKDROP_FIRST);
    if (player) {
        kind = code == 0x12A8 ? 0 : code == 0x1429 ? 1 : code == 0x13A0 ? 2 : 4;
        selector=du_usage(player,kind);
        if (selector >= 8 && selector < 32)
            return dp_cloth_from_archive(model,selector-8);
    }
    return DU_FN(0x0203C828,int (*)(void *,const u16 *,void *))(model,item,player);
}

static void du_free_textures(void) {
    unsigned i;
    for (i=0;i<24;i++) if (s_du_textures[i]) {
        DU_FN(0x02057190,void (*)(void *))(s_du_textures[i]->upload);
        FN_HEAP_FREE(s_du_heap,s_du_textures[i]);
        s_du_textures[i]=0;
    }
    s_du_context=0;
    s_du_missing=0;
}

static void *du_texture(unsigned key) {
    DuTexture *entry;
    u32 image[DP_DESIGN_BYTES/4];
    void *tex;
    if (key >= 24) return 0;
    entry=s_du_textures[key];
    if (entry) return DU_FN(0x0203C78C,void *(*)(void *))(entry->model);
    if (s_du_missing & (1u<<key)) return 0;
    s_du_missing |= 1u<<key;
    if (!dp_read_extra(key,image)) return 0;
    s_du_heap=*ROOT_HEAP_PTR_ADDR;
    entry=FN_HEAP_ALLOC(s_du_heap,sizeof(*entry));
    if (!entry) return 0;
    DU_FN(0x020571A8,void (*)(void *))(entry->upload);
    if (!DU_FN(0x0203C7BC,int (*)(void *,void *))(entry->model,image)) {
        FN_HEAP_FREE(s_du_heap,entry);
        return 0;
    }
    tex=DU_FN(0x0203C78C,void *(*)(void *))(entry->model);
    /* Use the same transparency and VRAM upload as the native designs. */
    if (!hook_design_tex_upload(tex,0)) {
        FN_HEAP_FREE(s_du_heap,entry);
        return 0;
    }
    s_du_missing &= ~(1u<<key);
    s_du_textures[key]=entry;
    return tex;
}

void hook_dp_texture_build(void *manager) {
    unsigned i;
    du_free_textures();
    s_du_usage_ready=0;
    DU_FN(0x02071794,void (*)(void *))(manager);
    /* Extra designs load lazily from their actual uses. */
}

void hook_dp_texture_end(void *manager) {
    barrier_free();
    du_free_textures();
    DU_FN(0x02071A24,void (*)(void *))(manager);
}

void *hook_dp_texture(void *manager, int player, int index) {
    unsigned design=s_du_context ? s_du_context : (unsigned)index;
    void *tex;
    if (design >= 8 && design < 32 && (tex=du_texture(design-8)) != 0) return tex;
    return DU_FN(0x02071A1C,void *(*)(void *,int,int))(manager,player,index & 7);
}

/* Native worn IDs retain all existing equip, take-off, name and animation
 * handling. Save the extra selector only once the native free-space check
 * has succeeded, just before the actual worn item is changed. */
u16 hook_dp_swap_worn(u8 *menu, unsigned kind, u16 item) {
    return DU_FN(0x022960A0,u16 (*)(void *,int,u16))(menu,kind,item);
}

void hook_dp_wear(u8 *menu, unsigned kind) {
    static const u16 first[]={0x12A8,0x1429,0x13A0};
    int design=hook_dp_selected(menu,menu[0xAE]);
    if (kind < 3 && (unsigned)design < 32) {
        unsigned worn=DU_FN(0x02296154,u16 (*)(void *,int))(menu,kind);
        if (kind == 2 && worn == ITEM_BRUSH) worn=0x13A0;
        if ((unsigned)(worn-first[kind]) >= 8 && worn != ITEM_EMPTY &&
                DU_FN(0x02099348,int (*)(void))() == -1) {
            DU_FN(0x02296D20,void (*)(void *,unsigned))(menu,kind);
            return;
        }
        if (!dp_use_select(FN_PLAYER_RECORD_CURRENT(),kind,design)) {
            DP_ERROR(menu,0x21,1);
            return;
        }
    }
    DU_FN(0x02296D20,void (*)(void *,unsigned))(menu,kind);
}

const u16 *hook_dp_current_wall(void) {
    static const u16 proxy=0x1188;
    const u16 *item=DU_FN(0x0222E0E8,const u16 *(*)(void))();
    return (unsigned)(*item-DU_SURFACE) < 24 ? &proxy : item;
}

const u16 *hook_dp_current_floor(void) {
    static const u16 proxy=0x1188;
    const u16 *item=DU_FN(0x0222E140,const u16 *(*)(void))();
    return (unsigned)(*item-DU_SURFACE) < 24 ? &proxy : item;
}

void dp_refresh_extra(unsigned key, const void *image) {
    DuTexture *entry;
    const u8 *pixels, *colors;
    u8 *dest;
    void *tex;
    int i;
    if (key >= 24) return;
    s_du_missing &= ~(1u<<key);
    if (!(entry=s_du_textures[key])) return;
    pixels=DU_FN(0x0207218C,const u8 *(*)(const void *))(image);
    dest=DU_FN(0x0203C7A8,u8 *(*)(void *))(entry->model);
    for (i=0;i<512;i++) dest[i]=pixels[i];
    colors=DU_FN(0x02072374,const u8 *(*)(const void *))(
        DU_FN(0x02072138,const void *(*)(const void *))(image));
    dest=DU_FN(0x0203C794,u8 *(*)(void *))(entry->model);
    for (i=0;i<32;i++) dest[i]=colors[i];
    tex=DU_FN(0x0203C78C,void *(*)(void *))(entry->model);
    DU_FN(0x02057084,int (*)(void *,void *,int,int,void *,int,int))(entry->upload,tex,0,0,tex,0,0);
}

void hook_dp_surface_code(u16 *code, int design) {
    if ((unsigned)(design-8) < 24) *code=DU_SURFACE+design-8;
    else DU_FN(0x02034474,void (*)(u16 *,int))(code,design);
}

static int du_surface(void *self, u16 *item, void *model, int mode, int wall) {
    unsigned key=(unsigned)*item-DU_SURFACE;
    u16 code=0x1188, old=((u16 *)self)[1], replaced=((u16 *)self)[0];
    int result;
    if (key >= 24)
        return wall ? DU_FN(0x0222E808,int (*)(void *,u16 *,void *,int))(self,item,model,mode)
                    : DU_FN(0x0222E57C,int (*)(void *,u16 *,void *,int))(self,item,model,mode);
    s_du_context=key+8;
    /* Force the binding when replacing another extra design whose proxy
     * is the same native ID. Preserve the actual replaced ID for undo. */
    ((u16 *)self)[1]=ITEM_EMPTY;
    result=wall ? DU_FN(0x0222E808,int (*)(void *,u16 *,void *,int))(self,&code,model,mode)
                : DU_FN(0x0222E57C,int (*)(void *,u16 *,void *,int))(self,&code,model,mode);
    s_du_context=0;
    ((u16 *)self)[0]=old;
    if (!result) { ((u16 *)self)[0]=replaced; ((u16 *)self)[1]=old; return 0; }
    ((u16 *)self)[1]=*item;
    if (wall) {
        hook_attic_wall_record(self,item,mode);
        DU_FN(0x02034210,int (*)(int,const u16 *))(DU_FN(0x020B55BC,int (*)(void))(),item);
    } else {
        hook_attic_floor_record(self,item,mode);
        DU_FN(0x020341E0,int (*)(int,const u16 *))(DU_FN(0x020B55BC,int (*)(void))(),item);
    }
    return result;
}

int hook_dp_carpet(void *self,u16 *item,void *model,int mode) { return du_surface(self,item,model,mode,0); }
int hook_dp_wallpaper(void *self,u16 *item,void *model,int mode) { return du_surface(self,item,model,mode,1); }

static int du_place(u32 *placement,unsigned design,int mode,unsigned kind) {
    static const u32 original[]={0x02237590,0x02237500,0x02237548,0x022374B8};
    u16 code;
    if ((unsigned)(design-8) >= 24)
        return DU_FN(original[kind],int (*)(u32 *,unsigned,int))(placement,design,mode);
    code=DU_FURNITURE+(kind*24+design-8)*4;
    return DU_FN(0x02237600,int (*)(u32 *,u16 *,int))(placement,&code,mode);
}
int hook_dp_place_shirt(u32 *out,unsigned design,int mode) { return du_place(out,design,mode,0); }
int hook_dp_place_hat(u32 *out,unsigned design,int mode) { return du_place(out,design,mode,1); }
int hook_dp_place_umbrella(u32 *out,unsigned design,int mode) { return du_place(out,design,mode,2); }
int hook_dp_place_easel(u32 *out,unsigned design,int mode) { return du_place(out,design,mode,3); }

int hook_dp_furniture_start(u8 *object) {
    unsigned number=*(unsigned *)(object+0x280), key=number-DU_NUMBER;
    int result;
    if (key >= 96) return DU_FN(0x0220FBF4,int (*)(void *))(object);
    while (key >= 24) key-=24;
    s_du_context=8+key;
    result=DU_FN(0x0220FBF4,int (*)(void *))(object);
    s_du_context=0;
    return result;
}

const u16 *dp_ground_view(const u16 *item) {
    static const u16 proxy=0xA7;
    if (item && (unsigned)(*item-DU_GROUND) < 24) {
        return &proxy;
    }
    return item;
}

/* A read-only view for native path finding. Keep the saved map's actual
 * reference intact; movement only needs to know that it is flat ground. */
const u16 *hook_dp_clear_tile(void *map,int ax,int az,int x,int z,int layer) {
    static const u16 proxy=0xA7;
    const u16 *item=DU_FN(0x0204ED00,const u16 *(*)(void *,int,int,int,int,int))(map,ax,az,x,z,layer);
    return item && (unsigned)(*item-DU_GROUND) < 24 ? &proxy : item;
}

int hook_dp_pick_ground(int slot, const int *tile) {
    void *map=*(void **)0x021C7BA4;
    const u16 *item;
    if (map && tile[0]>=0 && tile[1]>=0) {
        item=DU_FN(0x0204ED00,const u16 *(*)(void *,int,int,int,int,int))(
            map,tile[0]>>4,tile[1]>>4,tile[0]&15,tile[1]&15,0);
        if(item && barrier_is(*item)) return 0;
        if (item && (unsigned)(*item-DU_GROUND) < 24)
            return DU_FN(0x020426B0,int (*)(void *,int,int,const int *,int,int,int,int,int,int))(
                *(void **)0x021C7730,slot,3,tile,ITEM_EMPTY,*item,0,0,0,-1);
    }
    return crops_request_pickup(slot,tile);
}

int hook_dp_receive(u16 *item) {
    if (barrier_is(*item)) return 0;
    if ((unsigned)(*item-DU_GROUND) < 24 || (unsigned)(*item-DU_FURNITURE) < 384) return 1;
    return DU_FN(0x02099470,int (*)(u16 *))(item);
}

unsigned hook_dp_flea_number(u8 *object) {
    unsigned number=*(unsigned *)(object+0x280);
    return (unsigned)(number-DU_NUMBER) < 96 ? 0x361 : number;
}

int hook_dp_is_ground(unsigned code) {
    return (unsigned)(code-0xA7) < 32 || (unsigned)(code-DU_GROUND) < 24;
}

int hook_dp_drawable_ground(unsigned code, int marked) {
    return marked || barrier_is(code) || hook_dp_is_ground(code);
}

void *hook_dp_ground_draw(void *process,const u16 *code,DuMatrix matrix) {
    u8 *holder=(u8 *)process+0x3068;
    void *model=*(void **)(holder+0x5C), *tex;
    void *result;
    u16 proxy=0xA7;
    void *barrier_shape=0;u32 barrier_saved[4];
    u16 barrier_proxy;
    unsigned design;
    if(barrier_is(*code)) {
        unsigned key=(*code-BARRIER_FIRST)%BARRIER_PATTERNS;
        unsigned native=key<32 ? key : 0;
        holder=(u8 *)process+0x3068+native*0x9C;model=*(void **)(holder+0x5C);
        if(!barrier_prepare(model,*code,&barrier_shape,barrier_saved)) return 0;
        barrier_proxy=(u16)(key<32 ? 0xA7+key : DU_GROUND+key-32);code=&barrier_proxy;
    }
    design=(unsigned)(*code-DU_GROUND) < 24 ? *code-DU_GROUND+8 : 0;
    if (!design) {
        result=DU_FN(0x022213AC,void *(*)(void *,const u16 *,DuMatrix))(process,code,matrix);
        if(barrier_shape) barrier_restore(barrier_shape,barrier_saved);
        return result;
    }
    code=&proxy;
    if (!model || !(tex=du_texture(design-8))) {
        if(barrier_shape) barrier_restore(barrier_shape,barrier_saved);
        return 0;
    }
    {
        u8 *materials=(u8 *)model+*(u32 *)((u8 *)model+8);
        u8 *dict=materials+4;
        u8 *info=dict+*(u16 *)(dict+6);
        u8 *material=materials+*(u32 *)(info+4);
        u8 *texture=(u8 *)tex;
        u8 *td=texture+*(u16 *)(texture+0x0e);
        u8 *pd=texture+*(u16 *)(texture+0x34);
        u32 *param=(u32 *)(material+0x14);
        u16 *palette=(u16 *)(material+0x1c);
        u32 old_param=*param;
        u16 old_palette=*palette;
        u32 tex_param=*(u32 *)(td+*(u16 *)(td+6)+4);
        u16 pal_offset=*(u16 *)(pd+*(u16 *)(pd+6)+4);
        /* ForceBindMdlTex ORs an address into the material; it cannot
         * replace an already bound texture. Bind this 32x32 path directly,
         * preserving the material's repeat/flip and texgen settings, then
         * restore the exact original words for stock paths drawn next. */
        *param=(old_param & 0xC00F0000u) |
            (tex_param+( *(u32 *)(texture+8) & 0xFFFFu));
        *palette=(u16)((pal_offset+(*(u32 *)(texture+0x2c)&0xFFFFu)) >> 1);
        result=DU_FN(0x022213AC,void *(*)(void *,const u16 *,DuMatrix))(process,code,matrix);
        *param=old_param;
        *palette=old_palette;
    }
    if(barrier_shape) barrier_restore(barrier_shape,barrier_saved);
    return result;
}
