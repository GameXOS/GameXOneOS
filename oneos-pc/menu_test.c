#include "efi.h"
#include "menu_policy.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    for(unsigned target=0;target<=4;target++) {
        Menu m=initial_menu(target,5);
        assert(m.selected==RECOVERY && m.ticks==50);
        assert(step(&m,(Key){0,13})==OPEN_REPORT);
    }
    Menu m=initial_menu(RECOVERY,1);
    assert(initial_menu(WINDOWS,0).ticks==50);
    assert(initial_menu(ONEOS,61).ticks==50);
    assert(step(&m,(Key){2,0})==MOVED && m.selected==WINDOWS);
    assert(step(&m,(Key){0,13})==REFUSED && m.selected==RECOVERY);
    assert(step(&m,(Key){1,0})==MOVED && m.selected==ONEOS);
    assert(step(&m,(Key){0,13})==REFUSED);
    assert(step(&m,(Key){0,'1'})==REFUSED);
    assert(step(&m,(Key){0,'2'})==REFUSED);
    assert(step(&m,(Key){0,'3'})==OPEN_REPORT);
    assert(step(&m,(Key){23,0})==RETURN_FIRMWARE);
    assert(step(&m,(Key){0,27})==RETURN_FIRMWARE);
    assert(step(&m,(Key){0,'x'})==WAIT);
    assert(m.ticks==10);
    m.ticks=0;
    assert(step(&m,(Key){0,'1'})==TIMED_OUT);
    puts("Menu defaults, keys, refusals and expiry passed");
}
