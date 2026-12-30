/* Verdina is a separate, transient field visitor: never a resident save slot. */
#define SEED_PRICE 280u
#define SEED_HELLO 0xC0
#define SEED_QUANTITY 0xC1
#define SEED_BOUGHT 0xC4
#define SEED_FULL 0xC5
#define SEED_POOR 0xC6
#define SEED_EMPTY 0xC7
#define SEED_LEARN 0xC8
static u32 s_seed_anim[8];
static u8 *s_seed_idle, *s_seed_walk, *s_seed_speech;
static s32 s_seed_x,s_seed_y,s_seed_z,s_seed_tx,s_seed_tz;
static u32 s_seed_day,s_seed_rng,s_seed_heap;
static u16 s_seed_wait,s_seed_warmup;
static void seed_visitor_load(void);
static u8 s_seed_debug; /* Private emulator tests can set this in RAM; never saved. */
static u8 s_seed_ready,s_seed_attempted,s_seed_motion,s_seed_walking;

int seed_visitor_wednesday(const u8 *now) {
    if(!WW_CROPS_ENABLED) return 0;
 {
    /* project_day includes the 06:00 rollover. 2000-01-01 was a Saturday. */
    unsigned day=project_day(now);
    if(!day) return 0;
    while(day>7) day=(day&7)+(day>>3);
    return day==7;
}
}
int seed_visitor_purchase(u16 *items,unsigned flags,u32 *wallet,unsigned count) {
    if(!WW_CROPS_ENABLED) return 0;
 {
    unsigned price=count*SEED_PRICE;
    if(!count || count>9) return 0;
    if(*wallet<price) return -1;
    if(!crop_seed_order(items,flags,count)) return 0;
    *wallet-=price;
    return 1;
}
}
static int seed_visitor_available(void) {
    if(!WW_CROPS_ENABLED) return 0;
 {
    u8 now[8];
    if(PF_FN(0x020B55BC,int (*)(void))()!=0 || ambassador_travel_active()) return 0;
    PF_CLOCK(now);
    return s_seed_debug || seed_visitor_wednesday(now);
}
}
static unsigned seed_visitor_random(void) {
    s_seed_rng=s_seed_rng*1664525u+1013904223u;
    return s_seed_rng;
}
static int seed_visitor_open(int x,int z) {
    u16 *item=public_field_item(x>>13,z>>13);
    return item && *item==ITEM_EMPTY && PF_CAN_PLACE(x>>13,z>>13);
}
static void seed_visitor_reset(void) {
    u32 saved_heap=s_camp_mesh_heap;
    s_camp_mesh_heap=s_seed_heap;
    if(s_seed_mesh.file) {
        if(s_seed_anim[6]) {
            if(s_seed_motion) PF_FN(0x02055C88,void (*)(void *,void *))(s_seed_anim,s_seed_mesh.model+2);
            FN_HEAP_FREE(s_camp_mesh_heap,(void *)s_seed_anim[6]);
            PF_FN(0x02055E84,void (*)(void *))(s_seed_anim);
        }
        public_camp_free_mesh(&s_seed_mesh);
    }
    seed_delivery_free(s_seed_heap,(void (*)(void *))public_camp_free_mesh);
    if(s_seed_idle) FN_HEAP_FREE(s_camp_mesh_heap,s_seed_idle);
    if(s_seed_walk) FN_HEAP_FREE(s_camp_mesh_heap,s_seed_walk);
    if(s_seed_speech) FN_HEAP_FREE(s_camp_mesh_heap,s_seed_speech);
    s_seed_idle=s_seed_walk=s_seed_speech=0;
    s_seed_anim[6]=0;
    s_seed_ready=s_seed_attempted=s_seed_motion=s_seed_talking=0;s_seed_warmup=0;
    s_seed_heap=0;s_camp_mesh_heap=saved_heap;
}
int crops_mesh_ready(void);
void crops_sow_control(u32);
static void seed_visitor_tick(u32 actor) {
    if(!WW_CROPS_ENABLED) return;
 {
    u8 now[8];unsigned i,day;int dx,dz,turn,step;const s32 *pos=(const s32 *)(actor+0x5C);
    crops_sow_control(actor);
    if(actor && seed_is(*(u16 *)(FN_PLAYER_RECORD_CURRENT()+PREC_HELD_ITEM))) crops_mesh_ready();
    s_seed_walking=0;
    if(!actor || !seed_visitor_available()) {seed_visitor_reset();return;}
    if(!PF_FN(0x0206EF94,int (*)(void))()) return;
    if(s_work_bank==3 && !s_pf_receiver) {
        if(PF_FN(0x0206EFCC,int (*)(int))(0x3A)) s_work_bank=4;
        return;
    }
    if(s_work_receipt>=SEED_HELLO && public_field_show(s_work_receipt)) {s_work_receipt=0;return;}
    if(s_seed_warmup<180) {s_seed_warmup++;return;}
    seed_visitor_load();
    PF_CLOCK(now);day=project_day(now);
    if(!s_seed_ready || day!=s_seed_day) {
        s_seed_day=day;s_seed_rng=day^*(const u32 *)0x021DA9FC;
        for(i=0;i<128;i++) {
            int x=(pos[0]>>13)+(int)(seed_visitor_random()>>27)-16;
            int z=(pos[2]>>13)+(int)(seed_visitor_random()>>27)-16;
            x=(x<<13)+0x1000;z=(z<<13)+0x1000;
            if(seed_visitor_open(x,z) && seed_visitor_open(x+0x1800,z) && seed_visitor_open(x-0x1800,z) &&
               seed_visitor_open(x,z+0x1800) && seed_visitor_open(x,z-0x1800)) {
                s_seed_x=s_seed_tx=x;s_seed_z=s_seed_tz=z;s_seed_y=pos[1];
                s_seed_ready=1;s_seed_wait=60;break;
            }
        }
        return;
    }
    if(s_seed_talking) {
        turn=(s16)(public_work_heading(pos[0]-s_seed_x,pos[2]-s_seed_z)-s_seed_yaw);
    } else {
        if(s_pf_receiver || public_work_searching()) return;
        if(s_seed_wait) {s_seed_wait--;return;}
        if(public_work_length(s_seed_tx-s_seed_x,s_seed_tz-s_seed_z)<0x200) {
            s_seed_tx=s_seed_x+((int)(seed_visitor_random()>>16)-32768);
            s_seed_tz=s_seed_z+((int)(seed_visitor_random()>>16)-32768);
            if((seed_visitor_random()&7)==0) {s_seed_wait=60;return;}
        }
        dx=s_seed_tx-s_seed_x;dz=s_seed_tz-s_seed_z;
        turn=(s16)(public_work_heading(dx,dz)-s_seed_yaw);
        if(public_work_abs(turn)<0x1800) {
            int x=s_seed_x,z=s_seed_z;
            step=public_work_fraction(0x180,public_work_length(dx,dz));
            x+=(dx*step)>>12;z+=(dz*step)>>12;
            if(seed_visitor_open(x,z)) {s_seed_x=x;s_seed_z=z;s_seed_walking=1;}
            else {s_seed_tx=s_seed_x;s_seed_tz=s_seed_z;}
        }
    }
    if(turn>0x800) turn=0x800;if(turn < -0x800) turn=-0x800;
    s_seed_yaw+=turn;
}
}
static void seed_visitor_load(void) {
    u32 saved_heap=s_camp_mesh_heap;
    if(s_seed_attempted) return;
    /* The native scene's general-purpose child heap has its own unused reserve.
     * Keep the small root heap available for inventory and scene transitions.
     * crops_free_models releases this visitor before native scene teardown. */
    s_seed_heap=*(const u32 *)0x021C95F8;
    if(!s_seed_heap || FN_HEAP_ALLOCATABLE(s_seed_heap,4)<0x19000) return;
    s_camp_mesh_heap=s_seed_heap;
    s_seed_attempted=1;
    public_camp_load_mesh(&s_seed_mesh,"/npc_sp/model/verdina.nsbmd");
    if(s_seed_mesh.file &&
       PF_FN(0x02055D8C,int (*)(void *,void *,u32))(s_seed_anim,(void *)s_seed_mesh.model[3],s_seed_heap)) {
        PF_FN(0x0205569C,void (*)(void *,void (*)(void *),int,int,void *,void *))
            (s_seed_mesh.model,public_work_clerk_joint,6,2,0,0);
        seed_delivery_load(s_seed_heap,(void (*)(void *,const char *))public_camp_load_mesh);
        s_seed_idle=FN_FS_LOAD_DECOMPRESS("/anm/0/0.nsbca",s_seed_heap,4,0);
        s_seed_walk=FN_FS_LOAD_DECOMPRESS("/anm/0/1.nsbca",s_seed_heap,4,0);
        s_seed_speech=FN_FS_LOAD_DECOMPRESS("/anm/0/workstalk.nsbca",s_seed_heap,4,0);
    }
    s_camp_mesh_heap=saved_heap;
}
static void seed_visitor_draw(int ax,int az) {
    if(!WW_CROPS_ENABLED) return;
 {
    unsigned motion;const u8 *file;
    if(!s_seed_ready || ax!=s_seed_x>>17 || az!=s_seed_z>>17) return;
    if(!s_seed_mesh.file || !s_seed_idle || !s_seed_anim[6]) return;
    motion=seed_delivery_frame && seed_delivery_anim ? 4 : s_seed_talking ? 3 : s_seed_walking ? 2 : 1;
    file=motion==4 ? seed_delivery_anim : motion==3 ? s_seed_speech : motion==2 ? s_seed_walk : s_seed_idle;
    if(!file) file=s_seed_idle;
    if(s_seed_motion!=motion) {
        if(s_seed_motion) PF_FN(0x02055C88,void (*)(void *,void *))(s_seed_anim,s_seed_mesh.model+2);
        PF_FN(0x02055D34,void (*)(void *,const void *,int,int,int))(s_seed_anim,file+0x44,1,0x1000,0);
        PF_FN(0x02055C98,void (*)(void *,void *))(s_seed_anim,s_seed_mesh.model+2);
        s_seed_motion=motion;
    }
    *(u32 *)s_seed_anim[6]+=0x1000;
    if(*(u32 *)s_seed_anim[6]>=(u32)*(const u16 *)(file+0x48)<<12) *(u32 *)s_seed_anim[6]=0;
    {s32 ground[3];ground[0]=s_seed_x;ground[1]=s_seed_y;ground[2]=s_seed_z;
     PF_FN(0x020AC064,void (*)(const s32 *,int,int,int))(ground,0x1000,0x4000,0x1000);}
    public_draw_mesh_world(&s_seed_mesh,s_seed_x,s_seed_z,s_seed_y,0x1000);
    if(motion==4) seed_delivery_draw((void (*)(void *,int,int,int,int))public_draw_mesh_world,s_seed_x,s_seed_z,s_seed_y);
}
}
static int seed_visitor_tile(int x,int z) {
    if(!WW_CROPS_ENABLED) return 0;
 {
    return s_seed_ready && s_seed_mesh.file && x==s_seed_x>>13 && z==s_seed_z>>13;
}
}
static int seed_visitor_voice(void *receiver) {
    u32 id[3];(void)receiver;PF_NPC_ID((u8 *)id,83,0,0);
    return PF_FN(0x02002FFC,int (*)(const void *))(id);
}
static void seed_visitor_answer(u8 *receiver,unsigned line,int choice) {
    u8 now[8];
    if(line!=SEED_QUANTITY) {
        if(choice==0) public_field_say(receiver,SEED_QUANTITY);
        else if(choice==1) public_field_say(receiver,SEED_LEARN);
        else public_field_finish(receiver);
        return;
    }
    if(choice==1) {public_field_say(receiver,SEED_HELLO);return;}
    if(choice!=0) {public_field_finish(receiver);return;}
    PF_CLOCK(now);
    if(!crop_season(now[2]<6 && now[3]==1 ? (now[4]==1 ? 12 : now[4]-1) : now[4])) {
        public_field_say(receiver,SEED_EMPTY);return;
    }
    public_field_finish(receiver);s_work_bank=3;
}
static int seed_visitor_try(u32 actor) {
    if(!WW_CROPS_ENABLED) return 0;
 {
    const s32 *pos=(const s32 *)(actor+0x5C);unsigned line;
    if(!s_seed_ready || !s_seed_mesh.file || s_pf_receiver || s_work_bank || public_work_searching()) return 0;
    if(public_work_abs(pos[0]-s_seed_x)>0x2800 || public_work_abs(pos[2]-s_seed_z)>0x2800) return 0;
    line=SEED_HELLO;
    if(!public_field_show(line)) return 0;
    PF_FN(0x0203A65C,void (*)(void))();s_work_camera=1;
    return 1;
}
}
