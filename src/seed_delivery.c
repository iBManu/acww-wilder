/* Native seed packet and hand-over animation; transient scene-owned resources. */
#include "ftr_shared.h"
u8 s_work_bank;
u8 *seed_delivery_anim;
void *seed_delivery_mesh;
unsigned seed_delivery_frame;
void seed_delivery_load(u32 heap,void (*load)(void *,const char *)) {
    seed_delivery_mesh=FN_HEAP_ALLOC(heap,188);
    if(seed_delivery_mesh) {
        unsigned i;for(i=0;i<47;i++) ((u32 *)seed_delivery_mesh)[i]=0;
        load(seed_delivery_mesh,"/npc_sp/model/seed_bag.nsbmd");
    }
    seed_delivery_anim=FN_FS_LOAD_DECOMPRESS("/anm/1/34.nsbca",heap,4,0);
}
void seed_delivery_free(u32 heap,void (*drop)(void *)) {
    if(seed_delivery_mesh) {drop(seed_delivery_mesh);FN_HEAP_FREE(heap,seed_delivery_mesh);}
    if(seed_delivery_anim) FN_HEAP_FREE(heap,seed_delivery_anim);
    seed_delivery_mesh=0;seed_delivery_anim=0;seed_delivery_frame=0;
}
void hook_public_bank_limits(u32 *pad,int value,int high,int current) {
    if(s_work_bank==4) {value=9;high=9;current=0;pad[3]=1;}
    pad[4]=value;pad[5]=high;pad[6]=current;
}
void hook_seed_quantity_label(void *text,int id) {
    ((void (*)(void *,int))(0x0206FD24|1))(text,s_work_bank==4 ? 0xF9 : id);
}

void seed_delivery_draw(void (*draw)(void *,int,int,int,int),int x,int z,int y) {
    const s32 *p=(const s32 *)(((u32 (*)(int))(0x02095550|1))(4)+0x5C);
    if(seed_delivery_mesh && seed_delivery_frame<30)
        draw(seed_delivery_mesh,x+(((p[0]-x)*(int)seed_delivery_frame)>>5),
             z+(((p[2]-z)*(int)seed_delivery_frame)>>5),y+0x1800,0x1000);
    if(++seed_delivery_frame>=*(const u16 *)(seed_delivery_anim+0x48)) seed_delivery_frame=0;
}
