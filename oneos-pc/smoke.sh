#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 test.py
mkdir -p out esp/EFI/BOOT
clang --target=aarch64-windows-msvc -ffreestanding -fshort-wchar -fno-stack-protector -Wall -Werror -c menu.c -o menu.obj
lld-link /machine:arm64 /subsystem:efi_application /entry:efi_main /nodefaultlib /out:out/OneOS-PC-Lab.efi menu.obj
python3 check.py --efi out/OneOS-PC-Lab.efi
cp out/OneOS-PC-Lab.efi esp/EFI/BOOT/BOOTAA64.EFI
qemu-system-aarch64 -machine virt -cpu cortex-a57 -m 1024 -nographic -net none -monitor none -bios /usr/share/qemu-efi-aarch64/QEMU_EFI.fd -drive if=virtio,format=raw,file=fat:rw:esp >out/serial.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in {1..90}; do
  if grep -Fq 'RECOVERY REPORT: missing board UEFI' out/serial.log; then
    grep -Fq 'OneOS PC ARM64' out/serial.log
    kill "$pid"
    wait "$pid"
    trap - EXIT
    cd out; sha256sum OneOS-PC-Lab.efi serial.log > SHA256SUMS; sha256sum -c SHA256SUMS
    exit 0
  fi
  sleep 1
done
cat out/serial.log
exit 1
