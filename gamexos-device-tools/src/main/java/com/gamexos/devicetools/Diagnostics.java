package com.gamexos.devicetools;

import java.util.Locale;

/** Read-only, deterministic formatting and local measurements. No Android dependency. */
public final class Diagnostics {
    private Diagnostics() {}

    public static String profileFor(String model) {
        String m = model == null ? "" : model.trim().toUpperCase(Locale.ROOT);
        if (m.equals("SM-A376B") || m.equals("SM-A376B/DS")) return "Galaxy A37 5G — experimental profile";
        if (m.equals("SM-X110")) return "Galaxy Tab A9 Wi-Fi — experimental profile";
        if (m.equals("SM-X115")) return "Galaxy Tab A9 cellular — experimental profile";
        switch (m) {
            case "SM-X710": case "SM-X526": case "SM-X520": case "SM-X620":
            case "SM-X940": case "SM-X610": case "SM-X510": case "SM-X516":
            case "SM-X910": case "SM-X730": case "SM-X930": case "SM-X936":
            case "SM-X400": case "SM-X406":
                return "Galaxy Tab " + m + " — upstream Pad 4 candidate; not boot-tested";
            default: break;
        }
        return "Unlisted profile — compatibility not established";
    }

    public static int memoryUsedPercent(long available, long total) {
        if (available < 0 || total <= 0 || available > total) return -1;
        return (int) Math.round(100.0 * (total - available) / total);
    }

    public static Double batteryTemperatureC(int deciCelsius) {
        // The battery broadcast is optional. Do not turn absent/implausible values into 0 C.
        if (deciCelsius < -500 || deciCelsius > 1000) return null;
        return deciCelsius / 10.0;
    }

    public static String bytesLabel(long bytes) {
        if (bytes < 0) return "Unavailable";
        double value = bytes / (1024.0 * 1024.0);
        if (value < 1024) return String.format(Locale.US, "%.0f MiB", value);
        return String.format(Locale.US, "%.2f GiB", value / 1024.0);
    }

    /** Window render-frame samples, not game's or display/compositor FPS. */
    public static final class FrameBucket {
        private long firstVsync, lastVsync, totalDuration, count;
        private int missed;

        public synchronized void add(long vsyncNanos, long durationNanos, int droppedCallbacks) {
            if (droppedCallbacks > 0) missed += droppedCallbacks;
            if (vsyncNanos <= 0 || durationNanos <= 0 || durationNanos > 5_000_000_000L) return;
            if (count > 0 && vsyncNanos <= lastVsync) return;
            if (count == 0) firstVsync = vsyncNanos;
            lastVsync = vsyncNanos;
            totalDuration += durationNanos;
            count++;
        }

        public synchronized FrameSummary drain() {
            double mean = count == 0 ? Double.NaN : totalDuration / (1_000_000.0 * count);
            double rate = count >= 2 && lastVsync > firstVsync && missed == 0
                    ? (count - 1) * 1_000_000_000.0 / (lastVsync - firstVsync) : Double.NaN;
            FrameSummary summary = new FrameSummary(count, mean, rate, missed);
            firstVsync = lastVsync = totalDuration = count = 0;
            missed = 0;
            return summary;
        }
    }

    public static final class FrameSummary {
        public final long count;
        public final double meanMs, framesPerSecond;
        public final int missedCallbacks;
        FrameSummary(long count, double meanMs, double framesPerSecond, int missedCallbacks) {
            this.count = count;
            this.meanMs = meanMs;
            this.framesPerSecond = framesPerSecond;
            this.missedCallbacks = missedCallbacks;
        }
    }
}
