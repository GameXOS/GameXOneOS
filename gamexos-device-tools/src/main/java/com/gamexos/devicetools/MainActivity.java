package com.gamexos.devicetools;

import android.animation.ValueAnimator;
import android.app.Activity;
import android.app.ActivityManager;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Looper;
import android.os.StatFs;
import android.view.FrameMetrics;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.animation.LinearInterpolator;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** A permission-free, read-only diagnostics app. No root, tuning, or networking. */
public final class MainActivity extends Activity {
    private static final int BACKGROUND = Color.rgb(13, 22, 24);
    private static final int SURFACE = Color.rgb(24, 39, 42);
    private static final int FOREGROUND = Color.rgb(231, 246, 240);
    private static final int MUTED = Color.rgb(161, 184, 180);
    private static final int MINT = Color.rgb(145, 241, 197);
    private static final int WARNING = Color.rgb(242, 188, 118);
    private static final int SAVE_REPORT = 120;
    private final Handler main = new Handler(Looper.getMainLooper());
    private HandlerThread frames;
    private LinearLayout content;
    private Button labTab, engineTab, sampleButton, exportButton, labRunButton;
    private TextView memoryValue, storageValue, batteryValue, timingValue, reportValue;
    private WaveView wave;
    private boolean engine, resumed, testing;
    private String report;
    private Diagnostics.FrameBucket activeBucket;
    private Window.OnFrameMetricsAvailableListener frameListener;
    private ValueAnimator animation;
    private final Runnable refresh = new Runnable() {
        @Override public void run() {
            if (!resumed || !engine) return;
            updateMeasurements();
            main.postDelayed(this, 1000L);
        }
    };

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        frames = new HandlerThread("GameXFrameMetrics");
        frames.start();
        if (state != null) {
            report = state.getString("report");
            engine = state.getBoolean("engine");
        } else {
            engine = "engine".equals(getIntent().getStringExtra("gamexos_page"));
        }
        getWindow().setStatusBarColor(BACKGROUND);
        getWindow().setNavigationBarColor(BACKGROUND);
        getWindow().getDecorView().setSystemUiVisibility(0);
        buildUi();
        showPage(engine);
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String page = intent.getStringExtra("gamexos_page");
        if ("engine".equals(page)) showPage(true);
        if ("lab".equals(page)) showPage(false);
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putString("report", report);
        out.putBoolean("engine", engine);
    }

    @Override protected void onResume() {
        super.onResume();
        resumed = true;
        if (engine) {
            main.removeCallbacks(refresh);
            main.post(refresh);
        }
    }

    @Override protected void onPause() {
        resumed = false;
        main.removeCallbacks(refresh);
        stopSampling();
        super.onPause();
    }

    @Override protected void onDestroy() {
        main.removeCallbacks(refresh);
        stopSampling();
        frames.quitSafely();
        super.onDestroy();
    }

    private int dp(float n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    private GradientDrawable rounded(int color, float radius) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color); d.setCornerRadius(dp(radius)); return d;
    }

    private LinearLayout column() {
        LinearLayout view = new LinearLayout(this);
        view.setOrientation(LinearLayout.VERTICAL);
        return view;
    }

    private LinearLayout.LayoutParams matchWrap() {
        return new LinearLayout.LayoutParams(-1, -2);
    }

    private TextView text(String value, int sp, int color, boolean bold) {
        TextView tv = new TextView(this);
        tv.setText(value); tv.setTextSize(sp); tv.setTextColor(color);
        tv.setLineSpacing(dp(2), 1f);
        if (bold) tv.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return tv;
    }

    private void addSpace(LinearLayout layout, int amount) {
        View v = new View(this);
        layout.addView(v, new LinearLayout.LayoutParams(1, dp(amount)));
    }

    private Button button(String label, boolean selected) {
        Button b = new Button(this);
        b.setText(label); b.setAllCaps(false);
        b.setTextSize(15);
        b.setTextColor(selected ? BACKGROUND : FOREGROUND);
        b.setBackground(rounded(selected ? MINT : SURFACE, 15));
        b.setMinHeight(dp(48)); b.setPadding(dp(16), dp(12), dp(16), dp(12));
        return b;
    }

    private void selected(Button b, boolean yes) {
        b.setTextColor(yes ? BACKGROUND : FOREGROUND);
        b.setBackground(rounded(yes ? MINT : SURFACE, 15));
    }

    private void buildUi() {
        LinearLayout root = column();
        root.setBackgroundColor(BACKGROUND);
        root.setPadding(dp(20), dp(16), dp(20), dp(12));
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            // Android 15+ edge-to-edge and older layout both retain readable content.
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout());
                view.setPadding(dp(20) + bars.left, dp(16) + bars.top,
                        dp(20) + bars.right, dp(12) + bars.bottom);
            } else {
                view.setPadding(dp(20) + insets.getSystemWindowInsetLeft(),
                        dp(16) + insets.getSystemWindowInsetTop(),
                        dp(20) + insets.getSystemWindowInsetRight(),
                        dp(12) + insets.getSystemWindowInsetBottom());
            }
            return insets;
        });
        root.addView(text("GameX", 14, MINT, true));
        root.addView(text("Device Tools", 30, FOREGROUND, true));
        addSpace(root, 14);
        LinearLayout nav = new LinearLayout(this);
        nav.setOrientation(LinearLayout.HORIZONTAL);
        labTab = button("Device Lab", !engine);
        engineTab = button("Engine", engine);
        LinearLayout.LayoutParams navLeft = new LinearLayout.LayoutParams(0, -2, 1);
        navLeft.rightMargin = dp(8);
        nav.addView(labTab, navLeft);
        nav.addView(engineTab, new LinearLayout.LayoutParams(0, -2, 1));
        labTab.setOnClickListener(v -> showPage(false));
        engineTab.setOnClickListener(v -> showPage(true));
        root.addView(nav, matchWrap());
        addSpace(root, 16);
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        content = column();
        scroll.addView(content, new ScrollView.LayoutParams(-1, -2));
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
    }

    private LinearLayout card(String title) {
        LinearLayout area = column();
        area.setPadding(dp(16), dp(16), dp(16), dp(16));
        area.setBackground(rounded(SURFACE, 18));
        area.addView(text(title, 14, MINT, true));
        addSpace(area, 8);
        content.addView(area, matchWrap());
        addSpace(content, 12);
        return area;
    }

    private void showPage(boolean newEngine) {
        stopSampling();
        main.removeCallbacks(refresh);
        engine = newEngine;
        selected(labTab, !engine);
        selected(engineTab, engine);
        content.removeAllViews();
        if (engine) showEngine(); else showLab();
        if (engine && resumed) main.post(refresh);
    }

    private void showLab() {
        content.addView(text("Device Lab", 23, FOREGROUND, true));
        content.addView(text("Check your Android host without changing it.", 15, MUTED, false));
        addSpace(content, 16);
        LinearLayout profile = card("Device profile");
        profile.addView(text(Diagnostics.profileFor(Build.MODEL), 21, FOREGROUND, true));
        addSpace(profile, 8);
        profile.addView(text("Android API " + Build.VERSION.SDK_INT
                + "  •  " + primaryAbi(), 15, MUTED, false));
        profile.addView(text("Guest boot and kernel compatibility are not tested.", 14, WARNING, false));

        LinearLayout test = card("Local self-test");
        test.addView(text("Read available RAM, check battery reporting and verify a small temporary file in this app's private storage.", 15, MUTED, false));
        addSpace(test, 12);
        Button run = button("Run host self-test", true);
        labRunButton = run;
        run.setEnabled(!testing);
        test.addView(run, matchWrap());
        reportValue = text(report == null ? "Not run" : readableReport(report), 15, FOREGROUND, false);
        addSpace(test, 12);
        test.addView(reportValue);
        run.setOnClickListener(v -> {
            run.setEnabled(false);
            testing = true;
            reportValue.setText("Checking…");
            new Thread(() -> {
                String completed = createReport();
                main.post(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    report = completed;
                    testing = false;
                    if (!engine) {
                        reportValue.setText(readableReport(report));
                        exportButton.setEnabled(true);
                        selected(exportButton, true);
                        if (labRunButton != null) labRunButton.setEnabled(true);
                    }
                });
            }, "GameXLocalSelfTest").start();
        });
        exportButton = button("Save local report (JSON)", report != null);
        exportButton.setEnabled(report != null);
        exportButton.setOnClickListener(v -> {
            if (report == null) return;
            Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            i.setType("application/json");
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.putExtra(Intent.EXTRA_TITLE, "GameXOS-device-report.json");
            try { startActivityForResult(i, SAVE_REPORT); }
            catch (android.content.ActivityNotFoundException missing) {
                Toast.makeText(this, "No document provider available.", Toast.LENGTH_LONG).show();
            }
        });
        content.addView(exportButton, matchWrap());
        addSpace(content, 8);
        content.addView(text("The report contains only a broad profile, Android API, ABI and local test results. No serial, accounts, network uploads or private app logs.", 13, MUTED, false));
    }

    private String primaryAbi() {
        return Build.SUPPORTED_ABIS.length == 0 ? "ABI unavailable" : Build.SUPPORTED_ABIS[0];
    }

    private ActivityManager.MemoryInfo getMemory() {
        try {
            ActivityManager manager = (ActivityManager) getSystemService(Context.ACTIVITY_SERVICE);
            if (manager == null) return null;
            ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
            manager.getMemoryInfo(info); return info;
        } catch (RuntimeException unavailable) { return null; }
    }

    private Double batteryTemperature() {
        try {
            Intent battery = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
            if (battery == null) return null;
            return Diagnostics.batteryTemperatureC(
                    battery.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, Integer.MIN_VALUE));
        } catch (RuntimeException unavailable) { return null; }
    }

    private long availableStorage() {
        try { return new StatFs(getFilesDir().getAbsolutePath()).getAvailableBytes(); }
        catch (RuntimeException unavailable) { return -1; }
    }

    private String testPrivateStorage() {
        File file = null;
        try {
            byte[] expected = "GameXOS private storage check v1".getBytes(StandardCharsets.UTF_8);
            file = File.createTempFile("gamexos-test-", ".tmp", getCacheDir());
            try (FileOutputStream stream = new FileOutputStream(file)) {
                stream.write(expected);
            }
            byte[] actual = new byte[expected.length];
            int length = 0;
            try (FileInputStream stream = new FileInputStream(file)) {
                int n;
                while (length < actual.length && (n = stream.read(actual, length, actual.length - length)) > 0)
                    length += n;
                if (stream.read() != -1) return "Fail";
            }
            return length == expected.length && java.util.Arrays.equals(expected, actual) ? "Pass" : "Fail";
        } catch (IOException | RuntimeException error) {
            return "Fail";
        } finally {
            if (file != null && !file.delete()) file.deleteOnExit();
        }
    }

    private String createReport() {
        ActivityManager.MemoryInfo m = getMemory();
        String memory = m != null && Diagnostics.memoryUsedPercent(m.availMem, m.totalMem) >= 0 ? "Pass" : "Unavailable";
        String battery = batteryTemperature() == null ? "Unavailable" : "Pass";
        String storage = testPrivateStorage();
        try {
            JSONObject report = new JSONObject();
            report.put("schema", 1);
            report.put("profile", Diagnostics.profileFor(Build.MODEL));
            report.put("androidApi", Build.VERSION.SDK_INT);
            report.put("primaryAbi", primaryAbi());
            JSONObject checks = new JSONObject();
            checks.put("memoryReadable", memory);
            checks.put("batteryTemperatureReadable", battery);
            checks.put("privateStorageReadWrite", storage);
            checks.put("guestBootNavigation", "Not tested");
            report.put("checks", checks);
            return report.toString(2);
        } catch (JSONException invalid) {
            return "{\"schema\":1,\"error\":\"Could not create report\"}";
        }
    }

    private String readableReport(String raw) {
        try {
            JSONObject c = new JSONObject(raw).getJSONObject("checks");
            return "Memory API: " + c.getString("memoryReadable")
                    + "\nBattery temperature API: " + c.getString("batteryTemperatureReadable")
                    + "\nApp-private read/write: " + c.getString("privateStorageReadWrite")
                    + "\nGuest boot/navigation: Not tested";
        } catch (JSONException invalid) {
            return "Report unavailable.";
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != SAVE_REPORT || result != RESULT_OK || data == null
                || data.getData() == null || report == null) return;
        try (OutputStream out = getContentResolver().openOutputStream(data.getData(), "w")) {
            if (out == null) throw new IOException("Document provider returned no stream");
            out.write(report.getBytes(StandardCharsets.UTF_8));
            Toast.makeText(this, "Report saved.", Toast.LENGTH_SHORT).show();
        } catch (IOException | RuntimeException error) {
            Toast.makeText(this, "Could not save report.", Toast.LENGTH_LONG).show();
        }
    }

    private void showEngine() {
        content.addView(text("GameX Engine", 23, FOREGROUND, true));
        content.addView(text("Read-only measurements while this screen is open.", 15, MUTED, false));
        addSpace(content, 16);

        LinearLayout memory = card("System memory");
        memoryValue = text("Reading…", 21, FOREGROUND, true);
        memory.addView(memoryValue);
        memory.addView(text("Android available memory; not app-specific RAM.", 13, MUTED, false));

        LinearLayout battery = card("Battery temperature");
        batteryValue = text("Reading…", 23, FOREGROUND, true);
        battery.addView(batteryValue);
        battery.addView(text("Not CPU or GPU temperature.", 13, MUTED, false));

        LinearLayout storage = card("Storage");
        storageValue = text("Reading…", 21, FOREGROUND, true);
        storage.addView(storageValue);
        storage.addView(text("Available on the app's storage volume.", 13, MUTED, false));

        LinearLayout frame = card("App render timing");
        timingValue = text("Ready to sample", 18, FOREGROUND, true);
        frame.addView(timingValue);
        addSpace(frame, 8);
        wave = new WaveView(this);
        wave.setContentDescription("Animated sample workload while measurement is active");
        frame.addView(wave, new LinearLayout.LayoutParams(-1, dp(100)));
        addSpace(frame, 10);
        sampleButton = button("Start frame sample", true);
        frame.addView(sampleButton, matchWrap());
        sampleButton.setOnClickListener(v -> {
            if (activeBucket == null) startSampling(); else stopSampling();
        });
        addSpace(frame, 10);
        frame.addView(text("Measured render-frame cadence and mean duration from this app's own animated window only. Not a game benchmark, display output FPS or global frame counter.", 13, MUTED, false));
        content.addView(text("No CPU governors, memory cleaners, temperature overrides or performance settings are changed.", 13, WARNING, false));
        updateMeasurements();
    }

    private void updateMeasurements() {
        ActivityManager.MemoryInfo m = getMemory();
        int used = m == null ? -1 : Diagnostics.memoryUsedPercent(m.availMem, m.totalMem);
        memoryValue.setText(used < 0 ? "Unavailable"
                : Diagnostics.bytesLabel(m.availMem) + " available\n" + used + "% in use");
        Double temp = batteryTemperature();
        batteryValue.setText(temp == null ? "Sensor unavailable"
                : String.format(Locale.US, "%.1f °C", temp));
        storageValue.setText(Diagnostics.bytesLabel(availableStorage()) + " available");
        Diagnostics.FrameBucket bucket = activeBucket;
        if (bucket != null) {
            Diagnostics.FrameSummary s = bucket.drain();
            String fps = Double.isNaN(s.framesPerSecond) ? "Cadence unavailable"
                    : String.format(Locale.US, "%.1f measured frames/s", s.framesPerSecond);
            String mean = Double.isNaN(s.meanMs) ? "Waiting for render frames"
                    : String.format(Locale.US, "%.1f ms mean (%d samples)", s.meanMs, s.count);
            timingValue.setText(fps + "\n" + mean
                    + (s.missedCallbacks > 0 ? "\nSome metric callbacks were lost." : ""));
        }
    }

    private void startSampling() {
        if (!engine || !resumed || activeBucket != null) return;
        if (!wave.isHardwareAccelerated()) {
            timingValue.setText("Frame metrics unavailable (not hardware accelerated).");
            return;
        }
        if (!ValueAnimator.areAnimatorsEnabled()) {
            timingValue.setText("Android animations disabled. No sample started.");
            return;
        }
        Diagnostics.FrameBucket bucket = new Diagnostics.FrameBucket();
        activeBucket = bucket;
        frameListener = (window, metrics, dropped) ->
                bucket.add(metrics.getMetric(FrameMetrics.VSYNC_TIMESTAMP),
                           metrics.getMetric(FrameMetrics.TOTAL_DURATION), dropped);
        try {
            getWindow().addOnFrameMetricsAvailableListener(frameListener, new Handler(frames.getLooper()));
        } catch (RuntimeException unavailable) {
            frameListener = null;
            activeBucket = null;
            timingValue.setText("Frame metrics unavailable on this device.");
            return;
        }
        timingValue.setText("Collecting frame samples…");
        sampleButton.setText("Stop frame sample");
        animation = ValueAnimator.ofFloat(0f, 1f);
        animation.setDuration(1800L);
        animation.setRepeatCount(ValueAnimator.INFINITE);
        animation.setInterpolator(new LinearInterpolator());
        animation.addUpdateListener(a -> {
            wave.phase = (float) a.getAnimatedValue();
            wave.invalidate();
        });
        animation.start();
    }

    private void stopSampling() {
        activeBucket = null;
        if (frameListener != null) {
            getWindow().removeOnFrameMetricsAvailableListener(frameListener);
            frameListener = null;
        }
        if (animation != null) { animation.cancel(); animation = null; }
        if (sampleButton != null) sampleButton.setText("Start frame sample");
        if (timingValue != null) timingValue.setText("Ready to sample");
    }

    private final class WaveView extends View {
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        float phase;
        WaveView(Context context) { super(context); setBackground(rounded(BACKGROUND, 12)); }
        @Override protected void onDraw(Canvas c) {
            super.onDraw(c);
            // Deliberately inexpensive local vector workload, only while sampling.
            float step = getWidth() / 15f;
            paint.setColor(MINT);
            for (int i = 0; i < 13; i++) {
                float x = step * (i + 1);
                double signal = Math.sin(phase * Math.PI * 2.0 + i * 0.52);
                float h = (float) (getHeight() * (0.2 + 0.30 * (signal + 1)));
                float mid = getHeight() / 2f;
                c.drawRoundRect(x, mid - h / 2, x + step * 0.55f, mid + h / 2,
                        dp(4), dp(4), paint);
            }
        }
    }
}
