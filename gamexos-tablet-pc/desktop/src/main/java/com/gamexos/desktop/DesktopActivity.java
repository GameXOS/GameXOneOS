package com.gamexos.desktop;

import android.app.Activity;
import android.app.ActivityOptions;
import android.app.AlertDialog;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.hardware.display.DisplayManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.Editable;
import android.text.TextWatcher;
import android.text.TextUtils;
import android.util.DisplayMetrics;
import android.view.Display;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.BaseAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.GridView;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

/**
 * Optional, ordinary Android home activity. It never uses root, system
 * overlays, privileged services or copied OEM interfaces. Launch requests
 * remain subject to Android's display and multi-window policies.
 */
public final class DesktopActivity extends Activity {
    private static final int INK = Color.rgb(230, 248, 244);
    private static final int MUTED = Color.rgb(158, 190, 192);
    private static final int MINT = Color.rgb(136, 232, 198);
    private static final int BLUE = Color.rgb(148, 197, 245);
    private static final int DARK = Color.rgb(11, 28, 33);
    private static final int SURFACE = Color.argb(220, 21, 49, 53);
    private static final int LINE = Color.argb(130, 121, 181, 171);
    private static final int ACCENT_SURFACE = Color.argb(240, 37, 79, 76);

    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService appLoader = Executors.newSingleThreadExecutor();
    private final List<AppEntry> installed = new ArrayList<>();
    private List<String> pins = new ArrayList<>();
    private List<AppEntry> filtered = new ArrayList<>();
    private SharedPreferences prefs;
    private DisplayManager displays;
    private FrameLayout body;
    private LinearLayout barPins;
    private TextView displayText, displayButtonLabel, appCount;
    private Button windowButton, desktopButton, appsButton;
    private EditText searchBox;
    private GridView appGrid;
    private AppAdapter adapter;
    private boolean drawer, requestWindow, destroyed, displayListenerRegistered;
    private int targetDisplay = Display.INVALID_DISPLAY;
    private int loadGeneration;
    private Future<?> appLoadTask;
    private String query = "";
    private boolean loaded;

    private final DisplayManager.DisplayListener displayListener = new DisplayManager.DisplayListener() {
        @Override public void onDisplayAdded(int id) { refreshDisplayState(); }
        @Override public void onDisplayRemoved(int id) {
            if (targetDisplay == id) targetDisplay = Display.INVALID_DISPLAY;
            refreshDisplayState();
        }
        @Override public void onDisplayChanged(int id) { refreshDisplayState(); }
    };

    private static final class AppEntry {
        final ComponentName component;
        final String label;
        final Drawable icon;
        AppEntry(ComponentName component, String label, Drawable icon) {
            this.component = component;
            this.label = label;
            this.icon = icon;
        }
        String key() { return component.flattenToString(); }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("workspace", MODE_PRIVATE);
        String saved = prefs.getString("pins", "");
        if (saved != null && !saved.isEmpty()) pins.addAll(Arrays.asList(saved.split("\n")));
        requestWindow = prefs.getBoolean("windowHint", false);
        displays = (DisplayManager) getSystemService(DISPLAY_SERVICE);
        if (state != null) {
            drawer = state.getBoolean("drawer");
            query = state.getString("query", "");
            targetDisplay = state.getInt("targetDisplay", Display.INVALID_DISPLAY);
        }
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        else getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        buildUi();
        refreshDisplayState();
        if (state == null) showWorkspaceIntro();
    }

    @Override protected void onResume() {
        super.onResume();
        if (displays != null && !displayListenerRegistered) {
            displays.registerDisplayListener(displayListener, main);
            displayListenerRegistered = true;
        }
        refreshDisplayState();
        reloadApps();
    }

    @Override protected void onPause() {
        if (displays != null && displayListenerRegistered) {
            displays.unregisterDisplayListener(displayListener);
            displayListenerRegistered = false;
        }
        super.onPause();
    }

    @Override protected void onDestroy() {
        destroyed = true;
        if (appLoadTask != null) appLoadTask.cancel(true);
        appLoader.shutdownNow();
        main.removeCallbacksAndMessages(null);
        super.onDestroy();
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean("drawer", drawer);
        out.putString("query", query);
        out.putInt("targetDisplay", targetDisplay);
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (intent != null && intent.hasCategory(Intent.CATEGORY_HOME)) showDesktop();
    }

    /** Native keyboard, mouse and touch focus works without input or overlay permissions. */
    @Override public boolean dispatchKeyEvent(KeyEvent event) {
        if (event.getAction() == KeyEvent.ACTION_DOWN) {
            if (event.isCtrlPressed() && event.getKeyCode() == KeyEvent.KEYCODE_K) {
                showDrawer(true);
                return true;
            }
            if (drawer && event.getKeyCode() == KeyEvent.KEYCODE_P && appGrid != null && appGrid.hasFocus()) {
                int selected = appGrid.getSelectedItemPosition();
                if (selected >= 0 && selected < filtered.size() && event.getRepeatCount() == 0) {
                    pinDialog(filtered.get(selected));
                    return true;
                }
            }
            if (event.getKeyCode() == KeyEvent.KEYCODE_ESCAPE && drawer) {
                showDesktop(); return true;
            }
        }
        return super.dispatchKeyEvent(event);
    }

    @Override public void onBackPressed() {
        if (drawer) showDesktop();
        else super.onBackPressed();
    }

    private int dp(float n) { return Math.round(n * getResources().getDisplayMetrics().density); }
    private int widthDp() { return getResources().getConfiguration().screenWidthDp; }

    private GradientDrawable panel(int color, float radius) {
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(color);
        bg.setCornerRadius(dp(radius));
        bg.setStroke(dp(1), LINE);
        return bg;
    }

    private Drawable clickableBg(int color, float radius) {
        return new RippleDrawable(ColorStateList.valueOf(Color.argb(65, 149, 241, 211)),
                panel(color, radius), null);
    }

    private LinearLayout column() {
        LinearLayout v = new LinearLayout(this);
        v.setOrientation(LinearLayout.VERTICAL);
        return v;
    }

    private LinearLayout row() {
        LinearLayout v = new LinearLayout(this);
        v.setOrientation(LinearLayout.HORIZONTAL);
        v.setGravity(Gravity.CENTER_VERTICAL);
        return v;
    }

    private TextView text(String value, int size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(value); t.setTextColor(color); t.setTextSize(size);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private Button button(String label, boolean primary) {
        Button b = new Button(this);
        b.setText(label); b.setAllCaps(false);
        b.setTextColor(primary ? DARK : INK); b.setTextSize(14);
        b.setMinWidth(dp(48)); b.setMinHeight(dp(48));
        b.setPadding(dp(12), dp(6), dp(12), dp(6));
        b.setBackground(clickableBg(primary ? MINT : SURFACE, 12));
        b.setFocusable(true);
        return b;
    }

    private void gap(LinearLayout parent, int size, boolean horizontal) {
        parent.addView(new View(this), new LinearLayout.LayoutParams(
                horizontal ? dp(size) : 1, horizontal ? 1 : dp(size)));
    }

    private LinearLayout.LayoutParams wrap() {
        return new LinearLayout.LayoutParams(-1, -2);
    }

    private void buildUi() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(DARK);
        root.addView(new Backdrop(this), new FrameLayout.LayoutParams(-1, -1));
        LinearLayout workspace = column();
        int pad = dp(widthDp() >= 700 ? 20 : 10);
        workspace.setPadding(pad, pad, pad, pad);
        workspace.setOnApplyWindowInsetsListener((view, insets) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets safe = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                view.setPadding(pad + safe.left, pad + safe.top, pad + safe.right, pad + safe.bottom);
            } else {
                view.setPadding(pad + insets.getSystemWindowInsetLeft(),
                        pad + insets.getSystemWindowInsetTop(), pad + insets.getSystemWindowInsetRight(),
                        pad + insets.getSystemWindowInsetBottom());
            }
            return insets;
        });
        root.addView(workspace, new FrameLayout.LayoutParams(-1, -1));

        // Workspace header: the active display is real, measured at runtime.
        LinearLayout header = row();
        header.setBackground(panel(Color.argb(195, 13, 39, 43), 15));
        header.setPadding(dp(12), dp(7), dp(10), dp(7));
        ImageView mark = new ImageView(this);
        mark.setImageResource(com.gamexos.desktop.R.drawable.gx_launcher_icon);
        header.addView(mark, new LinearLayout.LayoutParams(dp(33), dp(33)));
        gap(header, 10, true);
        LinearLayout title = column();
        title.addView(text("GameXOS PC", 17, INK, true));
        title.addView(text("Tablet workspace", 11, MINT, false));
        header.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        displayButtonLabel = text("Display", 13, INK, true);
        displayButtonLabel.setGravity(Gravity.CENTER);
        displayButtonLabel.setPadding(dp(12), dp(11), dp(12), dp(11));
        displayButtonLabel.setBackground(clickableBg(ACCENT_SURFACE, 10));
        displayButtonLabel.setFocusable(true);
        displayButtonLabel.setOnClickListener(v -> chooseDisplay());
        header.addView(displayButtonLabel, new LinearLayout.LayoutParams(-2, dp(45)));
        workspace.addView(header, wrap());
        gap(workspace, 12, false);
        body = new FrameLayout(this);
        workspace.addView(body, new LinearLayout.LayoutParams(-1, 0, 1));
        gap(workspace, 12, false);

        LinearLayout bar = row();
        bar.setPadding(dp(7), dp(7), dp(7), dp(7));
        bar.setBackground(panel(Color.argb(239, 15, 39, 43), 19));
        appsButton = button("Apps", true);
        appsButton.setContentDescription("Open application launcher");
        appsButton.setOnClickListener(v -> showDrawer(false));
        bar.addView(appsButton, new LinearLayout.LayoutParams(-2, dp(48)));
        gap(bar, 6, true);
        desktopButton = button("Space", false);
        desktopButton.setContentDescription("Return to desktop workspace");
        desktopButton.setOnClickListener(v -> showDesktop());
        bar.addView(desktopButton, new LinearLayout.LayoutParams(-2, dp(48)));

        HorizontalScrollView shortcuts = new HorizontalScrollView(this);
        shortcuts.setHorizontalScrollBarEnabled(false);
        shortcuts.setFillViewport(false);
        barPins = row();
        barPins.setPadding(dp(4), 0, dp(4), 0);
        shortcuts.addView(barPins, new FrameLayout.LayoutParams(-2, -1));
        bar.addView(shortcuts, new LinearLayout.LayoutParams(0, dp(48), 1));
        gap(bar, 6, true);
        Button controls = button("Controls", false);
        controls.setContentDescription("Open Android system control panels and settings");
        controls.setOnClickListener(v -> chooseControls());
        bar.addView(controls, new LinearLayout.LayoutParams(-2, dp(48)));
        workspace.addView(bar, wrap());
        setContentView(root);
        root.requestApplyInsets();
        renderPins();
        if (drawer) showDrawer(false); else showDesktop();
    }

    /** Short optional launcher cold-start sequence, NOT a guest OS boot animation. */
    private void showWorkspaceIntro() {
        if (!android.animation.ValueAnimator.areAnimatorsEnabled()) return;
        ViewGroup root = findViewById(android.R.id.content);
        if (root == null) return;
        FrameLayout overlay = new FrameLayout(this);
        overlay.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
        overlay.setClickable(false);
        overlay.addView(new Backdrop(this), new FrameLayout.LayoutParams(-1, -1));
        LinearLayout brand = column();
        brand.setGravity(Gravity.CENTER);
        ImageView mark = new ImageView(this);
        mark.setImageResource(com.gamexos.desktop.R.drawable.gx_launcher_icon);
        brand.addView(mark, new LinearLayout.LayoutParams(dp(100), dp(100)));
        gap(brand, 12, false);
        TextView title = text("GameXOS PC", 32, INK, true);
        title.setGravity(Gravity.CENTER);
        brand.addView(title, wrap());
        TextView caption = text("TABLET WORKSPACE", 12, MINT, true);
        caption.setGravity(Gravity.CENTER);
        brand.addView(caption, wrap());
        overlay.addView(brand, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        root.addView(overlay, new ViewGroup.LayoutParams(-1, -1));
        overlay.animate().alpha(0f).setStartDelay(400).setDuration(350)
                .withEndAction(() -> root.removeView(overlay)).start();
    }

    private View shortcut(String label, String sub, Runnable action, int tint) {
        LinearLayout card = column();
        card.setPadding(dp(13), dp(13), dp(13), dp(12));
        card.setBackground(clickableBg(SURFACE, 15));
        card.setFocusable(true);
        card.setClickable(true);
        card.setContentDescription(label + ". " + sub);
        card.setOnClickListener(v -> action.run());
        TextView symbol = text(label.substring(0, 1), 19, DARK, true);
        symbol.setGravity(Gravity.CENTER);
        symbol.setBackground(panel(tint, 10));
        card.addView(symbol, new LinearLayout.LayoutParams(dp(38), dp(38)));
        gap(card, 8, false);
        card.addView(text(label, 15, INK, true), wrap());
        gap(card, 3, false);
        card.addView(text(sub, 12, MUTED, false), wrap());
        return card;
    }

    private void addDesktopTileRow(LinearLayout col, List<View> tiles, int count) {
        for (int i = 0; i < tiles.size(); i += count) {
            LinearLayout line = row();
            line.setGravity(Gravity.TOP);
            for (int j = i; j < i + count; j++) {
                View tile = j < tiles.size() ? tiles.get(j) : new View(this);
                LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
                if (j > i) p.leftMargin = dp(8);
                line.addView(tile, p);
            }
            col.addView(line, wrap());
            gap(col, 8, false);
        }
    }

    private void showDesktop() {
        drawer = false; hideKeyboard(); searchBox = null; adapter = null; appGrid = null; appCount = null;
        body.removeAllViews();
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(false);
        LinearLayout col = column();
        col.setPadding(dp(4), dp(10), dp(4), dp(8));
        scroll.addView(col, new ScrollView.LayoutParams(-1, -2));
        body.addView(scroll, new FrameLayout.LayoutParams(-1, -1));

        LinearLayout intro = column();
        intro.setPadding(dp(19), dp(18), dp(19), dp(18));
        intro.setBackground(panel(Color.argb(217, 19, 51, 56), 18));
        intro.addView(text("Your tablet. A wider workspace.", widthDp() >= 700 ? 29 : 24, INK, true));
        gap(intro, 7, false);
        displayText = text("", 14, MINT, false);
        intro.addView(displayText, wrap());
        gap(intro, 9, false);
        intro.addView(text("Launch installed apps; Android controls window and display support. Native system notifications remain available through the status bar.", 13, MUTED, false));
        gap(intro, 14, false);
        Button open = button("Browse installed apps", true);
        open.setOnClickListener(v -> showDrawer(false));
        intro.addView(open, new LinearLayout.LayoutParams(-2, dp(48)));
        col.addView(intro, wrap());
        gap(col, 15, false);

        col.addView(text("Workspace shortcuts", 17, INK, true), wrap());
        gap(col, 9, false);
        List<View> tiles = new ArrayList<>();
        tiles.add(shortcut("GameX Store", "Published apps and customization", () -> openPortal(DesktopPolicy.STORE), MINT));
        tiles.add(shortcut("GameX Cloud", "Portable local preferences", () -> openPortal(DesktopPolicy.CLOUD), BLUE));
        tiles.add(shortcut("Device Lab", "Check device tools and profiles", () -> openTools(DesktopPolicy.LAB), MINT));
        tiles.add(shortcut("GameX Engine", "Read-only performance diagnostics", () -> openTools(DesktopPolicy.ENGINE), BLUE));
        tiles.add(shortcut("GameXOS Status", "View actual build results", () -> openPortal(DesktopPolicy.STATUS), MINT));
        tiles.add(shortcut("System settings", "Keep your installed system apps", () -> launchSettings(Settings.ACTION_SETTINGS), BLUE));
        addDesktopTileRow(col, tiles, widthDp() >= 850 ? 3 : 2);
        gap(col, 16, false);
        LinearLayout hint = column();
        hint.setPadding(dp(13), dp(11), dp(13), dp(11));
        hint.setBackground(panel(Color.argb(180, 13, 40, 44), 13));
        hint.addView(text("Keyboard and mouse", 14, INK, true));
        hint.addView(text("Tab or arrow keys to navigate. Ctrl+K opens app search; Esc returns to workspace. Long-press an app or select it and press P to change its pinned shortcut.", 12, MUTED, false));
        col.addView(hint, wrap());
        refreshDisplayState();
    }

    private void showDrawer(boolean focusSearch) {
        drawer = true;
        body.removeAllViews();
        displayText = null;
        LinearLayout panel = column();
        panel.setPadding(dp(15), dp(13), dp(15), dp(13));
        panel.setBackground(panel(Color.argb(246, 15, 40, 45), 19));
        body.addView(panel, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout heading = row();
        heading.addView(text("Installed apps", 23, INK, true), new LinearLayout.LayoutParams(0, -2, 1));
        Button close = button("Close", false);
        close.setOnClickListener(v -> showDesktop());
        heading.addView(close, new LinearLayout.LayoutParams(-2, dp(45)));
        panel.addView(heading, wrap());
        gap(panel, 11, false);
        searchBox = new EditText(this);
        searchBox.setSingleLine();
        searchBox.setTextColor(INK); searchBox.setHintTextColor(MUTED);
        searchBox.setTextSize(16); searchBox.setHint("Search apps");
        searchBox.setPadding(dp(13), dp(9), dp(13), dp(9));
        searchBox.setBackground(panel(Color.rgb(10, 31, 35), 11));
        searchBox.setText(query);
        searchBox.setSelectAllOnFocus(false);
        panel.addView(searchBox, new LinearLayout.LayoutParams(-1, dp(50)));
        searchBox.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {
                query = s.toString(); filterApps();
            }
            @Override public void afterTextChanged(Editable editable) {}
        });
        gap(panel, 8, false);
        LinearLayout options = row();
        appCount = text("Loading apps…", 12, MUTED, false);
        options.addView(appCount, new LinearLayout.LayoutParams(0, -2, 1));
        windowButton = button(requestWindow ? "Window hint on" : "Window hint off", false);
        windowButton.setTextSize(12);
        windowButton.setContentDescription("Toggle requested freeform launch bounds. Android may ignore this hint.");
        windowButton.setOnClickListener(v -> {
            if (!supportsFreeform()) {
                message("This system does not advertise freeform window support.");
                return;
            }
            requestWindow = !requestWindow;
            prefs.edit().putBoolean("windowHint", requestWindow).apply();
            refreshDisplayState();
        });
        options.addView(windowButton, new LinearLayout.LayoutParams(-2, dp(43)));
        panel.addView(options, wrap());
        gap(panel, 5, false);
        panel.addView(text("Long-press or select and press P to pin. Launch bounds are optional hints.", 11, MUTED, false), wrap());
        gap(panel, 8, false);

        appGrid = new GridView(this);
        appGrid.setNumColumns(DesktopPolicy.columns(widthDp()));
        appGrid.setHorizontalSpacing(dp(7)); appGrid.setVerticalSpacing(dp(8));
        appGrid.setStretchMode(GridView.STRETCH_COLUMN_WIDTH);
        appGrid.setClipToPadding(false);
        appGrid.setPadding(0, dp(3), 0, dp(3));
        appGrid.setFocusable(true);
        adapter = new AppAdapter();
        appGrid.setAdapter(adapter);
        appGrid.setOnItemClickListener((a, view, pos, id) -> {
            if (pos >= 0 && pos < filtered.size()) launchApp(filtered.get(pos));
        });
        appGrid.setOnItemLongClickListener((a, view, pos, id) -> {
            if (pos >= 0 && pos < filtered.size()) pinDialog(filtered.get(pos));
            return true;
        });
        panel.addView(appGrid, new LinearLayout.LayoutParams(-1, 0, 1));
        filterApps();
        refreshDisplayState();
        if (focusSearch) {
            searchBox.requestFocus(); searchBox.setSelection(searchBox.length());
            InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
            if (imm != null) imm.showSoftInput(searchBox, InputMethodManager.SHOW_IMPLICIT);
        } else panel.setFocusableInTouchMode(true);
    }

    private class AppAdapter extends BaseAdapter {
        @Override public int getCount() { return filtered.size(); }
        @Override public Object getItem(int p) { return filtered.get(p); }
        @Override public long getItemId(int p) { return p; }

        @Override public View getView(int p, View recycled, ViewGroup parent) {
            AppEntry entry = filtered.get(p);
            LinearLayout tile = column();
            tile.setGravity(Gravity.CENTER);
            tile.setPadding(dp(6), dp(11), dp(6), dp(9));
            tile.setMinimumHeight(dp(88));
            tile.setBackground(clickableBg(pins.contains(entry.key()) ? ACCENT_SURFACE : SURFACE, 13));
            ImageView img = new ImageView(DesktopActivity.this);
            img.setImageDrawable(entry.icon != null ? entry.icon : getPackageManager().getDefaultActivityIcon());
            img.setScaleType(ImageView.ScaleType.FIT_CENTER);
            tile.addView(img, new LinearLayout.LayoutParams(dp(39), dp(39)));
            gap(tile, 7, false);
            TextView label = text(entry.label, 12, INK, true);
            label.setMaxLines(2); label.setEllipsize(TextUtils.TruncateAt.END);
            label.setGravity(Gravity.CENTER);
            tile.addView(label, wrap());
            tile.setContentDescription(entry.label + (pins.contains(entry.key()) ? ", pinned" : ""));
            return tile;
        }
    }

    private void reloadApps() {
        final int generation = ++loadGeneration;
        final PackageManager pm = getPackageManager();
        if (appLoadTask != null) appLoadTask.cancel(true);
        appLoadTask = appLoader.submit(() -> {
            Map<String, AppEntry> rows = new LinkedHashMap<>();
            Intent mainIntent = new Intent(Intent.ACTION_MAIN);
            mainIntent.addCategory(Intent.CATEGORY_LAUNCHER);
            try {
                for (ResolveInfo info : pm.queryIntentActivities(mainIntent, 0)) {
                    if (Thread.currentThread().isInterrupted()) return;
                    if (info.activityInfo == null || !info.activityInfo.enabled || !info.activityInfo.exported) continue;
                    String packageName = info.activityInfo.packageName;
                    if (getPackageName().equals(packageName)) continue;
                    ComponentName c = new ComponentName(packageName, info.activityInfo.name);
                    CharSequence label = info.loadLabel(pm);
                    Drawable icon = null;
                    try { icon = info.loadIcon(pm); } catch (RuntimeException ignored) {}
                    String title = label == null ? packageName : label.toString();
                    rows.put(c.flattenToString(), new AppEntry(c, title, icon));
                }
            } catch (RuntimeException ignored) {
                // Keep the previous list if querying the package manager failed.
                main.post(() -> { if (!destroyed && generation == loadGeneration) message("Installed app list unavailable."); });
                return;
            }
            List<AppEntry> result = new ArrayList<>(rows.values());
            Collections.sort(result, (a, b) -> String.CASE_INSENSITIVE_ORDER.compare(a.label, b.label));
            main.post(() -> {
                if (destroyed || generation != loadGeneration) return;
                installed.clear(); installed.addAll(result); loaded = true;
                List<String> keys = new ArrayList<>();
                for (AppEntry app : result) keys.add(app.key());
                pins = DesktopPolicy.sanitizePins(pins, keys);
                renderPins();
                filterApps();
            });
        });
    }

    private void filterApps() {
        if (adapter == null || appCount == null) return;
        List<AppEntry> list = new ArrayList<>();
        for (AppEntry entry : installed)
            if (DesktopPolicy.matches(entry.label, entry.component.getPackageName(), query)) list.add(entry);
        filtered = list;
        appCount.setText(loaded ? list.size() + (list.size() == 1 ? " app" : " apps") : "Loading apps…");
        adapter.notifyDataSetChanged();
    }

    private void pinDialog(AppEntry entry) {
        boolean pinned = pins.contains(entry.key());
        new AlertDialog.Builder(this).setTitle(entry.label)
                .setMessage(pinned ? "Remove shortcut from taskbar?" :
                        ("Pin shortcut to taskbar? Up to " + DesktopPolicy.MAX_PINNED + " pinned apps."))
                .setPositiveButton(pinned ? "Unpin" : "Pin", (dialog, which) -> {
                    if (!pinned && pins.size() >= DesktopPolicy.MAX_PINNED) {
                        message("Taskbar is full. Unpin an app first."); return;
                    }
                    pins = DesktopPolicy.togglePin(pins, entry.key());
                    prefs.edit().putString("pins", TextUtils.join("\n", pins)).apply();
                    renderPins();
                    if (adapter != null) adapter.notifyDataSetChanged();
                }).setNegativeButton("Cancel", null).show();
    }

    private void renderPins() {
        if (barPins == null) return;
        barPins.removeAllViews();
        for (String key : pins) {
            AppEntry found = null;
            for (AppEntry app : installed) if (app.key().equals(key)) { found = app; break; }
            if (found == null) continue;
            final AppEntry app = found;
            FrameLayout frame = new FrameLayout(this);
            frame.setContentDescription(app.label);
            frame.setBackground(clickableBg(ACCENT_SURFACE, 10));
            frame.setFocusable(true); frame.setClickable(true);
            frame.setOnClickListener(v -> launchApp(app));
            frame.setOnLongClickListener(v -> { pinDialog(app); return true; });
            ImageView image = new ImageView(this);
            image.setImageDrawable(app.icon != null ? app.icon : getPackageManager().getDefaultActivityIcon());
            FrameLayout.LayoutParams iconP = new FrameLayout.LayoutParams(dp(30), dp(30), Gravity.CENTER);
            frame.addView(image, iconP);
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(dp(44), dp(44));
            p.setMargins(dp(3), 0, dp(3), 0);
            barPins.addView(frame, p);
        }
    }

    private Display activeDisplay() {
        if (Build.VERSION.SDK_INT >= 30) {
            Display d = getDisplay();
            if (d != null) return d;
        }
        return getWindowManager().getDefaultDisplay();
    }

    private List<Display> availableDisplays() {
        List<Display> list = new ArrayList<>();
        if (displays != null) {
            final int active = activeDisplay().getDisplayId();
            for (Display d : displays.getDisplays()) {
                if (d.isValid() && ((d.getFlags() & Display.FLAG_PRIVATE) == 0
                        || d.getDisplayId() == active)) list.add(d);
            }
        }
        return list;
    }

    private Display chosenDisplay() {
        if (targetDisplay != Display.INVALID_DISPLAY && displays != null) {
            for (Display d : availableDisplays()) if (d.getDisplayId() == targetDisplay) return d;
            targetDisplay = Display.INVALID_DISPLAY;
        }
        return activeDisplay();
    }

    private void refreshDisplayState() {
        Display active = activeDisplay();
        Display target = chosenDisplay();
        DisplayMetrics m = new DisplayMetrics();
        active.getRealMetrics(m);
        int count = availableDisplays().size();
        boolean freeform = supportsFreeform();
        if (displayText != null) displayText.setText(m.widthPixels + " × " + m.heightPixels
                + " px display · " + widthDp() + " dp workspace · " + Math.round(active.getRefreshRate()) + " Hz"
                + "\n" + count + (count == 1 ? " display detected" : " displays detected")
                + " · Freeform " + (freeform ? "advertised; app support varies" : "not advertised"));
        if (displayButtonLabel != null) displayButtonLabel.setText(
                target.getDisplayId() == active.getDisplayId() ? "Display · here" : "Display · " + target.getDisplayId());
        if (windowButton != null) {
            windowButton.setEnabled(freeform);
            windowButton.setText(freeform ? requestWindow ? "Window hint on" : "Window hint off" : "Window hint unavailable");
        }
    }

    private boolean supportsFreeform() {
        return getPackageManager().hasSystemFeature("android.software.freeform_window_management");
    }

    private void chooseDisplay() {
        List<Display> all = availableDisplays();
        Display active = activeDisplay();
        Display current = chosenDisplay();
        List<String> names = new ArrayList<>();
        List<Integer> ids = new ArrayList<>();
        names.add("This workspace's display (" + active.getDisplayId() + ")");
        ids.add(Display.INVALID_DISPLAY);
        for (Display d : all) {
            if (d.getDisplayId() == active.getDisplayId()) continue;
            DisplayMetrics m = new DisplayMetrics(); d.getRealMetrics(m);
            ids.add(d.getDisplayId());
            names.add("Display " + d.getDisplayId() + " · " + m.widthPixels + " × " + m.heightPixels);
        }
        int selected = ids.indexOf(current.getDisplayId());
        if (selected < 0) selected = 0;
        new AlertDialog.Builder(this).setTitle("App launch display")
                .setSingleChoiceItems(names.toArray(new String[0]), selected, (dialog, which) -> {
                    targetDisplay = ids.get(which);
                    refreshDisplayState();
                    dialog.dismiss();
                    if (targetDisplay != Display.INVALID_DISPLAY)
                        message("Apps will request the selected display. Android may reject the request.");
                }).setNegativeButton("Cancel", null).show();
    }

    private void launchApp(AppEntry entry) {
        hideKeyboard();
        Intent i = new Intent(Intent.ACTION_MAIN);
        i.addCategory(Intent.CATEGORY_LAUNCHER);
        i.setComponent(entry.component);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
        Display selected = chosenDisplay();
        Display current = activeDisplay();
        boolean external = selected.getDisplayId() != current.getDisplayId();
        try {
            ActivityOptions opts = ActivityOptions.makeBasic();
            if (external) opts.setLaunchDisplayId(selected.getDisplayId());
            if (requestWindow && supportsFreeform()) {
                DisplayMetrics m = new DisplayMetrics(); selected.getRealMetrics(m);
                int[] rect = DesktopPolicy.windowHint(m.widthPixels, m.heightPixels);
                if (rect != null) opts.setLaunchBounds(new Rect(rect[0], rect[1], rect[2], rect[3]));
            }
            startActivity(i, opts.toBundle());
        } catch (RuntimeException e) {
            if (external) {
                new AlertDialog.Builder(this).setTitle("Display request rejected")
                        .setMessage("Android may restrict launching apps on the selected display. Open on the current display instead?")
                        .setPositiveButton("Open here", (dialog, which) -> {
                            try { startActivity(i); }
                            catch (RuntimeException ignored) { message("Unable to open this app."); }
                        }).setNegativeButton("Cancel", null).show();
            } else message("Unable to open " + entry.label + ".");
        }
    }

    private void chooseControls() {
        List<String> labels = Arrays.asList("Network and internet", "Sound and volume", "Display settings", "App notification settings", "All system settings", "Choose default home app");
        new AlertDialog.Builder(this).setTitle("System controls")
                .setItems(labels.toArray(new String[0]), (dialog, index) -> {
                    if (index == 0) {
                        if (Build.VERSION.SDK_INT >= 29 && tryStart(new Intent(Settings.Panel.ACTION_INTERNET_CONNECTIVITY))) return;
                        launchSettings(Settings.ACTION_WIFI_SETTINGS);
                    } else if (index == 1) {
                        if (Build.VERSION.SDK_INT >= 29 && tryStart(new Intent(Settings.Panel.ACTION_VOLUME))) return;
                        launchSettings(Settings.ACTION_SOUND_SETTINGS);
                    } else if (index == 2) launchSettings(Settings.ACTION_DISPLAY_SETTINGS);
                    else if (index == 3) chooseNotificationApp();
                    else if (index == 4) launchSettings(Settings.ACTION_SETTINGS);
                    else launchSettings(Settings.ACTION_HOME_SETTINGS);
                }).setNegativeButton("Close", null).show();
    }

    private void chooseNotificationApp() {
        if (installed.isEmpty()) {
            launchSettings(Settings.ACTION_SETTINGS);
            return;
        }
        List<AppEntry> choices = new ArrayList<>(installed);
        List<String> labels = new ArrayList<>();
        for (AppEntry app : choices) labels.add(app.label);
        new AlertDialog.Builder(this).setTitle("Choose app notification settings")
                .setItems(labels.toArray(new String[0]), (dialog, which) -> {
                    Intent notification = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
                    notification.putExtra(Settings.EXTRA_APP_PACKAGE, choices.get(which).component.getPackageName());
                    if (!tryStart(notification)) launchSettings(Settings.ACTION_SETTINGS);
                }).setNegativeButton("Cancel", null).show();
    }

    private void launchSettings(String action) {
        if (tryStart(new Intent(action))) return;
        if (!Settings.ACTION_SETTINGS.equals(action) && tryStart(new Intent(Settings.ACTION_SETTINGS))) return;
        message("This system has no available settings activity.");
    }

    private void openPortal(String uri) {
        if (!tryStart(new Intent(Intent.ACTION_VIEW, Uri.parse(uri)))) {
            new AlertDialog.Builder(this).setTitle("Browser unavailable")
                    .setMessage("Open this project link using a browser on a supported system:\n" + uri)
                    .setPositiveButton("Close", null).show();
        }
    }

    private void openTools(String fallback) {
        Intent tools = getPackageManager().getLaunchIntentForPackage("com.gamexos.devicetools");
        if (tools != null) {
            tools.putExtra("gamexos_page", DesktopPolicy.ENGINE.equals(fallback) ? "engine" : "lab");
            if (tryStart(tools)) return;
        }
        openPortal(fallback);
    }

    private boolean tryStart(Intent intent) {
        try { startActivity(intent); return true; }
        catch (RuntimeException ignored) { return false; }
    }

    private void hideKeyboard() {
        View focus = getCurrentFocus();
        if (focus != null) {
            InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
            if (imm != null) imm.hideSoftInputFromWindow(focus.getWindowToken(), 0);
            focus.clearFocus();
        }
    }

    private void message(String value) {
        if (!destroyed) Toast.makeText(this, value, Toast.LENGTH_LONG).show();
    }

    /** Original, static geometric backdrop; no OEM resources or per-frame animation. */
    private static final class Backdrop extends View {
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint edge = new Paint(Paint.ANTI_ALIAS_FLAG);
        private Shader gradient;
        private final Path sweep = new Path(), band = new Path();
        Backdrop(Context context) { super(context); setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO); }
        @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
            if (w <= 0 || h <= 0) return;
            gradient = new LinearGradient(0, 0, w, h,
                    new int[] {Color.rgb(10, 34, 41), Color.rgb(35, 79, 77), Color.rgb(13, 27, 47)},
                    null, Shader.TileMode.CLAMP);
            sweep.reset();
            sweep.moveTo(w * .35f, -h * .06f);
            sweep.cubicTo(w * .75f, h * .07f, w * .58f, h * .65f, w * 1.10f, h * .57f);
            sweep.lineTo(w * 1.1f, -h * .06f); sweep.close();
            band.reset();
            band.moveTo(-w * .12f, h * .83f);
            band.cubicTo(w * .13f, h * .47f, w * .55f, h * .82f, w * .82f, h * 1.05f);
            band.lineTo(-w * .12f, h * 1.05f); band.close();
        }
        @Override protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            if (gradient == null) return;
            fill.setShader(gradient);
            canvas.drawRect(0, 0, getWidth(), getHeight(), fill);
            fill.setShader(null);
            fill.setColor(Color.argb(55, 147, 237, 206));
            canvas.drawPath(sweep, fill);
            fill.setColor(Color.argb(65, 111, 167, 230));
            canvas.drawPath(band, fill);
            edge.setStyle(Paint.Style.STROKE);
            edge.setStrokeWidth(1.5f);
            edge.setColor(Color.argb(80, 180, 246, 214));
            canvas.drawPath(sweep, edge);
            canvas.drawPath(band, edge);
        }
    }
}
