/* Small permanent dispatcher; the tool UI/code lives in a relocated scene allocation. */
#include "acww.h"
#include "ftr_shared.h"
static u8 *s_tools;
static u32 s_tools_heap;
#define TW_BASE 0x00100000u
#define TW_MAGIC 0x314C5754u
#define TW_FN(a,t) ((t)((a)|1))
static void tools_load(void) {
    u32 size=0,i,*h,*rel,base;
    s_tools_heap=*FIELD_HEAP_PTR_ADDR;
    if(!s_tools_heap || FN_HEAP_ALLOCATABLE(s_tools_heap,32)<0x10000) return;
    s_tools=FN_FS_LOAD_DECOMPRESS("menu/toolwheel/module.bin",s_tools_heap,32,&size);
    if(!s_tools) return;
    h=(u32 *)s_tools;
    if(size<32 || h[0]!=TW_MAGIC || h[1]!=size || h[2]>=h[4] ||
       h[4]>size-32 || h[5]>(size-32-h[4])/4) goto fail;
    base=(u32)(s_tools+32);rel=(u32 *)(base+h[4]);
    for(i=0;i<h[5];i++) {
        if((rel[i]&3) || rel[i]>h[4]-4) goto fail;
        *(u32 *)(base+rel[i])+=base-TW_BASE;
    }
    ((void (*)(void *,u32))0x021179B0)(s_tools,size);
    ((void (*)(void *,u32))0x021179EC)(s_tools,size);
    return;
fail:
    FN_HEAP_FREE(s_tools_heap,s_tools);s_tools=0;
}
static int tools_service(u32 a,u32 b,unsigned kind) {
    if(s_tools && s_tools_heap!=*FIELD_HEAP_PTR_ADDR) s_tools=0;
    if(!s_tools && (kind==6 || (PAD_PRESSED&KEY_A))) tools_load();
    if(s_tools) return ((int (*)(u32,u32,u32,u32,unsigned))((u32)(s_tools+32)+((u32 *)s_tools)[2]+1))(a,b,0,0,kind);
    return 0;
}
void tools_menu(u8 *pockets,unsigned item) {tools_service((u32)pockets,item,6);}
int tools_action(u32 actor) {return tools_service(actor,0,7);}
void tool_swap_reset(void) {
    if(s_tools && s_tools_heap!=*FIELD_HEAP_PTR_ADDR) s_tools=0;
    if(s_tools) {
        ((void (*)(u32,u32,u32,u32,unsigned))((u32)(s_tools+32)+((u32 *)s_tools)[2]+1))(0,0,0,0,5);
        FN_HEAP_FREE(s_tools_heap,s_tools);s_tools=0;
    }
}
static void tools_tick(u32 actor,u32 a1,u32 a2,u32 a3,unsigned kind) {
    static const u32 original[5]={0x0200CC68,0x0200C3D8,0x02009538,0x0200C470,0x0200C6C8};
    if(s_tools && s_tools_heap!=*FIELD_HEAP_PTR_ADDR) s_tools=0;
    if(actor==FN_GET_PLAYER_ACTOR(4)) {
        if(!s_tools && FIELD_CONTROL_STATE==2 &&
           (((PAD_PRESSED&(KEY_L|KEY_R)) && !(PAD_HELD&(KEY_DPAD|KEY_A|KEY_B|KEY_X|KEY_Y|KEY_START|KEY_SELECT))) ||
            ((PAD_PRESSED&KEY_A) && !((int (*)(void))(0x020B55BC|1))()))) tools_load();
        if(s_tools) {
            ((void (*)(u32,u32,u32,u32,unsigned))((u32)(s_tools+32)+((u32 *)s_tools)[2]+1))(actor,a1,a2,a3,kind);
            return;
        }
    }
    ((void (*)(u32,u32,u32,u32))(original[kind]|1))(actor,a1,a2,a3);
}
void hook_player_stand_tick(u32 a,u32 b,u32 c,u32 d){tools_tick(a,b,c,d,0);}
void hook_player_action05_tick(u32 a,u32 b,u32 c,u32 d){tools_tick(a,b,c,d,1);}
void hook_player_action3f_tick(u32 a,u32 b,u32 c,u32 d){tools_tick(a,b,c,d,2);}
void hook_player_skid_tick(u32 a,u32 b,u32 c,u32 d){tools_tick(a,b,c,d,3);}
void hook_player_walk_tick(u32 a,u32 b,u32 c,u32 d){tools_tick(a,b,c,d,4);}
