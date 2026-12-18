"""Validate catalog copies and inspect actual EFI images without executing them."""
import argparse, hashlib, json, struct
from pathlib import Path
BASE=Path(__file__).resolve().parent
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def profiles():
    src=json.loads((BASE.parent/'gamexos-tablet-pc/runtime/profiles.json').read_text())
    rows={}
    for p in (BASE/'profiles').glob('*.json'):
        item=json.loads(p.read_text())
        a,w=item['android'],item['windows']
        if (a not in src['profiles'] or item['source']!=src['upstream'] or p.stem!=a['model']
            or w['model']!=a['model'] or w['arch']!='ARM64' or w['installation'] is not False
            or w['status']!=('Development' if p.stem in ('SM-X110','SM-X610') else 'Unsupported')
            or a['id'] in rows):raise ValueError('profile mismatch '+str(p))
        rows[a['id']]=item
    if len(rows)!=len(src['profiles']) or len(rows)!=16:raise ValueError('registry drift')
    return rows
def match(rows,model,device,chip):
    hits=[r for r in rows.values() if [r['android'][k] for k in ('model','codename','chip')]==[model,device,chip]]
    if len(hits)!=1:raise ValueError('unsupported board or variant')
    return hits[0]
def inspect_efi(path):
    if path.is_symlink() or not path.is_file():raise ValueError('regular EFI file required')
    with path.open('rb') as f:
        header=f.read(64)
        if len(header)<64 or header[:2]!=b'MZ':raise ValueError('DOS header')
        pos=struct.unpack_from('<I',header,60)[0]
        f.seek(pos);pe=f.read(94)
        if len(pe)!=94 or pe[:6]!=b'PE\0\0\x64\xaa' or pe[24:26]!=b'\x0b\x02' or pe[92:94]!=b'\x0a\x00':
            raise ValueError('ARM64 EFI application required')
    return digest(path)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--efi',type=Path)
    parser.add_argument('--board',nargs=3,metavar=('MODEL','DEVICE','CHIP'))
    args=parser.parse_args()
    rows=profiles()
    print(len(rows),'isolated profiles checked')
    if args.efi:print('ARM64 EFI header only, signature unverified:',inspect_efi(args.efi))
    if args.board:
        row=match(rows,*args.board)
        print(json.dumps(row['windows'],indent=2))
        raise SystemExit('BLOCKED: no approved Windows firmware or drivers')
