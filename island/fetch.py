import hashlib,subprocess,json,pathlib
def get(n,u,h):
 f=pathlib.Path(n)
 if not f.exists():subprocess.run(['curl','-fLsS','--retry','3','--proto','=https',u,'-o',n],check=True)
 if hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise SystemExit('hash mismatch '+n)
for n,(u,h) in json.load(open('sources.json')).items():
 get('payload/'+n+'.apk',u,h)
 subprocess.run(['apksigner','verify','payload/'+n+'.apk'],check=True)
