// ARM64 EFI application, read-only diagnostics. No OS loader is trusted yet.
#include <stdint.h>
#include <stddef.h>
typedef uint64_t Status;
typedef struct { uint16_t scan, ch; } Key;
typedef struct Input { void *reset; Status (*read)(struct Input*,Key*); } Input;
typedef struct Output { void *reset; Status (*write)(struct Output*,const uint16_t*); } Output;
typedef struct {
    uint8_t header[24]; void *vendor; uint32_t rev;
    void *inHandle; Input *in; void *outHandle; Output *out;
    void *errHandle,*err,*runtime;
    struct Services { uint8_t header[24]; void *beforeStall[28]; Status (*stall)(uint64_t); } *boot;
} System;
_Static_assert(offsetof(System,boot)==96,"UEFI System Table");
_Static_assert(offsetof(struct Services,stall)==248,"UEFI Stall");
#define say(str) t->out->write(t->out,(const uint16_t*)L##str)
Status efi_main(void *image,System *t) {
    (void)image;
    say("\r\nOneOS PC ARM64 - hardware validation required\r\n");
    say("1 Windows 11 / Tiny11 ARM64 [blocked]\r\n2 OneOS [blocked]\r\n3 Recovery report [default]\r\n");
    say("No matching approved board. Returning to firmware after diagnostics.\r\n");
    for(int i=0;i<50;i++){
        Key k;
        if(!t->in->read(t->in,&k)){
            if(k.ch=='3'||k.ch==13||k.scan==23) break;
            if(k.ch=='1'||k.ch=='2') say("Boot refused: missing validated platform chain.\r\n");
        }
        t->boot->stall(100000);
    }
    say("RECOVERY REPORT: missing board UEFI, ACPI and drivers. No writes.\r\n");
    return 0;
}
