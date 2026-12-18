package com.gamexos.desktop;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Build;

/** Read-only installed-package inspection, plus a user-opted public HOME intent.
 * None of these observations are a certificate or proof of DeX capabilities. */
final class NativeDesktopBridge {
    private final PackageManager pm;
    NativeDesktopBridge(Context context) { pm = context.getPackageManager(); }

    boolean samsungEnvironment() { return NativeDesktopPolicy.samsungEnvironment(Build.MANUFACTURER); }
    private ApplicationInfo systemApp(String name) {
        try {
            ApplicationInfo app = pm.getApplicationInfo(name, 0);
            int system = ApplicationInfo.FLAG_SYSTEM | ApplicationInfo.FLAG_UPDATED_SYSTEM_APP;
            return (app.flags & system) != 0 ? app : null;
        } catch (PackageManager.NameNotFoundException | RuntimeException ex) { return null; }
    }
    boolean legacyDexHomeObserved() { return systemApp(NativeDesktopPolicy.LEGACY_DEX_HOME) != null; }
    boolean legacyDexUiObserved() { return systemApp(NativeDesktopPolicy.LEGACY_DEX_UI) != null; }
    boolean installedSystemHomeObserved() { return systemApp(NativeDesktopPolicy.ONE_UI_HOME) != null; }
    Intent homeIntent() {
        ApplicationInfo app = systemApp(NativeDesktopPolicy.ONE_UI_HOME);
        if (app == null) return null;
        Intent intent = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                .setPackage(NativeDesktopPolicy.ONE_UI_HOME);
        try {
            for (ResolveInfo result : pm.queryIntentActivities(intent, PackageManager.MATCH_DEFAULT_ONLY)) {
                if (result.activityInfo == null) continue;
                if (!NativeDesktopPolicy.ONE_UI_HOME.equals(result.activityInfo.packageName)) continue;
                if (NativeDesktopPolicy.canOpenHome(Build.MANUFACTURER, true, app.enabled,
                        result.activityInfo.enabled && result.activityInfo.exported)) {
                    return intent.setComponent(new ComponentName(result.activityInfo.packageName,
                            result.activityInfo.name)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                }
            }
        } catch (RuntimeException ignored) { /* unavailable, never guess a private component */ }
        return null;
    }
}
