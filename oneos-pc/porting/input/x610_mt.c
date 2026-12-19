#include "x610_mt.h"

int x610_mt_init(x610_mt *mt,uint8_t slot_count)
{
    if (!mt || !slot_count || slot_count > X610_HID_MAX_CONTACTS) return 0;
    x610_mt fresh={0}; fresh.count=slot_count; *mt=fresh; return 1;
}
static int blocked(x610_mt *mt) { mt->blocked=1; return -1; }
int x610_mt_event(x610_mt *mt,x610_hid *hid,uint16_t type,uint16_t code,int32_t value,x610_touch_reports *out)
{
    if (!mt || !hid || !out || !hid->initialized || !mt->count ||
        mt->count!=hid->touch.max_contacts || mt->blocked) return -1;
    if (type==X610_EV_SYN) {
        if (code==X610_SYN_DROPPED) return blocked(mt);
        if (code!=X610_SYN_REPORT) return 0;
        x610_contact frame[X610_HID_MAX_CONTACTS]; size_t count=0;
        for (uint8_t i=0;i<mt->count;++i) {
            x610_mt_slot *slot=&mt->slots[i];
            if (!slot->active) continue;
            if (!slot->have_x || !slot->have_y) return blocked(mt);
            frame[count++]=slot->contact;
        }
        return x610_hid_touch(hid,frame,count,out) ? 1 : blocked(mt);
    }
    if (type!=X610_EV_ABS) return 0;
    if (code==X610_ABS_MT_SLOT) {
        if (value<0 || value>=mt->count) return blocked(mt);
        mt->current=(uint8_t)value; return 0;
    }
    x610_mt_slot *slot=&mt->slots[mt->current];
    if (code==X610_ABS_MT_TRACKING_ID) {
        if (value < -1) return blocked(mt);
        if (value == -1) { slot->active=0; slot->have_x=0; slot->have_y=0; }
        else if (!slot->active || slot->contact.tracking_id!=value) {
            slot->contact.tracking_id=value; slot->active=1; slot->have_x=0; slot->have_y=0;
        }
        return 0;
    }
    if (code==X610_ABS_MT_POSITION_X || code==X610_ABS_MT_POSITION_Y) {
        if (!slot->active) return blocked(mt);
        if (code==X610_ABS_MT_POSITION_X) { slot->contact.x=value; slot->have_x=1; }
        else { slot->contact.y=value; slot->have_y=1; }
    }
    return 0;
}
