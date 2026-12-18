// Read-only ACPI inspection in the pre-ExitBootServices identity map.
#include <stdint.h>
typedef struct {
    uint32_t type, pad;
    uint64_t start, virtual_address, pages, attributes;
} Descriptor;
typedef struct {
    const uint8_t *bytes;
    uint64_t size, stride;
} Map;

static uint64_t le(const uint8_t *p,unsigned n){
    uint64_t v=0;
    while(n) v=(v<<8)|p[--n];
    return v;
}
static int match(const uint8_t *a,const char *s){
    for(int i=0;s[i];i++) if(a[i]!=(uint8_t)s[i]) return 0;
    return 1;
}
static int checksum(const uint8_t *p,unsigned n){
    uint8_t sum=0;
    for(unsigned i=0;i<n;i++)sum+=p[i];
    return sum==0;
}
static int mapped(Map m,uint64_t addr,uint64_t n){
    if(!addr || !n || n>UINT64_MAX-addr || m.stride<sizeof(Descriptor)
       || m.size%m.stride || !m.bytes) return 0;
    for(uint64_t i=0;i<m.size;i+=m.stride){
        const uint8_t *d=m.bytes+i;
        uint64_t type=le(d,4),base=le(d+8,8),pages=le(d+24,8);
        // EfiACPIReclaimMemory and EfiACPIMemoryNVS only. Reject read-protected pages.
        if((type!=9 && type!=10) || (le(d+32,8)&0x2000) ||
           base>addr || pages>((UINT64_MAX-base)>>12)) continue;
        if(addr+n<=base+(pages<<12)) return 1;
    }
    return 0;
}
static const uint8_t *sdt(Map m,uint64_t a,uint32_t *budget){
    if(!mapped(m,a,36)) return 0;
    const uint8_t *p=(const uint8_t*)(uintptr_t)a;
    uint32_t n=le(p+4,4);
    if(n<36 || n>*budget || !mapped(m,a,n) || !checksum(p,n)) return 0;
    *budget-=n;
    return p;
}
static int rsdp_ok(Map m,const uint8_t *r){
    return mapped(m,(uintptr_t)r,36) && match(r,"RSD PTR ") && r[15]>=2 &&
           le(r+20,4)==36 && checksum(r,20) && checksum(r,36);
}
// Structure and checksum evidence only. No AML evaluation or platform approval.
static int inspect(Map m,const uint8_t *r){
    if(!rsdp_ok(m,r)) return 0;
    uint32_t budget=16*1024*1024;
    const uint8_t *x=sdt(m,le(r+24,8),&budget);
    if(!x || !match(x,"XSDT")) return 0;
    unsigned len=le(x+4,4);
    if((len-36)%8 || len>36+8*512) return 0;
    unsigned fadt=0,madt=0,timer=0;
    for(unsigned i=36;i<len;i+=8){
        uint64_t a=le(x+i,8);
        for(unsigned j=36;j<i;j+=8) if(le(x+j,8)==a) return 0;
        const uint8_t *p=sdt(m,a,&budget);
        if(!p) return 0;
        unsigned n=le(p+4,4);
        if(match(p,"FACP")){
            if(++fadt!=1 || n<148) return 0;
            const uint8_t *dsdt=sdt(m,le(p+140,8),&budget);
            if(!dsdt || !match(dsdt,"DSDT") || le(dsdt+4,4)==36) return 0;
        }else if(match(p,"APIC")){
            if(++madt!=1 || n<=44) return 0;
            int cpu=0,dist=0;
            for(unsigned j=44;j<n;){
                if(n-j<2 || p[j+1]<2 || p[j+1]>n-j) return 0;
                if(p[j]==11 && p[j+1]>=76 && (le(p+j+12,4)&1)) cpu=1;
                if(p[j]==12 && p[j+1]>=24) dist=1;
                j+=p[j+1];
            }
            if(!cpu || !dist) return 0;
        }else if(match(p,"GTDT")){
            if(++timer!=1 || n<96) return 0;
        }
    }
    return fadt && madt && timer;
}
