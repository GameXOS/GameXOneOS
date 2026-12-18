/* Generate a new, original optional asset, then verify before atomic output. */
import fs from 'node:fs';
import { resolve, join } from 'node:path';
import { frame, WIDTH, HEIGHT, FPS, INTRO, LOOP } from './render.mjs';
import { zipStore } from './format.mjs';
import { verifyZip } from './verify.mjs';
const out=resolve(process.argv[2]||'out/gamexos-pc-bootanimation');
const filename='GameXOS-PC-bootanimation.zip';
const desc=`${WIDTH} ${HEIGHT} ${FPS}\np 1 0 part0\np 0 0 part1\n`;
try{
  const entries=[['desc.txt',Buffer.from(desc)]];
  for(const [p,n] of [INTRO,LOOP].entries()){
    for(let i=0;i<n;i++){
      entries.push([`part${p}/${String(i).padStart(4,'0')}.png`,frame(p,i)]);
    }
  }
  const zip=zipStore(entries),verified=verifyZip(zip);
  fs.mkdirSync(out,{recursive:true});
  const tmp=join(out,`.${filename}.${process.pid}.tmp`),sumtmp=join(out,`.${filename}.sha256.${process.pid}.tmp`);
  try{
    fs.writeFileSync(tmp,zip);fs.writeFileSync(sumtmp,`${verified.sha256}  ${filename}\n`);
    fs.renameSync(tmp,join(out,filename));fs.renameSync(sumtmp,join(out,filename+'.sha256'));
  }finally{for(const f of [tmp,sumtmp]){try{fs.unlinkSync(f)}catch(err){if(err.code!=='ENOENT')throw err}}}
  console.log(`Verified ${verified.entries} stored entries, ${WIDTH}×${HEIGHT} at ${FPS} fps (intro ${INTRO}, idle ${LOOP}); SHA-256 ${verified.sha256}`);
  console.log(join(out,filename));
}catch(e){console.error(e.stack);process.exitCode=1}
