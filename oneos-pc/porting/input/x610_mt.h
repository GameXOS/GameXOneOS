#ifndef GAME_X610_MT_H
#define GAME_X610_MT_H
#include "x610_hid.h"

/* Numeric event codes follow Linux input-event-codes ABI. They are metadata,
 * not a claim that the SM-X610 transport or actual slot count is known. */
enum { X610_EV_SYN=0, X610_EV_ABS=3, X610_SYN_REPORT=0, X610_SYN_DROPPED=3,
       X610_ABS_MT_SLOT=0x2f, X610_ABS_MT_POSITION_X=0x35,
       X610_ABS_MT_POSITION_Y=0x36, X610_ABS_MT_TRACKING_ID=0x39 };
typedef struct {
    x610_contact contact;
    uint8_t active, have_x, have_y;
} x610_mt_slot;
typedef struct {
    x610_mt_slot slots[X610_HID_MAX_CONTACTS];
    uint8_t count, current, blocked;
} x610_mt;

int x610_mt_init(x610_mt *mt,uint8_t slot_count);
/* -1: error, stream blocked; 0: accepted/no report; 1: report available.
 * After SYN_DROPPED, caller must resynchronize using authoritative state;
 * this component deliberately cannot read devices or recover missing frames. */
int x610_mt_event(x610_mt *mt,x610_hid *hid,uint16_t type,uint16_t code,int32_t value,x610_touch_reports *out);
#endif
