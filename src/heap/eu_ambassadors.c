/* ADMP municipal visits, invitation mail and deterministic destinations. */
#include "heap/eu_ambassadors.h"
#include "heap/eu_public_projects.h"
#define AMB_FN(a,t) ((t)((a)|1))
#define AMB_PLAYER_INDEX AMB_FN(0x02098BC4,int (*)(u8 *))
#define AMB_PLAYER_ID AMB_FN(0x02098BD8,u8 *(*)(u8 *))
#define AMB_READ AMB_FN(0x02064458,int (*)(const char *,void *,int))

#if ACWW_AMBASSADORS_ENABLED
u32 ambassador_seed(u32 seed, u32 stream) {
    u32 x = seed ^ (stream * 0x9E3779B9u);
    x ^= x >> 16; x *= 0x7FEB352Du;
    x ^= x >> 15; x *= 0x846CA68Bu;
    return x ^ (x >> 16);
}

AmbassadorPlayer *ambassador_bind(AmbassadorState *state, unsigned slot,
                                 u32 identity, unsigned built_size) {
    AmbassadorPlayer *p;
    int i;
    if (!state || slot >= 4 || !identity || built_size < 2)
        return 0;
    p = &state->player[slot];
    if (p->identity != identity) {
        u8 *bytes = (u8 *)p;
        for (i=0; i<sizeof(*p); i++) bytes[i]=0;
        p->identity=identity;
    }
    return p;
}

int ambassador_enroll(AmbassadorPlayer *p, u32 day) {
    if (!p || !(p->flags & AMB_INVITED)) return 0;
    if (!(p->flags & AMB_ENROLLED)) {
        p->flags |= AMB_ENROLLED;
        p->enrolled_day = day;
        p->checked_day = day;
    }
    return 1;
}

/* Daily invitation roll: 1/4, at least three days after enrollment.
 * Its high-water mark prevents reopening a menu or rewinding the clock from
 * rerolling a date. */
int ambassador_candidate(AmbassadorPlayer *p, u32 day, u32 town_seed) {
    if (!p || !(p->flags & AMB_ENROLLED) || p->destination || day <= p->checked_day)
        return 0;
    p->checked_day=day;
    return day >= p->enrolled_day && day-p->enrolled_day >= 3 &&
        !(ambassador_seed(town_seed ^ p->identity, day) & 3);
}

int ambassador_catalog(AmbassadorTown *out, unsigned id) {
    struct { u32 magic; u16 count, version; AmbassadorTown towns[AMB_TOWN_COUNT]; } data;
    int i;
    int result;
    if (!out || !id) return 0;
    result=AMB_READ("menu/bbs/ambtown.bin",&data,sizeof(data));
    g_ambassador_travel_debug[7]=result;
    g_ambassador_travel_debug[8]=data.magic;
    g_ambassador_travel_debug[9]=data.count | (data.version<<16);
    if (result != sizeof(data) || data.magic != 0x31424D41u ||
        data.count != AMB_TOWN_COUNT || data.version != 1)
        return 0;
    for (i=0;i<AMB_TOWN_COUNT;i++) if (data.towns[i].id==id) {
        *out=data.towns[i]; return 1;
    }
    return 0;
}

static AmbassadorPlayer *ambassador_current(void) {
    u8 *record = FN_PLAYER_RECORD_CURRENT();
    unsigned size = *(u16 *)((u8 *)0x021DA9F8 + 0xE558 + 0x15A0) & 7;
    int slot;
    u32 identity=2166136261u;
    const u8 *id;
    int i;
    if (!record || size < 2) return 0;
    slot = AMB_PLAYER_INDEX(record);
    if ((unsigned)slot >= 4) return 0;
    id=AMB_PLAYER_ID(record);
    /* Town ID/name, player ID/name: exclude gender and padding. */
    for (i=0;i<20;i++) identity=(identity ^ id[i])*16777619u;
    if (!identity) identity=1;
    return ambassador_bind(ambassador_save_record(),slot,identity,size);
}

static void ambassador_wide(u16 *dst, const u16 *src, int count) {
    int i;
    for (i=0;i<count;i++) dst[i]=src[i];
}

static int ambassador_letter(unsigned slot, u8 *record, unsigned dest) {
    /* Verified EU Letter: two 0x18-byte parties, then 12/64/16 wide chars.
     * Use the native insertion routine; a full mailbox is left untouched. */
    u32 words[0xF4/4];
    u8 *letter=(u8 *)words;
    struct { u16 header[12], body[64], footer[16]; } text;
    int i;
    if (AMB_READ(dest ? "menu/bbs/ambinvite.bin" : "menu/bbs/ambmail.bin",&text,sizeof(text)) != sizeof(text))
        return 0;
    for (i=0;i<sizeof(words);i++) letter[i]=0;
    AMB_FN(0x02065FB4,void (*)(void *,const void *))(letter+4,AMB_PLAYER_ID(record));
    if(dest) {
        AmbassadorTown town;
        if(!ambassador_catalog(&town,dest)) return 0;
        *(u16 *)(letter+0x1C)=(u16)dest;*(u16 *)(letter+0x1E)=0x4D41;
        for(i=0;i<16;i++) text.footer[i]=0;
        for(i=0;i<8;i++) {
            unsigned c=town.name[i];
            text.footer[i]=c>='a' && c<='z' ? c-'a'+27 : c>='A' && c<='Z' ? c-'A'+1 : 0;
        }
    }
    letter[0x1C+0x16]=4; /* SPECIAL: sender is named by the footer. */
    ambassador_wide((u16 *)(letter+0x34),text.header,12);
    ambassador_wide((u16 *)(letter+0x4C),text.body,64);
    ambassador_wide((u16 *)(letter+0xCC),text.footer,16);
    letter[0xED]=0; letter[0xEE]=2; letter[0xEF]=0x11;
    *(u16 *)(letter+0xF0)=ITEM_EMPTY;
    return AMB_FN(0x02096E18,int (*)(void *,int,int))(letter,slot,0);
}

static AmbassadorPlayer *s_amb_ticket_owner;
static int s_amb_ticket_slot;
static int ambassador_ticket_at(const u8 *letter,unsigned id) {
    return letter[0x32]==4 && ((letter[0xEE]&0x3F)==2 || (letter[0xEE]&0x3F)==3) &&
        *(const u16 *)(letter+0x1E)==0x4D41 && *(const u16 *)(letter+0x1C)==id;
}
static int ambassador_has_ticket(u8 *record,unsigned id) {
    int i,slot=AMB_PLAYER_INDEX(record);
    for(i=0;i<10;i++) if(ambassador_ticket_at(record+0x1148+i*0xF4,id) ||
        ambassador_ticket_at((const u8 *)0x021ECA04+slot*0x98C+i*0xF4,id)) return 1;
    return 0;
}
void ambassador_native_tick(void) {
#if !ACWW_AMBASSADORS_ENABLED
    return;
#else

    AmbassadorPlayer *p=ambassador_current();
    u8 *record,now[8];
    int slot;
    unsigned pick;
    if (!p) return;
    record=FN_PLAYER_RECORD_CURRENT(); slot=AMB_PLAYER_INDEX(record);
    if (!(p->flags & AMB_INVITED)) {
        if(ambassador_letter(slot,record,0)) p->flags |= AMB_INVITED;
        return;
    }
    AMB_FN(0x0209D7E4,void (*)(u8 *))(now);
    if(ambassador_candidate(p,project_day(now),*(u16 *)0x021DA9FA)) {
        pick=ambassador_seed(p->identity,project_day(now))&255;
        while(pick>=50) pick-=50;
        p->destination=(u16)(pick+1);
    }
    if(p->destination && !(p->flags&4) &&
       (ambassador_has_ticket(record,p->destination) || ambassador_letter(slot,record,p->destination))) p->flags|=4;

#endif
}
unsigned ambassador_reissue(void) {
    AmbassadorPlayer *p=ambassador_current();
    if(p) p->flags&=~4;
    ambassador_native_tick();
    return 0xBA;
}
int ambassador_gate_depart(void) {
#if !ACWW_AMBASSADORS_ENABLED
    return 0;
#else

    AmbassadorPlayer *p=ambassador_current();
    u8 *record=FN_PLAYER_RECORD_CURRENT();
    int i;
    if(!p || !p->destination) return 0;
    for(i=0;i<10;i++) if(ambassador_ticket_at(record+0x1148+i*0xF4,p->destination)) {
        if(!ambassador_travel_queue(p->destination)) return 0;
        s_amb_ticket_owner=p;s_amb_ticket_slot=i;return 1;
    }
    return 0;

#endif
}
void ambassador_gate_used(void) {
    if(s_amb_ticket_owner && s_amb_ticket_owner->destination==s_amb_target) {
        FN_PLAYER_RECORD_CURRENT()[0x1148+s_amb_ticket_slot*0xF4+0xEE]=0;
        s_amb_ticket_owner->destination=0;s_amb_ticket_owner->flags&=~4;
    }
    s_amb_ticket_owner=0;
}

unsigned ambassador_hall_entry(void) {
    AmbassadorPlayer *p;
    ambassador_native_tick();
    p=ambassador_current();
    return !p ? 0xB0 : p->flags & AMB_ENROLLED ? 0xB4 : 0xB1;
}

unsigned ambassador_hall_join(void) {
    AmbassadorPlayer *p=ambassador_current();
    u8 now[8];
    /* The clerk can also offer the program while the mailbox is full. */
    if (!p) return 0xB0;
    p->flags |= AMB_INVITED;
    AMB_FN(0x0209D7E4,void (*)(u8 *))(now);
    return ambassador_enroll(p,project_day(now)) ? 0xB2 : 0xB0;
}

#else
int ambassador_catalog(AmbassadorTown *out,unsigned id) {(void)out;(void)id;return 0;}
void ambassador_native_tick(void) {}
int ambassador_gate_depart(void) {return 0;}
void ambassador_gate_used(void) {}
unsigned ambassador_reissue(void) {return 0xA1;}
unsigned ambassador_hall_entry(void) {return 0xA1;}
unsigned ambassador_hall_join(void) {return 0xA1;}
#endif
