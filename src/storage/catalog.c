/* Home storage borrows Nook's native order-catalog scene, not its purchase path. */
#include "heap/eu_home_storage.h"
#include "ftr_shared.h"
int inventory_extra_mode(void);
void inventory_catalog_leaving(void);
void inventory_storage_leaving(void);
void hook_inventory_child_closed(u8 *);
#define CF(a,t) ((t)((a)|1))
#define U16(p,o) (*(u16 *)((p)+(o)))
static u16 list[2032];
typedef char WardrobeRowsFit[(HS_ITEMS+POCKET_SLOTS+3+1 <= sizeof(list)/sizeof(list[0])) ? 1 : -1];
static unsigned loaded=255,limit,total;
static char wc_labels[160];
int home_wardrobe_mode(int);
static u8 wc_ready;
static int wardrobe(void) {return wc_ready || home_wardrobe_mode(-1)!=0;}
static int active(void) {return inventory_extra_mode()==17 || wardrobe();}
#include "storage/wardrobe_catalog.h"
static unsigned category(u16 v) {
 if((v>=0x450C && v<=0x45DB) || (v>=0x12B0 && v<=0x131F)) return 8;
 if(v>=0x45DC && v<=0x47D7) return 7;
 if(v>=0x3000 && v<0x5000) return 0;
 if(v>=0x1100 && v<=0x1143) return 1;
 if(v>=0x1144 && v<=0x1187) return 2;
 if(v>=0x11A8 && v<=0x12A7) return 3;
 if(v>=0x1498 && v<0x14B8) return 4;
 if(v>=0x13A8 && v<=0x1491) return 5;
 return 6;
}
static void collect(u8 *s) {
 unsigned i,c;u16 *items=home_storage_items();
 for(i=0;i<9;i++) U16(s,0xC4+2*i)=U16(s,0xD6+2*i)=0;
 total=0;for(i=0;i<limit;i++) if(items[i]!=ITEM_EMPTY) {c=category(items[i]);U16(s,0xC4+2*c)++;total++;}
 for(i=0;i<9;i++) U16(s,0xD6+2*i)=limit;
 if(wardrobe()) wc_counts(s);
 loaded=255;wc_rows=0;
}
u16 *hook_storage_catalog_item(u8 *s,int row) {
 unsigned i,n=0,c=s[0xBC];u16 *items;
 if(!active()) return CF(0x022998DC,u16 *(*)(u8 *,int))(s,row);
 if(loaded!=c) {
  items=home_storage_items();
  if(!items) {list[2020]=ITEM_EMPTY;return list+2020;}
  if(wardrobe()) n=wc_list(c);
  else for(i=0;i<limit;i++) if(items[i]!=ITEM_EMPTY && category(items[i])==c) list[n++]=items[i];
  while(n<2032) list[n++]=ITEM_EMPTY;loaded=c;
 }
 return list+(row<0 ? 0 : row<2020 ? row : 2020);
}
void hook_storage_catalog_setup(u8 *s) {
 if(active()) {limit=total=wc_rows=0;loaded=255;}
 CF(0x0229AD18,void (*)(u8 *))(s);
 if(active() && home_storage_open()) {
 unsigned i;char path[]="menu/inventory/wcENG.bin";
 const char *lang=CF(0x020661A0,const char *(*)(void))();
 if(wardrobe()) wc_begin();
 limit=home_storage_capacity(*(u16 *)(0x021DA9F8+0xE558+0x15A0)&7);collect(s);
 for(i=0;i<3;i++) path[17+i]=lang[8+i];
 CF(0x02064458,int (*)(const char *,void *,int))(path,wc_labels,160);
 }
}

int hook_storage_catalog_pick(u8 *s,int c,int row) {
 int changed;u16 *item;
 if(!active()) return CF(0x02299378,int (*)(u8 *,int,int))(s,c,row);
 changed=s[0xBE]!=c || (s16)U16(s,0xB8)!=row;s[0xBE]=(u8)c;U16(s,0xB8)=(u16)row;
 if(wardrobe()) {
  if(row>=0 && s[0xBC]<9) {hook_storage_catalog_item(s,row);wc_try(s[0xBC],row);}
  U16(s,0xB6)|=0x2E;s[0xBF]=5;return changed;
 }
 if(row<0) {U16(s,0xB6)&=~0x60;s[0xBF]=6;CF(0x02239124,void (*)(void *))(CF(0x022390FC,void *(*)(void))());}
 else {U16(s,0xB6)|=0x60;s[0xBF]=5;item=hook_storage_catalog_item(s,row);CF(0x0223914C,void (*)(void *,const u16 *))(CF(0x022390FC,void *(*)(void))(),item);}
 U16(s,0xB6)|=0x0E;return changed;
}
void hook_storage_catalog_order(u8 *s) {
 unsigned i,p;u16 value,*items,*pockets;int row=(s16)U16(s,0xB8);
 if(!active()) {CF(0x0229A3EC,void (*)(u8 *))(s);return;}
 if(!home_storage_items()) return;
 if(wardrobe()) {wc_confirm(s);return;}
 if(row<0) return;value=*hook_storage_catalog_item(s,row);if(value==ITEM_EMPTY) return;
 pockets=(u16 *)(FN_PLAYER_RECORD_CURRENT()+0x1B22);
 for(p=0;p<POCKET_SLOTS;p++) if(pockets[p]==ITEM_EMPTY &&
   !((*(u32 *)(FN_PLAYER_RECORD_CURRENT()+PREC_POCKET_FLAGS)>>(2*p))&3)) break;
 if(p==15) {CF(0x02004100,void (*)(int))(0x2B);return;}
 items=home_storage_items();for(i=0;i<limit;i++) if(items[i]==value) break;
 if(i==limit) return;pockets[p]=value;items[i]=ITEM_EMPTY;home_storage_changed();
 collect(s);hook_storage_catalog_pick(s,s[0xBC],-1);
 CF(0x02299864,void (*)(u8 *))(s); /* Rebuild the native list screen. */
 CF(0x0229976C,void (*)(u8 *,int))(s,0); /* Clamp scroll after removal. */
 CF(0x02004100,void (*)(int))(0x0C);
}
void hook_storage_catalog_message(u8 *s,int msg,int x,int y,unsigned color,int centered) {
 if(active() && msg==0xB8) msg=0xF8;
 CF(0x02299F0C,void (*)(u8 *,int,int,int,unsigned,int))(s,msg,x,y,color,centered);
}
void hook_storage_catalog_parent(void *parent,int mode,int delay) {
 if(!active()) CF(0x022958A4,void (*)(void *,int,int))(parent,mode,delay);
}
void hook_storage_catalog_closed(u8 *parent) {
 if(wardrobe()) {wc_end(0);home_wardrobe_mode(0);inventory_catalog_leaving();hook_inventory_child_closed(parent);}
 else if(active()) {inventory_catalog_leaving();hook_inventory_child_closed(parent);}
 else CF(0x0229581C,void (*)(u8 *))(parent);
}

void hook_storage_catalog_counts(u8 *s) {
 unsigned cat=s[0xBC],count;
 if(!active() || cat>=9) {CF(0x02299F98,void (*)(u8 *))(s);return;}
 count=U16(s,0xC4+2*cat);U16(s,0xC4+2*cat)=(u16)total;
 CF(0x02299F98,void (*)(u8 *))(s);
 U16(s,0xC4+2*cat)=(u16)count;
 CF(0x02299F50,void (*)(u8 *,int))(s,count);
}

int hook_storage_catalog_draw(u8 *s) {
 int result=CF(0x0229B220,int (*)(u8 *))(s);
 if(active() && wardrobe()) wc_frame();
 return result;
}
void hook_storage_catalog_category(u8 *s,int c) {
 if(wardrobe() && c<3) c=s[0xBC]==3 ? 8 : 3;
 CF(0x02299E18,void (*)(u8 *,int))(s,c);
}
int hook_storage_catalog_name(void *text,const u16 *item) {
 if(wardrobe() && *item>=0xF000 && *item<0xF100) {
  char name[48];char number[3];unsigned i=0,j,n=*item&15,c=(*item>>4)&15;const char *lang=CF(0x020661A0,const char *(*)(void))(),*label;
  label=wc_labels+(c==9 ? 128 : c==7 ? 0 : c==4 ? 32 : 64);
  while(i<31 && *label) name[i++]=*label++;
  if(c==9) {name[i]=0;CF(0x020627DC,void (*)(void *,const char *))(text,name);return 1;}
  name[i++]=32;
  n++;j=0;if(n>=10) {number[j++]='1';n-=10;}number[j++]=(char)('0'+n);number[j]=0;
  for(n=0;number[n];n++) name[i++]=number[n];name[i]=0;
  CF(0x020627DC,void (*)(void *,const char *))(text,name);return 1;
 }
 return CF(0x02062808,int (*)(void *,const u16 *))(text,item);
}
int hook_storage_catalog_tab_draw(int screen,const void *obj,int x,int y,int a,int b,const void *c) {
 unsigned cat=(*(u32 *)0x0229B470+136-(u32)obj)/16;
 if(wardrobe() && cat<3) return 0;
 return CF(0x02088AD0,int (*)(int,const void *,int,int,int,int,const void *))(screen,obj,x,y,a,b,c);
}

int hook_storage_catalog_cart(int a,const void *b,int c,int d,int e,int f,int g,int h,int i,int j,int k,int l) {
 return CF(0x02088210,int (*)(int,const void *,int,int,int,int,int,int,int,int,int,int))(a,b,c,d,e,f,g,h,i,j,k,l);
}
