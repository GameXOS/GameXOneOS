#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 test.py
# This is a protocol-core test, not a physical device or Windows driver test.
input_tmp="$(mktemp -d)"
cc -std=c11 -Wall -Wextra -Werror -pedantic -fsanitize=undefined \
  porting/input/x610_hid.c porting/input/x610_mt.c porting/input/test_input.c -o "$input_tmp/input-test"
"$input_tmp/input-test"
for core in x610_hid x610_mt; do
  clang --target=aarch64-windows-msvc -ffreestanding -fno-stack-protector \
    -Wall -Wextra -Werror -O2 -c "porting/input/$core.c" -o "$input_tmp/$core.obj"
  # COFF machine 0xAA64 (ARM64); an object file is not a Windows .sys.
  test "$(od -An -tx1 -N2 "$input_tmp/$core.obj" | tr -d ' \n')" = 64aa
done
rm -rf "$input_tmp"
cc -std=c11 -Wall -Wextra -Werror menu_test.c -o /tmp/oneos-menu-test
/tmp/oneos-menu-test
python3 test_resources.py
python3 test_x610_share.py
python3 test_x610_audit.py
python3 test_preflight.py
python3 test_boot_lab.py
python3 test_x610_backup.py
python3 x610_audit.py >/dev/null
python3 test_qemu_acpi.py
cc -std=c11 -Wall -Wextra -Werror acpi_test.c -o /tmp/oneos-acpi-test
/tmp/oneos-acpi-test
cc -std=c11 -Wall -Wextra -Werror media_test.c -o /tmp/oneos-media-test
/tmp/oneos-media-test
mkdir -p out
clang --target=aarch64-windows-msvc -ffreestanding -fshort-wchar -fno-stack-protector -Wall -Werror -O2 -DQEMU_LAB -c recovery.c -o recovery.obj
lld-link /machine:arm64 /subsystem:efi_application /entry:efi_main /nodefaultlib /out:out/Recovery.efi recovery.obj
python3 check.py --efi out/Recovery.efi
python3 - <<'PY'
from x610_audit import pe_info
with open("out/Recovery.efi", "rb") as f:
    info = pe_info(f)
if info["machine"] != "ARM64" or info["arm64_native_header"]:
    raise SystemExit("EFI application confused with kernel driver")
PY
python3 - <<'PYGEN'
from pathlib import Path
data=Path("out/Recovery.efi").read_bytes()
Path("child.inc").write_text("static unsigned char recovery[]={"+",".join(map(str,data))+"};")
PYGEN
cc -std=c11 -fshort-wchar -Wall -Wextra -Werror menu_loop_test.c -o /tmp/oneos-menu-loop-test
/tmp/oneos-menu-loop-test
clang --target=aarch64-windows-msvc -ffreestanding -fshort-wchar -fno-stack-protector -Wall -Werror -c menu.c -o menu.obj
lld-link /machine:arm64 /subsystem:efi_application /entry:efi_main /nodefaultlib /out:out/OneOS-PC-Lab.efi menu.obj
python3 check.py --efi out/OneOS-PC-Lab.efi
bash disk.sh
python3 verify_lab_gpt.py boot.img
sha256sum boot.img > lab-before.sha256
qemu-system-aarch64 -machine virt -cpu cortex-a57 -m 1024 -nographic -net none -monitor none -qmp unix:lab.qmp,server=on,wait=off -bios /usr/share/qemu-efi-aarch64/QEMU_EFI.fd -drive if=virtio,format=raw,file=boot.img,snapshot=on >out/serial.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in {1..90}; do
  if grep -Fq 'Recovery returned to parent EFI. No OS launched.' out/serial.log; then
    grep -Fq 'OneOS PC ARM64' out/serial.log
    grep -Fq 'Timeout: opening Recovery report only.' out/serial.log
    grep -Fq 'Recovery EFI started' out/serial.log
    grep -Fq 'ACPI 2.0 RSDP checksum valid' out/serial.log
    grep -Fq 'XSDT FADT DSDT MADT GTDT checks passed' out/serial.log || { cat out/serial.log; exit 1; }
    grep -Fq 'SM-X610 / gts9fepwifi / s5e8835' out/serial.log
    grep -Eq "UEFI whole media=[1-9][0-9]* partitions=[1-9][0-9]* largest MiB=70" out/serial.log || { cat out/serial.log; exit 1; }
    python3 qemu_acpi.py
    kill "$pid"
    wait "$pid"
    trap - EXIT
    sha256sum -c lab-before.sha256
    cd out; sha256sum Recovery.efi OneOS-PC-Lab.efi OneOS-PC-QEMU-Lab.img.gz serial.log QEMU-only-ACPI/*.dat > SHA256SUMS; sha256sum -c SHA256SUMS
    exit 0
  fi
  sleep 1
done
cat out/serial.log
exit 1
