package com.gamexos.desktop;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;

/** Non-Android policy helpers, testable on a regular JDK. */
final class DesktopPolicy {
    static final int MAX_PINNED = 6;
    static final String PORTAL = "https://gamexos.github.io/OneiOS/";
    static final String STORE = PORTAL + "#store";
    static final String CLOUD = PORTAL + "#cloud";
    static final String STATUS = PORTAL + "#status";
    static final String LAB = PORTAL + "#device-lab";
    static final String ENGINE = PORTAL + "#engine";

    private DesktopPolicy() {}

    static int columns(int widthDp) {
        if (widthDp >= 1100) return 6;
        if (widthDp >= 900) return 5;
        if (widthDp >= 720) return 4;
        if (widthDp >= 480) return 3;
        return 2;
    }

    /**
     * Rect proportional to a display; leaves safe margins and avoids creating
     * tiny windows. Android may decline this optional freeform hint.
     */
    static int[] windowHint(int widthPx, int heightPx) {
        if (widthPx < 400 || heightPx < 400) return null;
        final int left = Math.max(20, widthPx / 10);
        final int top = Math.max(20, heightPx / 10);
        return new int[] {left, top, widthPx - left, heightPx - top};
    }

    static boolean matches(String label, String pkg, String query) {
        String q = query == null ? "" : query.trim().toLowerCase(Locale.ROOT);
        return label.toLowerCase(Locale.ROOT).contains(q)
                || pkg.toLowerCase(Locale.ROOT).contains(q);
    }

    static List<String> sanitizePins(Iterable<String> saved, Iterable<String> available) {
        LinkedHashSet<String> allowed = new LinkedHashSet<>();
        for (String key : available) allowed.add(key);
        LinkedHashSet<String> result = new LinkedHashSet<>();
        for (String key : saved) {
            if (allowed.contains(key)) result.add(key);
            if (result.size() >= MAX_PINNED) break;
        }
        return new ArrayList<>(result);
    }

    static List<String> togglePin(List<String> pins, String key) {
        List<String> next = new ArrayList<>(pins);
        if (next.contains(key)) next.remove(key);
        else if (next.size() < MAX_PINNED) next.add(key);
        return next;
    }
}
