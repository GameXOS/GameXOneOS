#include "frame.h"
#include <cassert>
#include <cstdio>
int main(){
    for(int hz:{60,90,120,144}){
        Budget b(hz);
        for(int i=0;i<hz*10;i++)b.frame(2000./hz);
        assert(b.layers==2 && b.late==hz);
        for(int i=0;i<hz*4;i++)b.frame(1000./hz);
        assert(b.layers==2);
        for(int i=0;i<hz*40;i++)b.frame(1000./hz);
        assert(b.layers==8 && b.late==0);
        for(int i=0;i<hz;i++)b.frame(i%10==0?70:1000./hz);
        assert(b.layers==7 && b.p95==70);
    }
    puts("PASS: synthetic frame budgets, hysteresis and bounds at 60/90/120/144 Hz");
}
