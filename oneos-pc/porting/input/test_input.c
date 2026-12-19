#include "x610_hid.h"
#include "x610_mt.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>

static uint16_t get16(const uint8_t *p) { return (uint16_t)(p[0]|(uint16_t)p[1]<<8); }
static uint8_t *contact(x610_touch_reports *r,unsigned frame,unsigned index) {
    assert(frame<r->count && index<r->bytes[frame][1]); return r->bytes[frame]+2+6*index;
}
static x610_calibration fixture(uint8_t count) {
    /* Synthetic fixture, not a claim about raw SM-X610 axis ranges. */
    x610_calibration c={{-100,900},{0,2000},{0,8191},26600,16600,count,0,0,0};
    return c;
}
/* Independent short-item walk checks input/feature bit lengths, report IDs,
 * and collection/global stack balance (not a Windows HLK certification). */
typedef struct {unsigned id,size,count;} globals;
static void check_descriptor(const uint8_t *d,size_t n,uint8_t max) {
    globals g={0},stack[8]; unsigned depth=0,cols=0,input[4]={0},feature[4]={0};
    for(size_t i=0;i<n;) {
        uint8_t prefix=d[i++]; assert(prefix!=0xfe);
        unsigned len=prefix&3; if(len==3)len=4;
        assert(i+len<=n);
        uint32_t v=0; for(unsigned j=0;j<len;j++)v|=(uint32_t)d[i++]<<(8*j);
        unsigned type=(prefix>>2)&3,tag=prefix>>4;
        if(type==1) {
            if(tag==7)g.size=v;
            else if(tag==8)g.id=v;
            else if(tag==9)g.count=v;
            else if(tag==10){assert(depth<8);stack[depth++]=g;}
            else if(tag==11){assert(depth);g=stack[--depth];}
        } else if(type==0) {
            if(tag==10)cols++;
            else if(tag==12){assert(cols);cols--;}
            else if(tag==8||tag==11) {
                assert(g.id>0&&g.id<4);
                (tag==8?input:feature)[g.id]+=g.size*g.count;
            }
        }
    }
    assert(!cols&&!depth);
    assert(input[1]==(1u+6u*max)*8u && input[2]==56u && input[3]==0);
    assert(feature[1]==0&&feature[2]==0&&feature[3]==8);
}
int main(void) {
    x610_hid h; x610_calibration c=fixture(2); x610_touch_reports r;
    assert(!x610_hid_init(&h,&c,NULL));
    assert(x610_hid_init(&h,&c,&c));
    x610_contact a[]={{45,-100,0},{46,900,2000}};
    assert(x610_hid_touch(&h,a,2,&r)&&r.length==14&&r.count==1&&r.bytes[0][1]==2);
    uint8_t *p=contact(&r,0,0); assert(p[0]==1&&p[1]==0&&get16(p+2)==0&&get16(p+4)==0);
    p=contact(&r,0,1); assert(p[1]==1&&get16(p+2)==32767&&get16(p+4)==32767);
    /* Stable contact IDs even when input order changes. */
    x610_contact b[]={{46,400,1000},{45,0,100}};
    assert(x610_hid_touch(&h,b,2,&r));
    assert(contact(&r,0,0)[1]==0&&contact(&r,0,1)[1]==1);
    assert(get16(contact(&r,0,1)+2)==16384);
    /* Duplicate IDs and out-of-range coordinates fail without state/output mutation. */
    x610_hid before=h; x610_touch_reports saved=r;
    b[1].tracking_id=46; assert(!x610_hid_touch(&h,b,2,&r));
    assert(!memcmp(&before,&h,sizeof h)&&!memcmp(&saved,&r,sizeof r));
    b[1].tracking_id=45;b[1].x=901;assert(!x610_hid_touch(&h,b,2,&r));
    assert(!memcmp(&before,&h,sizeof h));
    /* Capacity-full replacement: releases then fresh contacts in two packets. */
    x610_contact replacement[]={{70,100,100},{71,200,200}};
    assert(x610_hid_touch(&h,replacement,2,&r)&&r.count==2);
    assert(contact(&r,0,0)[0]==0&&contact(&r,0,1)[0]==0);
    assert(get16(contact(&r,0,1)+2)==16384);
    assert(contact(&r,1,0)[0]==1&&contact(&r,1,1)[0]==1);
    assert(x610_hid_touch(&h,replacement,1,&r)&&r.count==1&&r.bytes[0][1]==2);
    assert(contact(&r,0,1)[0]==0);
    assert(x610_hid_touch(&h,NULL,0,&r)&&r.bytes[0][1]==1&&contact(&r,0,0)[0]==0);
    assert(x610_hid_touch(&h,NULL,0,&r)&&r.bytes[0][1]==0);
    /* Pen: hover, tip, barrel, pressure, release location, out-of-range. */
    uint8_t pen[X610_HID_PEN_BYTES];
    x610_pen_sample s={400,1000,0,1,0,0};
    assert(x610_hid_pen(&h,&s,pen)&&pen[0]==2&&pen[1]==2&&get16(pen+6)==0);
    s.tip=1;s.barrel=1;s.pressure=8191;
    assert(x610_hid_pen(&h,&s,pen)&&pen[1]==7&&get16(pen+6)==4095);
    s.tip=0;s.barrel=0;s.x=900;
    assert(x610_hid_pen(&h,&s,pen)&&get16(pen+2)==16384&&get16(pen+6)==0);
    assert(x610_hid_pen(&h,&s,pen)&&get16(pen+2)==32767);
    s.in_range=0;s.x=INT_MIN;assert(x610_hid_pen(&h,&s,pen)&&pen[1]==0&&get16(pen+2)==32767);
    s.tip=1;assert(!x610_hid_pen(&h,&s,pen));
    /* Linux type-B event stream: incremental position, slot selection, up and dropped. */
    x610_mt mt; assert(x610_mt_init(&mt,2));
#define ABS(code,value) assert(x610_mt_event(&mt,&h,X610_EV_ABS,code,value,&r)==0)
#define SYNC() assert(x610_mt_event(&mt,&h,X610_EV_SYN,X610_SYN_REPORT,0,&r)==1)
    ABS(X610_ABS_MT_TRACKING_ID,123); ABS(X610_ABS_MT_POSITION_X,0); ABS(X610_ABS_MT_POSITION_Y,20);
    ABS(X610_ABS_MT_SLOT,1); ABS(X610_ABS_MT_TRACKING_ID,124); ABS(X610_ABS_MT_POSITION_X,100); ABS(X610_ABS_MT_POSITION_Y,80);
    SYNC(); assert(r.bytes[0][1]==2);
    ABS(X610_ABS_MT_POSITION_X,900); SYNC();assert(get16(contact(&r,0,1)+2)==32767);
    ABS(X610_ABS_MT_TRACKING_ID,-1); SYNC();assert(contact(&r,0,1)[0]==0);
    assert(x610_mt_event(&mt,&h,X610_EV_SYN,X610_SYN_DROPPED,0,&r)==-1);
    assert(x610_mt_event(&mt,&h,X610_EV_SYN,X610_SYN_REPORT,0,&r)==-1);
    assert(x610_mt_init(&mt,2)); ABS(X610_ABS_MT_TRACKING_ID,5);
    assert(x610_mt_event(&mt,&h,X610_EV_SYN,X610_SYN_REPORT,0,&r)==-1);
    assert(x610_mt_init(&mt,2));
    assert(x610_mt_event(&mt,&h,X610_EV_ABS,X610_ABS_MT_SLOT,2,&r)==-1);
#undef ABS
#undef SYNC
    /* Descriptor validation at every capacity, including maximum. */
    uint8_t descriptor[X610_HID_DESCRIPTOR_BYTES], feature[2];
    for(uint8_t count=1;count<=X610_HID_MAX_CONTACTS;count++) {
        c=fixture(count);assert(x610_hid_init(&h,&c,&c));
        size_t n=x610_hid_descriptor(&h,descriptor,sizeof descriptor);assert(n);
        check_descriptor(descriptor,n,count);
        assert(x610_hid_contact_max(&h,feature)&&feature[0]==3&&feature[1]==count);
        uint8_t tiny=0xaa;assert(!x610_hid_descriptor(&h,&tiny,1)&&tiny==0xaa);
    }
    c=fixture(2);c.x.min=INT_MIN;c.x.max=INT_MAX;c.swap_xy=1;c.flip_x=1;c.flip_y=1;
    assert(x610_hid_init(&h,&c,&c));
    x610_contact extreme={1,INT_MAX,0};
    assert(x610_hid_touch(&h,&extreme,1,&r)&&get16(contact(&r,0,0)+2)==32767&&get16(contact(&r,0,0)+4)==0);
    puts("SM-X610 offline input port: event decoding, contact lifecycle, pen, report and descriptor checks passed");
    return 0;
}
