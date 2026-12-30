/* Draft outfit shared by all catalog categories; committed as one exchange. */
void look_change(int);
void body_colors_refresh(u32,u32);
static u16 wc_selected[3],wc_original[3],wc_yaw,wc_base;
static u8 wc_tan,wc_colors;
static int wc_camera=-1;
static u32 wc_background,wc_camera_state[128];
static u8 *wc_saved_camera;
static unsigned wc_rows,wc_category;
static u16 *wc_worn(unsigned part) {
 static const u16 offsets[3]={0x220C,0x2210,0x220E};
 return (u16 *)(FN_PLAYER_RECORD_CURRENT()+offsets[part]);
}
static int wc_player(void) {u8 *s=*(u8 **)0x020CC0C8;return s ? *(int *)(s+0x68) : 0;}
static unsigned wc_cat(u16 code) {
 if(code>=0x11A8 && code<=0x12A7) return 3;
 if(code>=0x13A8 && code<=0x1428) return 5;
 if(code>=0x1431 && code<=0x1491) return 6;
 return 0;
}
static u16 wc_item(unsigned slot) {
 u8 *r;
 if(slot<HS_ITEMS) return home_storage_items()[slot];
 slot-=HS_ITEMS;
 if(slot>=POCKET_SLOTS || !(r=FN_PLAYER_RECORD_CURRENT()) ||
    ((*(u32 *)(r+PREC_POCKET_FLAGS)>>(slot*2))&3)) return ITEM_EMPTY;
 return ((u16 *)(r+PREC_POCKET_ITEMS))[slot];
}
static void wc_counts(u8 *s) {
 unsigned c,i;
 for(c=0;c<9;c++) U16(s,0xC4+2*c)=0;
 for(i=0;i<limit;i++) {c=wc_cat(home_storage_items()[i]);if(c) U16(s,0xC4+2*c)++;}
 for(i=0;i<15;i++) {c=wc_cat(wc_item(HS_ITEMS+i));if(c) U16(s,0xC4+2*c)++;}
 for(i=0;i<3;i++) {c=wc_cat(wc_original[i]);if(c) U16(s,0xC4+2*c)++;}
 U16(s,0xCE)++;U16(s,0xD0)++;
 U16(s,0xCC)=12;U16(s,0xD2)=8;U16(s,0xD4)=11;
}
static unsigned wc_build(unsigned c) {
 unsigned i,n=0;
 if(c<3 || c>8) return 0;
 if(c==4 || c==7 || c==8) {unsigned count=c==4 ? 12 : c==7 ? 8 : 11;for(i=0;i<count;i++) list[n++]=(u16)(0xF000+c*16+i);return n;}
 if(c==5 || c==6) list[n++]=0xF090;
 for(i=0;i<3;i++) if(wc_cat(wc_original[i])==c) list[n++]=wc_original[i];
 for(i=0;i<limit;i++) if(wc_cat(home_storage_items()[i])==c) list[n++]=home_storage_items()[i];
 for(i=0;i<15;i++) if(wc_cat(wc_item(HS_ITEMS+i))==c) list[n++]=wc_item(HS_ITEMS+i);
 return n;
}
static unsigned wc_list(unsigned c) {
 wc_category=c;
 wc_rows=wc_build(c);
 return wc_rows;
}
static void wc_show(unsigned part,u16 item) {
    u16 before=*wc_worn(part);
    CF(0x02094988,int (*)(u16 *,int,int))(&item,part,wc_player());
    /* The saved code is deliberately unchanged during preview. The native
     * wear API can therefore skip an equal-code restore while the actor still
     * displays the draft. Always refresh its model explicitly as well. */
    {
        void *actor=(void *)FN_GET_PLAYER_ACTOR(4);
        if(actor) {
            if(part==0) {
                CF(0x02010124,void (*)(void *,u16 *))(actor,&item);
                CF(0x020100E0,void (*)(void *))(actor);
            } else if(part==1) CF(0x0200FE64,void (*)(void *,u16 *))(actor,&item);
            else {
                unsigned kind=CF(0x02010D70,unsigned (*)(void *))(actor);
                unsigned hair=CF(0x02010D5C,unsigned (*)(void *))(actor);
                CF(0x0200FB8C,void (*)(void *,u16 *,unsigned,unsigned,int))(actor,&item,kind,hair,0);
            }
        }
    }
    *wc_worn(part)=before; /* Only the model changes until Save. */
}
static void wc_baseline(void) {
 unsigned i;u8 *r=FN_PLAYER_RECORD_CURRENT();
 for(i=0;i<3;i++) {wc_selected[i]=0xFFFF;wc_original[i]=*wc_worn(i);}
 wc_tan=r[0x223D];wc_colors=r[0x1DD9];wc_base=*(u16 *)0x021EF9C2;
}
static void wc_begin(void) {
 unsigned i;u8 *actor=(u8 *)FN_GET_PLAYER_ACTOR(4),*camera=*(u8 **)0x021C6450;
 wc_baseline();wc_ready=1;home_wardrobe_mode(2);wc_camera=-1;wc_saved_camera=camera;
 CF(0x02239124,void (*)(void *))(CF(0x022390FC,void *(*)(void))());
 wc_yaw=actor ? *(u16 *)(actor+0x8E) : 0;
 wc_background=*(volatile u32 *)0x04000350;
 if(camera && actor) {
  wc_camera=*(int *)(camera+0x1F8);
  for(i=0;i<128;i++) wc_camera_state[i]=((u32 *)camera)[i];
  for(i=0;i<3;i++) *(s32 *)(camera+0x1CC+4*i)=*(s32 *)(actor+0x5C+4*i);
  *(s32 *)(camera+0x1D0)+=0x1000;camera[0x1CA]=0;
  CF(0x0203B870,int (*)(void *,int))(camera,2);
  CF(0x0203ADDC,int (*)(void *))(camera);
 }

}
static void wc_frame(void) {u8 *actor=(u8 *)FN_GET_PLAYER_ACTOR(4);if(wc_ready && actor) {home_wardrobe_mode(2);*(u16 *)(actor+0x8E)+=0x80;
 *(volatile u32 *)0x04000350=0x001F7BDE;
 if(*(void **)0x021C6450) CF(0x0203AD80,int (*)(void *))(*(void **)0x021C6450);
}}
static void wc_end(int save) {
 unsigned i;u8 *r=FN_PLAYER_RECORD_CURRENT(),*actor=(u8 *)FN_GET_PLAYER_ACTOR(4);
 if(!wc_ready) return;
 if(!save) {
  look_change(4);for(i=0;i<((wc_tan>>3)&7);i++) look_change(1);
  r[0x223D]=wc_tan;r[0x1DD9]=wc_colors;*(u16 *)0x021EF9C2=wc_base;
  if(actor) body_colors_refresh((u32)actor,(wc_tan>>3)&7);
  for(i=0;i<3;i++) wc_show(i,wc_original[i]);
 }
 if(actor) *(u16 *)(actor+0x8E)=wc_yaw;
 if(wc_camera>=0 && wc_saved_camera && *(u8 **)0x021C6450==wc_saved_camera)
  for(i=0;i<128;i++) ((u32 *)*(void **)0x021C6450)[i]=wc_camera_state[i];
 *(volatile u32 *)0x04000350=wc_background;
 wc_ready=0;
}
static void wc_try(unsigned c,int row) {
 unsigned i,part;u16 value;u8 *r=FN_PLAYER_RECORD_CURRENT();
 if(!r || c!=wc_category || (unsigned)row>=wc_rows || (unsigned)row>=sizeof(list)/sizeof(list[0])) return;
 value=list[row];
 if(value==ITEM_EMPTY) return;
 if(value>=0xF000) {
  unsigned n=value&15;
  if(value==0xF090) {part=c==5 ? 2 : 1;wc_selected[part]=0xFFFE;wc_show(part,ITEM_EMPTY);}
  else if(c==7) {look_change(4);for(i=0;i<n;i++) look_change(1);}
  else {unsigned current=c==4 ? r[0x1DD9]&15 : r[0x1DD9]>>4,count=c==4 ? 12 : 11;
   if(current>=count) current=0;
   n=n+count-current;while(n>=count) n-=count;
   for(i=0;i<n;i++) look_change(c==4 ? 2 : 3);}
  if(value!=0xF090) for(i=0;i<3;i++) {
   u16 selected=wc_selected[i];
   wc_show(i,selected==0xFFFF ? wc_original[i] : selected==0xFFFE ? ITEM_EMPTY : wc_item(selected));
  }
 } else {
  part=c==3 ? 0 : c==5 ? 2 : 1;
  if(row==(c==5 || c==6 ? 1 : 0) && value==wc_original[part] && wc_cat(value)==c) {
   wc_selected[part]=0xFFFF;wc_show(part,value);
  } else {
  for(i=0;i<limit;i++) if(home_storage_items()[i]==value) break;
  if(i==limit) {for(i=0;i<15;i++) if(wc_item(HS_ITEMS+i)==value) break;if(i==15) return;i+=HS_ITEMS;}
  wc_selected[part]=(u16)i;wc_show(part,value);
  }
  if(c==5 && value<=0x13C7) {wc_selected[1]=0xFFFE;wc_show(1,ITEM_EMPTY);}
  if(c==6) {u16 hat=wc_selected[2]<HS_ITEMS+15 ? wc_item(wc_selected[2]) : wc_original[2];
   if(hat>=0x13A8 && hat<=0x13C7) {wc_selected[2]=0xFFFE;wc_show(2,ITEM_EMPTY);}}
 }
 CF(0x02004100,void (*)(int))(0x25);
}
static void collect(u8 *);
static void wc_confirm(u8 *s) {
 unsigned i;u16 outfit[3];
 for(i=0;i<3;i++) {outfit[i]=wc_original[i];if(wc_selected[i]!=0xFFFF && ((i==0 && (outfit[i]<0x11A8 || outfit[i]>0x12A7)) || (i==2 && outfit[i]>=0x1429 && outfit[i]<=0x1430))) outfit[i]=ITEM_EMPTY;}
 if(!home_wardrobe_apply(wc_selected,outfit,*(u16 *)(0x021DA9F8+0xE558+0x15A0)&7)) {CF(0x02004100,void (*)(int))(0x2B);return;}
 for(i=0;i<3;i++) if(wc_selected[i]!=0xFFFF) CF(0x02094988,int (*)(u16 *,int,int))(&outfit[i],i,wc_player());
 /* The selected row no longer exists after the exchange. Return the native
  * catalog to its unselected state, including its focus and cart flags. */
 wc_baseline();collect(s);U16(s,0xB8)=0xFFFF;
 U16(s,0xB6)=(U16(s,0xB6)&~0x60)|0x0E;s[0xBF]=6;
 CF(0x0229976C,void (*)(u8 *,int))(s,0);CF(0x02004100,void (*)(int))(0x0C);
}
