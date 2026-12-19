// Host callbacks exercise the EFI loop without executing the embedded ARM64 image.
#include "menu.c"
#include <assert.h>
#include <stdio.h>
static unsigned waits,loaded,started,pos;
static Key *keys;
static Status read_key(Input *in,Key *k) {
    (void)in;
    if (!keys || (!keys[pos].ch && !keys[pos].scan)) return 1;
    *k=keys[pos++];return 0;
}
static Status write_msg(Output *out,const uint16_t *v){(void)out;(void)v;return 0;}
static Status stall(uint64_t n){if(n==100000) waits++;return 0;}
static Status load(uint8_t a,void *b,void *c,void *d,uint64_t n,void **h){
    assert(a==0 && b==NULL && c==NULL && d==recovery && n==sizeof(recovery)); *h=d;loaded++;return 0;
}
static Status start(void *h,uint64_t *a,uint16_t **b){assert(h==recovery && !a && !b);started++;return 0;}
static void run(Key *input,unsigned delay,unsigned count) {
    Input in={.read=read_key};Output out={.write=write_msg};
    struct Services bs={.load=load,.start=start,.stall=stall};
    System s={.in=&in,.out=&out,.boot=&bs};
    pos=waits=loaded=started=0;keys=input;
    assert(!efi_main(NULL,&s));
    assert(waits==delay && loaded==count && started==count);
}
int main(void){
    run(NULL,50,1);
    run((Key[]){{0,'1'},{0,'2'},{23,0},{0,0}},2,0);
    run((Key[]){{2,0},{0,13},{1,0},{0,13},{0,'3'},{0,0}},4,1);
    run((Key[]){{0,13},{0,0}},0,1);
    puts("Four host EFI callback scenarios passed");
}
