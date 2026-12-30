/* The on-demand chest extension: filtered item views and atomic outfit editing. */
#include "heap/eu_home_storage.h"
void inventory_storage_leaving(void);
int inventory_extra_mode(void);
void look_change(int);
void body_colors_refresh(u32,u32);
#define HUI_FN(a,t) ((t)((a)|1))
#define WINDOW(s) ((u16 *)((s)+0x2414))
#define PEN (*(volatile u8 *)0x021F7E18 && *(volatile u8 *)0x021F7E1C)
#define PX (*(volatile u8 *)0x021F2C98)
#define PY (*(volatile u8 *)0x021F2C94)
static unsigned s_hs_bank,s_hs_limit,s_hs_category,s_hs_banks;
static u8 s_hs_ui,s_hs_wardrobe,s_hs_done,s_hs_action;
static u16 s_hs_mapping[90],s_hs_selected[3],s_hs_original[3];
static u8 s_hs_resource[864+26*48];
static u32 s_hs_canvas[768],s_hs_task[14];
static u16 s_hs_palette[16];
static u16 s_hs_yaw,s_hs_skin_base;
static u8 s_hs_tan,s_hs_colors;
static int s_hs_camera_mode;
static u8 *s_hs_scene;
static unsigned s_hs_ticks,s_hs_draws,s_hs_draw_phase;
static int s_hs_read;
static unsigned s_hs_saves,s_hs_saved_shirt;
static char s_hs_path[24];
unsigned home_storage_category(u16 code) {
    int kind;
    if(code>=0x1660 && code<0x16B8) return 8;
    if(code==ITEM_EMPTY) return 0;
    if(code>=0x450C && code<=0x45DB) return 11;
    if(code>=0x3000 && code<0x5000) return 1;
    if(code>=0x11A8 && code<=0x12A7) return 2;
    if(code>=0x13A8 && code<=0x1428) return 3;
    if(code>=0x1431 && code<=0x1491) return 4;
    if(code>=0x1144 && code<=0x1187) return 5;
    if(code>=0x1100 && code<=0x1143) return 6;
    if(code>=0x12E8 && code<=0x131F) return 9;
    if(code>=0x12B0 && code<=0x12E7) return 10;
    if((fruit_count(code,&kind) && kind<12) || (code>=0x1500 && code<=0x1517)) return 8;
    if(code>=0x1320 && code<=0x13A7) return 7;
    return 12;
}
static int hs_matches(u16 item) {
    unsigned cat=home_storage_category(item);
    if(s_hs_wardrobe && (cat<2 || cat>4)) return 0;
    return item!=ITEM_EMPTY && (!s_hs_category || cat==s_hs_category);
}
static unsigned hs_capacity(void) {return home_storage_capacity(*(u16 *)(0x021DA9F8+0xE558+0x15A0)&7);}
static void hs_window_load(u16 *window) {
    unsigned i,n=0,skip=s_hs_bank*90,found=0,total=0;
    u16 *items=home_storage_items();
    for(i=0;i<s_hs_limit;i++) if(hs_matches(items[i])) total++;
    if(!s_hs_category && !s_hs_wardrobe) total=s_hs_limit;
    s_hs_banks=1;while(total>90) {s_hs_banks++;total-=90;}
    if(s_hs_bank>=s_hs_banks) {s_hs_bank=0;skip=0;}
    for(i=0;i<s_hs_limit;i++) if((!s_hs_category && !s_hs_wardrobe) || hs_matches(items[i])) {
        if(found++>=skip && n<90) {s_hs_mapping[n]=(u16)i;window[n++]=items[i];}
    }
    if(s_hs_category || s_hs_wardrobe) for(i=0;i<s_hs_limit && n<90;i++) if(items[i]==ITEM_EMPTY) {
        s_hs_mapping[n]=(u16)i;window[n++]=ITEM_EMPTY;
    }
    while(n<90) {s_hs_mapping[n]=0xFFFF;window[n++]=ITEM_EMPTY;}
}
static int hs_window_flush(const u16 *window) {
    unsigned i;
    if(s_hs_wardrobe) return 1;
    for(i=0;i<90;i++) if(s_hs_mapping[i]==0xFFFF && window[i]!=ITEM_EMPTY) return 0;
    for(i=0;i<90;i++) if(s_hs_mapping[i]!=0xFFFF) home_storage_items()[s_hs_mapping[i]]=window[i];
    home_storage_changed();return 1;
}
static const char *hs_label(unsigned n) {return (const char *)s_hs_resource+864+n*48;}
static unsigned hs_text(unsigned x,unsigned y,const char *text) {
    unsigned c,row,bit,w,address,shift;u8 *pixels=(u8 *)s_hs_canvas;const u8 *glyph;
    while(*text) {
        c=(u8)*text++;if(c<32 || c>127) c='?';glyph=s_hs_resource+(c-32)*9;w=glyph[0];
        if(x+w>256) break;
        for(row=0;row<8;row++) for(bit=0;bit<w;bit++) if(glyph[row+1]&(128>>bit)) {
            unsigned px=x+bit,py=y+row;
            address=((py>>3)*32+(px>>3))*32+(py&7)*4+(px&7)/2;shift=(px&1)*4;
            pixels[address]=(pixels[address]&~(15<<shift))|(2<<shift);
        }
        x+=w+1;
    }
    return x;
}
static unsigned hs_number(unsigned x,unsigned y,unsigned value) {
    char digits[6];unsigned n=0;
    do {unsigned q=0;while(value>=10) {value-=10;q++;}digits[n++]=(char)('0'+value);value=q;}while(value);
    while(n) {char one[2];one[0]=digits[--n];one[1]=0;x=hs_text(x,y,one);}return x;
}
static void hs_header(void) {
    unsigned i,x,used=0;u16 *palette=s_hs_palette;
    for(i=0;i<768;i++) s_hs_canvas[i]=0x11111111;
    hs_text(1,0,"<");hs_text(12,0,hs_label(s_hs_category));hs_text(122,0,">");
    hs_text(140,0,"<");x=hs_number(150,0,s_hs_bank+1);x=hs_text(x,0,"/");hs_number(x,0,s_hs_banks);hs_text(245,0,">");
    if(s_hs_action) {hs_text(2,8,hs_label(21));hs_text(176,8,hs_label(22));}
    else hs_text(2,8,hs_label(s_hs_wardrobe ? 14 : 13));
    if(s_hs_wardrobe) {
        for(i=256;i<512;i++) s_hs_canvas[i]=0x11111111;
        hs_text(2,8,hs_label(16));hs_text(88,8,hs_label(23));hs_text(133,8,hs_label(24));hs_text(196,8,hs_label(25));
    }
    if(!s_hs_wardrobe && !s_hs_action) {
        for(i=0;i<s_hs_limit;i++) if(home_storage_items()[i]!=ITEM_EMPTY) used++;
        x=hs_number(198,8,used);x=hs_text(x,8,"/");hs_number(x,8,s_hs_limit);
    }
    for(i=0;i<16;i++) palette[i]=0;palette[1]=0x6B7F;palette[2]=0x1550;
    HUI_FN(0x020B8978,int (*)(void *,const void *,int,int,int,int,const void *,int))(
        s_hs_task,s_hs_canvas,8,128,128,191,palette,15);
}
static int hs_local_player(void) {
    u8 *session=*(u8 **)0x020CC0C8;
    return session ? *(int *)(session+0x68) : 0;
}
static u16 *hs_worn(unsigned part) {
    static const u16 offsets[3]={0x220C,0x2210,0x220E};
    return (u16 *)(FN_PLAYER_RECORD_CURRENT()+offsets[part]);
}
static void hs_show_worn(unsigned part,u16 item) {
    u16 before=*hs_worn(part);
    if(!HUI_FN(0x02094988,int (*)(u16 *,int,int))(&item,part,hs_local_player())) {
        void *actor=(void *)FN_GET_PLAYER_ACTOR(4);
        if(actor) {
            if(part==0) {
                HUI_FN(0x02010124,void (*)(void *,u16 *))(actor,&item);
                HUI_FN(0x020100E0,void (*)(void *))(actor);
            } else if(part==1) HUI_FN(0x0200FE64,void (*)(void *,u16 *))(actor,&item);
            else {
                unsigned kind=HUI_FN(0x02010D70,unsigned (*)(void *))(actor);
                unsigned hair=HUI_FN(0x02010D5C,unsigned (*)(void *))(actor);
                HUI_FN(0x0200FB8C,void (*)(void *,u16 *,unsigned,unsigned,int))(actor,&item,kind,hair,0);
            }
        }
    }
    *hs_worn(part)=before; /* Only the model changes until Save. */
}
static void hs_wardrobe_begin(void) {
    unsigned i;u8 *record=FN_PLAYER_RECORD_CURRENT(),*actor=(u8 *)FN_GET_PLAYER_ACTOR(4);
    for(i=0;i<3;i++) {s_hs_selected[i]=0xFFFF;s_hs_original[i]=*hs_worn(i);}
    s_hs_tan=record[0x223D];s_hs_colors=record[0x1DD9];s_hs_skin_base=*(u16 *)0x021EF9C2;
    s_hs_yaw=actor ? *(u16 *)(actor+0x8E) : 0;s_hs_camera_mode=-1;
    {
        u8 *camera=*(u8 **)0x021C6450;
        if(camera && actor) {
            s_hs_camera_mode=*(int *)(camera+0x1F8);
            for(i=0;i<3;i++) *(s32 *)(camera+0x1CC+4*i)=*(s32 *)(actor+0x5C+4*i);
            *(s32 *)(camera+0x1D0)+=0x3000;camera[0x1CA]=0;
            HUI_FN(0x0203B870,int (*)(void *,int))(camera,2);
        }
    }
}
static void hs_wardrobe_end(int save) {
    unsigned i;u8 *record=FN_PLAYER_RECORD_CURRENT(),*actor=(u8 *)FN_GET_PLAYER_ACTOR(4);
    if(!save) {
        record[0x223D]=s_hs_tan;record[0x1DD9]=s_hs_colors;*(u16 *)0x021EF9C2=s_hs_skin_base;
        if(actor) body_colors_refresh((u32)actor,(s_hs_tan>>3)&7);
        for(i=0;i<3;i++) hs_show_worn(i,s_hs_original[i]);
    }
    if(actor) *(u16 *)(actor+0x8E)=s_hs_yaw;
    if(s_hs_camera_mode>=0 && *(void **)0x021C6450)
        HUI_FN(0x0203B870,int (*)(void *,int))(*(void **)0x021C6450,s_hs_camera_mode);
    s_hs_done=1;
}
static void hs_try_on(unsigned index) {
    unsigned cat;u16 item;
    if(index>=90 || s_hs_mapping[index]==0xFFFF) return;
    item=home_storage_items()[s_hs_mapping[index]];cat=home_storage_category(item);
    if(cat>=2 && cat<=4) {
        unsigned part=cat==2 ? 0 : cat==3 ? 2 : 1;
        s_hs_selected[part]=s_hs_mapping[index];hs_show_worn(part,item);
        if(cat==3 && item<=0x13C7) {s_hs_selected[1]=0xFFFE;hs_show_worn(1,ITEM_EMPTY);}
        if(cat==4) {
            u16 hat=s_hs_selected[2]<HS_ITEMS ? home_storage_items()[s_hs_selected[2]] : s_hs_original[2];
            if(hat>=0x13A8 && hat<=0x13C7) {s_hs_selected[2]=0xFFFE;hs_show_worn(2,ITEM_EMPTY);}
        }
        HUI_FN(0x02004100,void (*)(int))(0x25);
    }
}
static int hs_save_look(void) {
    unsigned i,stage=*(u16 *)(0x021DA9F8+0xE558+0x15A0)&7;u16 outfit[3];
    s_hs_saves++;
    for(i=0;i<3;i++) {
        outfit[i]=s_hs_original[i];
        if(s_hs_selected[i]!=0xFFFF && ((i==0 && (outfit[i]<0x11A8 || outfit[i]>0x12A7)) ||
           (i==2 && outfit[i]>=0x1429 && outfit[i]<=0x1430))) outfit[i]=ITEM_EMPTY;
    }
    if(!home_wardrobe_apply(s_hs_selected,outfit,stage)) {HUI_FN(0x02004100,void (*)(int))(0x2B);return 0;}
    for(i=0;i<3;i++) if(s_hs_selected[i]!=0xFFFF)
        HUI_FN(0x02094988,int (*)(u16 *,int,int))(&outfit[i],i,hs_local_player());
    s_hs_saved_shirt=*hs_worn(0);
    hs_wardrobe_end(1);return 1;
}
void hook_home_storage_load(const u16 *legacy,u16 *window,unsigned size) {
    unsigned i;char path[]="menu/inventory/hsENG.bin";const char *language;
    s_hs_scene=(u8 *)window-0x2414;s_hs_ticks=0;
    s_hs_bank=s_hs_category=0;s_hs_ui=home_storage_open();s_hs_limit=hs_capacity();
    s_hs_wardrobe=s_hs_ui && inventory_extra_mode()!=17;s_hs_done=s_hs_action=0;
    if(s_hs_ui) {
        HUI_FN(0x020B8ACC,void (*)(void *))(s_hs_task);
        language=HUI_FN(0x020661A0,const char *(*)(void))();for(i=0;i<3;i++) path[17+i]=language[8+i];
        for(i=0;i<23;i++) s_hs_path[i]=path[i];
        s_hs_read=HUI_FN(0x02064458,int (*)(const char *,void *,int))(path,s_hs_resource,sizeof(s_hs_resource));
        if(s_hs_wardrobe) {s_hs_category=2;hs_wardrobe_begin();}
        hs_window_load(window);
    } else for(i=0;i<size/2;i++) window[i]=legacy[i];
}
void hook_home_storage_copyback(const u16 *window,u16 *legacy,unsigned size) {
    unsigned i;
    if(s_hs_ui) {
        if(!hs_window_flush(window)) return;
        for(i=0;i<90;i++) legacy[i]=home_storage_items()[i];
    } else for(i=0;i<size/2;i++) legacy[i]=window[i];
}
static void hs_preview(u8 *scene) {
    unsigned cursor=scene[0x24D1];u16 item=ITEM_EMPTY;
    u8 *preview=HUI_FN(0x022390FC,u8 *(*)(void))();
    if(s_hs_wardrobe) {
        u8 *actor=(u8 *)FN_GET_PLAYER_ACTOR(4);if(actor) *(u16 *)(actor+0x8E)+=0x80;return;
    }
    if(scene[0x24CB]) item=*(u16 *)(scene+0x24C8);
    else if(cursor>=15 && cursor<30) item=WINDOW(scene)[scene[0x24D6]*15+cursor-15];
    if(item==ITEM_EMPTY) HUI_FN(0x02239124,void (*)(void *))(preview);
    else {
        u8 *object;
        if(item>=0x1100 && item<=0x1187) {
            if(HUI_FN(0x020E96A4,unsigned (*)(u32,int))(*(u32 *)0x021F7ECC,4)<0x8000) return;
            HUI_FN(0x02239308,void (*)(void *))(preview);
        }
        HUI_FN(0x0223914C,int (*)(void *,u16 *))(preview,&item);
        object=*(u8 **)(preview+4*(preview[12]&1));if(object) *(u16 *)(object+0x8E)+=0x100;
    }
}
void hook_home_storage_close(u8 *scene,int delay) {
    if(s_hs_ui && !hs_window_flush(WINDOW(scene))) {HUI_FN(0x02004100,void (*)(int))(0x2B);return;}
    if(s_hs_wardrobe && !s_hs_done) hs_wardrobe_end(0);
    if(s_hs_ui) HUI_FN(0x020B8CA4,void (*)(void *))(s_hs_task);
    if(s_hs_ui) HUI_FN(0x02239124,void (*)(void *))(HUI_FN(0x022390FC,void *(*)(void))());
    s_hs_done=1;s_hs_action=0;
    inventory_storage_leaving();HUI_FN(0x02298B00,void (*)(u8 *,int))(scene,delay);
}
int hook_home_storage_frame(u8 *scene) {
    unsigned pressed=PAD_PRESSED,x=PX,y=PY;int change=0,direction=1,result;
    s_hs_ticks++;
    if(!s_hs_ui || s_hs_done) return HUI_FN(0x0229AC00,int (*)(u8 *))(scene);
    if(!scene[0x24CB]) {
        if(((pressed&KEY_B) && !s_hs_action) || (PEN && x>=200 && x<=248 && y>=104 && y<=120)) {
            hook_home_storage_close(scene,0);return 1;
        }
        if((pressed&KEY_X) || (PEN && y<8 && x<134)) {change=1;direction=x<12 && PEN ? -1 : 1;}
        else if(((PAD_HELD&KEY_SELECT) && (pressed&(KEY_L|KEY_R))) || (PEN && y<8 && x>=134)) {
            change=2;direction=(pressed&KEY_L) || (PEN && x<165) ? -1 : 1;
        }
        if(change && hs_window_flush(WINDOW(scene))) {
            s_hs_action=0;
            if(change==1) {
                if(s_hs_wardrobe) s_hs_category=s_hs_category==4 ? 2 : s_hs_category+1;
                else s_hs_category=direction<0 ? (s_hs_category ? s_hs_category-1 : 12) : (s_hs_category==12 ? 0 : s_hs_category+1);
                s_hs_bank=0;
            } else s_hs_bank=direction<0 ? (s_hs_bank ? s_hs_bank-1 : s_hs_banks-1) : (s_hs_bank+1==s_hs_banks ? 0 : s_hs_bank+1);
            hs_window_load(WINDOW(scene));scene[0x24D6]=0;
            HUI_FN(0x0229A644,void (*)(u8 *))(scene);
            hs_header();return 1;
        }
        if(!s_hs_wardrobe && s_hs_action) {
            if(pressed&KEY_B) s_hs_action=0;
            else if((pressed&KEY_A) || (PEN && y>=8 && y<16 && x<176)) {
                int to=HUI_FN(0x02299B4C,int (*)(u8 *))(scene);
                if(to<15) {HUI_FN(0x02299B6C,void (*)(u8 *,int,int))(scene,scene[0x24D1],to);s_hs_action=0;}
                else HUI_FN(0x02004100,void (*)(int))(0x2B);
            }
            if(PEN && y>=104 && x>=200) {
                s_hs_action=0;hook_home_storage_close(scene,0);return 1;
            }
            hs_preview(scene);hs_header();return 1;
        }
        if(!s_hs_wardrobe && ((pressed&KEY_A) || PEN)) {
            int place=scene[0x24D1];
            if(PEN) place=HUI_FN(0x02299A1C,int (*)(u8 *,int,int,int))(scene,x,y,1);
            if(place>=15 && place<30 && WINDOW(scene)[scene[0x24D6]*15+place-15]!=ITEM_EMPTY) {
                scene[0x24D1]=(u8)place;s_hs_action=1;hs_preview(scene);hs_header();return 1;
            }
        }
        if(s_hs_wardrobe) {
            int place=scene[0x24D1];
            if((pressed&KEY_START) || (PEN && y>=8 && y<16 && x<80)) {if(hs_save_look()) hook_home_storage_close(scene,0);return 1;}
            if((pressed&KEY_SELECT) || (PEN && y>=8 && y<16 && x>=80 && x<128)) {look_change(((FN_PLAYER_RECORD_CURRENT()[0x223D]>>3)&7)==7 ? 4 : 1);hs_header();return 1;}
            if((pressed&KEY_L) || (PEN && y>=8 && y<16 && x>=128 && x<192)) {look_change(2);hs_header();return 1;}
            if((pressed&KEY_R) || (PEN && y>=8 && y<16 && x>=192)) {look_change(3);hs_header();return 1;}
            if(PEN) place=HUI_FN(0x02299A1C,int (*)(u8 *,int,int,int))(scene,x,y,1);
            if((pressed&KEY_Y) && (s_hs_category==3 || s_hs_category==4)) {
                unsigned part=s_hs_category==3 ? 2 : 1;s_hs_selected[part]=0xFFFE;hs_show_worn(part,ITEM_EMPTY);hs_header();return 1;
            }
            if(pressed&KEY_Y) {hs_header();return 1;}
            if((pressed&KEY_A) || PEN) {
                if(place>=15 && place<30) {scene[0x24D1]=(u8)place;hs_try_on(scene[0x24D6]*15+place-15);hs_header();return 1;}
                if(place<15) {hs_header();return 1;}
            }
        }
    }
    result=HUI_FN(0x0229AC00,int (*)(u8 *))(scene);
    if(!s_hs_done) {hs_preview(scene);hs_header();}return result;
}

void hook_home_storage_parent_mode(void *parent,int mode,int delay) {
    if(inventory_extra_mode()!=17) HUI_FN(0x022958A4,void (*)(void *,int,int))(parent,mode,delay);
}

int hook_home_storage_draw(u8 *scene) {
    int result;
    s_hs_draws++;s_hs_draw_phase=scene[0x8F];
    if(s_hs_ui && !s_hs_done && s_hs_ticks) {
        unsigned col;u16 obj[4]={0x4000,0x8000,0,0};
        hs_header();
        for(col=0;col<8;col++) {
            obj[2]=(u16)(0xF080+col*4);
            HUI_FN(0x02088AD0,int (*)(int,const void *,int,int,int,int,const void *))(
                1,obj,col*32,0,-1,0,0);
        }
    }
    result=HUI_FN(0x0229AE6C,int (*)(u8 *))(scene);
    return result;
}
