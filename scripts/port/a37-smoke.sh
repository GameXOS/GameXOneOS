#!/usr/bin/env bash
set -euo pipefail
adb root
adb wait-for-device
test "$(adb shell id -u | tr -d '\r')" = 0
apk=$(find out/apk -name '*.apk' -print -quit)
test -s "$apk"
pkg=$("$ANDROID_HOME/build-tools/37.0.0/aapt2" dump badging "$apk" | sed -n "s/^package: name='\([^']*\)'.*/\1/p")
test -n "$pkg"
adb install -t "$apk"
activity=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER "$pkg" | tr -d '\r' | tail -1)
[[ "$activity" == "$pkg/"* ]]
adb logcat -c
adb shell am start -W -S -n "$activity" | tee start.txt
grep -q 'Status: ok' start.txt
sleep 15
adb shell pidof "$pkg"
adb shell dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity|ResumedActivity' | grep -F "$pkg/"
adb logcat -b crash -d > crash.txt
if grep -F "$pkg" crash.txt; then exit 1; fi
adb exec-out screencap -p > launch.png
test -s launch.png
