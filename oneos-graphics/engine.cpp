#define NOMINMAX
#define UNICODE
#include <windows.h>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <dxgi1_3.h>
#include <wrl/client.h>
#include <chrono>
#include <condition_variable>
#include <thread>
#include <mutex>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include "frame.h"
using Microsoft::WRL::ComPtr;
using Clock=std::chrono::steady_clock;
void check(HRESULT hr){if(FAILED(hr))throw std::runtime_error("Direct3D operation failed");}
struct Params {float x,y,t,n;float wave[8][4];};
// One dedicated simulation thread. The UI thread owns all GPU resources.
class Simulation {
    std::mutex lock; std::condition_variable ready;
    Params next{},last{}; bool pending=false,stop=false;
    std::thread thread;
    void run(){
        for(;;){
            std::unique_lock<std::mutex> guard(lock);
            ready.wait(guard,[&]{return stop||pending;});
            if(stop)return;
            auto p=next;pending=false;
            guard.unlock();
            for(int i=0;i<int(p.n);++i){
                auto w=p.wave[i];
                float a=p.t*(.28f+.035f*i)+i*.71f;
                w[0]=.16f*std::sin(a);w[1]=.12f*std::cos(a*.72f);
                w[2]=.026f*i;w[3]=1.3f+.1f*i;
            }
            guard.lock();last=p;
        }
    }
public:
    Simulation():thread([this]{run();}){}
    ~Simulation(){{std::lock_guard<std::mutex> g(lock);stop=true;}ready.notify_one();thread.join();}
    Params step(Params p){
        std::lock_guard<std::mutex> g(lock);next=p;pending=true;ready.notify_one();
        return last.n?last:p;
    }
};
const char shader[]=R"(
cbuffer Scene : register(b0) {float4 screen; float4 wave[8];}
float4 vs(uint id:SV_VertexID):SV_Position {
    return float4(id==2?3:-1,id==1?3:-1,0,1);
}
float4 ps(float4 pos:SV_Position):SV_Target {
    float2 uv=(pos.xy-screen.xy*.5)/screen.y;
    float3 c=float3(.018,.035,.091)+float3(.022,.045,.095)*saturate(.6-uv.y);
    [loop] for(int i=0;i<(int)screen.w;i++){
        float4 w=wave[i];
        float d=uv.y-.18*sin(uv.x*w.w*2.8+screen.z*.24+w.x*3)-w.y-w.z+.095;
        float3 hue=lerp(float3(.09,.95,.85),float3(.63,.23,1),saturate(i*.17));
        c+=hue*(.28*exp2(-abs(d)*92)+.18*exp2(-abs(d)*14));
    }
    return float4(c,1);
})";
ComPtr<ID3DBlob> compile(const char* name,const char* target){
    ComPtr<ID3DBlob> code,errors;
    HRESULT hr=D3DCompile(shader,strlen(shader),nullptr,nullptr,nullptr,name,target,D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&errors);
    if(errors)fprintf(stderr,"%s",(char*)errors->GetBufferPointer());
    check(hr);return code;
}
LRESULT CALLBACK windowProc(HWND w,UINT msg,WPARAM key,LPARAM l){
    if(msg==WM_KEYDOWN && key==VK_ESCAPE){DestroyWindow(w);return 0;}
    if(msg==WM_DESTROY){PostQuitMessage(0);return 0;}
    return DefWindowProc(w,msg,key,l);
}
int main(int argc,char** argv) try{
    bool test=argc==2&&!strcmp(argv[1],"--warp-test");
    SetProcessDPIAware();
    WNDCLASS wc{};wc.lpfnWndProc=windowProc;wc.hInstance=GetModuleHandle(nullptr);
    wc.lpszClassName=L"OneOSGraphics";wc.hCursor=LoadCursor(nullptr,IDC_ARROW);
    RegisterClass(&wc);
    HWND window=CreateWindow(wc.lpszClassName,L"OneOS PC | Graphics Lab",WS_OVERLAPPEDWINDOW,
        CW_USEDEFAULT,CW_USEDEFAULT,1100,720,nullptr,nullptr,wc.hInstance,nullptr);
    if(!window)return 2;
    ComPtr<ID3D11Device> dev;ComPtr<ID3D11DeviceContext> ctx;
    D3D_FEATURE_LEVEL level=D3D_FEATURE_LEVEL_11_0;
    check(D3D11CreateDevice(nullptr,test?D3D_DRIVER_TYPE_WARP:D3D_DRIVER_TYPE_HARDWARE,nullptr,0,
          &level,1,D3D11_SDK_VERSION,&dev,nullptr,&ctx));
    ComPtr<IDXGIDevice1> dx;check(dev.As(&dx));check(dx->SetMaximumFrameLatency(1));
    ComPtr<IDXGIAdapter> adapter;check(dx->GetAdapter(&adapter));
    ComPtr<IDXGIFactory2> factory;check(adapter->GetParent(IID_PPV_ARGS(&factory)));
    ComPtr<IDXGISwapChain1> swap;
    if(!test){
        DXGI_SWAP_CHAIN_DESC1 desc{};desc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;desc.BufferCount=2;
        desc.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;desc.SampleDesc.Count=1;
        desc.SwapEffect=DXGI_SWAP_EFFECT_FLIP_DISCARD;
        check(factory->CreateSwapChainForHwnd(dev.Get(),window,&desc,nullptr,nullptr,&swap));
        ShowWindow(window,SW_SHOW);
    }
    auto v=compile("vs","vs_5_0"),p=compile("ps","ps_5_0");
    ComPtr<ID3D11VertexShader> vs; ComPtr<ID3D11PixelShader> ps;
    check(dev->CreateVertexShader(v->GetBufferPointer(),v->GetBufferSize(),nullptr,&vs));
    check(dev->CreatePixelShader(p->GetBufferPointer(),p->GetBufferSize(),nullptr,&ps));
    ctx->VSSetShader(vs.Get(),nullptr,0);ctx->PSSetShader(ps.Get(),nullptr,0);
    ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    D3D11_BUFFER_DESC bd{};bd.ByteWidth=sizeof(Params);bd.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
    ComPtr<ID3D11Buffer> buf;check(dev->CreateBuffer(&bd,nullptr,&buf));
    ctx->PSSetConstantBuffers(0,1,buf.GetAddressOf());
    ComPtr<ID3D11RenderTargetView> target;ComPtr<ID3D11Texture2D> tex;
    int width=0,height=0,frames=0;Budget budget(60);Simulation sim;
    auto start=Clock::now(),prev=start;
    HMONITOR monitor=nullptr;
    for(;;){
        MSG msg{};
        while(PeekMessage(&msg,nullptr,0,0,PM_REMOVE)){
            if(msg.message==WM_QUIT)return 0;
            TranslateMessage(&msg);DispatchMessage(&msg);
        }
        if(!test && IsIconic(window)){WaitMessage();prev=Clock::now();continue;}
        auto current=MonitorFromWindow(window,MONITOR_DEFAULTTONEAREST);
        if(current!=monitor||frames%120==0){
            monitor=current;
            MONITORINFOEX info{};info.cbSize=sizeof(info);
            DEVMODE mode{};mode.dmSize=sizeof(mode);
            if(GetMonitorInfo(monitor,&info)&&EnumDisplaySettings(info.szDevice,ENUM_CURRENT_SETTINGS,&mode)
                &&mode.dmDisplayFrequency>=30 && int(mode.dmDisplayFrequency)!=budget.hz)budget=Budget(mode.dmDisplayFrequency);
        }
        RECT r{};GetClientRect(window,&r);
        int w=test?320:r.right,h=test?180:r.bottom;
        if(!w||!h){Sleep(80);continue;}
        if(w!=width||h!=height){
            ctx->OMSetRenderTargets(0,nullptr,nullptr);target.Reset();tex.Reset();
            if(test){
                D3D11_TEXTURE2D_DESC d{};d.Width=w;d.Height=h;d.MipLevels=d.ArraySize=d.SampleDesc.Count=1;
                d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.BindFlags=D3D11_BIND_RENDER_TARGET;
                check(dev->CreateTexture2D(&d,nullptr,&tex));
            }else{
                check(swap->ResizeBuffers(0,w,h,DXGI_FORMAT_UNKNOWN,0));
                check(swap->GetBuffer(0,IID_PPV_ARGS(&tex)));
            }
            width=w;height=h;
            check(dev->CreateRenderTargetView(tex.Get(),nullptr,&target));
            D3D11_VIEWPORT vp{0,0,float(w),float(h),0,1};ctx->RSSetViewports(1,&vp);
            prev=Clock::now();budget.times.clear();
        }
        auto t=Clock::now();
        Params state=sim.step({float(w),float(h),std::chrono::duration<float>(t-start).count(),float(budget.layers),{}});
        ctx->UpdateSubresource(buf.Get(),0,nullptr,&state,0,0);
        ctx->OMSetRenderTargets(1,target.GetAddressOf(),nullptr);
        ctx->Draw(3,0);++frames;
        if(test){
            if(frames<16)continue;
            D3D11_TEXTURE2D_DESC d{};tex->GetDesc(&d);d.BindFlags=0;d.Usage=D3D11_USAGE_STAGING;d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
            ComPtr<ID3D11Texture2D> read;check(dev->CreateTexture2D(&d,nullptr,&read));
            ctx->CopyResource(read.Get(),tex.Get());D3D11_MAPPED_SUBRESOURCE m{};
            check(ctx->Map(read.Get(),0,D3D11_MAP_READ,0,&m));
            unsigned lo=255,hi=0;
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                unsigned value=((unsigned char*)m.pData)[y*m.RowPitch+x*4+1];
                lo=std::min(lo,value);hi=std::max(hi,value);
            }
            ctx->Unmap(read.Get(),0);
            printf("x64 WARP only: %d frames, green channel %u to %u\n",frames,lo,hi);
            return hi-lo>40?0:3;
        }
        auto status=swap->Present(1,0);check(status);
        if(status==DXGI_STATUS_OCCLUDED){Sleep(150);prev=Clock::now();continue;}
        auto now=Clock::now();
        if(budget.frame(std::chrono::duration<double,std::milli>(now-prev).count())){
            wchar_t title[256];
            swprintf_s(title,L"OneOS PC | %.1f FPS | p95 %.1f ms | late %d | %d Hz | layers %d",budget.fps,budget.p95,budget.late,budget.hz,budget.layers);
            SetWindowText(window,title);
        }
        prev=now;
    }
}catch(const std::exception& err){fprintf(stderr,"%s\n",err.what());return 1;}
