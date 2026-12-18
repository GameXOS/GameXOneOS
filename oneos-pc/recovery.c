// Standalone EFI recovery inspector. No variables, disks or ACPI tables are changed.
#include "efi.h"
static int equal(const Guid *x,const Guid *y){
    const uint8_t *a=(const uint8_t*)x,*b=(const uint8_t*)y;
    for(int i=0;i<16;i++)if(a[i]!=b[i])return 0;
    return 1;
}
#include "acpi.h"
static uint64_t descriptors[16384];
Status efi_main(void *image,System *t){
    (void)image;
    const Guid acpi={0x8868e871,0xe4f1,0x11d3,{0xbc,0x22,0,0x80,0xc7,0x3c,0x88,0x81}};
    const Guid dt={0xb1b621d5,0xf19c,0x41a5,{0x83,0x0b,0xd9,0x15,0x2c,0x69,0xaa,0xe0}};
    int rsdp=0,fdt=0;
    const uint8_t *root=NULL;
    uint64_t size=sizeof descriptors,key=0,stride=0;
    uint32_t version=0;
    say("Recovery EFI started\r\n");
    if(t->boot->getMap(&size,descriptors,&key,&stride,&version) ||
       size>sizeof descriptors || version!=1) size=0;
    Map map={(const uint8_t*)descriptors,size,stride};
    if(t->entries && t->count<=4096)for(uint64_t i=0;i<t->count;i++){
        Entry *e=&t->entries[i];
        const uint8_t *p=e->ptr;
        if(equal(&e->guid,&acpi)){ rsdp++; root=p; }
        if(equal(&e->guid,&dt) && p) fdt++;
    }
    if(rsdp==1 && rsdp_ok(map,root)){
        say("ACPI 2.0 RSDP checksum valid\r\n");
        if(inspect(map,root)){
            say("XSDT FADT DSDT MADT GTDT checks passed\r\n");
#ifdef QEMU_LAB
            uint16_t hex[19];
            for(int j=0;j<16;j++) hex[j]="0123456789abcdef"[((uintptr_t)root>>(60-4*j))&15];
            hex[16]=13; hex[17]=10; hex[18]=0;
            say("QEMU RSDP ");
            t->out->write(t->out,hex);
#endif
        }
        else say("ACPI tree incomplete or invalid\r\n");
    }else say("ACPI root unavailable, unsafe or ambiguous\r\n");
    if(fdt==1)say("FDT pointer advertised, unverified\r\n");
    say("SM-X610 / gts9fepwifi / s5e8835: no approved Windows platform\r\n");
    say("No storage changes. Returning to the parent menu.\r\n");
    return 0;
}
