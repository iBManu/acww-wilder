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
#define BATCH_MSG_SINGLE_ASSESSED 0xF0

#define BATCH_RESULT (*(volatile u8 *)0x021CEB54)
#define BATCH_SLOT (*(volatile u8 *)0x021CEB48)
#define BATCH_TALK_SLOT(t) (*(int *)((t) + 0xC4))
#define BATCH_TALK_ITEM(t) (*(u16 *)((t) + 0xCA))
#define BATCH_MUSEUM_RECORD ((void *)0x021F0748)

#define BATCH_SET_MODE ((void (*)(u8 *, int, int))(0x02015244 | 1))
#define BATCH_REQUEST ((int (*)(u8 *, int))(0x020152A4 | 1))
#define BATCH_HOLD_COMMENT ((int (*)(u8 *, int))(0x0201500C | 1))
#define BATCH_RESUME_TALK ((void (*)(u8 *))(0x02015048 | 1))
#define BATCH_RECEIVE ((int (*)(u8 *, const u16 *, int, int, int))(0x02014DB8 | 1))
#define BATCH_PUT_AWAY ((int (*)(u8 *))(0x02014B20 | 1))
#define BATCH_GIVE_BACK ((int (*)(u8 *))(0x020149EC | 1))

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
static u8 s_batch_mode;
static u8 *s_handoff_talk;
static u8 s_handoff_slots[POCKET_SLOTS], s_handoff_count, s_handoff_mode;
static u8 s_handoff_offered, s_handoff_line;

/* Blathers' native continuation dispatcher clears B4 after calling it, then
 * moves BC into B4. Queue there rather than replacing the callback being run. */
static void batch_after(u8 *talk, void (*next)(u8 *)) {
    *(u32 *)(talk + 0xBC) = (u32)next;
    *(u32 *)(talk + 0xC0) = 0;
}

static int batch_donatable(u16 item) {
    return (item >= 0x12B0 && item <= 0x131F)    /* insects and fish */
        || (item >= 0x3894 && item <= 0x38E3)    /* genuine paintings */
        || (item >= 0x450C && item <= 0x45DB);   /* assessed fossils */
}

static void batch_open(u8 *talk, int mode, int after) {
    s_batch_talk = 0;
    s_batch_mode = 0;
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

/* Setting the queued message alone leaves it pending after the tray closes.
 * Request a fresh bubble even when the receive animation left a blank one
 * open. The native talk command consumes this request on its next update. */
static void batch_message(u8 *talk, const u8 *line) {
    u32 *bubble = *(u32 **)(talk + 0x3C);
    BATCH_SAY(bubble, line, BATCH_OWL_FILE);
    if (bubble) {
        /* Mode 4 holds the empty hand-off bubble and consumes the request
         * before loading its text. Release it before asking for a new page. */
        bubble[5] = 0;
        bubble[2] = 1;
    }
}

static void batch_say(u8 *talk, u8 line) {
    BATCH_TALK_SLOT(talk) = -1;
    BATCH_TALK_ITEM(talk) = ITEM_EMPTY;
    /* State 1 waits for the whole conversation to close. The named reply
     * continues to "Any other fossils?", so leave the completed hand-off idle
     * and allow the next picker to start within the same conversation. */
    if (line != BATCH_MSG_SINGLE_ASSESSED && line != 0x20) BATCH_RESUME_TALK(talk);
    batch_message(talk, &line);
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
        return -1;
    }
    s_batch_mode = 0;
    s_batch_talk = 0;
    return BATCH_RESULT == 1;
}

static void batch_finish_handoff(u8 *talk) {
    u8 line;
    if (talk != s_handoff_talk) return;
    line = s_handoff_line;
    s_handoff_talk = 0;
    s_handoff_mode = 0;
    batch_say(talk, line);
}

/* Keep the line open until the native talk command has shown all its pages.
 * Only then return the representative fossil; no extra pocket transfer. */
static void batch_return_commented(u8 *talk) {
    s_handoff_line = 0x20; /* native "Any other fossils?" */
    if (BATCH_GIVE_BACK(talk)) batch_after(talk, batch_finish_handoff);
    else batch_finish_handoff(talk);
}

static void batch_finish_receive(u8 *talk) {
    u8 *rec;
    u16 *pockets;
    int i, accepted = 0, returning;
    if (talk != s_handoff_talk) return;
    rec = FN_PLAYER_RECORD_CURRENT();
    pockets = (u16 *)(rec + PREC_POCKET_ITEMS);
    if (s_handoff_mode == BATCH_ASSESS) {
        for (i = 0; i < s_handoff_count; i++) {
            BATCH_TALK_SLOT(talk) = s_handoff_slots[i];
            BATCH_TALK_ITEM(talk) = BATCH_RAW_FOSSIL;
            BATCH_ASSESS_FOSSIL(talk);
        }
        s_handoff_line = s_handoff_count == 1 ? BATCH_MSG_SINGLE_ASSESSED : BATCH_MSG_ASSESSED;
        batch_message(talk, &s_handoff_line);
        if (BATCH_HOLD_COMMENT(talk, 0)) batch_after(talk, batch_return_commented);
        else batch_return_commented(talk);
        return;
    } else {
        if (BATCH_CAN_DONATE()) {
            for (i = 0; i < s_handoff_count; i++) {
                u16 item = pockets[s_handoff_slots[i]];
                if (batch_donatable(item) && !BATCH_IS_DONATED(BATCH_MUSEUM_RECORD, &item)) {
                    BATCH_TALK_SLOT(talk) = s_handoff_slots[i];
                    BATCH_TALK_ITEM(talk) = item;
                    BATCH_DONATE_ITEM(talk);
                    accepted++;
                }
            }
        }
        s_handoff_line = !accepted ? BATCH_MSG_REFUSED :
            accepted == s_handoff_offered ? BATCH_MSG_DONATED :
            /* FE and FF are native dialogue commands. ED holds the 14-return case. */
            s_handoff_offered - accepted == 14 ? BATCH_MSG_PARTIAL :
            0xF0 + s_handoff_offered - accepted;
        returning = !accepted;
    }
    /* Let the native return/put-away action finish before clearing references
     * or resuming dialogue. No timer and no inventory transfer in animation. */
    if (returning ? BATCH_GIVE_BACK(talk) : BATCH_PUT_AWAY(talk))
        batch_after(talk, batch_finish_handoff);
    else
        batch_finish_handoff(talk);
}

static void batch_receive(u8 *talk, int mode, const u8 *slots, int count, int offered) {
    int i;
    s_handoff_talk = talk;
    s_handoff_mode = mode;
    s_handoff_count = count;
    s_handoff_offered = offered;
    for (i = 0; i < count; i++) s_handoff_slots[i] = slots[i];
    BATCH_TALK_SLOT(talk) = slots[0];
    BATCH_TALK_ITEM(talk) = ((const u16 *)(FN_PLAYER_RECORD_CURRENT() + PREC_POCKET_ITEMS))[slots[0]];
    if (BATCH_RECEIVE(talk, (const u16 *)(talk + 0xCA), 0, 10, 0))
        batch_after(talk, batch_finish_receive);
    else
        batch_finish_receive(talk);
}

void hook_batch_assess(u8 *talk) {
    u8 slots[POCKET_SLOTS];
    int count, offered, result = batch_close(talk, BATCH_ASSESS);
    if (result < 0) { BATCH_TAKE_FOSSIL(talk); return; }
    if (!result) { batch_say(talk, 0x22); return; }
    count = batch_slots(slots, &offered, 1);
    if (!count) { batch_say(talk, BATCH_MSG_NOT_FOSSILS); return; }
    batch_receive(talk, BATCH_ASSESS, slots, count, offered);
}

/* Batch assessments complete their own return before resuming dialogue.
 * This hook is only the untouched vanilla offer continuation. */
void hook_batch_return_single(u8 *talk) {
    BATCH_OFFER_FOSSIL(talk);
}

void hook_batch_donate(u8 *talk) {
    u8 slots[POCKET_SLOTS];
    int count, offered, result = batch_close(talk, BATCH_DONATE);
    if (result < 0) { BATCH_TAKE_OFFERED(talk); return; }
    if (!result) { batch_say(talk, 0x22); return; }
    count = batch_slots(slots, &offered, 0);
    if (!count) { batch_say(talk, BATCH_MSG_REFUSED); return; }
    batch_receive(talk, BATCH_DONATE, slots, count, offered);
}
