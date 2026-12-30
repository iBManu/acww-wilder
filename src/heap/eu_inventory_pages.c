/* Two extra inventory pages use the native bulletin-paper child scene. */
#include "acww.h"
#include "heap/eu_home_storage.h"
#define IP_FN(a,t) ((t)((a)|1))
static u8 *s_inventory_parent;
static unsigned s_inventory_extra;
int home_wardrobe_mode(int);

int inventory_extra_mode(void) { return s_inventory_extra; }
unsigned hook_inventory_closed(u8 *parent) {
    unsigned tab=parent[0x93];
    if(tab==7) {
        home_wardrobe_mode(0);
        if(!parent[0x97]) {
            IP_FN(0x0206E364,void (*)(void))();
            IP_FN(0x022958CC,void (*)(u8 *))(parent);
        }
    } else if(tab<=17) parent[0x8D]=1;
    return tab;
}

int hook_inventory_touch(void) {
    unsigned x=*(volatile u8 *)0x021F2C98,y=*(volatile u8 *)0x021F2C94;
    if (!*(volatile u8 *)0x021F7E18 || !*(volatile u8 *)0x021F7E1C || y>17) return -1;
    if(x<53) return y>=1 && x>=1 && x<50 && x!=25 ? (x<25 ? (home_storage_is_home() ? 17 : -1) : 16) : -1;
    if(y>16) return -1;
    x-=53;
    {unsigned place=0;while(x>=25) {x-=25;place++;}return place<7 ? place : 7;}
}
unsigned hook_inventory_next(unsigned tab) {
    *(volatile u8 *)0x02295EE0=10;
    return tab==6 ? (home_storage_is_home() ? 17 : 16) : tab==17 ? 16 : tab==16 ? 0 : tab<6 ? tab+1 : 0;
}
unsigned hook_inventory_previous(unsigned tab) {
    *(volatile u8 *)0x02295EE0=10;
    return tab==0 ? 16 : tab==16 ? (home_storage_is_home() ? 17 : 6) : tab==17 ? 6 : tab<=6 ? tab-1 : 6;
}
void hook_inventory_request(u8 *parent) {
    unsigned tab=parent[0x93];
    if(home_wardrobe_mode(-1)==1 && tab==0) {parent[0x93]=17;tab=17;}
    if(tab==17 && !home_storage_is_home()) {
        IP_FN(0x0229594C,void (*)(u8 *,unsigned))(parent,0);return;
    }
    if(tab==16 || tab==17) {
        if(*(volatile u8 *)0x02295EE0) return;
        IP_FN(0x02004100,void (*)(int))(3);
        s_inventory_parent=parent;s_inventory_extra=tab;
        parent[0x95]=0;parent[0x8D]=0;
        IP_FN(0x0206F3E0,void (*)(int))(tab==17 ? 0x23 : 0xB);
        if(tab==17) IP_FN(0x0206F06C,void (*)(int))(0x3E);
    } else IP_FN(0x022957EC,void (*)(u8 *))(parent);
}
void hook_inventory_child_closed(u8 *parent) {
    if(s_inventory_extra && parent==s_inventory_parent) {
        s_inventory_extra=0;s_inventory_parent=0;
        if(parent[0x93]==16 || parent[0x93]==17) parent[0x8D]=1;
        else IP_FN(0x022958EC,int (*)(u8 *))(parent);
    } else IP_FN(0x0229581C,void (*)(u8 *))(parent);
}
/* The paper closes through its own wipe; it must never call MenuDispatch's
 * mode setter with a MenuTabs parent. B/X closes the inventory as usual. */
int inventory_extra_input(u8 *paper) {
    int tab=-1;
    if(!s_inventory_extra || !s_inventory_parent) return 0;
    if(PAD_PRESSED&(KEY_B|KEY_X)) tab=7;
    else if(*(volatile u8 *)0x021F7E18 && *(volatile u8 *)0x021F7E1C &&
            *(volatile u8 *)0x021F2C94>=164 && *(volatile u8 *)0x021F2C94<=180 &&
            *(volatile u8 *)0x021F2C98>=152) tab=7;
    else tab=hook_inventory_touch();
    if(tab<0 || (unsigned)tab==s_inventory_extra) return 0;
    IP_FN(0x0229594C,void (*)(u8 *,unsigned))(s_inventory_parent,tab);
    paper[0x8F]=5;
    return 1;
}
static u32 inventory_icon_signature(const u8 *parent) {
 unsigned i,row,j;u32 hash=0;
 for(i=0;i<2;i++) for(row=0;row<2;row++) {
  const u32 *p=(const u32 *)(parent+0x144+(24+4*i+32*row)*32);
  for(j=0;j<24;j++) hash=hash*33+p[j];
 }
 return hash;
}
int hook_inventory_draw(u8 *parent) {
    /* Native OAM submission reads words: u16 arrays may be only halfword-aligned. */
    static const u32 icons[4][2]={
        {(0x419Du<<16)|0x00A0,0xE098}, {(0x01ADu<<16)|0x80A0,0xE09A},
        {(0x4183u<<16)|0x00A0,0xE09C}, {(0x0193u<<16)|0x80A0,0xE09E}
    };
    static const char *const files[4]={"menu/tag/calendar1.bin","menu/tag/calendar2.bin",
        "menu/tag/storage1.bin","menu/tag/storage2.bin"};
    static u16 extra_palette[16];
    static u8 *loaded_parent;
    static unsigned loaded_tab=255;
    static u32 loaded_signature;
    int i,result=IP_FN(0x02295C08,int (*)(u8 *))(parent);
    if(result && (loaded_parent!=parent || loaded_tab!=parent[0x93] || loaded_signature!=inventory_icon_signature(parent))) {
        u8 tile[192];unsigned row,j;
        for(i=0;i<2;i++) if(IP_FN(0x02064458,int (*)(const char *,void *,int))(
                files[2*i+(parent[0x93]==16+i ? (i==0 ? 1 : 0) : (i==0 ? 0 : 1))],tile,192)==192)
            for(row=0;row<2;row++) for(j=0;j<96;j++)
                parent[0x144+(24+4*i+32*row)*32+j]=tile[row*96+j];
        IP_FN(0x020B8BE8,void (*)(void *,const void *,int,int,int,int))(
            parent+0x9C,parent+0x144,8,0x80,0x80,0xBF);
        IP_FN(0x02064458,int (*)(const char *,void *,int))("menu/tag/extra.bpl",extra_palette,32);
        loaded_parent=parent;loaded_tab=parent[0x93];loaded_signature=inventory_icon_signature(parent);
    }
    if(result) IP_FN(0x02002580,int (*)(void *,int,int,int,int))(extra_palette,8,14,14,14);
    if(result) for(i=0;i<(home_storage_is_home() ? 4 : 2);i++)
        IP_FN(0x02088AD0,void (*)(int,const void *,int,int,int,int,void *))(
            1,icons[i],i<2 ? 125 : 126,81+parent[0x92],-1,2,0);
    return result;
}

void inventory_storage_leaving(void) {
    if(s_inventory_extra==17 && s_inventory_parent)
        IP_FN(0x0229594C,void (*)(u8 *,unsigned))(s_inventory_parent,7);
}

void inventory_catalog_leaving(void) {
    if(s_inventory_extra==17 && s_inventory_parent)
        IP_FN(0x0229594C,void (*)(u8 *,unsigned))(s_inventory_parent,0);
}

/* Wardrobes request the catalog overlay; their draft lives only while it is open. */
static int s_catalog_wardrobe;
int home_wardrobe_mode(int value) {if(value>=0) s_catalog_wardrobe=value;return s_catalog_wardrobe;}
int hook_home_wardrobe_open(unsigned mode) {
 if(mode==0x22 && home_storage_is_home()) {s_catalog_wardrobe=1;mode=0;}
 return IP_FN(0x0206EFCC,int (*)(unsigned))(mode);
}
int hook_home_menu_start(int group) {
 return IP_FN(0x0206F420,int (*)(int))(group==9 && s_catalog_wardrobe==1 ? 0 : group);
}
void hook_home_menu_mode(unsigned mode) {
 if(mode==0x22 && home_storage_is_home()) {
  s_catalog_wardrobe=1;mode=0;
  if(*(volatile u8 *)0x020DEAE0==2 && (*(volatile u8 *)0x020DEAE1==9 || *(volatile u8 *)0x020DEAE1==0x13)) *(volatile u8 *)0x020DEAE1=0;
 }
 *(volatile u8 *)0x021CEB58=(u8)mode;
}
int hook_home_menu_request(int group) {
 return IP_FN(0x0206F3E0,int (*)(int))((group==9 || group==0x13) && s_catalog_wardrobe==1 ? 0 : group);
}

void hook_wardrobe_camera(u8 *camera,void *target) {
 IP_FN(0x022434E4,void (*)(void *,void *))(camera,target);
 if(s_catalog_wardrobe==2 && !target) {
  u8 *actor=(u8 *)FN_GET_PLAYER_ACTOR(4);unsigned i;
  *(s32 *)(camera+0x100)=0x6000;
  if(actor) {for(i=0;i<3;i++) *(s32 *)(camera+0x110+4*i)=*(s32 *)(actor+0x5C+4*i);*(s32 *)(camera+0x114)+=0x1000;}
 }
}
void hook_wardrobe_floor_item(void *ctx,unsigned item,const void *pos,const void *scale,int a,int b,int c) {
 if(s_catalog_wardrobe!=2) IP_FN(0x0222FE28,void (*)(void *,unsigned,const void *,const void *,int,int,int))(ctx,item,pos,scale,a,b,c);
}

void hook_wardrobe_floor_icon(void *ctx,unsigned icon,const void *pos,const void *scale,int a,int b,int c) {
 if(s_catalog_wardrobe!=2) IP_FN(0x0222FE80,void (*)(void *,unsigned,const void *,const void *,int,int,int))(ctx,icon,pos,scale,a,b,c);
}
