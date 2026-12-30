/* The 48 state entries below are populated from verified native ROM routines.
 * Do not substitute animation IDs, interpolation timers or manual root snaps.
 * Only room ownership, map placement, occupancy and contact sound are adapted. */
volatile u32 of_house[59];
volatile u16 of_move_sounds[2]={210,211};
volatile u32 of_room_byte=1;
static u32 of_original[48];
static unsigned of_installed,of_pending,of_flag,of_claim_status=1;
static int of_rotation;
static s32 of_transform[3],of_origin[3];
static u32 of_mover[128],of_object[164],of_vtable[40];
static int of_mover_ready;
void of_nop(void) {}
int of_zero(void) {return 0;}
int of_local(void) {return 1;}
int of_ready(void) {return of_claim_status;}
void of_claim(const s32 *p) {(void)p;of_claim_status=1;}
void of_release(void) {of_claim_status=1;}
void *of_binding(void) {return of_object;}
void of_contact(const s32 *p) {(void)p;}
void of_actor_sound(u32 actor,int sound) {
 /* The region-specific furniture movement aliases contain the exact native effects in
  * the resident field bank. Other room-only actor cues remain unavailable. */
 if(sound<0x400)OF(0x0200EDB0,void (*)(u32,int))(actor,sound);
}
static int of_test(int dx,int dz,int rotation) {
 return !of_pending && of_plan(of_actor,dx,dz,rotation,0);
}
int of_can_push(void) {return of_test(of_dir[of_direction][0],of_dir[of_direction][1],0);}
int of_can_pull(void) {return of_test(-of_dir[of_direction][0],-of_dir[of_direction][1],0);}
int of_can_turn_left(void) {return of_test(0,0,1);}
int of_can_turn_right(void) {return of_test(0,0,3);}
static void of_commit(void) {
 of_plan(of_actor,of_dx,of_dz,of_rotation,1);
 of_pending=0;of_flag=0;
 of_motion[0]=of_motion[1]=of_motion[2]=0;
}
void of_object_done(void *obj,int action) {
 (void)obj;(void)action;if(of_pending==2)of_commit();
}
static int of_begin_motion(int dx,int dz,int rotation) {
 unsigned i;
 if(!of_test(dx,dz,rotation))return 0;
 of_dx=dx;of_dz=dz;of_rotation=rotation;
 of_origin[0]=of_x*0x2000+0x1000;of_origin[1]=*(s32 *)(of_actor+0x60);
 of_origin[2]=of_z*0x2000+0x1000;
 of_transform[0]=of_transform[1]=0;of_transform[2]=(of_item&3)<<14;
 if(rotation) {
  for(i=0;i<164;i++)of_object[i]=0;
  for(i=0;i<40;i++)of_vtable[i]=(u32)of_nop|1;
  of_object[0]=(u32)of_vtable;
  *(u16 *)((u8 *)of_object+0x8E)=(of_item&3)<<14;
  *(u16 *)((u8 *)of_object+0x168)=((of_item+rotation)&3)<<14;
  /* Native actor: don't traverse the indoor secondary-object collection. */
  *((u8 *)of_object+0x284)=1;of_pending=2;
 } else {
  if(!of_mover_ready) {
   ((void (*)(void *))of_house[50])(of_mover);
   ((void (*)(void *))of_house[51])(of_mover);
   of_mover_ready=1;
   if(!of_mover[6] || !of_mover[7] || !of_mover[10])return 0;
  }
  of_flag=0;
  i=(dx*of_dir[of_direction][0]+dz*of_dir[of_direction][1])>0?54:55;
  if(!((int (*)(void *,void *,const s32 *,int))of_house[i])(
       of_mover,&of_flag,of_origin,of_direction<<14))return 0;
  of_pending=1;
 }
 of_motion[0]=(s32)of_cell(of_x,of_z);of_motion[1]=(s32)of_transform;
 of_actor_sound(of_actor,of_move_sounds[rotation?1:0]);
 return 1;
}
int of_push(void) {return of_begin_motion(of_dir[of_direction][0],of_dir[of_direction][1],0);}
int of_pull(void) {return of_begin_motion(-of_dir[of_direction][0],-of_dir[of_direction][1],0);}
void of_turn_left(void) {of_begin_motion(0,0,1);}
void of_turn_right(void) {of_begin_motion(0,0,3);}
/* The original seat dispatcher tests front and side exits before requesting
 * its own turn/stand-up states. Check the equivalent town cell here. */
static int of_exit(const s32 *p,unsigned angle) {
 int x,z,dx,dz;u16 *cell;
 unsigned d=((angle+0x2000)>>14)&3;
 FN_POS_TO_UNIT_XZ(&x,&z,p);dx=of_dir[d][0];dz=of_dir[d][1];cell=of_cell(x+dx,z+dz);
 return cell && !of_covers(x+dx,z+dz,of_x,of_z,of_item) &&
  !OF(0x0204E9B4,int (*)(u32,int,int))(*TOWN_MAP_PTR_ADDR,x+dx,z+dz) &&
  OF(0x02030FD4,int (*)(int,int,int,int,int))(x,z,x+dx,z+dz,1);
}
int of_exit_front(const s32 *p,unsigned angle) {return of_exit(p,angle);}
int of_exit_left(const s32 *p,unsigned angle) {return of_exit(p,angle+0x4000);}
int of_exit_right(const s32 *p,unsigned angle) {return of_exit(p,angle-0x4000);}
static void of_model_tick(void) {
 if(of_pending==1) {
  s32 p[3];
  int ended=((int (*)(void *,void *,s32 *))of_house[56])(of_mover,&of_flag,p);
  of_transform[0]=p[0]-of_origin[0];of_transform[1]=p[2]-of_origin[2];
  if(ended)of_commit();
 } else if(of_pending==2) {
  ((void (*)(void *))of_house[57])(of_object);
  of_transform[2]=*(u16 *)((u8 *)of_object+0x8E);
 }
}
static void of_state_start(u32 actor,u32 request,u32 previous) {
 unsigned action=*(u32 *)request;
 if(action>=0x1D && action<=0x2C) {
  u32 fn=of_house[(action-0x1D)*3];
  if(fn)((void (*)(u32,u32,u32))fn)(actor,request,previous);
 }
}
static void of_state_tick(u32 actor) {
 unsigned action=*(u32 *)(actor+0x7EC);
 if(action>=0x1D && action<=0x2C) {
  u32 fn=of_house[(action-0x1D)*3+1];
  /* Only the active player's native contact step may enter its own furniture.
   * Other walkers still see the ordinary outdoor collision cylinders. */
  of_motion[0]=(s32)of_cell(of_x,of_z);of_motion[2]=1;
  /* Start is deferred until the native contact/transaction has ended. */
  if(PAD_PRESSED&KEY_START)of_save_requested=1;
  if(of_save_requested) {
   *(volatile u16 *)0x021F7E82&=~KEY_START;
   if(action==0x28 && !of_pending) {
    unsigned way;const s32 *p=(const s32 *)(actor+0x5C);
    unsigned yaw=*(u16 *)(actor+0x8E);
    for(way=0;way<3;way++) {
     if(of_exit(p,yaw+(way==1?0x4000:way==2?0xC000:0))) {
      ((int (*)(u32,int,int,int))of_house[58])(actor,way,6,-1);
      break;
     }
    }
    /* If every normal dismount is blocked, Start may return to the last
     * standing position, but only after revalidating its terrain/occupancy.
     * This is a recovery path, never a shortcut for ordinary movement. */
    if(way==3) {
     int x,z;unsigned i;
     FN_POS_TO_UNIT_XZ(&x,&z,of_back);
     if(of_cell(x,z) && !of_covers(x,z,of_x,of_z,of_item) &&
        !OF(0x0204E9B4,int (*)(u32,int,int))(*TOWN_MAP_PTR_ADDR,x,z) &&
        OF(0x02030FD4,int (*)(int,int,int,int,int))(x,z,x,z,1)) {
      for(i=0;i<3;i++) {
       *(s32 *)(actor+0x5C+i*4)=of_back[i];
       *(s32 *)(actor+0x68+i*4)=of_back[i];
      }
      of_finish();return;
     }
    }
   }
  }
  if(fn)((void (*)(u32))fn)(actor);
  of_motion[2]=0;of_model_tick();
 }
}
static void of_state_exit(u32 actor,u32 next) {
 unsigned action=*(u32 *)(actor+0x7EC);
 if(action>=0x1D && action<=0x2C) {
  u32 fn=of_house[(action-0x1D)*3+2];
  if(fn)((void (*)(u32,u32))fn)(actor,next);
 }
}
static u32 *const of_tables[]={(u32 *)0x021C0ABC,(u32 *)0x021C018C,(u32 *)0x021BFCF4};
static const void *const of_dispatch[]={of_state_start,of_state_tick,of_state_exit};
static void of_install_native(void) {
 unsigned i,j;if(of_installed)return;
 for(i=0;i<16;i++)for(j=0;j<3;j++) {
  u32 *slot=of_tables[j]+(0x1D+i)*2;
  of_original[i*3+j]=*slot;*slot=(u32)of_dispatch[j]|1;
 }
 of_installed=1;
}
static void of_restore_native(void) {
 unsigned i,j;if(of_installed) {
  for(i=0;i<16;i++)for(j=0;j<3;j++)of_tables[j][(0x1D+i)*2]=of_original[i*3+j];
  of_installed=0;
 }
 if(of_mover_ready) {
  ((void (*)(void *))of_house[52])(of_mover);
  ((void (*)(void *))of_house[53])(of_mover);of_mover_ready=0;
 }
}
