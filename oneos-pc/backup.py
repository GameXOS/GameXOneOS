"""Audit the integrity of an existing backup against an independently retained manifest hash."""
from check import digest,profiles
from pathlib import Path
import argparse,json,re

def audit(folder,board,pin):
    if board not in profiles():raise ValueError('unknown profile')
    manifest=folder/'manifest.json'
    if manifest.is_symlink() or not manifest.is_file() or digest(manifest)!=pin:raise ValueError('manifest hash')
    data=json.loads(manifest.read_text())
    if data['profile']!=board or data['slots'] not in [[''],['_a','_b']]:raise ValueError('profile or slot mismatch')
    required={'gpt-primary.bin','gpt-backup.bin'}|{name+slot+'.img' for slot in data['slots'] for name in ('boot','vbmeta')}
    if data.get('recovery')=='dedicated': required.add('recovery.img')
    elif data.get('recovery')!='in-boot':raise ValueError('unsupported recovery layout')
    if set(data['hashes'])!=required:raise ValueError('backup file set')
    for name,pin in data['hashes'].items():
        p=folder/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size==0 or not re.fullmatch('[0-9a-f]{64}',pin) or digest(p)!=pin:
            raise ValueError('damaged backup: '+name)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('profile')
    parser.add_argument('manifest_sha256')
    args=parser.parse_args()
    audit(args.folder,args.profile,args.manifest_sha256)
    print('File hashes match. Restore eligibility and device identity unverified. No disk writes.')
