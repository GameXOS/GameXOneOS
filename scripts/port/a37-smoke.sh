#!/usr/bin/env bash
set -euo pipefail
# Evidence is collected on success and on failure. This is an Android AVD, not an Exynos board.
collect() {
  status=$?
  trap - EXIT
  adb shell getprop ro.product.model > emulator-model.txt 2>&1 || true
  adb shell getprop ro.product.cpu.abi > emulator-abi.txt 2>&1 || true
  adb shell getprop ro.build.version.sdk > emulator-api.txt 2>&1 || true
  adb shell id > emulator-root.txt 2>&1 || true
  adb logcat -b crash -d > crash.txt 2>&1 || true
  adb logcat -d -t 1500 > emulator-logcat.txt 2>&1 || true
  adb exec-out screencap -p > launch.png 2>/dev/null || true
  exit "$status"
}
trap collect EXIT
# adb root may briefly close the transport while adbd restarts.
# Only perform this test on the isolated Android virtual device.
timeout 30 adb wait-for-device
test "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" = 1
root_ok=0
for attempt in 1 2 3 4 5; do
  if timeout 20 adb wait-for-device && uid=$(timeout 10 adb shell id -u | tr -d '\r') && [[ "$uid" == 0 ]]; then
    root_ok=1
    break
  fi
  echo "Emulator root transport attempt $attempt"
  timeout 15 adb root || true
  sleep 3
done
if [[ "$root_ok" != 1 ]]; then
  timeout 20 adb wait-for-device
  test "$(timeout 10 adb shell id -u | tr -d '\r')" = 0
fi
test "$(adb shell getprop ro.product.cpu.abi | tr -d '\r')" = x86_64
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
# Exercise normal app restart without claiming a guest boot or using a physical device.
adb shell am force-stop "$pkg"
adb shell am start -W -n "$activity" | tee restart.txt
grep -q 'Status: ok' restart.txt
sleep 5
adb shell pidof "$pkg"
adb logcat -b crash -d > crash.txt
if grep -F "$pkg" crash.txt; then exit 1; fi
