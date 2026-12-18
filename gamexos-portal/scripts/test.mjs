#!/usr/bin/env node
// Deterministic portal output checks. No device boots or network calls.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFile, readdir, lstat } from 'node:fs/promises';
import { dirname, extname, join, relative, resolve } from 'node:path';
import { validateStatus, emptyStatus, normalizeRuns, WORKFLOWS, BRANCH } from '../site/ecosystem/status-model.mjs';
import { releaseAsset } from '../site/ecosystem/suite.mjs';
import { assetUrl, parseChecksum, PORTAL, REPO, selectLatest, validateReport, validateUpdates } from './build.mjs';

const dist = join(PORTAL,'dist');
const readJson = async name => JSON.parse(await readFile(join(dist,'data',name),'utf8'));
const nonempty = value => typeof value === 'string' && value.trim().length > 0;
const sourceLink = value => typeof value === 'string' &&
  /^https:\/\/github\.com\/GameXOS\/OneiOS\/(?:releases\/tag\/[A-Za-z0-9._-]+|commit\/[a-f0-9]{7,40}|pull\/\d+|blob\/[^?#]+)$/.test(value);

async function walk(dir) {
  const result = [];
  for (const entry of await readdir(dir,{withFileTypes:true})) {
    const path = join(dir,entry.name);
    assert(!entry.isSymbolicLink(),`Static site must not contain symlinks: ${path}`);
    if (entry.isDirectory()) result.push(...await walk(path));
    else if (entry.isFile()) result.push(path);
    else assert.fail(`Unsupported file type: ${path}`);
  }
  return result;
}

function testChecksumParsing() {
  const value = 'a'.repeat(64);
  assert.equal(parseChecksum(value+'  app.apk\n','app.apk'),value);
  assert.equal(parseChecksum(value+' *app.apk\r\n','app.apk'),value);
  assert.equal(parseChecksum(value+'  ./app.apk\n','app.apk'),value);
  assert.equal(parseChecksum(value+'\n','app.apk',true),value);
  assert.throws(()=>parseChecksum(value+'\n','app.apk'),/exactly one/);
  assert.throws(()=>parseChecksum(value+'  wrong.apk','app.apk'),/exactly one/);
  assert.throws(()=>parseChecksum(value+'  ../app.apk','app.apk'),/exactly one/);
  assert.throws(()=>parseChecksum(value+'  app.apk\n'+value+'  app.apk','app.apk'),/exactly one/);
  assert.throws(()=>assetUrl('gamexos-test','../private'),/Invalid release asset name/);
  assert.throws(()=>assetUrl('../not-release','test.apk'),/Invalid GameXOS release tag/);
}

async function testData() {
  const updates = validateUpdates(await readJson('updates.json'));
  assert.equal(updates.repository, REPO);
  const latest = selectLatest(updates.releases);
  assert(latest.assets.some(a=>a.name===latest.managerAsset.name));
  assert(latest.assets.some(a=>a.name===latest.checksumAsset.name));
  // A newer image-only release must not displace the manager download.
  const newestImage = {
    ...updates.latest,tag:'gamexos-test-system-image', publishedAt:'2999-01-01T00:00:00Z',
    assets:[{name:'guest.img.gz',url:assetUrl('gamexos-test-system-image','guest.img.gz'),size:1024}]
  };
  assert.equal(selectLatest([newestImage,...updates.releases]).tag, latest.tag);
  assert.throws(()=>validateUpdates({...updates,latest:newestImage}),/Latest must/);
  assert.throws(()=>selectLatest([{...latest,assets:[latest.managerAsset]}]),/checksum asset/);

  const report = validateReport(await readJson('test-report.json'));
  assert.equal(report.hardware,'not-tested');
  assert.throws(()=>validateReport({...report,hardware:'pass'}),/cannot assert hardware/);
  const spoofed = structuredClone(report);
  spoofed.checkedAt=null;
  spoofed.sourceRun=null;
  spoofed.checks[0].status='pass';
  assert.throws(()=>validateReport(spoofed),/Offline report/);
  if (report.checkedAt) {
    assert(report.checks.some(check=>check.name==='SHA-256 checksum' && check.status==='pass' && /[a-f0-9]{64}/.test(check.detail)));
  }

  const catalog = await readJson('catalog.json');
  assert(Array.isArray(catalog.cards));
  assert.deepEqual(catalog.cards.map(x=>x.name),['Classic','Next','Pure','Ultra','Vision','Future','Galaxy']);
  for (const card of catalog.cards) {
    assert(nonempty(card.base) && nonempty(card.summary));
    assert(/^#[a-f0-9]{6}$/i.test(card.accent));
  }
  assert(Array.isArray(catalog.devices) && catalog.devices.length >= 2);
  assert(catalog.devices.some(d=>d.model.includes('SM-X110')));
  assert(catalog.devices.some(d=>d.model.includes('A37')));
  for (const device of catalog.devices) {
    assert(nonempty(device.name) && nonempty(device.model) && nonempty(device.notes));
    assert.equal(device.status,'Experimental','No device may be marked verified by the portal');
  }
  const models=['SM-X110','SM-X115','SM-X710','SM-X526','SM-X520','SM-X620','SM-X940','SM-X610','SM-X510','SM-X516','SM-X910','SM-X730','SM-X930','SM-X936','SM-X400','SM-X406'];
  assert.deepEqual(catalog.desktopProfiles.map(x=>x.model),models);
  assert(catalog.desktopProfiles.every(d=>d.status==='Experimental candidate'&&d.tested===false&&nonempty(d.notes)));
  const status=validateStatus(await readJson('status.json'));
  assert(status.services.some(s=>s.key==='pc'));
  assert.deepEqual(validateStatus(emptyStatus()).services.map(s=>s.state),WORKFLOWS.map(()=> 'unknown'));
  const observed='2026-12-18T00:00:00Z';
  const run={path:'.github/workflows/gamexos-tablet-pc.yml',head_branch:BRANCH,id:1234,status:'completed',conclusion:'failure',created_at:observed,updated_at:observed};
  const checked=normalizeRuns({workflow_runs:[run,{...run,id:1235,head_branch:'main',conclusion:'success'}]},observed);
  assert.equal(checked.services.find(s=>s.key==='pc').state,'failure');
  assert.throws(()=>validateStatus({...checked,source:'offline'}),/timestamp/);
  assert.equal(releaseAsset({repository:REPO,releases:[]},'pc'),null);
  const tag='gamexos-tablet-pc-preview-1', name='GameXOS-PC-Desktop.apk', sum='SHA256SUMS.sha256';
  const tablet={tag,prerelease:true,url:'https://github.com/'+REPO+'/releases/tag/'+tag,assets:[{name,url:assetUrl(tag,name),size:10},{name:sum,url:assetUrl(tag,sum),size:10}]};
  assert.equal(releaseAsset({repository:REPO,releases:[tablet]},'pc').asset.name,name);
  assert.equal(releaseAsset({repository:REPO,releases:[{...tablet,assets:[tablet.assets[0]]}]},'pc'),null);
  assert.equal(releaseAsset({repository:REPO,releases:[{...tablet,assets:[{...tablet.assets[0],url:'https://evil.invalid/app.apk'},tablet.assets[1]]}]},'pc'),null);
  const v2tag='gamexos-tablet-pc-preview-2', layer='GameXOS-PC-Android-Product-Layer.zip';
  const newer={tag:v2tag,prerelease:true,url:'https://github.com/'+REPO+'/releases/tag/'+v2tag,assets:[{name,url:assetUrl(v2tag,name),size:10},{name:sum,url:assetUrl(v2tag,sum),size:10},{name:layer,url:assetUrl(v2tag,layer),size:10}]};
  assert.equal(releaseAsset({repository:REPO,releases:[tablet,newer]},'pc').release.tag,v2tag);
  assert.equal(releaseAsset({repository:REPO,releases:[tablet,{...newer,assets:[newer.assets[0]]}]},'pc').release.tag,tag);
  assert.equal(releaseAsset({repository:REPO,releases:[tablet,newer]},'layer').asset.name,layer);
  assert.equal(releaseAsset({repository:REPO,releases:[tablet]},'layer'),null);
  const v3tag='gamexos-tablet-pc-preview-3', layerimg='GameXOS-PC-Original-System-Layer.img.gz';
  const v3={tag:v3tag,prerelease:true,url:'https://github.com/'+REPO+'/releases/tag/'+v3tag,assets:[{name,url:assetUrl(v3tag,name),size:10},{name:sum,url:assetUrl(v3tag,sum),size:10},{name:layerimg,url:assetUrl(v3tag,layerimg),size:10}]};
  assert.equal(releaseAsset({repository:REPO,releases:[tablet,newer,v3]},'pc').release.tag,v3tag);
  assert.equal(releaseAsset({repository:REPO,releases:[tablet,newer,v3]},'system').asset.name,layerimg);
  assert.equal(releaseAsset({repository:REPO,releases:[tablet,newer]},'system'),null);
  const boot='GameXOS-PC-bootanimation.zip';
  assert.equal(releaseAsset({repository:REPO,releases:[tablet]},'boot'),null);
  assert.equal(releaseAsset({repository:REPO,releases:[{...tablet,assets:[...tablet.assets,{name:boot,url:assetUrl(tag,boot),size:100}]}]},'boot').asset.name,boot);
  assert(Array.isArray(catalog.devlog) && catalog.devlog.length >= 3);
  for (const item of catalog.devlog) {
    assert(nonempty(item.title) && nonempty(item.summary));
    assert(Number.isFinite(Date.parse(item.date)) && sourceLink(item.url));
  }
  assert(Array.isArray(catalog.wiki) && catalog.wiki.length >= 4);
  for (const item of catalog.wiki) assert(nonempty(item.title) && nonempty(item.summary) && nonempty(item.body));
}

async function testStaticFiles() {
  const all = await walk(dist);
  const names = new Set(all.map(p=>relative(dist,p).replaceAll('\\','/')));
  for (const needed of ['index.html','styles.css','app.js','data/catalog.json','data/updates.json','data/test-report.json','data/status.json','ecosystem/suite.mjs','ecosystem/status-model.mjs','ecosystem/suite.css','ecosystem/store-cloud.js','ecosystem/store-cloud.css']) assert(names.has(needed),`Missing ${needed}`);
  let total=0;
  for (const path of all) {
    const info=await lstat(path);
    total+=info.size;
    assert(!/\.(apk|img|img\.gz|zip|kc|ipsw|tar|zst)$/i.test(path),'A site artifact must not contain operating-system binaries');
    const ext=extname(path);
    if (ext!=='.html' && ext!=='.js' && ext!=='.mjs') continue;
    if (ext==='.js'||ext==='.mjs') {
      const result=spawnSync(process.execPath,['--check',path],{encoding:'utf8'});
      assert.equal(result.status,0,`Javascript syntax: ${relative(dist,path)}\n${result.stderr}`);
      continue;
    }
    const html=await readFile(path,'utf8');
    assert(!/Debian|x86-64 Linux|GameXOS-PC\.iso/i.test(html),'Tablet PC must not advertise the obsolete ISO');
    for(const id of ['device-lab','store','cloud','engine','pc','status']) assert(html.includes('id="'+id+'"'),'Missing ecosystem module '+id);
    assert(/<title>[^<]+<\/title>/i.test(html),'HTML requires a page title');
    assert(/name=["']viewport["']/i.test(html),'HTML requires responsive viewport metadata');
    // Check literal local href/src references without following external network links.
    for (const match of html.matchAll(/\b(?:href|src)\s*=\s*["']([^"']+)["']/gi)) {
      const url=match[1];
      if (/^(https?:|mailto:|tel:|data:|#)/i.test(url)) continue;
      const file=url.split(/[?#]/)[0];
      if (!file) continue;
      assert(!file.startsWith('/')&&!file.includes('\\')&&!file.startsWith('javascript:'),`Static URL must be relative and safe: ${file}`);
      const resolved=resolve(dirname(path),decodeURIComponent(file));
      assert(resolved.startsWith(dist+'/'),`Local link escapes dist: ${file}`);
      const target=await lstat(resolved).catch(()=>null);
      assert(target,`Broken local link: ${file}`);
    }
  }
  assert(total<10*1024*1024,`Unexpectedly large static site: ${total} bytes`);
  return `${all.length} static files, ${total.toLocaleString('en-US')} bytes`;
}

try {
  testChecksumParsing();
  await testData();
  const summary = await testStaticFiles();
  const storeTests=spawnSync(process.execPath,[join(PORTAL,'scripts','test-store-cloud.mjs')],{encoding:'utf8'});
  assert.equal(storeTests.status,0,storeTests.stderr);
  console.log(storeTests.stdout.trim());
  console.log(`PASS: fixture schema, latest-manager selection, checksum parser, reporting honesty, local links, and JS syntax (${summary}).`);
  console.log('No emulator or physical-device test was performed.');
} catch (error) {
  console.error('Portal test failed:', error.message);
  process.exitCode=1;
}
