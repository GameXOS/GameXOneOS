package com.gamexos.desktop;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class DesktopPolicyTest {
    private static void check(boolean good, String label) {
        if (!good) throw new AssertionError(label);
    }
    public static void main(String[] args) {
        check(DesktopPolicy.columns(300) == 2, "compact layout");
        check(DesktopPolicy.columns(480) == 3, "small tablet layout");
        check(DesktopPolicy.columns(720) == 4, "tablet layout");
        check(DesktopPolicy.columns(900) == 5, "wide layout");
        check(DesktopPolicy.columns(1200) == 6, "large display layout");
        check(DesktopPolicy.windowHint(300, 1080) == null, "no tiny window bounds");
        check(Arrays.equals(DesktopPolicy.windowHint(2400, 1600), new int[] {240,160,2160,1440}), "proportional freeform hint");
        check(DesktopPolicy.matches("Camera", "a.b", "CAM"), "case-insensitive search");
        check(DesktopPolicy.matches("Camera", "a.b", " a.b "), "component package search");
        check(!DesktopPolicy.matches("Camera", "a.b", "store"), "nonmatching label");
        List<String> pins = DesktopPolicy.sanitizePins(Arrays.asList("a","a","b","x","c","d","e","f","g"),
                Arrays.asList("a","b","c","d","e","f","g"));
        check(pins.equals(Arrays.asList("a","b","c","d","e","f")), "dedupe, filter, cap pinned apps");
        check(DesktopPolicy.togglePin(pins, "g").size() == 6, "full taskbar unchanged");
        check(!DesktopPolicy.togglePin(pins, "a").contains("a"), "unpin");
        check(DesktopPolicy.togglePin(new ArrayList<>(), "g").equals(Arrays.asList("g")), "pin");
        check(DesktopPolicy.LAB.endsWith("#device-lab") && DesktopPolicy.ENGINE.endsWith("#engine")
                && DesktopPolicy.STORE.endsWith("#store") && DesktopPolicy.CLOUD.endsWith("#cloud")
                && DesktopPolicy.STATUS.endsWith("#status"), "ecosystem navigation");
        check(NativeDesktopPolicy.canOpenHome("samsung", true, true, true), "existing Samsung home");
        check(!NativeDesktopPolicy.canOpenHome("OPPO", true, true, true), "ColorOS no forced Home");
        check(!NativeDesktopPolicy.canOpenHome("samsung", false, true, true), "non-system package rejected");
        check(!NativeDesktopPolicy.canOpenHome("samsung", true, false, true), "disabled Home rejected");
        check(!NativeDesktopPolicy.canOpenHome("samsung", true, true, false), "nonexported Home rejected");
        check(Arrays.equals(NativeDesktopPolicy.fitWindow(900,-9,600,500,1000,700,240,220),
                new int[]{400,0,600,500}), "window stays visible");
        check(Arrays.equals(NativeDesktopPolicy.fitWindow(10,10,600,500,200,180,240,220),
                new int[]{0,0,200,180}), "compact workspace window fit");
        check(Arrays.equals(NativeDesktopPolicy.fitWindow(0,0,100,100,0,180,240,220),
                new int[]{0,0,0,0}), "zero workspace");
        check(InputPolicy.flags(true,true,false,true)==11,"touch and keyboard/touchpad");
        check(InputPolicy.label(15).equals("Touch · Keyboard · Mouse · Touchpad"),"peripheral labels");
        check(InputPolicy.label(0).equals("No input devices reported"),"no fake detection");
        check(InputPolicy.dockIconDp(400)<InputPolicy.dockIconDp(900),"compact adaptive dock");
        System.out.println("PASS: 26 desktop policy checks (native Home, window geometry, input and dock).");
    }
}
