"""Read one explicitly selected Android device via adb without root or partition reads."""
import argparse, json, re, subprocess
from check import profiles,match
from pathlib import Path

def collect(read):
    def prop(key):return read('getprop '+key)
    model,device,chip=map(prop,('ro.product.model','ro.product.device','ro.soc.model'))
    row=match(profiles(),model,device,chip)
    slot=prop('ro.boot.slot_suffix')
    usb=read('for d in /sys/bus/usb/devices/*; do if [ -r "$d/idVendor" ] && [ -r "$d/idProduct" ]; then echo "$(cat "$d/idVendor"):$(cat "$d/idProduct")"; fi; done')
    return dict(board=row['android']['id'],model=model,device=device,chip=chip,
                kernel=read('uname -r'),machine=read('uname -m'),android_build=prop('ro.build.id'),
                verified_boot=prop('ro.boot.verifiedbootstate') or None,
                slot=slot if slot in ('_a','_b') else None,
                efi_visible=read('if [ -d /sys/firmware/efi ]; then echo visible; fi') or None,
                acpi_visible=read('if [ -d /sys/firmware/acpi/tables ]; then echo visible; fi') or None,
                usb_vid_pid=[x for x in usb.splitlines() if re.fullmatch('[0-9a-fA-F]{4}:[0-9a-fA-F]{4}',x)],
                windows_installation=False)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--serial',required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    def read(cmd):
        return subprocess.run(['adb','-s',args.serial,'shell',cmd],timeout=12,check=True,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout.strip()
    try: report=collect(read)
    except subprocess.SubprocessError:raise SystemExit('ADB read failed, no report created') from None
    with args.out.open('x') as f:json.dump(report,f,indent=2)
