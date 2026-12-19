#ifndef GAME_X610_HID_H
#define GAME_X610_HID_H

#include <stddef.h>
#include <stdint.h>

/* Offline protocol core only. No bus access, OS driver or installation API. */
#define X610_HID_MAX_CONTACTS 10u
#define X610_HID_TOUCH_BYTES (2u + 6u * X610_HID_MAX_CONTACTS)
#define X610_HID_PEN_BYTES 8u
#define X610_HID_DESCRIPTOR_BYTES 1536u

typedef struct {
    int32_t min, max;
} x610_axis;

typedef struct {
    x610_axis x, y, pressure;
    /* Hundredths of a millimetre: caller must supply verified measurements. */
    uint16_t width, height;
    uint8_t max_contacts, swap_xy, flip_x, flip_y;
} x610_calibration;

typedef struct {
    int32_t tracking_id, x, y;
} x610_contact;

typedef struct {
    int32_t tracking_id;
    uint16_t x, y;
    uint8_t active;
} x610_slot;

typedef struct {
    x610_calibration touch, pen;
    x610_slot slots[X610_HID_MAX_CONTACTS];
    uint16_t pen_x, pen_y;
    uint8_t pen_range, pen_tip, initialized;
} x610_hid;

typedef struct {
    uint8_t count; /* 1 or 2 reports; send in order, never truncate. */
    uint8_t bytes[2][X610_HID_TOUCH_BYTES];
    size_t length;
} x610_touch_reports;

typedef struct {
    int32_t x, y, pressure;
    uint8_t in_range, tip, barrel;
} x610_pen_sample;

/* Separate digitizer calibrations; raw ranges are NOT assumed from display pixels. */
int x610_hid_init(x610_hid *s, const x610_calibration *touch, const x610_calibration *pen);
/* Complete, synchronized decoded contact snapshot (e.g. after Linux SYN_REPORT).
 * Stable nonnegative tracking IDs; invalid snapshot leaves state/output unchanged.
 * A release-heavy replacement may generate two independently valid frames. */
int x610_hid_touch(x610_hid *s, const x610_contact *contacts, size_t count, x610_touch_reports *out);
int x610_hid_pen(x610_hid *s, const x610_pen_sample *sample, uint8_t out[X610_HID_PEN_BYTES]);
/* Original HID descriptor for the generated reports, not a verified SM-X610
 * firmware descriptor. No OS registration or input injection is performed. */
size_t x610_hid_descriptor(const x610_hid *s, uint8_t *out, size_t capacity);
int x610_hid_contact_max(const x610_hid *s, uint8_t out[2]);

#endif
