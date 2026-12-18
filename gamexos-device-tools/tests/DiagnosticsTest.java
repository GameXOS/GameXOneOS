package com.gamexos.devicetools;

public class DiagnosticsTest {
    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    public static void main(String[] args) {
        check(Diagnostics.profileFor("SM-A376B/DS").startsWith("Galaxy A37"), "A37 profile");
        check(Diagnostics.profileFor("SM-X110").startsWith("Galaxy Tab A9"), "Tab A9 profile");
        check(Diagnostics.profileFor("SM-A376B-MODIFIED").startsWith("Unlisted"), "reject ambiguous model");
        check(Diagnostics.profileFor("SM-X610").contains("Pad 4 candidate"), "exact tablet profile");
        check(Diagnostics.profileFor("SM-X115").contains("cellular"), "cellular profile");
        check(Diagnostics.profileFor("SM-X710/DS").startsWith("Unlisted"), "no variant inference");
        check(Diagnostics.profileFor(null).startsWith("Unlisted"), "unknown model");
        check(Diagnostics.memoryUsedPercent(2, 8) == 75, "memory math");
        check(Diagnostics.memoryUsedPercent(9, 8) == -1, "invalid memory");
        check(Diagnostics.memoryUsedPercent(0, 0) == -1, "unknown total");
        check(Diagnostics.batteryTemperatureC(372) == 37.2, "deci-C formatting");
        check(Diagnostics.batteryTemperatureC(Integer.MIN_VALUE) == null, "missing temperature");
        check(Diagnostics.batteryTemperatureC(1001) == null, "implausible temperature");
        check(Diagnostics.bytesLabel(-1).equals("Unavailable"), "missing RAM value");
        Diagnostics.FrameBucket b = new Diagnostics.FrameBucket();
        b.add(1_000_000_000L, 4_000_000L, 0);
        b.add(1_016_666_667L, 8_000_000L, 0);
        b.add(1_033_333_334L, 6_000_000L, 0);
        b.add(1_033_333_334L, 6_000_000L, 0); // duplicate ignored
        Diagnostics.FrameSummary s = b.drain();
        check(s.count == 3 && Math.abs(s.meanMs - 6) < 0.001, "render frame measurement");
        check(Math.abs(s.framesPerSecond - 60) < 0.01, "frame rate from observed timestamps");
        check(Double.isNaN(b.drain().framesPerSecond), "empty frame window");
        b.add(2_000_000_000L, 1_000_000L, 0);
        b.add(2_010_000_000L, 2_000_000L, 1);
        s = b.drain();
        check(s.missedCallbacks == 1 && Double.isNaN(s.framesPerSecond), "lost sample must suppress rate");
        System.out.println("PASS: Device Lab profile and diagnostic calculations; Engine timing and lost-sample handling.");
    }
}
