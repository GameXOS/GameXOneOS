"""Release evidence gate. The detached signature is checked in the workflow."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
tests=set('cold_boot windows_to_oneos oneos_to_windows restart shutdown sleep_wake touch keyboard mouse touchpad usb_flash usb_ssd hub dock monitor wifi bluetooth ethernet speaker microphone charging storage_rw windows_update oneos_update rollback recovery wrong_profile'.split())
def require(value,label):
    if not value:raise ValueError(label)
def sha(value):return isinstance(value,str) and re.fullmatch('[a-f0-9]{64}',value)
def validate(report):
    require(re.fullmatch(r'oneos-pc-v[0-9]+[.][0-9]+[.][0-9]+',report['tag']),'stable version required')
    require(report['windows_redistributed'] is False and report['compatibility_bypass'] is False,'distribution policy')
    require(report['portal_verified'] is True and sha(report['installer_sha256']),'release metadata')
    profiles=[json.loads(p.read_text()) for p in (root/'oneos-pc/profiles').glob('*.json')]
    names={p['android']['model'] for p in profiles}
    require(len(names)>=16 and len(names)==len(profiles) and names==set(report['devices']),'all models required')
    for p in profiles:
        a,w=p['android'],p['windows']
        d=report['devices'][a['model']]
        require(w['model']==a['model'] and w['status']=='Supported' and w['installation'] is True and w['arch']=='ARM64','unsupported board')
        require(d['profile']==a['id'] and d['physical'] is True and d['installer_sha256']==report['installer_sha256'],'physical test scope')
        require(all(sha(d[k]) for k in ['uefi_sha256','acpi_sha256','driver_bundle_sha256','boot_log_sha256']),'hardware evidence')
        require(all(d['tests'].get(k)=='pass' for k in tests),'incomplete test report')
    return report['tag']
if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text())
    tag=validate(data)
    if len(sys.argv)>2:
        rel=json.loads(Path(sys.argv[2]).read_text())
        require(rel['tag_name']==tag and rel['prerelease'] is False and rel['draft'] is False,'stable release required')
        with open(sys.argv[3],'rb') as f:
            require(hashlib.file_digest(f,'sha256').hexdigest()==data['installer_sha256'],'asset digest')
        portal=json.loads(Path(sys.argv[4]).read_text())
        require(portal['tag']==tag and portal['installer_sha256']==data['installer_sha256'],'public portal mismatch')
    print(tag)
