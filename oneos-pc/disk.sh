#!/bin/bash
# Run only in the disposable CI build directory. Never accept a device path.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
disk="$work/lab.img"
esp="$work/esp.fat"
truncate -s 70M "$disk"
sgdisk -n 1:2048:+64M -t 1:ef00 -c 1:OneOS-LAB "$disk"
sgdisk -v "$disk" | tee "$work/check"
grep -q 'No problems found' "$work/check"
truncate -s 64M "$esp"
mkfs.fat -F 32 -h 2048 -n ONEOSLAB "$esp"
mmd -i "$esp" ::/EFI ::/EFI/BOOT
mcopy -i "$esp" out/OneOS-PC-Lab.efi ::/EFI/BOOT/BOOTAA64.EFI
printf 'QEMU ARM64 diagnostics only. No Windows or OneOS install. Never flash a tablet.\r\n' > "$work/README.TXT"
mcopy -i "$esp" "$work/README.TXT" ::/README.TXT
fsck.fat -n "$esp"
dd if="$esp" of="$disk" bs=1M seek=1 conv=notrunc status=none
gzip -n -c "$disk" > out/OneOS-PC-QEMU-Lab.img.gz
gzip -t out/OneOS-PC-QEMU-Lab.img.gz
gzip -dc out/OneOS-PC-QEMU-Lab.img.gz > boot.img
cmp "$disk" boot.img
mcopy -i boot.img@@1048576 ::/EFI/BOOT/BOOTAA64.EFI "$work/check.efi"
cmp out/OneOS-PC-Lab.efi "$work/check.efi"
