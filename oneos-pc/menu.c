#include "efi.h"
#include "child.inc"
#include "menu_policy.h"
#ifndef MENU_SECONDS
#define MENU_SECONDS 5
#endif
static void show_choice(System *t, unsigned index) {
    if (index == WINDOWS) say("Selected Windows [blocked]\r\n");
    else if (index == ONEOS) say("Selected OneOS [blocked]\r\n");
    else say("Selected Recovery report\r\n");
}
Status efi_main(void *image,System *t) {
    void *child=NULL;
    say("\r\nOneOS PC ARM64 - hardware validation required\r\n");
    say("1 Windows 11 / Tiny11 ARM64 [blocked]\r\n2 OneOS [blocked]\r\n3 Recovery report [default]\r\n");
    say("Up/Down and Enter or 1-3. Esc returns to firmware.\r\n");
    Menu menu = initial_menu(RECOVERY, MENU_SECONDS);
    for (;;) {
        if (menu.ticks && menu.ticks % 10 == 0) {
            unsigned n = menu.ticks / 10;
            uint16_t remaining[] = {'0'+n/10, '0'+n%10, 's', 13, 10, 0};
            say("Recovery in ");
            t->out->write(t->out, remaining);
        }
        Key k = {0,0};
        if (menu.ticks && t->in && t->in->read && t->in->read(t->in,&k))
            k = (Key){0,0};
        enum Decision action = step(&menu, k);
        if (action == RETURN_FIRMWARE) return 0;
        if (action == OPEN_REPORT) break;
        if (action == TIMED_OUT) {
            say("Timeout: opening Recovery report only.\r\n");
            break;
        }
        if (action == REFUSED)
            say("Boot refused: missing validated platform chain.\r\n");
        if (action == MOVED || action == REFUSED) show_choice(t, menu.selected);
        Status delay = t->boot->stall(100000);
        if (delay) return delay;
        menu.ticks--;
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
