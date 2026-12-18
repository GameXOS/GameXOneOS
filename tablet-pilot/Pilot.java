package tr.gamex.pilot;
import android.app.*;
import android.os.*;
import android.content.*;
import android.hardware.usb.*;
import android.hardware.display.DisplayManager;
import android.hardware.input.InputManager;
import android.view.*;
import android.widget.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import org.json.*;
import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;

public class Pilot extends Activity {
    final int mint=0xff76efd4, muted=0xffaec1d7, white=0xfff5faff;
    final String board=Board.resolve(Build.MODEL,Build.DEVICE,Build.SOC_MODEL);
    LinearLayout page;
    TextView details, result;
    Button run, save;
    Waves waves;
    JSONObject data, timing;
    String pending;
    int dp(int i){return Math.round(i*getResources().getDisplayMetrics().density);}
    TextView line(String s,int size,int color){
        TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(color);
        v.setPadding(0,dp(6),0,dp(6));page.addView(v);return v;
    }
    Button action(String title,View.OnClickListener click){
        Button b=new Button(this);b.setAllCaps(false);b.setText(title);b.setTextColor(0xff071729);
        GradientDrawable bg=new GradientDrawable();bg.setCornerRadius(dp(14));bg.setColor(mint);
        b.setBackground(bg);b.setOnClickListener(click);
        LinearLayout.LayoutParams l=new LinearLayout.LayoutParams(-1,dp(52));l.topMargin=dp(12);page.addView(b,l);return b;
    }
    public void onCreate(Bundle b){
        super.onCreate(b);
        ScrollView sc=new ScrollView(this);sc.setBackgroundColor(0xff091323);
        page=new LinearLayout(this);page.setOrientation(LinearLayout.VERTICAL);page.setPadding(dp(24),dp(46),dp(24),dp(54));
        sc.addView(page);setContentView(sc);
        sc.setOnApplyWindowInsetsListener((v,i)->{Insets in=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());v.setPadding(in.left,in.top,in.right,in.bottom);return i;});
        line("ONEOS PC    /    TABLET TESTİ     0.3",13,mint);
        line(board==null?"Profil eşleşmedi":board,25,white);
        line(Build.MODEL+"   ·   "+Build.DEVICE+"   ·   "+Build.SOC_MODEL,15,muted);
        line("Windows kurulumu kapalı",18,0xffffca83);
        line("UEFI, ACPI ve Windows ARM64 sürücüleri doğrulanmadı. Bu uygulama Android donanımını ölçer.",15,muted);
        if(board==null){line("Yalnızca SM-X110 ve SM-X610 Wi-Fi profilleri için. Model, kod adı ve işlemci birlikte eşleşmelidir.",16,white);return;}
        if ("SM-X110".equals(Build.MODEL))
            line("A9 Wi-Fi • Android sürücü denetimi. 32 bit uygulama desteği ve sistem geçişi ayrı kontrol edilmelidir.",14,muted);
        waves=new Waves();page.addView(waves,new LinearLayout.LayoutParams(-1,dp(122)));
        result=line("Android grafik testi 10 saniye sürer. Pencereyi açık tut.",15,white);
        run=action("Grafik testini başlat",v->waves.begin());
        save=action("JSON raporunu kaydet",v->{
            refresh();
            if(data==null)return;
            pending=data.toString();
            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("application/json").putExtra(Intent.EXTRA_TITLE,"OneOS-"+Build.MODEL+".json"),7);
        });
        details=line("",15,muted);action("Donanımı yeniden tara",v->refresh());
        line("Seri numarası, hesap, IP ve MAC adresi toplanmaz. Rapor yalnızca seçtiğin konuma kaydedilir.",13,muted);
        refresh();
    }
    void refresh(){
        if(board==null)return;
        try{
            JSONObject j=new JSONObject();
            j.put("model",Build.MODEL).put("device",Build.DEVICE).put("soc",Build.SOC_MODEL)
              .put("kernel",System.getProperty("os.version")).put("build",Build.ID).put("sdk",Build.VERSION.SDK_INT)
              .put("abis32",new JSONArray(Arrays.asList(Build.SUPPORTED_32_BIT_ABIS)))
              .put("abis64",new JSONArray(Arrays.asList(Build.SUPPORTED_64_BIT_ABIS)))
              .put("architectures",new JSONArray(Arrays.asList(Build.SUPPORTED_ABIS)))
              .put("windows_installation",Board.canInstall()).put("physical_windows_boot_verified",false);
            ActivityManager.MemoryInfo mem=new ActivityManager.MemoryInfo();getSystemService(ActivityManager.class).getMemoryInfo(mem);
            j.put("ram_bytes",mem.totalMem).put("data_free_bytes",getFilesDir().getUsableSpace());
            j.put("battery_percent",getSystemService(BatteryManager.class).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY));
            j.put("thermal_status",getSystemService(PowerManager.class).getCurrentThermalStatus());
            j.put("efi_visible_android",new File("/sys/firmware/efi").isDirectory());
            j.put("acpi_visible_android",new File("/sys/firmware/acpi/tables").isDirectory());
            JSONArray usb=new JSONArray(),displays=new JSONArray(),inputs=new JSONArray();
            UsbManager u=getSystemService(UsbManager.class);
            if(u!=null)for(UsbDevice dev:u.getDeviceList().values())
                usb.put(String.format(Locale.ROOT,"USB\\VID_%04X&PID_%04X",dev.getVendorId(),dev.getProductId()));
            for(Display d:getSystemService(DisplayManager.class).getDisplays()){
                Display.Mode mode=d.getMode();
                displays.put(mode.getPhysicalWidth()+" × "+mode.getPhysicalHeight()+"   "+Math.round(mode.getRefreshRate())+" Hz");
            }
            for(int id:InputDevice.getDeviceIds()){
                InputDevice d=InputDevice.getDevice(id);
                if(d!=null&&!d.isVirtual())inputs.put(new JSONObject().put("sources",d.getSources()).put("vid",d.getVendorId()).put("pid",d.getProductId()));
            }
            j.put("usb",usb).put("displays",displays).put("inputs",inputs).put("android_frame_test",timing);
            data=j;
            details.setText("32 bit ABI   "+Arrays.toString(Build.SUPPORTED_32_BIT_ABIS)+"\n64 bit ABI   "+Arrays.toString(Build.SUPPORTED_64_BIT_ABIS)+"\nEkranlar   "+displays.join(" · ")+"\nUSB   "+(usb.length()==0?"Aygıt görünmüyor":usb.join(", "))+
                "\nGiriş aygıtları   "+inputs.length()+"\nAndroid çekirdeği   "+System.getProperty("os.version")+
                "\nRAM   "+mem.totalMem/1048576+" MiB    ·    Pil   %"+j.getInt("battery_percent")+"\nDerleme   "+Build.ID);
        }catch(Exception e){data=null;details.setText("Donanım raporu alınamadı. "+e.getClass().getSimpleName());}
    }
    protected void onActivityResult(int req,int code,Intent reply){
        super.onActivityResult(req,code,reply);
        if(req!=7||code!=RESULT_OK||reply==null||reply.getData()==null||pending==null)return;
        try(OutputStream o=getContentResolver().openOutputStream(reply.getData(),"wt")){
            if(o==null)throw new IOException();
            o.write(pending.getBytes(StandardCharsets.UTF_8));o.flush();
        }catch(Exception e){Toast.makeText(this,"Kaydetme başarısız",Toast.LENGTH_LONG).show();return;}
        Toast.makeText(this,"Rapor kaydedildi",Toast.LENGTH_SHORT).show();
    }
    protected void onPause(){if(waves!=null&&waves.active)waves.stop();super.onPause();}
    class Waves extends View {
        final Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
        final Path path=new Path();
        final ArrayList<Long> frames=new ArrayList<>();
        boolean active;long start,last;
        Waves(){super(Pilot.this);pen.setStyle(Paint.Style.STROKE);pen.setStrokeWidth(dp(2));}
        void begin(){
            start=last=0;frames.clear();timing=null;active=true;
            run.setEnabled(false);save.setEnabled(false);result.setText("Ölçülüyor…");postInvalidateOnAnimation();
        }
        void stop(){active=false;run.setEnabled(true);save.setEnabled(true);result.setText("Test yarıda kesildi.");}
        protected void onDraw(Canvas c){
            long now=System.nanoTime();
            if(active){
                if(start==0)start=last=now;
                else {frames.add(now-last);last=now;}
            }
            float t=active?(now-start)/1e9f:0;
            for(int i=0;i<12;i++){
                pen.setColor(Color.rgb(65+i*8,230-i*10,216+i*3));path.reset();
                for(int x=0;x<=128;x++){
                    float y=(float)(.36+i*.028+.17*Math.sin(x*.054+i*.23+t*2)+.07*Math.cos(x*.08-t));
                    if(x==0)path.moveTo(0,y*getHeight());else path.lineTo(x*getWidth()/128f,y*getHeight());
                }
                c.drawPath(path,pen);
            }
            if(!active)return;
            if(t<10){postInvalidateOnAnimation();return;}
            active=false;post(()->{
                run.setEnabled(true);save.setEnabled(true);
                Collections.sort(frames);
                double p95=frames.get((frames.size()*95-1)/100)/1e6;
                double fps=frames.size()/(double)t;
                try{
                    timing=new JSONObject().put("draw_fps",fps).put("p95_ms",p95).put("frames",frames.size()).put("hw_canvas",isHardwareAccelerated());
                    result.setText(String.format(Locale.getDefault(),"Android çizimi   %.1f FPS   ·   p95 %.1f ms",fps,p95));
                    refresh();
                }catch(JSONException e){result.setText("Ölçüm geçersiz");}
            });
        }
    }
}
