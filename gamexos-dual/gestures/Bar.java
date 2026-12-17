package tr.gamex.gestures;
import android.accessibilityservice.AccessibilityService;
import android.app.KeyguardManager;
import android.content.*;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.AccessibilityEvent;
public class Bar extends AccessibilityService {
 private WindowManager wm; private View bar; private boolean added,registered; private final Handler h=new Handler(Looper.getMainLooper());
 private final Runnable check=new Runnable(){public void run(){refresh();h.postDelayed(this,500);}};
 private final BroadcastReceiver screen=new BroadcastReceiver(){public void onReceive(Context c,Intent i){refresh();}};
 private int dp(float x){return Math.round(x*getResources().getDisplayMetrics().density);}
 private boolean unlocked(){KeyguardManager k=getSystemService(KeyguardManager.class);PowerManager p=getSystemService(PowerManager.class);return k!=null&&!k.isKeyguardLocked()&&p!=null&&p.isInteractive();}
 private void refresh(){if(bar==null)return;boolean show=unlocked();
 if(show&&!added){try{WindowManager.LayoutParams lp=new WindowManager.LayoutParams(dp(148),dp(30),WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE|WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,PixelFormat.TRANSLUCENT);lp.gravity=Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL;wm.addView(bar,lp);added=true;}catch(RuntimeException ignored){}}
 else if(!show&&added){try{wm.removeViewImmediate(bar);}catch(RuntimeException ignored){}added=false;}}
 @Override public void onServiceConnected(){wm=getSystemService(WindowManager.class);bar=new View(this){
 final Paint paint=new Paint(3);float x,y;long start;
 @Override protected void onDraw(Canvas c){float l=(getWidth()-dp(110))/2f,t=getHeight()-dp(9);paint.setColor(Color.BLACK);c.drawRoundRect(l-dp(1),t-dp(1),l+dp(111),t+dp(6),dp(4),dp(4),paint);paint.setColor(Color.WHITE);c.drawRoundRect(l,t,l+dp(110),t+dp(5),dp(3),dp(3),paint);}
 @Override public boolean onTouchEvent(MotionEvent e){switch(e.getActionMasked()){case MotionEvent.ACTION_DOWN:x=e.getRawX();y=e.getRawY();start=SystemClock.uptimeMillis();return true;case MotionEvent.ACTION_UP:float dx=e.getRawX()-x,dy=e.getRawY()-y;long t=SystemClock.uptimeMillis()-start;if(!unlocked())return true;if(dy<-dp(25)&&Math.abs(dy)>Math.abs(dx))performGlobalAction(t>=450?GLOBAL_ACTION_RECENTS:GLOBAL_ACTION_HOME);else if(Math.abs(dx)>dp(35)&&Math.abs(dx)>Math.abs(dy))performGlobalAction(GLOBAL_ACTION_BACK);else if(Math.abs(dx)<dp(12)&&Math.abs(dy)<dp(12))performGlobalAction(GLOBAL_ACTION_HOME);return true;default:return true;}}};
 bar.setContentDescription("GameXOS Home Indicator. Tap or swipe up for Home; slow swipe up for Recents; swipe sideways for Back.");
 IntentFilter f=new IntentFilter();f.addAction(Intent.ACTION_SCREEN_OFF);f.addAction(Intent.ACTION_SCREEN_ON);f.addAction(Intent.ACTION_USER_PRESENT);registerReceiver(screen,f,Context.RECEIVER_NOT_EXPORTED);registered=true;h.post(check);}
 @Override public void onAccessibilityEvent(AccessibilityEvent event){refresh();}
 @Override public void onInterrupt(){}
 @Override public void onDestroy(){h.removeCallbacks(check);if(registered){unregisterReceiver(screen);registered=false;}if(added){try{wm.removeViewImmediate(bar);}catch(RuntimeException ignored){}added=false;}super.onDestroy();}
}