/* Strict local package verifier: no trusted output solely from the renderer. */
import fs from 'node:fs';
import { inflateSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { crc32 } from './format.mjs';
import { WIDTH, HEIGHT, FPS, INTRO, LOOP } from './render.mjs';
const must=(v,m)=>{if(!v)throw Error(m)};
const nameFor=(part,i)=>`part${part}/${String(i).padStart(4,'0')}.png`;
function readPng(data,name){
  must(data.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])),`PNG signature: ${name}`);
  const chunks=[];let off=8,seen=false,end=false;
  while(off<data.length){
    must(off+12<=data.length,`PNG chunk header: ${name}`);const length=data.readUInt32BE(off),type=data.subarray(off+4,off+8).toString('ascii');
    must(length+off+12<=data.length,`PNG chunk range: ${name}`);
    const payload=data.subarray(off+8,off+8+length);
    must(crc32(data.subarray(off+4,off+8+length))===data.readUInt32BE(off+8+length),`PNG CRC: ${name}`);
    if(type==='IHDR'){
      must(!seen&&off===8&&length===13,`IHDR order: ${name}`);
      must(payload.readUInt32BE(0)===WIDTH&&payload.readUInt32BE(4)===HEIGHT&&payload[8]===8&&payload[9]===2&&payload[10]===0&&payload[11]===0&&payload[12]===0,`PNG RGB dimensions: ${name}`);seen=true;
    }else if(type==='IDAT'){must(seen&&!end,`IDAT order: ${name}`);chunks.push(payload)}
    else if(type==='IEND'){must(length===0&&seen&&!end,`IEND order: ${name}`);end=true}
    else throw Error(`Unexpected PNG chunk ${type}: ${name}`);
    off+=length+12;
  }
  must(seen&&end&&chunks.length,`PNG incomplete: ${name}`);
  const stride=WIDTH*3+1, raw=inflateSync(Buffer.concat(chunks),{maxOutputLength:HEIGHT*stride});
  must(raw.length===HEIGHT*stride,`PNG decoded length: ${name}`);
  for(let y=0;y<HEIGHT;y++)must(raw[y*stride]===1,`PNG row filter: ${name}`);
}
export function verifyZip(bytes){
  const end=bytes.length-22;
  must(end>=0&&bytes.readUInt32LE(end)===0x06054b50,'ZIP EOCD');
  must(bytes.readUInt16LE(end+4)===0&&bytes.readUInt16LE(end+6)===0&&bytes.readUInt16LE(end+20)===0,'ZIP disks/comments');
  const count=bytes.readUInt16LE(end+10), dirLen=bytes.readUInt32LE(end+12), dirStart=bytes.readUInt32LE(end+16);
  must(count===1+INTRO+LOOP&&count===bytes.readUInt16LE(end+8)&&dirStart+dirLen===end,'ZIP entry count and size');
  const names=['desc.txt', ...Array.from({length:INTRO},(_,i)=>nameFor(0,i)),...Array.from({length:LOOP},(_,i)=>nameFor(1,i))];
  let c=dirStart,expectedOffset=0;const frames=new Map();
  for(const expected of names){
    must(c+46<=end&&bytes.readUInt32LE(c)===0x02014b50,'ZIP central directory entry');
    must(bytes.readUInt16LE(c+8)===0&&bytes.readUInt16LE(c+10)===0,'ZIP must use STORE, no flags');
    const crc=bytes.readUInt32LE(c+16),packed=bytes.readUInt32LE(c+20),unpacked=bytes.readUInt32LE(c+24),nl=bytes.readUInt16LE(c+28),el=bytes.readUInt16LE(c+30),cl=bytes.readUInt16LE(c+32),off=bytes.readUInt32LE(c+42);
    must(c+46+nl+el+cl<=end&&packed===unpacked&&el===0&&cl===0&&off===expectedOffset,'ZIP stored size, contiguous local data');
    const name=bytes.subarray(c+46,c+46+nl).toString('ascii');
    must(name===expected,`ZIP entry mismatch: ${name} ≠ ${expected}`);
    must(off+30<=dirStart&&bytes.readUInt32LE(off)===0x04034b50,'ZIP local header');
    must(bytes.readUInt16LE(off+6)===0&&bytes.readUInt16LE(off+8)===0&&bytes.readUInt32LE(off+14)===crc&&bytes.readUInt32LE(off+18)===packed&&bytes.readUInt32LE(off+22)===unpacked&&bytes.readUInt16LE(off+26)===nl&&bytes.readUInt16LE(off+28)===0,'ZIP local fields');
    must(bytes.subarray(off+30,off+30+nl).toString('ascii')===expected,'ZIP local name');
    const start=off+30+nl,finish=start+packed;
    must(finish<=dirStart,'ZIP local payload range');
    const data=bytes.subarray(start,finish);
    must(crc32(data)===crc,`ZIP CRC: ${name}`);
    if(name==='desc.txt')must(data.toString('ascii')===`${WIDTH} ${HEIGHT} ${FPS}\np 1 0 part0\np 0 0 part1\n`,'Invalid desc.txt');
    else{readPng(data,name);frames.set(name,createHash('sha256').update(data).digest('hex'));}
    c+=46+nl;expectedOffset=finish;
  }
  must(c===end&&expectedOffset===dirStart,'Unaccounted bytes in ZIP');
  must(frames.get(nameFor(0,INTRO-1))===frames.get(nameFor(1,0)),'Intro-to-loop continuity');
  must(new Set(frames.values()).size>Math.floor((INTRO+LOOP)*.55),'Frames must contain real animation');
  return {width:WIDTH,height:HEIGHT,fps:FPS,intro:INTRO,loop:LOOP,entries:count,sha256:createHash('sha256').update(bytes).digest('hex')};
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try{
    if(process.argv.length!==3)throw Error('Usage: node verify.mjs FILE.zip');
    const out=verifyZip(fs.readFileSync(process.argv[2]));
    console.log('PASS: valid STORE bootanimation ZIP, manifest, all PNGs, CRCs, animation continuity and integrity.');
    console.log(JSON.stringify(out));
  }catch(e){console.error(e.message);process.exitCode=1}
}
