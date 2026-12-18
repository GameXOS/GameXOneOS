#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "acpi.h"

static uint8_t page[4096] __attribute__((aligned(4096)));
static void put(uint8_t *p,uint64_t v,unsigned n){
    while(n--){ *p++=v; v>>=8; }
}
static void fix(uint8_t *p,unsigned n,unsigned at){
    p[at]=0;
    for(unsigned i=0;i<n;i++) if(i!=at) p[at]-=p[i];
}
static void table(uint8_t *p,const char *sig,unsigned n){
    memcpy(p,sig,4);
    put(p+4,n,4);
    fix(p,n,9);
}
int main(void){
    Descriptor d={9,0,(uintptr_t)page,0,1,0};
    Map m={(void*)&d,sizeof d,sizeof d};
    uint8_t *r=page,*x=r+64,*f=x+128,*a=f+256,*t=a+256,*s=t+128;
    memcpy(r,"RSD PTR ",8);
    r[15]=2;r[20]=36;
    put(r+24,(uintptr_t)x,8);
    fix(r,20,8);fix(r,36,32);
    put(x+36,(uintptr_t)f,8);put(x+44,(uintptr_t)a,8);put(x+52,(uintptr_t)t,8);
    table(x,"XSDT",60);
    put(f+140,(uintptr_t)s,8);
    table(f,"FACP",244);
    table(s,"DSDT",40);
    a[44]=11;a[45]=80;a[56]=1;a[124]=12;a[125]=24;
    table(a,"APIC",148);table(t,"GTDT",96);
    assert(inspect(m,r));
    d.type=11; assert(!inspect(m,r)); d.type=10;
    d.attributes=0x2000; assert(!inspect(m,r)); d.attributes=0;
    assert(!mapped(m,UINT64_MAX-4,8));
    assert(!mapped(m,(uintptr_t)page+4095,2));
    assert(!inspect((Map){m.bytes,m.size,0},r));
    for(unsigned i=0;i<6;i++){
        uint8_t *p=((uint8_t*[]){r,x,f,a,t,s})[i];
        p[0]^=1;assert(!inspect(m,r));p[0]^=1;
    }
    a[45]=0;fix(a,148,9);assert(!inspect(m,r));
    a[45]=80;fix(a,148,9);assert(inspect(m,r));
    put(x+52,(uintptr_t)a,8);fix(x,60,9);assert(!inspect(m,r));
    put(x+52,UINT64_MAX,8);fix(x,60,9);assert(!inspect(m,r));
    put(x+52,(uintptr_t)t,8);fix(x,60,9);
    put(s+4,UINT32_MAX,4);assert(!inspect(m,r));
    puts("ACPI fixture and negative checks passed");
}
