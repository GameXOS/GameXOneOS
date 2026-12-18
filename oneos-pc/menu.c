#include "efi.h"
#include "child.inc"
Status efi_main(void *image,System *t) {
    void *child=NULL;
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
    Status loaded=t->boot->load(0,image,NULL,recovery,sizeof(recovery),&child);
    if(loaded||!child){
        say("Firmware refused recovery load. Stopping.\r\n");
        return loaded?loaded:0x8000000000000001ULL;
    }
    Status rc=t->boot->start(child,NULL,NULL);
    if(rc){say("Recovery returned an error.\r\n");return rc;}
    say("Recovery returned to parent EFI. No OS launched.\r\n");
    t->boot->stall(1500000);
    return 0;
}
