package tr.gamex.mobile;
import android.app.*;
import android.os.*;

import android.widget.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.provider.Settings;

public class Hub extends Home {
 int px(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
 boolean night(){return (getResources().getConfiguration().uiMode&48)==32;}
 TextView text(String value,int size,boolean bold){
  TextView t=new TextView(this);t.setText(value);t.setTextSize(size);t.setTextColor(night()?0xffffffff:0xff17171e);
  if(bold)t.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);t.setPadding(px(18),px(13),px(18),px(13));return t;
 }
 void action(LinearLayout v,String title,Runnable click){
  TextView t=text(title,17,false);GradientDrawable card=new GradientDrawable();card.setColor(night()?0xff202025:0xffffffff);card.setCornerRadius(px(22));t.setBackground(card);
  t.setOnClickListener(x->click.run());LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=px(9);v.addView(t,p);
 }
 void launch(Intent i){try{startActivity(i);}catch(Exception ex){Toast.makeText(this,"Bu işlem için uygun uygulama bulunamadı.",1).show();}}
 void externalApp(String pkg){Intent x=getPackageManager().getLaunchIntentForPackage(pkg);if(x!=null)launch(x);else launch(new Intent(Settings.ACTION_SETTINGS));}
 void browser(String url){launch(new Intent(Intent.ACTION_VIEW,Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE));}
 void next(){
  ComponentName c=new ComponentName(this,"tr.gamex.mobile.Intro");
  Intent wizard=new Intent(Intent.ACTION_MAIN).setClassName("org.lineageos.setupwizard","org.lineageos.setupwizard.SetupWizardActivity");
  Intent zfl=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).setClassName("com.zfl.launcher","com.zfl.launcher.MainActivity");
  boolean setup=Settings.Secure.getInt(getContentResolver(),"user_setup_complete",0)==0;
  Intent target=setup?wizard:zfl;
  if(target.resolveActivityInfo(getPackageManager(),0)==null){launch(new Intent(Settings.ACTION_HOME_SETTINGS));return;}
  try{startActivity(target);getPackageManager().setComponentEnabledSetting(c,PackageManager.COMPONENT_ENABLED_STATE_DISABLED,PackageManager.DONT_KILL_APP);finish();}
  catch(Exception e){launch(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).setPackage(setup?"org.lineageos.setupwizard":"com.zfl.launcher"));}
 }
 void show(boolean intro){
  ScrollView sc=new ScrollView(this);sc.setBackgroundColor(night()?0xff000000:0xfff2f2f7);LinearLayout v=new LinearLayout(this);v.setOrientation(1);v.setPadding(px(17),px(68),px(17),px(48));sc.addView(v);
  ImageView icon=new ImageView(this);icon.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));v.addView(icon,-1,px(86));
  v.addView(text(intro?"Merhaba":"Ayarlar",34,true));
  if(intro){
   v.addView(text("GameXOS’a hoş geldin. iCloud’u dilersen tarayıcıda açabilirsin. Parolanı yalnızca Apple’ın sitesine gir.",16,false));
   action(v,"iCloud.com’u aç   ↗",()->browser("https://www.icloud.com/"));
   action(v,"Devam et   ›",this::next);
  }else{
   action(v,"GameXOS Ayarları   ›",()->startActivity(new Intent(this,Home.class)));
   action(v,"Ana ekran • ZFL   ›",()->launch(new Intent(Settings.ACTION_HOME_SETTINGS)));
   action(v,"Denetim Merkezi   ›",()->{build();controls();});
   action(v,"Canlı Ada   ›",()->externalApp("com.ajit.dynamicisland"));
   action(v,"Kilit ekranı   ›",()->externalApp("app.chronotif"));
   action(v,"IPA arşivi   ›",this::ipa);
   action(v,"Sistem güncellemeleri   ↗",()->browser("https://github.com/GameXOS/OneiOS/releases/tag/gamexos-system-a37-2"));
   action(v,"iCloud.com   ↗",()->browser("https://www.icloud.com/"));
   action(v,"Android ayarları   ›",()->launch(new Intent(Settings.ACTION_SETTINGS)));
  }
  setContentView(sc);v.setAlpha(0);v.setTranslationY(px(24));v.animate().translationY(0).alpha(1).setDuration(340).start();
 }
 public void onCreate(Bundle b){
  super.onCreate(b);Intent i=getIntent();String cls=i.getComponent().getClassName();
  if(cls.endsWith(".Center")){controls();return;}
  if(cls.endsWith(".ClockView")){externalApp("app.chronotif");finish();return;}
  boolean intro=cls.endsWith(".Intro");show(intro);
  if(Intent.ACTION_VIEW.equals(i.getAction())&&i.getData()!=null&&"content".equals(i.getScheme())){
   final Uri u=i.getData();
   new AlertDialog.Builder(this).setTitle("Bu uygulama içe aktarılsın mı?").setMessage("Seçilen IPA, GameXOS arşivine kopyalanır. Yalnızca güvendiğin dosyaları kabul et.").setPositiveButton("Kabul et",(x,y)->new Thread(()->importFile(u)).start()).setNegativeButton("Vazgeç",(x,y)->finish()).setOnCancelListener(x->finish()).show();
  }
 }
}
