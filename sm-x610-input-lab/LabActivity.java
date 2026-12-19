package tr.gamexos.x610inputlab;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.os.Build;
import android.os.Bundle;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import org.json.JSONObject;
import java.util.Arrays;
import java.util.Locale;

public final class LabActivity extends Activity {
    private static native boolean resetCore();
    private static native byte[] touchCore(int[] triples);
    private static native byte[] penCore(int x,int y,int pressure,int flags);
    private boolean coreReady;
    private String coreStatus;
    private TextView status;
    private TestSurface surface;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            System.loadLibrary("x610input");
            coreReady=resetCore();
        } catch (LinkageError ex) {coreReady=false;}
        coreStatus=coreReady?"Yerel C çekirdeği hazır":"Yerel C çekirdeği yüklenemedi";
        LinearLayout page=new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setBackgroundColor(Color.rgb(9,13,26));
        page.setPadding(dp(18),dp(18),dp(18),dp(12));
        TextView name=label("GameXOS Input Lab",24,0xffe8f4ff);
        page.addView(name);
        TextView info=label("SM-X610 • Android fiziksel giriş testi",14,0xff9caec9);
        page.addView(info);
        TextView gate=label(("SM-X610".equals(Build.MODEL)?"Hedef model eşleşti":"Farklı model: yalnız tanı")+"\nWindows kurulumu kapalı",14,0xffffcb79);
        page.addView(gate);
        status=label(coreStatus+"\nHenüz giriş testi yapılmadı.",14,0xffe8f4ff);
        page.addView(status);
        surface=new TestSurface();
        LinearLayout.LayoutParams area=new LinearLayout.LayoutParams(-1,0,1);
        area.topMargin=dp(12);area.bottomMargin=dp(12);
        page.addView(surface,area);
        LinearLayout actions=new LinearLayout(this);
        Button reset=new Button(this); reset.setText("Sıfırla");
        reset.setOnClickListener(v->surface.clear());
        Button copy=new Button(this); copy.setText("Raporu kopyala");
        copy.setOnClickListener(v->{
            ClipboardManager cb=(ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
            if(cb!=null){cb.setPrimaryClip(ClipData.newPlainText("GameXOS input test",surface.report()));Toast.makeText(this,"Ayıklanmış rapor kopyalandı",Toast.LENGTH_SHORT).show();}
        });
        actions.addView(reset,new LinearLayout.LayoutParams(0,-2,1));
        actions.addView(copy,new LinearLayout.LayoutParams(0,-2,1));
        page.addView(actions);
        setContentView(page);
    }

    private int dp(float v){return (int)(v*getResources().getDisplayMetrics().density+0.5f);}
    private TextView label(String s,int sp,int color){TextView t=new TextView(this);t.setText(s);t.setTextSize(sp);t.setTextColor(color);t.setPadding(0,dp(4),0,dp(4));return t;}

    private final class TestSurface extends View {
        private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        private float[] points=new float[0];
        private float penX,penY;
        private boolean penVisible,penDown;
        private int touches,penReports,rejected,maxFingers,hoverReports,barrelReports;
        private float maxPressure=0;
        private JSONObject touchRanges=new JSONObject(),penRanges=new JSONObject();
        private String lastTouch="—",lastPen="—";
        TestSurface(){super(LabActivity.this);setBackgroundColor(0xff111c32);setContentDescription("Dokunmatik ve kalem test alanı");setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);}
        private int norm(float v,int dimension){
            if(!Float.isFinite(v)||dimension<2)return -1;
            return Math.round(10000f*Math.max(0,Math.min(1,v/(dimension-1))));
        }
        private int normPressure(float p){
            if(!Float.isFinite(p))return -1;
            return Math.round(4095f*Math.max(0,Math.min(1,p)));
        }
        private void measure(MotionEvent e, boolean stylus){
            InputDevice d=e.getDevice();
            if(d==null)return;
            JSONObject values=new JSONObject();
            int[] axes={MotionEvent.AXIS_X,MotionEvent.AXIS_Y,MotionEvent.AXIS_PRESSURE,MotionEvent.AXIS_DISTANCE,MotionEvent.AXIS_TILT};
            String[] names={"x","y","pressure","distance","tilt"};
            try {
                for(int i=0;i<axes.length;i++){
                    InputDevice.MotionRange r=d.getMotionRange(axes[i],e.getSource());
                    if(r!=null&&Float.isFinite(r.getMin())&&Float.isFinite(r.getMax())&&Float.isFinite(r.getResolution())){
                        JSONObject v=new JSONObject();v.put("min",r.getMin());v.put("max",r.getMax());v.put("resolution",r.getResolution());values.put(names[i],v);
                    }
                }
                values.put("source",e.getSource());
                if(stylus)penRanges=values;else touchRanges=values;
            } catch(org.json.JSONException ignored){rejected++;}
        }
        private void show(){
            status.setText(coreStatus+"\nTemas kareleri: "+touches+" | En fazla parmak: "+maxFingers+
                    "\nKalem: "+penReports+" | Hover: "+hoverReports+" | Reddedilen: "+rejected+
                    "\nHID touch "+lastTouch+" · pen "+lastPen);
            invalidate();
        }
        private void touch(int[] data){
            if(!coreReady)return;
            byte[] r=touchCore(data);
            if(r==null||r.length<2||(r[0]&255)<1||(r[0]&255)>2||(r[1]&255)!=62||r.length!=2+(r[0]&255)*(r[1]&255)){rejected++;return;}
            for(int i=0;i<(r[0]&255);i++){
                int o=2+i*62;
                if((r[o]&255)!=1||(r[o+1]&255)>10){rejected++;return;}
            }
            touches++;lastTouch=(r[0]&255)+"×62 B";
        }
        private void pen(MotionEvent e,int i,boolean range,boolean tip){
            if(!coreReady)return;
            boolean barrel=range&&(e.getButtonState()&MotionEvent.BUTTON_STYLUS_PRIMARY)!=0;
            float p=e.getPressure(i);
            if(tip&&Float.isFinite(p))maxPressure=Math.max(maxPressure,p);
            measure(e,true);
            byte[] r=penCore(norm(e.getX(i),getWidth()),norm(e.getY(i),getHeight()),normPressure(p),(range?2:0)|(tip?1:0)|(barrel?4:0));
            if(r==null||r.length!=8||r[0]!=2){rejected++;return;}
            penReports++;if(range&&!tip)hoverReports++;if(barrel)barrelReports++;
            lastPen=String.format(Locale.ROOT,"%d/4095", (r[6]&255)|((r[7]&255)<<8));
            penVisible=range;penDown=tip;penX=e.getX(i);penY=e.getY(i);
        }
        @Override public boolean onTouchEvent(MotionEvent e){
            int action=e.getActionMasked();
            if(action==MotionEvent.ACTION_CANCEL){
                if(coreReady){touch(new int[0]);if(penVisible){byte[] r=penCore(0,0,0,0);if(r!=null)penReports++;}}
                points=new float[0];penVisible=false;penDown=false;show();return true;
            }
            int[] temp=new int[e.getPointerCount()*3];
            float[] drawing=new float[e.getPointerCount()*2];
            int n=0;
            boolean fingerEvent=points.length!=0;
            for(int i=0;i<e.getPointerCount();i++){
                boolean lifted=(action==MotionEvent.ACTION_UP||action==MotionEvent.ACTION_POINTER_UP)&&i==e.getActionIndex();
                int type=e.getToolType(i);
                if(type==MotionEvent.TOOL_TYPE_STYLUS){pen(e,i,true,!lifted);continue;}
                if(type!=MotionEvent.TOOL_TYPE_FINGER && !(type==MotionEvent.TOOL_TYPE_UNKNOWN && e.isFromSource(InputDevice.SOURCE_TOUCHSCREEN)))continue;
                fingerEvent=true;
                measure(e,false);
                if(lifted)continue;
                temp[n*3]=e.getPointerId(i);temp[n*3+1]=norm(e.getX(i),getWidth());temp[n*3+2]=norm(e.getY(i),getHeight());
                drawing[n*2]=e.getX(i);drawing[n*2+1]=e.getY(i);n++;
            }
            if(fingerEvent){touch(Arrays.copyOf(temp,n*3));maxFingers=Math.max(maxFingers,n);}
            points=Arrays.copyOf(drawing,n*2);
            show();
            return true;
        }
        @Override public boolean onHoverEvent(MotionEvent e){
            if(e.getPointerCount()>0&&e.getToolType(0)==MotionEvent.TOOL_TYPE_STYLUS){
                int a=e.getActionMasked();
                if(a==MotionEvent.ACTION_HOVER_ENTER||a==MotionEvent.ACTION_HOVER_MOVE||a==MotionEvent.ACTION_HOVER_EXIT){
                    pen(e,0,a!=MotionEvent.ACTION_HOVER_EXIT,false);show();return true;
                }
            }
            return super.onHoverEvent(e);
        }
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);
            paint.setColor(0xff8fa7cd);paint.setTextSize(dp(16));
            c.drawText("Birden fazla parmakla dokun",dp(16),dp(28),paint);
            c.drawText("S Pen ile çiz veya havada gezdir",dp(16),dp(52),paint);
            paint.setColor(0xff5ab9ff);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(dp(3));
            for(int i=0;i<points.length;i+=2)c.drawCircle(points[i],points[i+1],dp(22),paint);
            paint.setColor(0xffbe9dff);
            if(penVisible){paint.setStyle(penDown?Paint.Style.FILL:Paint.Style.STROKE);c.drawCircle(penX,penY,dp(12),paint);}
            paint.setStyle(Paint.Style.FILL);
        }
        void clear(){
            touches=penReports=rejected=maxFingers=hoverReports=barrelReports=0;maxPressure=0;
            points=new float[0];penVisible=penDown=false;touchRanges=new JSONObject();penRanges=new JSONObject();lastTouch=lastPen="—";
            if(coreReady)coreReady=resetCore();
            coreStatus=coreReady?"Yerel C çekirdeği hazır":"Yerel C çekirdeği yüklenemedi";show();
        }
        String report(){
            try{
                JSONObject obj=new JSONObject();
                obj.put("schema","gamexos.x610.input-lab.v1");obj.put("model",Build.MODEL);obj.put("sdk",Build.VERSION.SDK_INT);
                obj.put("scope","Android framework input + native protocol core; no Windows or raw bus test");
                obj.put("core_loaded",coreReady);obj.put("touch_frames",touches);obj.put("max_fingers",maxFingers);
                obj.put("pen_reports",penReports);obj.put("pen_hover_reports",hoverReports);obj.put("pen_barrel_reports",barrelReports);
                obj.put("max_android_pressure_observed",maxPressure);obj.put("rejected_frames",rejected);
                obj.put("android_touch_ranges",touchRanges);obj.put("android_pen_ranges",penRanges);
                obj.put("raw_spi_i2c_verified",false);obj.put("windows_driver_verified",false);obj.put("installation_allowed",false);
                return obj.toString(2);
            }catch(org.json.JSONException ex){return "Rapor oluşturulamadı";}
        }
    }
}
