#!/bin/sh
set -eu
# Read-only diagnostics; never changes device settings or partitions.
case "${1:-device}" in
device)
 adb wait-for-device
 adb shell getprop ro.product.model
 adb shell getprop ro.build.display.id
 adb shell getprop sys.boot_completed
 adb shell getprop ro.board.platform
 ;;
engine)
 adb shell cat /proc/meminfo
 adb shell dumpsys battery
 adb shell dumpsys cpuinfo
 adb shell dumpsys thermalservice
 ;;
boot)
 adb shell getprop sys.boot_completed
 adb logcat -d -b crash -t 100
 ;;
*) echo "Usage: sh device-lab.sh device|engine|boot" >&2; exit 2;;
esac
