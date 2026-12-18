// Standalone EFI recovery inspector. No variables, disks or ACPI tables are changed.
#include "efi.h"
static int equal(const Guid *x,const Guid *y){
    const uint8_t *a=(const uint8_t*)x,*b=(const uint8_t*)y;
    for(int i=0;i<16;i++)if(a[i]!=b[i])return 0;
    return 1;
}
static int match(const uint8_t *a,const char *s){
    for(int i=0;s[i];i++)if(a[i]!=(uint8_t)s[i])return 0;
    return 1;
}
static int checksum(const uint8_t *p,unsigned n){
    uint8_t sum=0;
    for(unsigned i=0;i<n;i++)sum+=p[i];
    return sum==0;
}
Status efi_main(void *image,System *t){
    (void)image;
    const Guid acpi={0x8868e871,0xe4f1,0x11d3,{0xbc,0x22,0,0x80,0xc7,0x3c,0x88,0x81}};
    const Guid dt={0xb1b621d5,0xf19c,0x41a5,{0x83,0x0b,0xd9,0x15,0x2c,0x69,0xaa,0xe0}};
    int rsdp=0,fdt=0;
    say("Recovery EFI started\r\n");
    if(t->entries && t->count<=4096)for(uint64_t i=0;i<t->count;i++){
        Entry *e=&t->entries[i];
        const uint8_t *p=e->ptr;
        if(!p)continue;
        if(equal(&e->guid,&acpi)&&match(p,"RSD PTR ")&&checksum(p,20)&&p[15]>=2
            &&p[20]==36&&!p[21]&&!p[22]&&!p[23]&&checksum(p,36))rsdp++;
        if(equal(&e->guid,&dt)&&p[0]==0xd0&&p[1]==0x0d&&p[2]==0xfe&&p[3]==0xed)fdt++;
    }
    if(rsdp==1)say("ACPI 2.0 RSDP checksum valid\r\n");
    else say("ACPI 2.0 RSDP unavailable or ambiguous\r\n");
    if(fdt==1)say("FDT header found\r\n");
    say("SM-X610 / gts9fepwifi / s5e8835: no approved Windows platform\r\n");
    say("No storage changes. Returning to the parent menu.\r\n");
    return 0;
}
