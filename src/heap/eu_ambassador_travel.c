/* Offline destinations live only in RAM. The home snapshot is never written
 * to a temporary save file and all native town saving is blocked while away. */
#include "heap/eu_ambassadors.h"
#include "heap/eu_public_projects.h"
#include "ftr_shared.h"
#if ACWW_AMBASSADORS_ENABLED
#define AT_FN(a,t) ((t)((a)|1))
#define AT_TOWN ((u8 *)0x021DA9F8)
#define AT_BYTES 0x15FE0
#define AT_PLAYER_BYTES 0x228C
#define AT_RNG (*(u32 *)0x021CB068)
#define AT_EXIT ((u8 *)0x021F2A20)
static u8 *s_amb_home;
static u8 s_amb_identity[16];
static unsigned s_amb_packed;
static unsigned s_amb_trip, s_amb_target, s_amb_fade, s_amb_staging;
static unsigned s_amb_visited;
static s32 s_amb_departure[3], s_amb_landing[3];
static int s_amb_home_scene;
static u16 s_amb_home_yaw;
static unsigned s_amb_player_offset;
/* Observable debug state: phase, destination, failure (0 success). */
u32 g_ambassador_travel_debug[12];

int ambassador_travel_active(void) { return s_amb_home != 0; }
const u8 *ambassador_home_town(void) { return s_amb_home ? s_amb_identity : AT_TOWN; }
static void ambassador_copy(u8 *dst, const u8 *src, unsigned n) {
    unsigned i; for (i=0;i<n;i++) dst[i]=src[i];
}
/* Word runs and a short history compress terrain, mail and repeated texture
 * pixels. Count first, then allocate exactly. No disk backup or extra player
 * record is needed. The decoder's history also works across a preserved range. */
static unsigned ambassador_match(const u16 *src,unsigned at,unsigned words,unsigned *distance) {
    unsigned d,best=0;
    if(at+3>=words) return 0;
    for(d=1;d<=64 && d<=at;d++) {
        unsigned n=0;
        if(src[at]!=src[at-d] || src[at+1]!=src[at-d+1]) continue;
        while(at+n<words && n<16384 && src[at+n]==src[at+n-d]) n++;
        if(n>best) {best=n;*distance=d;if(n>=128) break;}
    }
    return best>=4 ? best : 0;
}
unsigned ambassador_pack(u16 *dst, const u16 *src, unsigned words) {
    unsigned at=0,out=0;
    while(at<words) {
        unsigned run=1,start,n,d=0;
        while(at+run<words && run<32768 && src[at+run]==src[at]) run++;
        if(run>=3) {
            if(dst) {dst[out]=(u16)(0x8000|(run-1));dst[out+1]=src[at];}
            out+=2;at+=run;
        } else if((n=ambassador_match(src,at,words,&d))!=0) {
            if(dst) {dst[out]=(u16)(0x4000|(n-1));dst[out+1]=(u16)d;}
            out+=2;at+=n;
        } else {
            start=at;at++;
            while(at<words && at-start<128) {
                if(at+2<words && src[at]==src[at+1] && src[at]==src[at+2]) break;
                if(ambassador_match(src,at,words,&d)) break;
                at++;
            }
            n=at-start;
            if(dst) {unsigned i;dst[out]=(u16)(n-1);for(i=0;i<n;i++) dst[out+1+i]=src[start+i];}
            out+=1+n;
        }
    }
    return out*2;
}
static int ambassador_unpack_keep(u16 *dst, unsigned words, const u16 *src, unsigned bytes, unsigned keep, unsigned kept) {
    unsigned at=0,out=0;
    u16 history[64];
    if(bytes&1) return 0;
    while(at<bytes/2 && out<words) {
        unsigned tag=src[at++],n=(tag & (tag&0x8000 ? 0x7fff : 0x3fff))+1,i,value=0,dist=0;
        if(n>words-out) return 0;
        if(tag&0xC000) {
            if(at>=bytes/2) return 0;
            value=src[at++];
            if(!(tag&0x8000)) {dist=value;if(!dist || dist>64 || dist>out || n<4) return 0;}
        } else if(n>bytes/2-at) return 0;
        for(i=0;i<n;i++,out++) {
            unsigned v=dist ? history[(out-dist)&63] : tag&0x8000 ? value : src[at++];
            history[out&63]=(u16)v;
            if(out<keep || out-keep>=kept) dst[out]=(u16)v;
        }
    }
    return out==words && at==bytes/2;
}

int ambassador_unpack(u16 *dst, unsigned words, const u16 *src, unsigned bytes) {
    return ambassador_unpack_keep(dst,words,src,bytes,0,0);
}

static void ambassador_dark(unsigned level) {
    unsigned reg=(*(volatile u16 *)0x04000304 & 0x8000) ? 0x0400106C : 0x0400006C;
    *(volatile u16 *)reg=level ? 0x8000|level : 0;
}

int ambassador_travel_queue(unsigned id) {
#if !ACWW_AMBASSADORS_ENABLED
    return 0;
#else

    void *session=*(void **)0x020CC0C8;
    if ((s_amb_trip && !(s_amb_trip==3 && !id)) || !session || AT_FN(0x02073178,int (*)(void *))(session) ||
        (!s_amb_home && (!id || public_work_searching()))) return 0;
    s_amb_target=id; s_amb_trip=s_amb_home ? 4 : 1; s_amb_fade=0;s_amb_staging=0;
    g_ambassador_travel_debug[0]=s_amb_trip;
    return 1;

#endif
}

static int ambassador_make_destination(unsigned id) {
    AmbassadorTown dest;
    u32 heap=*ROOT_HEAP_PTR_ADDR, rng=AT_RNG, choice=*(u32 *)0x020E2DFC;
    u8 *rec=FN_PLAYER_RECORD_CURRENT();
    int i,x,z,found=0;
    u32 seed;
    g_ambassador_travel_debug[3]=(u32)rec;
    g_ambassador_travel_debug[4]=FN_HEAP_ALLOCATABLE(heap,4);
    g_ambassador_travel_debug[5]=id;
    if (!ambassador_catalog(&dest,id)) {g_ambassador_travel_debug[6]=1;return 0;}
    if (!heap || !rec || rec<AT_TOWN+12 || rec+AT_PLAYER_BYTES>AT_TOWN+0x8A3C) {
        g_ambassador_travel_debug[6]=2;return 0;
    }
    s_amb_packed=ambassador_pack(0,(const u16 *)AT_TOWN,AT_BYTES/2);
    g_ambassador_travel_debug[11]=s_amb_packed;
    if(FN_HEAP_ALLOCATABLE(heap,4)<s_amb_packed+0x1B000) {
        g_ambassador_travel_debug[6]=3;return 0;
    }
    s_amb_home=FN_HEAP_ALLOC(heap,s_amb_packed);
    if (!s_amb_home) return 0;
    ambassador_copy(s_amb_identity,AT_TOWN,16);
    ambassador_pack((u16 *)s_amb_home,(const u16 *)AT_TOWN,AT_BYTES/2);
    s_amb_player_offset=rec-AT_TOWN;
    /* Fresh destination records: do not inherit mail, museum or shop data.
     * Keep the four live player records and the native eight-byte clock offset. */
    for(i=0x8A3C;i<AT_BYTES;i++) if(i<0x15FB4 || i>=0x15FBC) AT_TOWN[i]=0;
    seed=ambassador_seed(dest.seed,1);
    /* EU names are eight single-byte characters, not the KR wide names. */
    *(u16 *)(AT_TOWN+2)=(u16)(0x8000|(dest.id&0x7fff));
    for(i=0;i<8;i++) {
        unsigned c=dest.name[i];
        AT_TOWN[4+i]=c>='a' && c<='z' ? c-'a'+27 : c>='A' && c<='Z' ? c-'A'+1 : 0;
    }
    AT_RNG=seed;
    AT_FN(0x0209B914,void (*)(unsigned))(1+(seed&3));
    g_ambassador_travel_debug[6]=10;
    AT_FN(0x0204DE48,void (*)(void *,u32))(PROJECT_TOWN,heap);
    AT_FN(0x0204E058,void (*)(void *))(PROJECT_TOWN);
    g_ambassador_travel_debug[6]=11;
    AT_FN(0x0209DB68,void (*)(void *))(AT_TOWN);
    AT_RNG=ambassador_seed(dest.seed,2);
    AT_FN(0x0209DB94,void (*)(void *))(AT_TOWN);
    AT_FN(0x020AE7F8,void (*)(void *,int))(AT_TOWN+0x15DB4,1);
    AT_FN(0x02052838,void (*)(void))();
    g_ambassador_travel_debug[6]=12;
    /* Restore the immutable destination name after native setup. */
    *(u16 *)(AT_TOWN+2)=(u16)(0x8000|(dest.id&0x7fff));
    for(i=0;i<8;i++) {
        unsigned c=dest.name[i];
        AT_TOWN[4+i]=c>='a' && c<='z' ? c-'a'+27 : c>='A' && c<='Z' ? c-'A'+1 : 0;
    }
    /* Explicit native fruit stream, independent of layout and date. */
    seed=ambassador_seed(dest.seed,3);
    while(seed>15) seed=(seed>>4)+(seed&15);
    while(seed>=5) seed-=5;
    g_ambassador_travel_debug[6]=13;
    *(u32 *)0x021F0850=seed;
    AT_FN(0x0204C440,void (*)(void *))((void *)0x021F084C);
    g_ambassador_travel_debug[6]=14;
    AT_FN(0x02085288,void (*)(void))();
    AT_FN(0x0208520C,void (*)(void))();
    /* Arrive in the town hall plaza, whose template is guaranteed by the
     * native town generator. The gate remains the normal way home. */
    for(z=16;z<80 && !found;z++) for(x=16;x<80;x++) {
        unsigned acre=((z>>4)-1)*4+(x>>4)-1;
        if(PROJECT_TOWN->items[acre][(z&15)*16+(x&15)]==0x5000) {
            s_amb_landing[0]=x*8192+4096;
            s_amb_landing[1]=512;
            s_amb_landing[2]=(z+5)*8192+4096;
            found=1;break;
        }
    }
    g_ambassador_travel_debug[6]=15;
    AT_RNG=rng; *(u32 *)0x020E2DFC=choice;
    if (!found) {
        ambassador_unpack((u16 *)AT_TOWN,AT_BYTES/2,(const u16 *)s_amb_home,s_amb_packed);
        AT_FN(0x0209DB68,void (*)(void *))(AT_TOWN);
        AT_FN(0x02085288,void (*)(void))();
    AT_FN(0x0208520C,void (*)(void))();
        FN_HEAP_FREE(heap,s_amb_home);s_amb_home=0;
        return 0;
    }
    return 1;
}

static void ambassador_restore_destination(void) {
    /* Restore the home town around the live player record. Skipping that
     * range preserves carried items without allocating a second 9 KB record. */
    ambassador_unpack_keep((u16 *)AT_TOWN,AT_BYTES/2,(const u16 *)s_amb_home,
                           s_amb_packed,s_amb_player_offset/2,AT_PLAYER_BYTES/2);
    AT_FN(0x0209DB68,void (*)(void *))(AT_TOWN);
    AT_FN(0x0204D554,void (*)(void))();
    AT_FN(0x0204D500,void (*)(void))();
    AT_FN(0x02052838,void (*)(void))();
    AT_FN(0x02085288,void (*)(void))();
    AT_FN(0x0208520C,void (*)(void))();
}

void ambassador_travel_loaded(void) {
#if !ACWW_AMBASSADORS_ENABLED
    return;
#else

    if(s_amb_trip==2) { ambassador_gate_used();s_amb_visited=s_amb_target;s_amb_trip=3;s_amb_fade=16; }
    else if(s_amb_trip==5) {
        FN_HEAP_FREE(*ROOT_HEAP_PTR_ADDR,s_amb_home);s_amb_home=0;
        if(s_amb_visited>=1 && s_amb_visited<=AMB_TOWN_COUNT) {
            AmbassadorState *history=ambassador_save_record();
            if(history) {
                u8 date[8];unsigned i=s_amb_visited-1;
                AT_FN(0x0209D7E4,void (*)(void *))(date);
                if(history->visits[i]!=65535) history->visits[i]++;
                if(history->total!=65535) history->total++;
                history->last_visit[i]=(date[5]<<9)|(date[4]<<5)|date[3];
            }
            s_amb_visited=0;
        }
        s_amb_trip=6;s_amb_fade=16;
    }
    g_ambassador_travel_debug[0]=s_amb_trip;

#endif
}

int ambassador_travel_exit(int scene) {
#if !ACWW_AMBASSADORS_ENABLED
    return 0;
#else

    if(s_amb_home && s_amb_trip==3 && scene>=0xB && scene<=0xE) {
        ambassador_travel_queue(0);return 1;
    }
    if(!s_amb_home && scene>=0xB && scene<=0xE) return ambassador_gate_depart();
    return 0;

#endif
}

int ambassador_travel_frame(u32 actor) {
#if !ACWW_AMBASSADORS_ENABLED
    return 0;
#else

    int scene;
    unsigned combo=KEY_L|KEY_R|KEY_SELECT;
    if(actor!=FN_GET_PLAYER_ACTOR(4)) return 0;
    g_ambassador_travel_debug[10]++;
    g_ambassador_travel_debug[0]=s_amb_trip;
    scene=AT_FN(0x020B55BC,int (*)(void))();
    if(!s_amb_trip && scene==0 && (PAD_HELD&combo)==combo && (PAD_PRESSED&KEY_SELECT))
        ambassador_travel_queue(1);
    else if(s_amb_trip==3 && (scene==0 || scene==9) &&
            (PAD_HELD&combo)==combo && (PAD_PRESSED&KEY_SELECT)) ambassador_travel_queue(0);
    if((s_amb_trip==7 || s_amb_trip==8) && scene==9) {
        s_amb_trip=s_amb_trip==7 ? 1 : 4;s_amb_fade=16;
        ambassador_dark(16);
    }
    if(s_amb_trip==3 || s_amb_trip==6) {
        if(s_amb_fade) { ambassador_dark(--s_amb_fade);return 1; }
        if(s_amb_trip==6) s_amb_trip=0;
        return 0;
    }
    if(s_amb_trip!=1 && s_amb_trip!=4) return s_amb_trip!=0;
    if(!AT_FN(0x0206EF94,int (*)(void))() || (scene!=0 && scene!=9)) return 0;
    if(s_amb_fade<16) { ambassador_dark(++s_amb_fade);return 1; }
    if(AT_EXIT[0]!=0x3F) return 1;
    /* Unload the field before replacing its native map resources. The hall
     * is a black-screen staging room, so no old NPC/model can draw a freed map. */
    if(!s_amb_staging) {
        if(s_amb_trip==1) {
            int i;s_amb_home_scene=scene;s_amb_home_yaw=*(u16 *)(actor+0x8E);
            for(i=0;i<3;i++) s_amb_departure[i]=((s32 *)(actor+0x5C))[i];
        }
        s_amb_staging=1;
        if(scene==0) {
            static const s32 counter[3]={0xFA66,512,0x17000};
            AT_FN(0x020B53EC,int (*)(void *,int,const s32 *,u32,s16,int,int))(
                AT_EXIT,9,counter,0,-0x8000,0,0);
            s_amb_trip=s_amb_trip==1 ? 7 : 8;
            g_ambassador_travel_debug[0]=s_amb_trip;
            AT_FN(0x020B4E3C,void (*)(int,int))(0,0);return 1;
        }
    }
    if(s_amb_trip==1) {
        if(s_amb_home_scene==9) {
            int x,z;
            for(z=16;z<80;z++) for(x=16;x<80;x++)
                if(PROJECT_TOWN->items[((z>>4)-1)*4+(x>>4)-1][(z&15)*16+(x&15)]==0x5000) {
                    s_amb_departure[0]=x*8192+4096;s_amb_departure[1]=512;
                    s_amb_departure[2]=(z+5)*8192+4096;
                }
        }
        if(!ambassador_make_destination(s_amb_target)) {
            g_ambassador_travel_debug[2]=1;s_amb_trip=6;return 1;
        }
        s_amb_trip=2;
        AT_FN(0x020B53EC,int (*)(void *,int,const s32 *,u32,s16,int,int))(
            AT_EXIT,0,s_amb_landing,0,0,0,0);
    } else {
        ambassador_restore_destination();s_amb_trip=5;
        AT_FN(0x020B53EC,int (*)(void *,int,const s32 *,u32,s16,int,int))(
            AT_EXIT,0,s_amb_departure,0,s_amb_home_yaw,0,0);

    }
    g_ambassador_travel_debug[0]=s_amb_trip;
    g_ambassador_travel_debug[1]=s_amb_target;
    AT_FN(0x020B4E3C,void (*)(int,int))(0,0);
    return 1;

#endif
}

#else
static unsigned s_amb_target;
u32 g_ambassador_travel_debug[12];
int ambassador_travel_active(void) {return 0;}
const u8 *ambassador_home_town(void) {return (const u8 *)0x021DA9F8;}
int ambassador_travel_queue(unsigned id) {(void)id;return 0;}
int ambassador_travel_exit(int scene) {(void)scene;return 0;}
int ambassador_travel_frame(u32 actor) {(void)actor;return 0;}
void ambassador_travel_loaded(void) {}
#endif
