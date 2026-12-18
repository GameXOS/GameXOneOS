package com.gamexos.desktop;

/** Policy is intentionally evidence-based: package presence does not prove DeX support. */
final class NativeDesktopPolicy {
    static final String ONE_UI_HOME = "com.sec.android.app.launcher";
    static final String LEGACY_DEX_HOME = "com.sec.android.app.desktoplauncher";
    static final String LEGACY_DEX_UI = "com.sec.android.desktopmode.uiservice";
    private NativeDesktopPolicy() {}
    static boolean canOpenHome(String manufacturer, boolean systemApp, boolean enabled,
                               boolean exportedHomeActivity) {
        return "samsung".equalsIgnoreCase(manufacturer) && systemApp && enabled && exportedHomeActivity;
    }
    static boolean samsungEnvironment(String manufacturer) {
        return "samsung".equalsIgnoreCase(manufacturer);
    }
    static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(Math.max(min, max), value));
    }
    /** Fits an original in-app window to the current workspace; does not control outside apps. */
    static int[] fitWindow(int x, int y, int w, int h, int areaW, int areaH, int minW, int minH) {
        if (areaW <= 0 || areaH <= 0) return new int[] {0, 0, 0, 0};
        w = clamp(w, Math.min(minW, areaW), areaW);
        h = clamp(h, Math.min(minH, areaH), areaH);
        return new int[] {clamp(x, 0, areaW-w), clamp(y, 0, areaH-h), w, h};
    }
}
