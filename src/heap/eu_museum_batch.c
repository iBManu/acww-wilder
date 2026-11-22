/* Blathers uses Nook's drag-and-drop tray (ov100). It outputs a compact list of codes,
 * while the original pocket slots and flags are still in the menu's backup. Restore
 * that backup before applying the results, so refused objects stay in their slots. */
#include "acww.h"

#define BATCH_SCREEN_MODE 0x1D
#define BATCH_REQUEST_MODE 2
#define BATCH_ASSESS 1
#define BATCH_DONATE 2
#define BATCH_RAW_FOSSIL 0x1549
#define BATCH_MSG_ASSESSED 0xEB
#define BATCH_MSG_DONATED 0xEC
#define BATCH_MSG_PARTIAL 0xED
#define BATCH_MSG_REFUSED 0xEE
#define BATCH_MSG_NOT_FOSSILS 0xEF

#define BATCH_RESULT (*(volatile u8 *)0x021CEB54)
#define BATCH_SLOT (*(volatile u8 *)0x021CEB48)
#define BATCH_TALK_SLOT(t) (*(int *)((t) + 0xC4))
#define BATCH_TALK_ITEM(t) (*(u16 *)((t) + 0xCA))
#define BATCH_MUSEUM_RECORD ((void *)0x021F0748)

#define BATCH_SET_MODE ((void (*)(u8 *, int, int))(0x02015244 | 1))
#define BATCH_REQUEST ((int (*)(u8 *, int))(0x020152A4 | 1))
#define BATCH_RESUME_TALK ((void (*)(u8 *))(0x02015048 | 1))
#define BATCH_SET_AFTER ((void (*)(u8 *, int))(0x0225E0A4 | 1))
#define BATCH_TAKE_FOSSIL ((void (*)(u8 *))(0x0225DCA8 | 1))
#define BATCH_TAKE_OFFERED ((void (*)(u8 *))(0x0225DD48 | 1))
#define BATCH_ASSESS_FOSSIL ((void (*)(u8 *))(0x0225D044 | 1))
#define BATCH_OFFER_FOSSIL ((void (*)(u8 *))(0x0225CF78 | 1))
#define BATCH_RETURN_FOSSIL ((void (*)(u8 *))(0x0225CF64 | 1))
#define BATCH_DONATE_ITEM ((void (*)(u8 *))(0x0225D738 | 1))
#define BATCH_IS_DONATED ((int (*)(void *, const u16 *))(0x02070680 | 1))
#define BATCH_CAN_DONATE ((int (*)(void))(0x0202E20C | 1))
#define BATCH_POCKETS_LIST ((const u16 *(*)(void))(0x0206EEC4 | 1))
#define BATCH_POCKETS_RESTORE ((void (*)(void))(0x0206EEE8 | 1))
#define BATCH_SAY ((void (*)(void *, const u8 *, const char *))(0x02067D60 | 1))
#define BATCH_OWL_FILE ((const char *)0x0225F0E0)
#define BATCH_BOX_LOCKED ((int (*)(void *, int))(0x022998A8 | 1))
#define BATCH_BOX_ITEM ((u16 (*)(void *, int))(0x022997B8 | 1))

static u8 *s_batch_talk;
static u8 *s_batch_single_assessment;
static u8 s_batch_mode;

static int batch_donatable(u16 item) {
    return (item >= 0x12B0 && item <= 0x131F)    /* insects and fish */
        || (item >= 0x3894 && item <= 0x38E3)    /* genuine paintings */
        || (item >= 0x450C && item <= 0x45DB);   /* assessed fossils */
}

static void batch_open(u8 *talk, int mode, int after) {
    s_batch_single_assessment = 0;
    BATCH_SET_MODE(talk, BATCH_SCREEN_MODE, 0);
    if (BATCH_REQUEST(talk, BATCH_REQUEST_MODE)) {
        s_batch_talk = talk;
        s_batch_mode = mode;
        BATCH_SET_AFTER(talk, after);
    }
}

void hook_batch_open_donate(u8 *talk) { batch_open(talk, BATCH_DONATE, 0); }
void hook_batch_open_assess(u8 *talk) { batch_open(talk, BATCH_ASSESS, 1); }

/* The left grid's lock pass. Keep the native protection for wrapped or errand items.
 * Allow forgeries into the donation tray too, so Blathers can refuse and return them. */
int hook_batch_tray_lock(void *box, int place) {
    int locked = BATCH_BOX_LOCKED(box, place);
    u16 item;
    if (locked || !s_batch_mode) {
        return locked;
    }
    item = BATCH_BOX_ITEM(box, place);
    if (item == ITEM_EMPTY) {
        return 0;
    }
    if (s_batch_mode == BATCH_ASSESS) {
        return item != BATCH_RAW_FOSSIL;
    }
    return !batch_donatable(item) && !(item >= 0x38E4 && item <= 0x3983);
}

static void batch_say(u8 *talk, u8 line) {
    BATCH_TALK_SLOT(talk) = -1;
    BATCH_TALK_ITEM(talk) = ITEM_EMPTY;
    BATCH_RESUME_TALK(talk);
    BATCH_SAY(*(void **)(talk + 0x3C), &line, BATCH_OWL_FILE);
}

/* Turn the tray's code list back into distinct, plain pocket slots. The list
 * omits slot numbers; duplicate codes are equivalent and each can match once. */
static int batch_slots(u8 *out, int *offered, int assess) {
    const u16 *list = BATCH_POCKETS_LIST();
    u8 *rec;
    const u16 *pockets;
    u32 flags;
    u16 used = 0;
    int i, count = 0;
    BATCH_POCKETS_RESTORE();
    rec = FN_PLAYER_RECORD_CURRENT();
    pockets = (const u16 *)(rec + PREC_POCKET_ITEMS);
    flags = *(const u32 *)(rec + PREC_POCKET_FLAGS);
    for (i = 0; i < POCKET_SLOTS && list[i] != ITEM_EMPTY; i++) {
        int j;
        u16 item = list[i];
        if (assess ? item != BATCH_RAW_FOSSIL : !batch_donatable(item)) {
            continue;
        }
        for (j = 0; j < POCKET_SLOTS; j++) {
            u16 bit = 1u << j;
            if (!(used & bit) && !((flags >> (2 * j)) & 3) && pockets[j] == item) {
                out[count++] = j;
                used |= bit;
                break;
            }
        }
    }
    *offered = i;
    return count;
}

static int batch_close(u8 *talk, int mode) {
    if (s_batch_talk != talk || s_batch_mode != mode) {
        return 0;
    }
    s_batch_mode = 0;
    s_batch_talk = 0;
    return BATCH_RESULT == 1;
}

void hook_batch_assess(u8 *talk) {
    u8 slots[POCKET_SLOTS];
    int count, i, offered;
    if (!batch_close(talk, BATCH_ASSESS)) {
        BATCH_TAKE_FOSSIL(talk);
        return;
    }
    count = batch_slots(slots, &offered, 1);
    if (count == 1) {
        BATCH_SLOT = slots[0];
        s_batch_single_assessment = talk;
        BATCH_TAKE_FOSSIL(talk);  /* original named appraisal dialogue and animation */
        return;
    }
    for (i = 0; i < count; i++) {
        BATCH_TALK_SLOT(talk) = slots[i];
        BATCH_TALK_ITEM(talk) = BATCH_RAW_FOSSIL;
        BATCH_ASSESS_FOSSIL(talk); /* use the original draw and pocket replacement */
    }
    batch_say(talk, count ? BATCH_MSG_ASSESSED : BATCH_MSG_NOT_FOSSILS);
}

void hook_batch_return_single(u8 *talk) {
    if (s_batch_single_assessment == talk) {
        s_batch_single_assessment = 0;
        BATCH_RETURN_FOSSIL(talk);
    } else {
        BATCH_OFFER_FOSSIL(talk);
    }
}

void hook_batch_donate(u8 *talk) {
    u8 slots[POCKET_SLOTS];
    u8 *rec;
    u16 *pockets;
    int count, i, offered, accepted = 0;
    if (!batch_close(talk, BATCH_DONATE)) {
        BATCH_TAKE_OFFERED(talk);
        return;
    }
    count = batch_slots(slots, &offered, 0);
    rec = FN_PLAYER_RECORD_CURRENT();
    pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    if (BATCH_CAN_DONATE()) {
        if (count == 1 && offered == 1) {
            BATCH_SLOT = slots[0];
            BATCH_TAKE_OFFERED(talk); /* preserve the original single donation response */
            return;
        }
        for (i = 0; i < count; i++) {
            u16 item = pockets[slots[i]];
            /* The first accepted copy immediately updates the record. This catches
             * another copy in the same batch, even with a different rotation code. */
            if (batch_donatable(item) && !BATCH_IS_DONATED(BATCH_MUSEUM_RECORD, &item)) {
                BATCH_TALK_SLOT(talk) = slots[i];
                BATCH_TALK_ITEM(talk) = item;
                BATCH_DONATE_ITEM(talk);
                accepted++;
            }
        }
    }
    batch_say(talk, !accepted ? BATCH_MSG_REFUSED : accepted == offered ? BATCH_MSG_DONATED : BATCH_MSG_PARTIAL);
}
