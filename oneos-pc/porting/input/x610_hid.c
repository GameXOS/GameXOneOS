#include "x610_hid.h"

static int calibration_ok(const x610_calibration *c, int pen)
{
    return c && c->x.max > c->x.min && c->y.max > c->y.min &&
        (!pen || c->pressure.max > c->pressure.min) &&
        c->width && c->width <= 32767u && c->height && c->height <= 32767u &&
        c->max_contacts >= 1u && c->max_contacts <= X610_HID_MAX_CONTACTS &&
        c->swap_xy <= 1u && c->flip_x <= 1u && c->flip_y <= 1u;
}

int x610_hid_init(x610_hid *s, const x610_calibration *touch, const x610_calibration *pen)
{
    if (!s || !calibration_ok(touch, 0) || !calibration_ok(pen, 1)) return 0;
    x610_hid fresh = {0};
    fresh.touch = *touch;
    fresh.pen = *pen;
    fresh.initialized = 1;
    *s = fresh;
    return 1;
}

static int scale(x610_axis a, int32_t v, uint16_t limit, uint16_t *out)
{
    if (v < a.min || v > a.max || a.max <= a.min) return 0;
    uint64_t span = (uint64_t)((int64_t)a.max - a.min);
    uint64_t offset = (uint64_t)((int64_t)v - a.min);
    *out = (uint16_t)((offset * limit + span / 2u) / span);
    return 1;
}

static int xy(const x610_calibration *c, int32_t x, int32_t y, uint16_t *ox, uint16_t *oy)
{
    uint16_t a, b;
    if (!scale(c->x, x, 32767, &a) || !scale(c->y, y, 32767, &b)) return 0;
    if (c->swap_xy) { uint16_t t = a; a = b; b = t; }
    *ox = c->flip_x ? (uint16_t)(32767u - a) : a;
    *oy = c->flip_y ? (uint16_t)(32767u - b) : b;
    return 1;
}

static void put16(uint8_t *p, uint16_t x) { p[0] = (uint8_t)x; p[1] = (uint8_t)(x >> 8); }

static void record(uint8_t *report, uint8_t id, const x610_slot *s, uint8_t tip)
{
    size_t o = 2u + 6u * report[1]++;
    report[o] = tip;
    report[o+1] = id;
    put16(report+o+2, s->x);
    put16(report+o+4, s->y);
}

static int lookup(const x610_slot *slots, size_t size, int32_t id)
{
    for (size_t i=0; i<size; ++i)
        if (slots[i].active && slots[i].tracking_id == id) return (int)i;
    return -1;
}

int x610_hid_touch(x610_hid *s, const x610_contact *contacts, size_t count, x610_touch_reports *out)
{
    if (!s || !s->initialized || !out || count > s->touch.max_contacts || (count && !contacts)) return 0;
    size_t max = s->touch.max_contacts;
    x610_slot decoded[X610_HID_MAX_CONTACTS] = {0};
    x610_slot next[X610_HID_MAX_CONTACTS] = {0};
    uint8_t used[X610_HID_MAX_CONTACTS] = {0};
    uint8_t released[X610_HID_MAX_CONTACTS] = {0};
    size_t releases = 0;
    x610_touch_reports r = {0};
    r.count = 1; r.length = 2u + 6u*max; r.bytes[0][0] = 1; r.bytes[1][0] = 1;
    for (size_t i=0; i<count; ++i) {
        if (contacts[i].tracking_id < 0 || lookup(decoded, i, contacts[i].tracking_id) >= 0 ||
            !xy(&s->touch, contacts[i].x, contacts[i].y, &decoded[i].x, &decoded[i].y)) return 0;
        decoded[i].active = 1; decoded[i].tracking_id = contacts[i].tracking_id;
    }
    for (size_t i=0; i<max; ++i) {
        if (!s->slots[i].active) continue;
        int n = lookup(decoded, count, s->slots[i].tracking_id);
        if (n < 0) {
            released[i] = 1; releases++;
        } else {
            next[i] = decoded[n]; used[n] = 1;
        }
    }
    /* IDs released in frame A cannot be reused within frame A. */
    int split = count + releases > max;
    for (size_t i=0; i<max; ++i) {
        if (released[i]) record(r.bytes[0], (uint8_t)i, &s->slots[i], 0);
        else if (next[i].active) record(r.bytes[0], (uint8_t)i, &next[i], 1);
    }
    if (split) r.count = 2;
    for (size_t i=0; i<count; ++i) {
        if (used[i]) continue;
        size_t j;
        for (j=0; j<max; ++j)
            if (!next[j].active && (split || !released[j])) break;
        /* Even if count + releases fits, occupied IDs can be exhausted only
         * if a caller violates the complete snapshot contract. */
        if (j == max) return 0;
        next[j] = decoded[i];
        if (!split) record(r.bytes[0], (uint8_t)j, &next[j], 1);
    }
    if (split)
        for (size_t i=0; i<max; ++i)
            if (next[i].active) record(r.bytes[1], (uint8_t)i, &next[i], 1);
    for (size_t i=0; i<max; ++i) s->slots[i] = next[i];
    *out = r;
    return 1;
}

int x610_hid_pen(x610_hid *s, const x610_pen_sample *p, uint8_t out[X610_HID_PEN_BYTES])
{
    if (!s || !s->initialized || !p || !out || p->in_range>1 || p->tip>1 || p->barrel>1 ||
        (!p->in_range && (p->tip || p->barrel))) return 0;
    uint16_t x=s->pen_x, y=s->pen_y, pressure=0;
    if (p->in_range) {
        uint16_t nx, ny;
        if (!xy(&s->pen,p->x,p->y,&nx,&ny)) return 0;
        /* First report after tip-up keeps last on-surface coordinate. */
        if (!(s->pen_tip && !p->tip)) { x=nx; y=ny; }
        if (p->tip && !scale(s->pen.pressure,p->pressure,4095,&pressure)) return 0;
    }
    out[0]=2; out[1]=(uint8_t)(p->tip | (p->in_range<<1) | (p->barrel<<2));
    put16(out+2,x); put16(out+4,y); put16(out+6,pressure);
    s->pen_x=x; s->pen_y=y; s->pen_range=p->in_range; s->pen_tip=p->tip;
    return 1;
}

int x610_hid_contact_max(const x610_hid *s, uint8_t out[2])
{
    if (!s || !s->initialized || !out) return 0;
    out[0]=3; out[1]=s->touch.max_contacts;
    return 1;
}

/* Report layout and descriptor authored together, per HID digitizer usages. */
typedef struct { uint8_t *out; size_t pos, max; int ok; } writer;
static void emit(writer *w,const uint8_t *b,size_t n)
{
    if (!w->ok || n>w->max-w->pos) { w->ok=0; return; }
    for (size_t i=0;i<n;++i) w->out[w->pos++]=b[i];
}
#define EMIT(w,...) do { const uint8_t b[]={__VA_ARGS__}; emit((w),b,sizeof b); } while (0)

static void coords(writer *w,uint8_t usage,uint16_t physical)
{
    /* Push globals, Generic Desktop X/Y, 0..32767, SI linear cm x 10^-3. */
    EMIT(w,0xA4,0x05,0x01,0x09,usage,0x15,0x00,0x26,0xFF,0x7F,
         0x35,0x00,0x46,(uint8_t)physical,(uint8_t)(physical>>8),
         0x55,0x0D,0x65,0x11,0x75,0x10,0x95,0x01,0x81,0x02,0xB4);
}

size_t x610_hid_descriptor(const x610_hid *s,uint8_t *out,size_t capacity)
{
    if (!s || !s->initialized || !out) return 0;
    /* Construct privately to avoid handing callers partial descriptors. */
    uint8_t descriptor[X610_HID_DESCRIPTOR_BYTES];
    writer a={descriptor,0,sizeof descriptor,1}; writer *w=&a;
    uint8_t max=s->touch.max_contacts;
    EMIT(w,0x05,0x0D,0x09,0x04,0xA1,0x01,0x85,0x01);
    EMIT(w,0x09,0x54,0x15,0x00,0x25,max,0x75,0x08,0x95,0x01,0x81,0x02);
    for (uint8_t i=0;i<max;++i) {
        EMIT(w,0x09,0x22,0xA1,0x02,0x09,0x42,0x15,0x00,0x25,0x01,
             0x75,0x01,0x95,0x01,0x81,0x02,0x75,0x07,0x95,0x01,0x81,0x03,
             0x09,0x51,0x15,0x00,0x25,(uint8_t)(max>1?max-1:1),0x75,0x08,0x95,0x01,0x81,0x02);
        coords(w,0x30,s->touch.width); coords(w,0x31,s->touch.height);
        EMIT(w,0xC0);
    }
    EMIT(w,0x85,0x03,0x09,0x55,0x15,0x00,0x25,max,0x75,0x08,0x95,0x01,0xB1,0x02,0xC0);
    EMIT(w,0x05,0x0D,0x09,0x02,0xA1,0x01,0x85,0x02,0x09,0x20,0xA1,0x00,
         0x09,0x42,0x09,0x32,0x09,0x44,0x15,0x00,0x25,0x01,
         0x75,0x01,0x95,0x03,0x81,0x02,0x75,0x05,0x95,0x01,0x81,0x03);
    coords(w,0x30,s->pen.width); coords(w,0x31,s->pen.height);
    EMIT(w,0x09,0x30,0x15,0x00,0x26,0xFF,0x0F,0x75,0x10,0x95,0x01,0x81,0x02,0xC0,0xC0);
    if (!a.ok || capacity<a.pos) return 0;
    for (size_t i=0;i<a.pos;++i) out[i]=descriptor[i];
    return a.pos;
}
