/*
 * AC:WW+ Tool swap with the shoulder buttons.
 *
 * While the player stands with free field control (the moments when Y would open the pockets):
 *   R: equip the next tool from the pockets (the tool in hand takes its slot)
 *   L: put the tool in hand away into a free slot; with empty hands, take the last one back out
 * Holding L/R while walking still runs, as in vanilla (pad_to_player treats L/R like B): only a tap with no
 * direction or face button held counts. A tap during the equip animation is buffered for ~20 frames.
 * Equipping goes through player action 0x3F (func_02094ec4), the same request the pockets screen's doll uses,
 * so the animation, sounds and action priority rules are the game's own.
 */
#include "acww.h"
#include "ftr_shared.h"
#include "heap/eu_crops.h"

#define FN_STAND_TICK_ORIG          ((void (*)(u32, u32, u32, u32))(0x0200CC68 | 1))
#define FN_ACTION05_TICK_ORIG       ((void (*)(u32, u32, u32, u32))(0x0200C3D8 | 1))
#define FN_ACTION3F_TICK_ORIG       ((void (*)(u32, u32, u32, u32))(0x02009538 | 1))
#define FN_SKID_TICK_ORIG           ((void (*)(u32, u32, u32, u32))(0x0200C470 | 1))
#define FN_WALK_TICK_ORIG           ((void (*)(u32, u32, u32, u32))(0x0200C6C8 | 1))
#define FN_PLAYER_EQUIP_ITEM        ((int (*)(u16 *item))(0x02094EC4 | 1))   /* queues action 0x3F */
#define FN_PLAYER_REQUEST_STAND     ((int (*)(u32 actor, int pack, int prio, int arg))(0x0200CF6C | 1))
#define FN_MENU_IS_IDLE             ((int (*)(void))(0x0206F468 | 1))
#define FN_EVENT_CURRENT_EXISTS     ((int (*)(void))(0x0203E434 | 1))
#define FIELD_HUB_BLOCK             (*(volatile u32 *)0x021DA914)            /* hub refuses to open when != 0 */

#define TOOL_FIRST                  0x1369   /* shovel .. golden slingshot */
#define TOOL_LAST                   0x137B
#define TOY_FIRST                   0x13A0   /* held toys: vanish when unequipped in vanilla */
#define TOY_LAST                    0x13A7
#define BUFFER_TICKS                20

static u8 s_next_slot;              /* where R starts looking */
static s8 s_put_slot = -1;          /* slot of the tool L put away last */
static u8 s_field_equip;            /* 1 after an L/R equip until the player is back to standing */
static u16 s_buf_key;               /* buffered KEY_L / KEY_R tap */
static u8 s_buf_age, s_r_ticks;
static int wheel_open(void);
static int wheel_poll(void);
static void wheel_close(void);
static u8 s_wheel_active;

static int is_tool(u16 item) {
    return (item >= TOOL_FIRST && item <= TOOL_LAST) || (WW_CROPS_ENABLED && item >= 0x1660 && item <= 0x1668);
}

static int is_toy(u16 item) {
    return item >= TOY_FIRST && item <= TOY_LAST;
}

static u32 slot_flags(u8 *rec, int slot) {
    return (*(u32 *)(rec + PREC_POCKET_FLAGS) >> (slot * 2)) & 3;
}

static void slot_flags_clear(u8 *rec, int slot) {
    *(u32 *)(rec + PREC_POCKET_FLAGS) &= ~(3u << (slot * 2));
}

/* Same conditions under which the hub opens the pockets from the field (menu_manager_tick). */
static int field_is_free(void) {
    return FIELD_CONTROL_STATE == 2 && FN_MENU_IS_IDLE() && FIELD_HUB_BLOCK == 0 && !FN_EVENT_CURRENT_EXISTS();
}

/* Remembers a lone L or R tap; called from every hooked tick of the local player. */
static void capture_tap(void) {
    unsigned held=PAD_HELD,pressed=PAD_PRESSED;
    if (s_r_ticks) {
        if (held & (KEY_DPAD|KEY_L|KEY_A|KEY_B|KEY_X|KEY_Y|KEY_START|KEY_SELECT)) s_r_ticks=0;
        else if (!(held & KEY_R)) {s_buf_key=KEY_R;s_buf_age=0;s_r_ticks=0;}
        else if (s_r_ticks<12 && ++s_r_ticks==12) {
            if(field_is_free()) wheel_open();
            s_r_ticks=0;s_buf_key=0;
        }
    } else if ((pressed&(KEY_L|KEY_R))==KEY_R &&
               !(held&(KEY_DPAD|KEY_L|KEY_A|KEY_B|KEY_X|KEY_Y|KEY_START|KEY_SELECT))) s_r_ticks=1;
    if ((pressed&(KEY_L|KEY_R))==KEY_L &&
        !(held&(KEY_DPAD|KEY_R|KEY_A|KEY_B|KEY_X|KEY_Y|KEY_START|KEY_SELECT))) {
        s_buf_key=KEY_L;s_buf_age=0;
    } else if(s_buf_key && ++s_buf_age>BUFFER_TICKS) s_buf_key=0;
}

/* Equip pocket slot k (swapping the item in hand into it). Returns 1 when the game accepted the action. */
static int equip_from_slot(u8 *rec, int k) {
    u16 *pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    u16 *hand = (u16 *)(rec + PREC_HELD_ITEM);
    u16 item = pockets[k];
    u16 old = *hand;
    if (!FN_PLAYER_EQUIP_ITEM(&item)) {
        return 0;
    }
    s_field_equip = 1;
    pockets[k] = old == ITEM_BRUSH ? ITEM_EMPTY : old;
    slot_flags_clear(rec, k);
    return 1;
}

static void do_swap(u16 key) {
    u8 *rec = FN_PLAYER_RECORD_CURRENT();
    u16 *pockets;
    u16 *hand;
    int i;

    if (rec == 0) {
        return;
    }
    pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    hand = (u16 *)(rec + PREC_HELD_ITEM);
    if (is_toy(*hand)) {
        return; /* putting a toy away would destroy it */
    }

    if (key == KEY_R) {
        /* Next tool in slot order, starting after the slot used last time */
        for (i = 0; i < POCKET_SLOTS; i++) {
            int k = s_next_slot + i;
            if (k >= POCKET_SLOTS) {
                k -= POCKET_SLOTS;
            }
            if (is_tool(pockets[k]) && slot_flags(rec, k) == 0) {
                if (equip_from_slot(rec, k)) {
                    s_next_slot = (u8)(k + 1 < POCKET_SLOTS ? k + 1 : 0);
                    s_put_slot = -1;
                }
                return;
            }
        }
        return;
    }

    /* L: put away */
    if (*hand == ITEM_BRUSH) {
        u16 none = ITEM_EMPTY;
        if (FN_PLAYER_EQUIP_ITEM(&none)) {
            s_field_equip = 1;
            s_put_slot = -1;
        }
        return;
    }
    if (*hand != ITEM_EMPTY) {
        for (i = 0; i < POCKET_SLOTS; i++) {
            if (pockets[i] == ITEM_EMPTY) {
                u16 none = ITEM_EMPTY;
                u16 old = *hand;
                if (FN_PLAYER_EQUIP_ITEM(&none)) {
                    s_field_equip = 1;
                    pockets[i] = old;
                    slot_flags_clear(rec, i);
                    s_put_slot = (s8)i;
                }
                return;
            }
        }
        return; /* pockets full: keep it */
    }
    /* L with empty hands: take the last tool back out (else the first tool in the pockets) */
    if (s_put_slot >= 0 && is_tool(pockets[s_put_slot]) && slot_flags(rec, s_put_slot) == 0) {
        if (equip_from_slot(rec, s_put_slot)) {
            s_put_slot = -1;
        }
        return;
    }
    for (i = 0; i < POCKET_SLOTS; i++) {
        if (is_tool(pockets[i]) && slot_flags(rec, i) == 0) {
            equip_from_slot(rec, i);
            return;
        }
    }
}

/*
 * Hook: stand action tick (action 2; rodata member-function pair at 0x020D65A4, copied into the action tick
 * table 0x021C018C by func_02005368).
 */
void hook_player_stand_tick(u32 actor, u32 a1, u32 a2, u32 a3) {
    FN_STAND_TICK_ORIG(actor, a1, a2, a3);
    if (actor != FN_GET_PLAYER_ACTOR(4)) {
        return;
    }
    s_field_equip = 0; /* standing again (or never left) */
    capture_tap();
    if (s_buf_key != 0) {
        u16 key = s_buf_key;
        s_buf_key = 0;
        if (field_is_free()) {
            do_swap(key);
        }
    }
}

/*
 * Hook: action 5 tick (pair at 0x020D6804). Action 0x3F (equip) ends in action 5, the "item selected" pose that
 * the pockets screen keeps until it closes. After an L/R equip from the field there is no screen to close, so
 * the player is sent back to standing.
 */
void hook_player_action05_tick(u32 actor, u32 a1, u32 a2, u32 a3) {
    FN_ACTION05_TICK_ORIG(actor, a1, a2, a3);
    if (actor != FN_GET_PLAYER_ACTOR(4)) {
        return;
    }
    capture_tap();
    if (s_field_equip && FN_PLAYER_REQUEST_STAND(actor, 3, 5, -1)) {
        s_field_equip = 0;
    }
}

/* Hook: action 0x3F (equip animation) tick (pair at 0x020D6634): only buffers taps. */
void hook_player_action3f_tick(u32 actor, u32 a1, u32 a2, u32 a3) {
    FN_ACTION3F_TICK_ORIG(actor, a1, a2, a3);
    if (s_field_equip && actor == FN_GET_PLAYER_ACTOR(4)) {
        capture_tap();
    }
}

/* Hook: skid tick (action 4, pair at 0x020D680C), the short stop after walking: buffers a tap made while stopping. */
void hook_player_skid_tick(u32 actor, u32 a1, u32 a2, u32 a3) {
    FN_SKID_TICK_ORIG(actor, a1, a2, a3);
    if (actor == FN_GET_PLAYER_ACTOR(4)) {
        capture_tap();
    }
}

/* Hook: walk tick (action 3, pair at 0x020D6814): buffers a tap made while slowing down (no direction held). */
void hook_player_walk_tick(u32 actor, u32 a1, u32 a2, u32 a3) {
    FN_WALK_TICK_ORIG(actor, a1, a2, a3);
    if (actor == FN_GET_PLAYER_ACTOR(4)) {
        capture_tap();
    }
}

/* A temporary text-BG overlay. Preserve every byte borrowed from the field. */
#define WFN(a,t) ((t)((a)|1))
#define W_BG (*(volatile u16 *)0x0400000A)
#define W_DISPLAY (*(volatile u32 *)0x04000000)
#define W_X (*(volatile u16 *)0x04000014)
#define W_Y (*(volatile u16 *)0x04000016)
static volatile u32 *w_chars,*w_clear;
static volatile u16 *w_map;
#define W_CHARS w_chars
#define W_MAP w_map
#define W_PALETTE ((volatile u16 *)0x050001E0)
typedef struct {
 u32 pixels[2048],backup[2048];u16 screen[1024],palette[16];u32 clear[8];u8 resource[5100];
} WheelBuffers;
static WheelBuffers *w_buffers;
static u32 w_heap;
#define w_pixels (w_buffers->pixels)
#define w_backup (w_buffers->backup)
#define w_screen_backup (w_buffers->screen)
#define w_pal_backup (w_buffers->palette)
#define w_clear_backup (w_buffers->clear)
#define w_resource (w_buffers->resource)
static u16 w_control,w_x,w_y;
static u32 w_enabled;
static u8 w_slots[16],w_count,w_selected,w_page,w_repeat;
static u16 w_nav,w_scale;
static u8 w_phase,w_closing,w_glide;
static int w_result;
static int w_cursor_x,w_cursor_y;
static int w_cursor_tx,w_cursor_ty;
static unsigned w_pages(void) {return w_count ? (w_count+7)>>3 : 1;}
static void w_begin_close(int result) {w_closing=1;w_result=result;}
static void w_pixel(int x,int y,unsigned color) {
    unsigned at,shift;u8 *p=(u8 *)w_pixels;
    if((unsigned)x>=128 || (unsigned)y>=128) return;
    at=((y>>3)*16+(x>>3))*32+(y&7)*4+(x&7)/2;shift=(x&1)*4;
    p[at]=(p[at]&~(15<<shift))|(color<<shift);
}
static void w_blit(int x,int y,const u8 *pixels,unsigned width,unsigned height) {
 unsigned i,j,c,sx,sy,dw=width*w_scale>>8,dh=height*w_scale>>8;
 unsigned step;
 static const u16 steps[9]={0,2048,1024,682,512,409,341,292,256};
 if(!dw || !dh)return;
 step=steps[w_phase];x+=(width-dw)/2;y+=(height-dh)/2;
 for(j=0;j<dh;j++)for(i=0;i<dw;i++) {
  sx=i*step>>8;sy=j*step>>8;
  c=(pixels[(sy*width+sx)>>1]>>(((sy*width+sx)&1)*4))&15;
  if(c)w_pixel(x+i,y+j,c);
 }
}
static unsigned w_text(int x,int y,const char *text,int draw) {
    unsigned c,w=0,row,bit;const u8 *g;
    while(*text) {
        c=(u8)*text++;if(c<32 || c>127)c='?';g=w_resource+(c-32)*9;
        if(draw)for(row=0;row<8;row++)for(bit=0;bit<g[0];bit++)
            if(g[row+1]&(128>>bit))w_pixel(x+w+bit,y+row,2);
        w+=g[0]+1;
    }
    return w;
}
static u16 w_item(unsigned selected) {
    u8 *rec=FN_PLAYER_RECORD_CURRENT();
    if(selected>=w_count)return ITEM_EMPTY;
    return *(u16 *)(rec+(w_slots[selected]==15 ? PREC_HELD_ITEM : PREC_POCKET_ITEMS+2*w_slots[selected]));
}
static void w_icon(int x,int y,u16 item) {
 unsigned index=item>=0x1369 && item<=0x137B?item-0x1369:item==ITEM_BRUSH?20:19;
 w_blit(x-8,y-8,w_resource+2412+index*128,16,16);
}
static const s8 w_positions[8][2]={{64,18},{96,32},{110,64},{96,96},{64,110},{32,96},{18,64},{32,32}};
static unsigned w_position(unsigned i) {return i;}
static void w_draw(void) {
 unsigned i,k,pages=w_pages();
 w_scale=w_phase<<5;
 for(i=0;i<2048;i++)w_pixels[i]=0;
 for(i=0;i<8;i++) {
  int x=64+(w_positions[i][0]-64)*w_phase/8;
  int y=64+(w_positions[i][1]-64)*w_phase/8;
  k=w_page*8+i;
  w_blit(x-16,y-16,w_resource+1388,32,32);
  if(k<w_count)w_icon(x,y,w_item(k));
 }
 /* Same neutral hand graphic used by the inventory, over the selected slot. */
 w_blit(64+((w_cursor_x>>8)-64)*w_phase/8-3,
        64+((w_cursor_y>>8)-64)*w_phase/8-18,w_resource+1900,32,32);
 if(w_phase==8 && pages>1) {
  w_text(1,60,"<",1);w_text(121,60,">",1);
 }
 for(i=0;i<2048;i++)W_CHARS[i]=w_pixels[i];
}
static int wheel_open(void) {
    u8 *rec=FN_PLAYER_RECORD_CURRENT();u16 *pockets=(u16 *)(rec+PREC_POCKET_ITEMS);
    unsigned i;char path[]="menu/toolwheel/ENG.bin";const char *language;
    w_count=w_page=w_selected=w_repeat=0;w_nav=0;
    for(i=0;i<15;i++)if(is_tool(pockets[i]) && !slot_flags(rec,i))w_slots[w_count++]=i;
    if(is_tool(*(u16 *)(rec+PREC_HELD_ITEM)) || *(u16 *)(rec+PREC_HELD_ITEM)==ITEM_BRUSH) {
        w_selected=w_count;w_slots[w_count++]=15;w_page=w_selected>>3;
    }
    w_phase=w_closing=w_glide=0;w_result=-1;
    w_cursor_x=w_cursor_tx=w_positions[w_selected&7][0]<<8;
    w_cursor_y=w_cursor_ty=w_positions[w_selected&7][1]<<8;
    language=WFN(0x020661A0,const char *(*)(void))();for(i=0;i<3;i++)path[15+i]=language[8+i];
    w_heap=*FIELD_HEAP_PTR_ADDR;
    if(!w_heap || FN_HEAP_ALLOCATABLE(w_heap,32)<sizeof(WheelBuffers)+0x8000)return 0;
    w_buffers=FN_HEAP_ALLOC(w_heap,sizeof(WheelBuffers));if(!w_buffers)return 0;
    if(WFN(0x02064458,int (*)(const char *,void *,int))(path,w_resource,sizeof(w_resource))!=sizeof(w_resource)) {
        FN_HEAP_FREE(w_heap,w_buffers);w_buffers=0;return 0;
    }
    w_control=W_BG;w_x=W_X;w_y=W_Y;w_enabled=W_DISPLAY&0x200;
    /* BG1 remains text in every legal main-engine mode. BG3 may be affine.
     * DISPCNT also adds independent global character/screen base offsets. */
    w_chars=(volatile u32 *)(0x06000000+((W_DISPLAY>>24)&7)*0x10000);
    w_clear=w_chars+0x800;
    w_map=(volatile u16 *)(0x06002800+((W_DISPLAY>>27)&7)*0x10000);
    for(i=0;i<2048;i++)w_backup[i]=W_CHARS[i];
    for(i=0;i<8;i++)w_clear_backup[i]=w_clear[i];
    for(i=0;i<1024;i++)w_screen_backup[i]=W_MAP[i];
    for(i=0;i<16;i++)w_pal_backup[i]=W_PALETTE[i];
    for(i=0;i<16;i++)W_PALETTE[i]=((u16 *)(w_resource+1356))[i];
    for(i=0;i<1024;i++)W_MAP[i]=0xF000;
    /* Character 256 is transparent; the wheel's 16x16 tiles occupy 0..255. */
    for(i=0;i<8;i++)w_clear[i]=0;
    for(i=0;i<1024;i++)W_MAP[i]=0xF100;
    for(i=0;i<256;i++)W_MAP[(4+(i>>4))*32+8+(i&15)]=0xF000|i;
    W_BG=(5<<8);W_X=W_Y=0;
    w_draw();WFN(0x020021FC,void (*)(int,int,int))(0,0,0);
    WFN(0x020020B8,void (*)(int))(0);W_DISPLAY|=0x200;s_wheel_active=1;
    WFN(0x02004100,void (*)(int))(3);return 1;
}
static void wheel_close(void) {
    unsigned i;if(!s_wheel_active)return;
    W_DISPLAY&=~0x200;
    for(i=0;i<2048;i++)W_CHARS[i]=w_backup[i];
    for(i=0;i<8;i++)w_clear[i]=w_clear_backup[i];
    for(i=0;i<1024;i++)W_MAP[i]=w_screen_backup[i];
    for(i=0;i<16;i++)W_PALETTE[i]=w_pal_backup[i];
    WFN(0x020021FC,void (*)(int,int,int))(0,w_x,w_y);
    if(w_enabled)WFN(0x020020B8,void (*)(int))(0);else WFN(0x0200212C,void (*)(int))(0);
    W_BG=w_control;W_X=w_x;W_Y=w_y;W_DISPLAY=(W_DISPLAY&~0x200)|w_enabled;
    s_wheel_active=0;s_r_ticks=0;s_buf_key=0;w_closing=0;
    FN_HEAP_FREE(w_heap,w_buffers);w_buffers=0;
}
static int wheel_poll(void) {
    unsigned keys=PAD_PRESSED,held=PAD_HELD,i,next=w_selected,confirm=keys&KEY_A;
    unsigned touch=*(volatile u8 *)0x021F7E18 && *(volatile u8 *)0x021F7E1C;
    int x=(int)*(volatile u8 *)0x021F2C98-64,y=(int)*(volatile u8 *)0x021F2C94-32;
    int direction=-1;
    *(volatile u16 *)0x021F7E80=0;*(volatile u16 *)0x021F7E82=0;
    *(volatile u8 *)0x021F7E1C=0;
    if(keys&KEY_START) {
        wheel_close();*(volatile u16 *)0x021F7E82|=KEY_START;return 1;
    }
    if(!field_is_free()) {wheel_close();return 1;}
    if(w_closing) {
        if(w_phase)--w_phase;
        w_draw();
        if(!w_phase) {
            int result=w_result;u8 *rec=FN_PLAYER_RECORD_CURRENT();wheel_close();
            if(result>=0) {
                if(is_tool(*(u16 *)(rec+PREC_POCKET_ITEMS+result*2)) && !slot_flags(rec,result) && equip_from_slot(rec,result)) {
                    s_next_slot=result<14?result+1:0;s_put_slot=-1;
                }
            } else if(result==-2 && *(u16 *)(rec+PREC_HELD_ITEM)!=ITEM_EMPTY)do_swap(KEY_L);
        }
        return 1;
    }
    if(!(held&KEY_R) || (keys&(KEY_B|KEY_X|KEY_START|KEY_SELECT))) {
        w_begin_close(-1);return 1;
    }
    if(w_phase<8)++w_phase;
    if((held&KEY_DPAD)!=w_nav) {w_nav=held&KEY_DPAD;w_repeat=0;}
    else if(w_nav && ++w_repeat>=16) {if((w_repeat&3)==0)keys|=w_nav;}
    if(keys&KEY_DPAD) {
        if((held&KEY_UP) && (held&KEY_LEFT))direction=7;
        else if((held&KEY_UP) && (held&KEY_RIGHT))direction=1;
        else if((held&KEY_DOWN) && (held&KEY_LEFT))direction=5;
        else if((held&KEY_DOWN) && (held&KEY_RIGHT))direction=3;
        else if(held&KEY_RIGHT)direction=((w_selected&7)+1)&7;
        else if(held&KEY_LEFT)direction=((w_selected&7)+7)&7;
        else direction=(held&KEY_UP)?0:4;
        next=w_page*8+direction;
    }
    if(keys&KEY_L) {
        unsigned pages=w_pages();
        w_page=w_page+1;
        while(w_page>=pages)w_page-=pages;next=w_page*8;
    }
    if(touch) {
        if((x<0 || x>=128) && y>=48 && y<=80) {
            unsigned pages=w_pages();w_page=(w_page+(x<0?pages-1:1));while(w_page>=pages)w_page-=pages;next=w_page*8;
        } else for(i=0;i<8;i++) {
            unsigned p=w_position(i);int dx=x-w_positions[p][0],dy=y-w_positions[p][1];
            if(dx*dx+dy*dy<=196){next=w_page*8+i;confirm=1;break;}
        }
    }
    if(next!=w_selected){
        w_selected=next;w_glide=4;
        w_cursor_tx=w_positions[next&7][0]<<8;w_cursor_ty=w_positions[next&7][1]<<8;
        WFN(0x02004100,void (*)(int))(0xB);
    }
    if(w_glide) {
        w_cursor_x+=(w_cursor_tx-w_cursor_x)>>1;
        w_cursor_y+=(w_cursor_ty-w_cursor_y)>>1;
        if(!--w_glide){w_cursor_x=w_cursor_tx;w_cursor_y=w_cursor_ty;}
    }
    w_draw();
    if(confirm) {
        u8 *rec=FN_PLAYER_RECORD_CURRENT();unsigned slot;
        if(w_selected>=w_count){
            unsigned j;u16 hand=*(u16 *)(rec+PREC_HELD_ITEM);
            if(hand!=ITEM_EMPTY && hand!=ITEM_BRUSH) {
                for(j=0;j<15;j++)if(*(u16 *)(rec+PREC_POCKET_ITEMS+2*j)==ITEM_EMPTY)break;
                if(j==15 || is_toy(hand)){WFN(0x02004100,void (*)(int))(0x2B);return 1;}
            }
            w_begin_close(-2);return 1;
        }
        slot=w_slots[w_selected];
        /* Revalidate against live pockets; never equip a wrapped or changed item. */
        if(slot==15 || (is_tool(*(u16 *)(rec+PREC_POCKET_ITEMS+slot*2)) && !slot_flags(rec,slot))) {
            w_begin_close(slot==15?-1:(int)slot);
        } else {WFN(0x02004100,void (*)(int))(0x2B);w_begin_close(-1);}
    }
    *(volatile u16 *)0x021F7E80=0;*(volatile u16 *)0x021F7E82=0;
    *(volatile u8 *)0x021F7E1C=0;
    return 1;
}
#include "toolwheel/outdoor.inc"
int tool_module_tick(u32 actor,u32 a1,u32 a2,u32 a3,unsigned kind) {
    if(kind==5){wheel_close();of_finish();of_restore_native();return 0;}
    if(kind==6){of_menu((u8 *)actor,a1);return 0;}
    /* Reserve the interaction before the native dispatcher can queue an NPC
     * conversation/pickup. Polling only from the action tick is too late. */
    if(kind==7){if(s_wheel_active)return 1;if(of_mode || of_start(actor)){of_eat_input();return 1;}return 0;}
    if(s_wheel_active){OF(0x020109E8,void (*)(u32))(actor);wheel_poll();return 1;}
    if(of_poll(actor))return 1;
    switch(kind){
    case 0:hook_player_stand_tick(actor,a1,a2,a3);break;
    case 1:hook_player_action05_tick(actor,a1,a2,a3);break;
    case 2:hook_player_action3f_tick(actor,a1,a2,a3);break;
    case 3:hook_player_skid_tick(actor,a1,a2,a3);break;
    case 4:hook_player_walk_tick(actor,a1,a2,a3);break;
    }
    return 0;
}
