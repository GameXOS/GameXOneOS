package tr.gamex.suite;

import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.content.res.Configuration;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.ImageDecoder;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaPlayer;
import android.media.MediaMetadata;
import android.media.session.*;
import android.net.Uri;
import android.os.*;
import android.provider.*;
import android.view.*;
import android.widget.*;
import java.math.BigDecimal;
import java.math.MathContext;
import java.util.Locale;

public final class MainActivity extends Activity {
    private LinearLayout body;
    private int fg, bg, card, muted;
    private int blue;
    private String mode;
    private MediaPlayer player;
    private MediaSession session;
    private TextView track, selected, result;
    private ImageView image;
    private Uri chosen;
    private BigDecimal stored;
    private String operator, digits="0";
    private boolean fresh=true, playing=false;
    private Chronometer chrono;
    private long elapsed=0;
    private boolean counting=false;
    private int dp(float n){ return Math.round(n*getResources().getDisplayMetrics().density); }
    private GradientDrawable rounded(int color,int radius){
        GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;
    }
    private TextView text(String s,int size,int color,boolean bold){
        TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(color);
        if(bold)v.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return v;
    }
    private void gap(int n){View v=new View(this);body.addView(v,new LinearLayout.LayoutParams(1,dp(n)));}
    private void desc(String s){TextView t=text(s,14,muted,false);t.setPadding(dp(4),dp(4),dp(4),dp(12));body.addView(t);}
    private TextView button(String title,Runnable action){
        TextView v=text(title,17,blue,true);v.setGravity(Gravity.CENTER_VERTICAL);v.setPadding(dp(18),dp(16),dp(18),dp(16));v.setBackground(rounded(card,24));
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=dp(8);body.addView(v,p);
        v.setClickable(true);v.setFocusable(true);v.setOnClickListener(w->action.run());return v;
    }
    private EditText input(String hint){
        EditText e=new EditText(this);e.setTextColor(fg);e.setHintTextColor(muted);e.setTextSize(17);e.setHint(hint);e.setPadding(dp(16),dp(12),dp(16),dp(12));e.setBackground(rounded(card,18));
        body.addView(e,new LinearLayout.LayoutParams(-1,-2));return e;
    }
    private void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    private void launch(Intent i){try{startActivity(i);}catch(Exception e){toast("Bu işlem cihazda kullanılamıyor.");}}
    private void picker(String type,int code){Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType(type);i.addCategory(Intent.CATEGORY_OPENABLE);i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);try{startActivityForResult(i,code);}catch(Exception e){toast("Dosya seçici bulunamadı.");}}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        boolean dark=(getResources().getConfiguration().uiMode&Configuration.UI_MODE_NIGHT_MASK)==Configuration.UI_MODE_NIGHT_YES;
        bg=dark?0xff101a2a:0xffedf2f7;card=dark?0xff203149:0xffffffff;fg=dark?0xffedf8ff:0xff23364b;muted=dark?0xffa8bbce:0xff53697f;blue=dark?0xff92dfcd:0xff176c72;
        getWindow().setStatusBarColor(bg);getWindow().setNavigationBarColor(bg);
        if(!dark)getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
        mode=getPackageName().substring(getPackageName().lastIndexOf('.')+1);
        ScrollView sc=new ScrollView(this);sc.setFillViewport(true);sc.setBackgroundColor(bg);
        body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);int available=getResources().getConfiguration().screenWidthDp;
        body.setPadding(dp(20),dp(25),dp(20),dp(26));
        int width=available>=700?dp(Math.min(720,available-44)):-1;
        sc.addView(body,new FrameLayout.LayoutParams(width,-2,Gravity.TOP|Gravity.CENTER_HORIZONTAL));setContentView(sc);
        LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);
        ImageView logo=new ImageView(this);logo.setImageDrawable(getApplicationInfo().loadIcon(getPackageManager()));
        header.addView(logo,new LinearLayout.LayoutParams(dp(50),dp(50)));
        TextView title=text(getApplicationInfo().loadLabel(getPackageManager()).toString(),27,fg,true);
        title.setPadding(dp(12),0,0,0);header.addView(title,new LinearLayout.LayoutParams(0,-2,1));body.addView(header);gap(16);
        switch(mode){
            case "photos": photos();break;case "files": files();break;case "music": music();break;
            case "calculator": calculator();break;case "notes": notes();break;case "clock": clock();break;
            case "downloads": downloads();break;case "controls": controls();break;case "browser": browser();break;case "phone": phone();break;
            default:desc("Uygulama bulunamadı.");
        }
        if(android.animation.ValueAnimator.areAnimatorsEnabled()){body.setAlpha(0);body.animate().alpha(1).setDuration(180).start();}
    }
    private void photos(){
        desc("Cihazındaki bir fotoğrafı seç ve görüntüle.");button("Fotoğraf seç",()->picker("image/*",11));
        image=new ImageView(this);image.setAdjustViewBounds(true);image.setScaleType(ImageView.ScaleType.FIT_CENTER);body.addView(image,new LinearLayout.LayoutParams(-1,dp(360)));
    }
    private void files(){
        desc("Android dosya seçicisi üzerinden dosyalarına eriş.");button("Dosya seç",()->picker("*/*",12));
        selected=text("Dosya seçilmedi",16,fg,false);body.addView(selected);gap(10);
        button("Seçilen dosyayı aç",()->{if(chosen==null){toast("Önce bir dosya seç.");return;}Intent i=new Intent(Intent.ACTION_VIEW);i.setDataAndType(chosen,getContentResolver().getType(chosen));i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);launch(i);});
    }
    private String name(Uri uri){
        try(Cursor c=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){if(c!=null&&c.moveToFirst())return c.getString(0);}catch(Exception ignored){}return "Seçilen dosya";
    }
    private void music(){
        desc("Yerel ses dosyalarını oynat. Android medya oturumu ile oynat/duraklat desteği.");
        track=text("Parça seçilmedi",21,fg,true);body.addView(track);gap(12);
        button("Müzik seç",()->picker("audio/*",13));button("Oynat / duraklat",()->toggleMusic());button("Durdur",()->stopMusic());
        session=new MediaSession(this,"GameXOSMusic");
        session.setCallback(new MediaSession.Callback(){
            @Override public void onPlay(){if(player!=null&&!playing)toggleMusic();}
            @Override public void onPause(){if(playing)toggleMusic();}
            @Override public void onStop(){stopMusic();}
        });
        session.setActive(true);publishState();
    }
    private void publishState(){if(session==null)return;int state=playing?PlaybackState.STATE_PLAYING:player==null?PlaybackState.STATE_STOPPED:PlaybackState.STATE_PAUSED;
        long pos=0;try{if(player!=null)pos=player.getCurrentPosition();}catch(Exception ignored){}
        session.setPlaybackState(new PlaybackState.Builder().setActions(PlaybackState.ACTION_PLAY|PlaybackState.ACTION_PAUSE|PlaybackState.ACTION_PLAY_PAUSE|PlaybackState.ACTION_STOP).setState(state,pos,playing?1:0).build());
    }
    private void toggleMusic(){if(player==null){toast("Önce müzik seç.");return;}try{if(playing)player.pause();else player.start();playing=!playing;publishState();}catch(Exception e){toast("Oynatma hatası.");}}
    private void stopMusic(){if(player!=null){try{player.pause();player.seekTo(0);}catch(Exception ignored){}}playing=false;publishState();}
    @Override protected void onActivityResult(int request,int code,Intent data){
        super.onActivityResult(request,code,data);if(code!=RESULT_OK||data==null||data.getData()==null)return;Uri u=data.getData();
        try{
            if(request==11){image.setImageBitmap(ImageDecoder.decodeBitmap(ImageDecoder.createSource(getContentResolver(),u),(decoder,info,src)->{int w=info.getSize().getWidth(),h=info.getSize().getHeight();int factor=Math.max(1,(Math.max(w,h)+1599)/1600);decoder.setTargetSampleSize(factor);}));}
            if(request==12){chosen=u;selected.setText(name(u));}
            if(request==13){if(player!=null)player.release();player=null;playing=false;player=MediaPlayer.create(this,u);if(player==null){toast("Bu ses biçimi açılamadı.");return;}track.setText(name(u));session.setMetadata(new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE,name(u)).putLong(MediaMetadata.METADATA_KEY_DURATION,player.getDuration()).build());player.setOnCompletionListener(p->{playing=false;publishState();});toggleMusic();}
        }catch(Exception e){toast("Dosya açılamadı.");}
    }
    private void calculator(){
        result=text("0",44,fg,true);result.setGravity(Gravity.END);body.addView(result);gap(16);
        String[][] keys={{"AC","±","%","÷"},{"7","8","9","×"},{"4","5","6","−"},{"1","2","3","+"},{"0",".","⌫","="}};
        for(String[] line:keys){LinearLayout r=new LinearLayout(this);for(String k:line){TextView b=text(k,24,k.matches("[÷×−+=]")?Color.WHITE:fg,true);b.setGravity(Gravity.CENTER);b.setBackground(rounded(k.matches("[÷×−+=]")?blue:card,24));LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,dp(68),1);p.setMargins(dp(3),dp(3),dp(3),dp(3));r.addView(b,p);b.setOnClickListener(v->key(k));}body.addView(r);}
    }
    private BigDecimal val(){return new BigDecimal(digits);}
    private String format(BigDecimal x){return x.round(MathContext.DECIMAL64).stripTrailingZeros().toPlainString();}
    private void calculate(){if(stored==null||operator==null)return;BigDecimal b=val(),a=stored;switch(operator){case "+":a=a.add(b);break;case "−":a=a.subtract(b);break;case "×":a=a.multiply(b);break;case "÷":a=a.divide(b,MathContext.DECIMAL64);break;}digits=format(a);stored=null;operator=null;}
    private void key(String k){try{
        if(k.equals("AC")){digits="0";operator=null;stored=null;fresh=true;}
        else if(k.equals("±")){digits=format(val().negate());}
        else if(k.equals("%")){digits=format(val().movePointLeft(2));}
        else if(k.equals("⌫")){if(!fresh&&digits.length()>1)digits=digits.substring(0,digits.length()-1);else digits="0";if(digits.equals("-"))digits="0";}
        else if(k.equals("=")){calculate();fresh=true;}
        else if("÷×−+".contains(k)){if(!fresh)calculate();stored=val();operator=k;fresh=true;}
        else {if(fresh){digits="0";fresh=false;}if(k.equals(".")){if(!digits.contains("."))digits+=".";}else if(digits.length()<24)digits=digits.equals("0")?k:digits+k;}
        result.setText(digits);
    }catch(Exception ex){digits="0";stored=null;operator=null;fresh=true;result.setText("Hata");}}
    private void notes(){desc("Notların yalnızca bu uygulamanın yerel depolamasına kaydedilir.");EditText e=input("Not yaz…");e.setGravity(Gravity.TOP);e.setMinLines(12);e.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE|android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        e.setText(getPreferences(MODE_PRIVATE).getString("note",""));e.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){}public void onTextChanged(CharSequence s,int st,int b,int c){getPreferences(MODE_PRIVATE).edit().putString("note",s.toString()).apply();}public void afterTextChanged(android.text.Editable s){}});gap(12);button("Kaydet",()->toast("Not kaydedildi."));}
    private void clock(){
        TextClock tc=new TextClock(this);tc.setTextSize(48);tc.setTextColor(fg);tc.setFormat12Hour("HH:mm:ss");tc.setFormat24Hour("HH:mm:ss");tc.setGravity(Gravity.CENTER);body.addView(tc);gap(14);
        button("Android alarmları",()->launch(new Intent(AlarmClock.ACTION_SHOW_ALARMS)));
        chrono=new Chronometer(this);chrono.setTextSize(36);chrono.setTextColor(fg);chrono.setGravity(Gravity.CENTER);body.addView(chrono);gap(12);
        button("Kronometre başlat / duraklat",()->{if(counting){elapsed=SystemClock.elapsedRealtime()-chrono.getBase();chrono.stop();}else{chrono.setBase(SystemClock.elapsedRealtime()-elapsed);chrono.start();}counting=!counting;});
        button("Sıfırla",()->{elapsed=0;counting=false;chrono.stop();chrono.setBase(SystemClock.elapsedRealtime());});
    }
    private void downloads(){
        desc("Yalnızca güvendiğin ve kullanma iznin olan HTTPS bağlantılarından dosya indir. Otomatik APK kurmaz.");
        EditText e=input("https://…");e.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);gap(12);
        button("İndirmeyi başlat",()->{try{Uri u=Uri.parse(e.getText().toString().trim());if(!"https".equalsIgnoreCase(u.getScheme())||u.getHost()==null||u.getUserInfo()!=null)throw new IllegalArgumentException();String f=u.getLastPathSegment();if(f==null||f.length()==0)f="download.apk";f=f.replaceAll("[^a-zA-Z0-9._-]","_");if(f.length()>100)f=f.substring(0,100);
            DownloadManager.Request r=new DownloadManager.Request(u).setTitle(f).setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED).setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS,System.currentTimeMillis()+"-"+f);
            ((DownloadManager)getSystemService(DOWNLOAD_SERVICE)).enqueue(r);toast("İndirme sıraya eklendi.");
        }catch(Exception ex){toast("Geçerli bir HTTPS dosya bağlantısı gir.");}});
        button("İndirmeleri görüntüle",()->launch(new Intent(DownloadManager.ACTION_VIEW_DOWNLOADS)));
    }
    private void controls(){
        desc("Android'in gerçek sistem ayarlarını aç. Root veya sistem değiştirme gerektirmez.");
        button("İnternet",()->launch(new Intent(Settings.Panel.ACTION_INTERNET_CONNECTIVITY)));button("Ses",()->launch(new Intent(Settings.Panel.ACTION_VOLUME)));
        button("Ekran",()->launch(new Intent(Settings.ACTION_DISPLAY_SETTINGS)));button("Bildirimler",()->launch(new Intent("android.settings.NOTIFICATION_SETTINGS")));
        button("Bluetooth",()->launch(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS)));button("Uçak modu",()->launch(new Intent(Settings.ACTION_AIRPLANE_MODE_SETTINGS)));
        button("Pil",()->launch(new Intent(Intent.ACTION_POWER_USAGE_SUMMARY)));button("GameXOS Ayarları",()->{Intent i=getPackageManager().getLaunchIntentForPackage("tr.gamex.mobile");if(i==null)launch(new Intent(Settings.ACTION_SETTINGS));else launch(i);});
    }
    private void browser(){desc("HTTPS adresini varsayılan Android tarayıcısında aç.");EditText e=input("https://…");e.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);gap(12);button("Aç",()->{Uri u=Uri.parse(e.getText().toString().trim());if("https".equalsIgnoreCase(u.getScheme())&&u.getHost()!=null)launch(new Intent(Intent.ACTION_VIEW,u));else toast("HTTPS adresi gir.");});}
    private void phone(){desc("Arama yapmadan önce Android telefon uygulamasında numarayı kontrol et.");EditText e=input("Telefon numarası");e.setInputType(android.text.InputType.TYPE_CLASS_PHONE);gap(12);button("Numarayı aç",()->launch(new Intent(Intent.ACTION_DIAL,Uri.fromParts("tel",e.getText().toString(),null))));button("Kişiler",()->launch(new Intent(Intent.ACTION_VIEW,ContactsContract.Contacts.CONTENT_URI)));}
    @Override public boolean onKeyDown(int code,KeyEvent event){
        if("calculator".equals(mode)&&result!=null){
            char c=(char)event.getUnicodeChar();
            if(c>='0'&&c<='9'||c=='.'||c=='+'||c=='='){key(String.valueOf(c));return true;}
            if(c=='-'){key("−");return true;}if(c=='*'){key("×");return true;}if(c=='/'){key("÷");return true;}
            if(code==KeyEvent.KEYCODE_ENTER||code==KeyEvent.KEYCODE_NUMPAD_ENTER){key("=");return true;}
            if(code==KeyEvent.KEYCODE_DEL){key("⌫");return true;}
            if(code==KeyEvent.KEYCODE_ESCAPE){key("AC");return true;}
        }
        return super.onKeyDown(code,event);
    }
    @Override protected void onDestroy(){if(player!=null){player.release();player=null;}if(session!=null){session.setActive(false);session.release();}super.onDestroy();}
}
