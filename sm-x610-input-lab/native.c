#include <jni.h>
#include "x610_hid.h"

static x610_hid hid;

JNIEXPORT jboolean JNICALL Java_tr_gamexos_x610inputlab_LabActivity_resetCore(JNIEnv *env,jclass cls)
{
    (void)env;(void)cls;
    /* App-view normalized coordinates and fixture dimensions only. Actual
       Android ranges are separately reported; these are NOT SPI/I2C limits. */
    const x610_calibration c={{0,10000},{0,10000},{0,4095},26600,16600,10,0,0,0};
    return x610_hid_init(&hid,&c,&c) ? JNI_TRUE : JNI_FALSE;
}

JNIEXPORT jbyteArray JNICALL Java_tr_gamexos_x610inputlab_LabActivity_touchCore(JNIEnv *env,jclass cls,jintArray a)
{
    (void)cls;
    if (!a) return NULL;
    jsize n=(*env)->GetArrayLength(env,a);
    if (n<0 || n%3 || n>30) return NULL;
    jint data[30];
    if (n) (*env)->GetIntArrayRegion(env,a,0,n,data);
    if ((*env)->ExceptionCheck(env)) return NULL;
    x610_contact c[10];
    for (jsize i=0;i<n/3;i++) {
        c[i].tracking_id=data[i*3];
        c[i].x=data[i*3+1]; c[i].y=data[i*3+2];
    }
    x610_touch_reports r;
    if (!x610_hid_touch(&hid,c,(size_t)n/3,&r)) return NULL;
    jbyte out[2+2*X610_HID_TOUCH_BYTES];
    out[0]=(jbyte)r.count; out[1]=(jbyte)r.length;
    for (uint8_t i=0;i<r.count;i++)
        for (size_t j=0;j<r.length;j++) out[2+i*r.length+j]=(jbyte)r.bytes[i][j];
    jsize size=(jsize)(2+r.count*r.length);
    jbyteArray result=(*env)->NewByteArray(env,size);
    if (result) (*env)->SetByteArrayRegion(env,result,0,size,out);
    return result;
}
JNIEXPORT jbyteArray JNICALL Java_tr_gamexos_x610inputlab_LabActivity_penCore(JNIEnv *env,jclass cls,jint x,jint y,jint pressure,jint flags)
{
    (void)cls;
    if (flags<0 || flags>7) return NULL;
    const x610_pen_sample p={x,y,pressure,(uint8_t)((flags>>1)&1),(uint8_t)(flags&1),(uint8_t)((flags>>2)&1)};
    uint8_t out[X610_HID_PEN_BYTES];
    if (!x610_hid_pen(&hid,&p,out)) return NULL;
    jbyteArray result=(*env)->NewByteArray(env,X610_HID_PEN_BYTES);
    if (result) (*env)->SetByteArrayRegion(env,result,0,X610_HID_PEN_BYTES,(const jbyte *)out);
    return result;
}
