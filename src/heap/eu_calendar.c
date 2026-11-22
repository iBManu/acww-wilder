/* EU ADMP: a read-only calendar inside the native bulletin-board scene. */
#include "acww.h"
#include "ftr_shared.h"
#include "heap/eu_ambassadors.h"
int inventory_extra_mode(void);
int inventory_extra_input(u8 *);
#define CAL_FN(a,t) ((t)((a)|1))
#define CAL_FONT_A (96*33)
#define CAL_FONT_BYTES (96*33+96*9)
#define CAL_BUTTON_DATA (CAL_FONT_BYTES+150*16+41*32)
#define CAL_RESOURCE (CAL_BUTTON_DATA+6*18*32+6*32)
#define CAL_PEN_DOWN (*(volatile const u8 *)0x021F7E18 && *(volatile const u8 *)0x021F7E1C)
#define CAL_PEN_X (*(volatile const u8 *)0x021F2C98)
#define CAL_PEN_Y (*(volatile const u8 *)0x021F2C94)
#define CAL_CURSOR 21

typedef struct { u16 id,kind; u32 start,end; } CalEvent;
typedef struct { u16 id,kind; u32 rules[6]; } CalEntry;
typedef struct {
    u8 *owner;
    u32 heap;
    u16 original[1024];
    u32 days[32];
    u8 resource[CAL_RESOURCE];
    u16 palette[16];
    u8 npc[8];
    u8 year,month,day,today_y,today_m,today_d,active,event;
    u16 buttons[4][18];
    u32 canvas[1920]; /* 160x96 pixels, tiled 4bpp */
    u8 lit,pending;
} Calendar;
typedef char CalendarOverlayFits[(sizeof(Calendar)<=0x5500) ? 1 : -1];
static Calendar *s_calendar;
static int calendar_layer(void) {return inventory_extra_mode() ? 6 : 2;}

int hook_calendar_start(u8 *owner) {
    u32 heap=*ROOT_HEAP_PTR_ADDR;
    if(!inventory_extra_mode()) return CAL_FN(0x02299DB0,int (*)(u8 *))(owner);
    /* The bulletin uses main BG3; the inventory owns sub BG3. Keep the
     * field and toolbar on their screens and borrow only the paper artwork. */
    CAL_FN(0x020015B8,void (*)(int))(0);
    CAL_FN(0x02002398,void (*)(int,int))(6,2);
    CAL_FN(0x0200226C,void (*)(int,int,int,int))(6,0,0,0);
    if(CAL_FN(0x02064458,int (*)(const char *,void *,int))(
            "menu/bbs/b_bbs.bsc",owner+0xA0,2048)!=2048) return 0;
    CAL_FN(0x020026C4,int (*)(const char *,u32,int,int,int,int))(
        "menu/bbs/b_bbs.bpl",heap,6,8,8,14);
    CAL_FN(0x0200261C,int (*)(const char *,u32,int,int,int,int))(
        "menu/bbs/b_bbs.bch",heap,6,16,16,319);
    CAL_FN(0x020024F0,int (*)(void *,int,int,int))(owner+0xA0,6,2048,0);
    CAL_FN(0x020021FC,void (*)(int,int,int))(6,0,0);
    CAL_FN(0x020020B8,void (*)(int))(6);
    *(u16 *)(owner+0x98)=0;owner[0x9B]=CAL_CURSOR;
    owner[0x8F]=2;
    return 1;
}

int calendar_month_days(unsigned year,unsigned month) {
    static const u8 days[12]={31,28,31,30,31,30,31,31,30,31,30,31};
    if (month<1 || month>12) return 0;
    return days[month-1]+(month==2 && (year&3)==0);
}
int calendar_weekday(unsigned year,unsigned month,unsigned day) {
    unsigned i,n=6+year+(year+3)/4+day-1;
    for (i=1;i<month;i++) n+=calendar_month_days(year,i);
    while (n>=7) n-=7;
    return n;
}
static const char *calendar_label(Calendar *c,unsigned i) {
    return (const char *)c->resource+CAL_FONT_BYTES+150*16+i*32;
}
static const char *calendar_name(Calendar *c,unsigned i) {
    return (const char *)c->resource+CAL_FONT_BYTES+i*16;
}
static u16 *calendar_screen(Calendar *c) { return (u16 *)(c->owner+0xA0); }
static void calendar_upload(Calendar *c) {
    if(inventory_extra_mode()) {
        CAL_FN(0x020024F0,int (*)(void *,int,int,int))(calendar_screen(c),6,2048,0);
        return;
    }
    *(u16 *)(c->owner+0x98)|=1;
    CAL_FN(0x02299658,void (*)(u8 *))(c->owner);
}
static unsigned calendar_button_at(unsigned x) {
    unsigned i=0;
    if (x<8 || x>=248) return 255;
    x-=8;
    while (x>=48) { x-=48; i++; }
    return i==3 ? CAL_CURSOR : i==4 ? 3 : i;
}
static int calendar_buttons(Calendar *c) {
    static const u8 order[5]={0,1,2,4,3};
    unsigned i,x,y,id,tile,changed=0;
    u16 footer[96];
    u16 *screen=calendar_screen(c)+20*32;
    for (i=0;i<96;i++) footer[i]=16;
    for (i=0;i<5;i++) {
        id=order[i];
        if(inventory_extra_mode() && (id==4 || (inventory_extra_mode()==17 && id==2))) continue;
        for (y=0;y<3;y++) for (x=0;x<6;x++) {
            if (id==4) tile=320+(c->active ? 36 : 0)+y*6+x;
            else if (id==2 && c->active) tile=338+y*6+x;
            else if(inventory_extra_mode()) tile=374+(id==0 ? 0 : id==1 ? 18 : 36)+y*6+x;
            else tile=c->buttons[id][y*6+x]&4095;
            footer[y*32+1+i*6+x]=(u16)(tile|((c->lit&(1<<id)) ? 0xE000 : 0xD000));
        }
    }
    for (i=0;i<96;i++) if (screen[i]!=footer[i]) { screen[i]=footer[i];changed=1; }
    return changed;
}
static void calendar_pixel(Calendar *c,unsigned x,unsigned y,unsigned color) {
    unsigned address,shift;
    u8 *canvas=(u8 *)c->canvas;
    if (x>=160 || y>=96) return;
    address=((y>>3)*20+(x>>3))*32+(y&7)*4+(x&7)/2;
    shift=(x&1)*4;
    canvas[address]=(u8)((canvas[address]&~(15<<shift))|(color<<shift));
}
static unsigned calendar_text(Calendar *c,unsigned x,unsigned y,const char *text,int large) {
    unsigned ch,row,bit,w,h=large ? 16 : 8,step=large ? 33 : 9;
    const u8 *glyph;
    while (*text) {
        ch=(u8)*text++;
        if (ch<32 || ch>127) ch='?';
        glyph=c->resource+(large ? 0 : CAL_FONT_A)+(ch-32)*step;
        w=glyph[0];
        if (x+w>160) break;
        for (row=0;row<h;row++) {
            unsigned bits=large ? (glyph[row*2+1]<<8)|glyph[row*2+2] : glyph[row+1];
            for (bit=0;bit<w;bit++) if (bits&((large ? 32768u : 128u)>>bit))
                calendar_pixel(c,x+bit,y+row,1);
        }
        x+=w+1;
    }
    return x;
}
static unsigned calendar_number(Calendar *c,unsigned x,unsigned y,unsigned n,int zero) {
    char text[3]; unsigned tens=0;
    while (n>=10) { n-=10; tens++; }
    text[0]=(char)('0'+tens);text[1]=(char)('0'+n);text[2]=0;
    return calendar_text(c,x,y,text+(!zero && !tens),0);
}
static const char *calendar_town_label(Calendar *c,unsigned i) {
    return (const char *)c->resource+CAL_BUTTON_DATA+6*18*32+i*32;
}
static void calendar_visits(Calendar *c) {
    const AmbassadorState *h=ambassador_history_view();
    unsigned i,n=0,row=0,selected=255,start=c->event*7,x,date=0;
    calendar_text(c,12,0,calendar_town_label(c,0),1);
    calendar_text(c,114,16,calendar_town_label(c,1),0);
    calendar_number(c,145,2,c->event+1,0);
    if(h) for(i=0;i<AMB_TOWN_COUNT;i++) if(h->visits[i]) {
        AmbassadorTown town;
        if(n++<start || row>=7) continue;
        if(row==c->day) {
            unsigned xx,yy;selected=i;
            for(yy=0;yy<8;yy++) for(xx=0;xx<160;xx++) calendar_pixel(c,xx,24+row*8+yy,6);
        }
        if(ambassador_catalog(&town,i+1)) calendar_text(c,2,24+row*8,town.name,0);
        { char digits[6];unsigned value=h->visits[i],at=5;
          digits[at]=0;
          do {unsigned rem=value;value=0;while(rem>=10) {rem-=10;value++;}digits[--at]='0'+rem;}while(value);
          calendar_text(c,120,24+row*8,digits+at,0); }
        row++;
    }
    if(!n) calendar_text(c,2,40,calendar_town_label(c,3),0);
    if(selected<50) {
        date=h->last_visit[selected];x=calendar_text(c,1,88,calendar_town_label(c,2),0);
        x=calendar_number(c,x+3,88,date&31,1);x=calendar_text(c,x,88,"/",0);
        x=calendar_number(c,x,88,(date>>5)&15,1);x=calendar_text(c,x,88,"/",0);
        calendar_number(c,x,88,date>>9,1);
    }
}
static void calendar_native_chars(Calendar *c) {
    /* The post's six line bitmaps remain in the scene's RAM while the calendar
     * borrows their VRAM characters. Restore them before displaying posts. */
    CAL_FN(0x02002438,int (*)(void *,int,int,int,int))(c->owner+0x8A0,2,17,17,256);
}
static void calendar_assets(Calendar *c) {
    CAL_FN(0x02002438,int (*)(void *,int,int,int,int))(c->resource+CAL_BUTTON_DATA,calendar_layer(),320,320,inventory_extra_mode() ? 427 : 373);
    CAL_FN(0x02002580,int (*)(void *,int,int,int,int))(c->palette,calendar_layer(),15,15,15);
}
/* Native rules are used only for deterministic festivals, never the visitor
 * schedule, blocking rules or event activation. Noon excludes a festival's
 * closing tail at 06:00 on the following day. */
void calendar_collect(Calendar *c) {
    unsigned day,i,id,index,n=calendar_month_days(c->year,c->month);
    const CalEntry *table=(const CalEntry *)0x020D9DF4;
    const u8 *roster=(const u8 *)0x021E3434;
    const u8 *traits=(const u8 *)0x020CC9B8;
    for (day=0;day<32;day++) c->days[day]=0;
    for (i=0;i<8;i++) {
        const u8 *npc=roster+i*0x700+0x6C0;
        c->npc[i]=255;
        if (!CAL_FN(0x020030B4,int (*)(const u8 *))(npc)) continue;
        index=npc[11];
        if (index>=150) continue;
        c->npc[i]=(u8)index;
        day=traits[index*0x4E + 0x27];
        if (traits[index*0x4E + 0x26]==c->month && day>=1 && day<=n)
            c->days[day]|=1u<<i;
    }
    for (i=0;i<99;i++) {
        id=table[i].id;
        if (id<9 || id>0x13) continue;
        for (day=1;day<=n;day++) {
            CalEvent e;
            u32 key=((u32)c->month<<24)|(day<<16)|(12<<8)|calendar_weekday(c->year,c->month,day);
            if (CAL_FN(0x0203F728,int (*)(CalEvent *,const CalEntry *,int,u32))(
                &e,table+i,c->year,key) && (e.start&~255u)<=(key&~255u) && (e.end&~255u)>(key&~255u))
                c->days[day]|=1u<<(8+id-9);
        }
    }
    if (c->month==10) c->days[31]|=1u<<19; /* Halloween */
    if (c->month==12) c->days[25]|=1u<<20; /* Christmas */
    /* Saturday concerts, also informational; no visitor scheduling. */
    for (day=1;day<=n;day++)
        if (calendar_weekday(c->year,c->month,day)==6) c->days[day]|=1u<<21;
    if (c->day>n) c->day=(u8)n;
    c->event=0;
}
static void calendar_render(Calendar *c) {
    unsigned i,d,col,week,x,y,xx,yy,count=0,selected=255;
    u16 *screen=calendar_screen(c);
    u32 mask=c->days[c->day];
    for (i=0;i<1920;i++) c->canvas[i]=0x55555555;
    if(inventory_extra_mode()==17) {calendar_visits(c);goto upload;}
    calendar_text(c,12,0,calendar_label(c,7+c->month),1);
    calendar_text(c,116,2,"20",0);calendar_number(c,126,2,c->year,1);
    for (i=0;i<7;i++) calendar_text(c,6+i*22,17,calendar_label(c,20+(i==6 ? 0 : i+1)),0);
    col=(calendar_weekday(c->year,c->month,1)+6);if(col>=7) col-=7;week=0;
    for (d=1;d<=(unsigned)calendar_month_days(c->year,c->month);d++) {
        x=3+col*22;y=26+week*10;
        if (d==c->day) {
            for (yy=0;yy<8;yy++) for (xx=0;xx<19;xx++)
                if ((yy && yy<7) || (xx>2 && xx<16)) calendar_pixel(c,x+xx,y+yy,6);
        } else if (c->year==c->today_y && c->month==c->today_m && d==c->today_d) {
            for (xx=3;xx<16;xx++) calendar_pixel(c,x+xx,y+7,4);
        }
        calendar_number(c,x+(d<10 ? 7 : 4),y,d,0);
        if (c->days[d]&255) for (yy=8;yy<10;yy++) for (xx=6;xx<8;xx++) calendar_pixel(c,x+xx,y+yy,2);
        if (c->days[d]&~255u) for (yy=8;yy<10;yy++) for (xx=11;xx<13;xx++) calendar_pixel(c,x+xx,y+yy,3);
        if (++col==7) { col=0;week++; }
    }
    for (xx=0;xx<160;xx++) calendar_pixel(c,xx,86,7);
    for (i=0;i<22;i++) if (mask&(1u<<i)) { if (count==c->event) selected=i;count++; }
    if (selected<8) {
        x=calendar_text(c,1,88,calendar_name(c,c->npc[selected]),0);
        calendar_text(c,x+4,88,calendar_label(c,3),0);
    } else calendar_text(c,1,88,calendar_label(c,selected==255 ? 2 : 27+selected-8),0);
    if (count>1) {
        x=calendar_number(c,137,88,c->event+1,0);x=calendar_text(c,x,88,"/",0);calendar_number(c,x,88,count,0);
    }
upload:
    /* White tile 17 is the canvas's empty upper-left tile. Clear all native
     * post cells, including the date's narrow left/right margin. */
    for (y=3;y<18;y++) for (x=6;x<26;x++)
        if (y!=3 || (x!=16 && x!=17)) screen[y*32+x]=0xF011;
    for (y=3;y<5;y++) { screen[y*32+5]=0xF011;screen[y*32+26]=0xF011; }
    i=0;for (y=4;y<16;y++) for (x=6;x<26;x++,i++) screen[y*32+x]=(u16)(0xF000+17+i);
    calendar_buttons(c);
    CAL_FN(0x02002438,int (*)(void *,int,int,int,int))(c->canvas,calendar_layer(),17,17,256);
    calendar_upload(c);
}
static void calendar_month(Calendar *c,int delta) {
    if (delta<0) {
        if (c->month>1) c->month--;
        else if (c->year) { c->year--; c->month=12; }
        else return;
    } else {
        if (c->month<12) c->month++;
        else if (c->year<99) { c->year++; c->month=1; }
        else return;
    }
    calendar_collect(c);
}
static void calendar_restore(Calendar *c) {
    unsigned i;u16 *screen=calendar_screen(c);
    calendar_native_chars(c);
    for (i=0;i<1024;i++) screen[i]=c->original[i];
    c->active=c->lit=c->pending=0;
    calendar_buttons(c);calendar_upload(c);
    c->owner[0x9B]=CAL_CURSOR;
    if (PAD_PRESSED) CAL_FN(0x022993F4,void (*)(u8 *))(c->owner);
    else CAL_FN(0x02299410,void (*)(u8 *))(c->owner);
}
static void calendar_open(Calendar *c) {
    unsigned i;u16 *screen=calendar_screen(c);
    for (i=0;i<1024;i++) c->original[i]=screen[i];
    c->lit=16;c->pending=4;
    calendar_buttons(c);calendar_upload(c);
    CAL_FN(0x02004100,void (*)(int))(0x39);
}
int hook_calendar_action(u8 *owner) {
    if (s_calendar && s_calendar->owner==owner && owner[0x9B]==CAL_CURSOR) {
        calendar_open(s_calendar);return 1;
    }
    return CAL_FN(0x02298D24,int (*)(u8 *))(owner);
}
int hook_calendar_cursor_x(u8 *owner) {
    unsigned id=owner[0x9B];
    if (!s_calendar || s_calendar->owner!=owner) return CAL_FN(0x02298C88,int (*)(u8 *))(owner);
    if (id==CAL_CURSOR) return 191;
    if (id<3) return 47+id*48;
    if (id==3) return 239;
    return CAL_FN(0x02298C88,int (*)(u8 *))(owner);
}
int hook_calendar_cursor_y(u8 *owner) {
    return owner[0x9B]==CAL_CURSOR ? 0xAA : CAL_FN(0x02298C24,int (*)(u8 *))(owner);
}
int hook_calendar_touch(u8 *owner) {
    unsigned id;
    if (s_calendar && s_calendar->owner==owner && CAL_PEN_Y>=164 && CAL_PEN_Y<=180) {
        id=calendar_button_at(CAL_PEN_X);
        if (id==255) return 0;
        owner[0x9B]=(u8)id;return 1;
    }
    return CAL_FN(0x02298F50,int (*)(u8 *))(owner);
}
void hook_calendar_light(u8 *owner,int lit) {
    unsigned id=owner[0x9B];Calendar *c=s_calendar;
    if (c && c->owner==owner && (id<4 || id==CAL_CURSOR)) {
        if (id==CAL_CURSOR) id=4;
        if (lit) c->lit|=(u8)(1<<id);else c->lit&=(u8)~(1<<id);
        calendar_buttons(c);calendar_upload(c);return;
    }
    CAL_FN(0x02298EC4,void (*)(u8 *,int))(owner,lit);
}
int hook_calendar_move(u8 *owner,u32 keys) {
    unsigned was=owner[0x9B],id=was;
    if (s_calendar && s_calendar->owner==owner && (id<4 || id==CAL_CURSOR)) {
        if (CAL_FN(0x0220490C,int (*)(u32))(keys)) {
            id=was==3 ? CAL_CURSOR : was==CAL_CURSOR ? 2 : was ? was-1 : 3;
            if (!was) *(u16 *)(owner+0x98)|=16;
        } else if (CAL_FN(0x022048FC,int (*)(u32))(keys)) {
            id=was==3 ? 0 : was==CAL_CURSOR ? 3 : was==2 ? CAL_CURSOR : was+1;
            if (was==3) *(u16 *)(owner+0x98)|=32;
        } else {
            if (was==CAL_CURSOR) owner[0x9B]=2;
            CAL_FN(0x022988C4,int (*)(u8 *,u32))(owner,keys);
            if (owner[0x9B]==2 && was==CAL_CURSOR) owner[0x9B]=CAL_CURSOR;
            return owner[0x9B]!=was;
        }
        owner[0x9B]=(u8)id;return id!=was;
    }
    return CAL_FN(0x022988C4,int (*)(u8 *,u32))(owner,keys);
}
int hook_calendar_input(u8 *owner) {
    Calendar *c=s_calendar;
    unsigned i,j,x=CAL_PEN_X,y=CAL_PEN_Y,keys=PAD_PRESSED,changed=0;
    int day;
    if (!c) {
        u8 now[8];
        char path[]="menu/bbs/calENG.bin";
        const char *language=CAL_FN(0x020661A0,const char *(*)(void))();
        for (i=0;i<3;i++) path[12+i]=language[8+i];
        c=(Calendar *)0x0229A0E0; /* Reserved by ov113; released with the child scene. */
        c->heap=*ROOT_HEAP_PTR_ADDR;c->owner=owner;c->active=c->lit=c->pending=0;
        CAL_FN(0x0209D7E4,void (*)(void *))(now);
        c->today_y=c->year=now[5];c->today_m=c->month=now[4];c->today_d=c->day=now[3];
        if (c->year>99 || !calendar_month_days(c->year,c->month) || !c->day || c->day>31) {
            c->year=c->today_y=0;c->month=c->today_m=1;c->day=c->today_d=1;
        }
        if (CAL_FN(0x02064458,int (*)(const char *,void *,int))(
            path,c->resource,CAL_RESOURCE)!=CAL_RESOURCE) {
            return CAL_FN(0x02299AB4,int (*)(u8 *))(owner);
        }
        for (i=0;i<4;i++) {
            unsigned row,col;
            for (row=0;row<3;row++) for (col=0;col<6;col++) c->buttons[i][row*6+col]=calendar_screen(c)[(20+row)*32+4+i*6+col];
        }
        for (i=0;i<16;i++) c->palette[i]=0x7FFF;
        c->palette[1]=0x0952;c->palette[2]=0x49BF;c->palette[3]=0x2668;
        c->palette[4]=0x15B;c->palette[6]=0x3ADF;c->palette[7]=0x4B3F;
        calendar_assets(c);s_calendar=c;
        calendar_buttons(c);calendar_upload(c);
        if(inventory_extra_mode()) {
            c->active=1;calendar_collect(c);
            if(inventory_extra_mode()==17) c->day=0;
            calendar_render(c);return 1;
        }
    }
    if (c->owner!=owner) return CAL_FN(0x02299AB4,int (*)(u8 *))(owner);
    if(inventory_extra_mode() && inventory_extra_input(owner)) return 1;
    if (c->pending) {
        CAL_FN(0x022996A0,void (*)(u8 *))(owner);
        if (!--c->pending) {
            c->active=1;c->lit=0;
            CAL_FN(0x02298C00,void (*)(u8 *))(owner);
            calendar_collect(c);
            if(inventory_extra_mode()==17) c->day=0;
            calendar_render(c);
        }
        return 1;
    }
    if (!c->active) {
        if (keys&KEY_X) { calendar_open(c);return 1; }
        i=CAL_FN(0x02299AB4,int (*)(u8 *))(owner);
        /* Do not restart the native DMA task every frame: it uploads in
         * chunks, so re-queuing a still-identical map starves the footer. */
        if (calendar_buttons(c)) calendar_upload(c);
        return i;
    }
    if(!inventory_extra_mode()) CAL_FN(0x022996A0,void (*)(u8 *))(owner);
    if (keys) CAL_FN(0x022040B4,int (*)(u8 *,int))(owner,1);
    if(inventory_extra_mode()==17) {
        int delta=0;
        if(keys&KEY_L) delta=-1;
        if(keys&KEY_R) delta=1;
        if(CAL_PEN_DOWN && y>=164 && y<=180) {
            i=calendar_button_at(x);if(i==0) delta=-1;if(i==1) delta=1;
            if(i==3) {owner[0x8C]=3;owner[0x8F]=1;return 1;}
        }
        if(delta) {c->event=(c->event+8+delta)&7;c->day=0;changed=1;}
        if((keys&KEY_UP) && c->day) {c->day--;changed=1;}
        if((keys&KEY_DOWN) && c->day<6) {c->day++;changed=1;}
        if(CAL_PEN_DOWN && x>=48 && x<208 && y>=56 && y<112) {c->day=(y-56)>>3;changed=1;}
        if(changed) calendar_render(c);
        return 1;
    }
    if ((keys&(KEY_B|KEY_X))) {
        calendar_restore(c);CAL_FN(0x02004100,void (*)(int))(0x12);return 1;
    }
    day=c->day;
    if (keys&KEY_L) { calendar_month(c,-1);changed=1; }
    if (keys&KEY_R) { calendar_month(c,1);changed=1; }
    if (keys&KEY_LEFT) day--;
    if (keys&KEY_RIGHT) day++;
    if (keys&KEY_UP) day-=7;
    if (keys&KEY_DOWN) day+=7;
    if (CAL_PEN_DOWN) {
        CAL_FN(0x02204074,int (*)(u8 *))(owner);
        if ((y>=84 && y<=112 && x<=24) || (y>=164 && y<=180 && calendar_button_at(x)==0)) {
            calendar_month(c,-1);changed=1;
        } else if ((y>=84 && y<=112 && x>=232) || (y>=164 && y<=180 && calendar_button_at(x)==1)) {
            calendar_month(c,1);changed=1;
        } else if (y>=164 && y<=180) {
            i=calendar_button_at(x);
            if (i==CAL_CURSOR || i==3) {
                calendar_restore(c);
                if (i==3) { owner[0x9B]=3;hook_calendar_action(owner); }
                return 1;
            }
            if (i==2) { c->year=c->today_y;c->month=c->today_m;c->day=c->today_d;day=c->day;calendar_collect(c);changed=1; }
        } else if (x>=51 && x<205 && y>=58 && y<118) {
            x-=51;y-=58;i=j=0;
            while (x>=22) { x-=22;i++; }
            while (y>=10) { y-=10;j++; }
            { unsigned first=calendar_weekday(c->year,c->month,1)+6;
              if(first>=7) first-=7;day=1+j*7+i-first; }
        }
    }
    if (day>=1 && day<=calendar_month_days(c->year,c->month) && day!=c->day) { c->day=(u8)day;c->event=0;changed=1; }
    if ((keys&KEY_A) || (CAL_PEN_DOWN && CAL_PEN_X>=48 && CAL_PEN_X<208 && CAL_PEN_Y>=120 && CAL_PEN_Y<136)) {
        unsigned n=0;
        for (i=0;i<22;i++) if (c->days[c->day]&(1u<<i)) n++;
        if (n && ++c->event>=n) c->event=0;
        changed=1;
    }
    if (changed) {
        CAL_FN(0x02004100,void (*)(int))(0xB);calendar_render(c);
    }
    return 1;
}
int hook_calendar_draw(u8 *owner) {
    unsigned n;int result;
    if(inventory_extra_mode()) return 1;
    if (s_calendar && s_calendar->owner==owner && s_calendar->active) {
        n=owner[0x9D];owner[0x9D]=0;
        result=CAL_FN(0x02299C60,int (*)(u8 *))(owner);
        owner[0x9D]=(u8)n;return result;
    }
    return CAL_FN(0x02299C60,int (*)(u8 *))(owner);
}
int hook_calendar_close(u8 *owner) {
    Calendar *c=s_calendar;int extra=inventory_extra_mode();
    int result=CAL_FN(0x02299D94,int (*)(u8 *))(owner);
    if(extra) CAL_FN(0x0200212C,void (*)(int))(6);
    if (c && c->owner==owner) { s_calendar=0; }
    return result;
}
