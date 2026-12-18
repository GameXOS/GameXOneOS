#pragma once
#include <algorithm>
#include <cmath>
#include <vector>
struct Budget {
    int hz, layers=6, stable=0;
    double fps=0,p95=0;
    int late=0;
    std::vector<double> times;
    explicit Budget(int refresh):hz(std::clamp(refresh,30,240)) {}
    bool frame(double ms){
        if(!std::isfinite(ms)||ms<=0)return false;
        times.push_back(ms);
        if(times.size()<size_t(hz))return false;
        std::sort(times.begin(),times.end());
        p95=times[(times.size()*95-1)/100];
        double total=0, period=1000.0/hz;
        late=0;
        for(double x:times){total+=x;late+=x>period*1.5;}
        fps=1000*times.size()/total;
        if(p95>period*1.35||fps<hz*.90){
            layers=std::max(2,layers-1);stable=0;
        }else if(p95<period*1.13&&fps>hz*.97){
            if(++stable==5){layers=std::min(8,layers+1);stable=0;}
        }else stable=0;
        times.clear();
        return true;
    }
};
