import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { parseBackup, serializePreferences, collectApps, filterItems, THEMES, WALLPAPERS } from "../site/ecosystem/store-cloud.js";

const config={theme:"midnight",density:"compact",category:"wallpapers"};
assert.deepEqual(parseBackup(serializePreferences(config)),config);
assert.throws(()=>parseBackup(JSON.stringify({format:"gamexos-portal-preferences",version:2,preferences:config})),/Unsupported/);
assert.throws(()=>serializePreferences({...config,password:"forbidden"}),/invalid/);
assert.throws(()=>serializePreferences({...config,theme:"javascript:alert(1)"}),/invalid/);
assert.throws(()=>parseBackup(JSON.stringify({format:"gamexos-portal-preferences",version:1,preferences:{...config,deviceId:"do not import"}})),/invalid/);
assert.throws(()=>parseBackup("{".repeat(4097)),/smaller/);
assert.throws(()=>parseBackup("false"),/Unsupported/);
assert.throws(()=>parseBackup('{"format":"gamexos-portal-preferences","version":1,"preferences":{"theme":"emerald","density":"compact","category":"all","__proto__":{}}}'),/invalid/);
assert.throws(()=>parseBackup("{\""),/valid JSON/);
assert.equal(new Set(THEMES.map(t=>t.id)).size,THEMES.length);
assert.equal(new Set(WALLPAPERS.map(t=>t.id)).size,WALLPAPERS.length);
assert(THEMES.every(t=>t.colors.every(c=>/^#[0-9A-Fa-f]{6}$/.test(c))));
assert(WALLPAPERS.every(t=>t.palette.every(c=>/^#[0-9A-Fa-f]{6}$/.test(c))));
const fixture=JSON.parse(await readFile(new URL("../site/data/updates.json",import.meta.url),"utf8"));
const apps=collectApps(fixture);
assert(apps.length>0);
assert(apps.some(x=>x.url===fixture.latest.managerAsset.url && x.latest));
assert(apps.every(x=>x.category==="apps" && x.file.endsWith(".apk") && x.url.startsWith("https://github.com/GameXOS/OneiOS/releases/download/")));
assert.equal(new Set(apps.map(x=>x.url)).size,apps.length);
const malicious=structuredClone(fixture);
malicious.releases[0].assets.push(
  {name:"fake.apk",url:"https://evil.invalid/GameXOS/OneiOS/releases/download/"+fixture.latest.tag+"/fake.apk",size:1},
  {name:"fake.apk",url:"https://github.com/GameXOS/OneiOS/releases/download/wrong/fake.apk",size:1},
  {name:"fake.apk",url:"https://github.com/GameXOS/OneiOS/releases/download/"+fixture.latest.tag+"/real.apk",size:1},
  {name:"fake.apk",url:"https://github.com/GameXOS/OneiOS/releases/download/"+fixture.latest.tag+"/fake.apk?evil=1",size:1},
  {name:"fake.apk",url:"https://github.com/GameXOS/OneiOS/releases/download/"+fixture.latest.tag+"/fake.apk",size:Infinity},
  structuredClone(malicious.releases[0].assets[0]),
);
assert.deepEqual(collectApps(malicious),apps);
assert.throws(()=>collectApps({...fixture,repository:"Other/repo"}),/unavailable/);
const localItems=[...THEMES.map(x=>({...x,category:"themes"})),...WALLPAPERS.map(x=>({...x,category:"wallpapers"}))];
const all=[...apps,...localItems];
assert.equal(filterItems(all,"themes").length,THEMES.length);
assert.equal(filterItems(all,"wallpapers","orbit").length,1);
assert.equal(filterItems(all,"all","nonsense-should-not-match").length,0);
assert.equal(filterItems(all,"apps",fixture.latest.tag).length,apps.filter(x=>x.tag===fixture.latest.tag).length);
assert.throws(()=>filterItems(all,"injected"),/Unknown/);
console.log("PASS: store release provenance, URL checks, filters, unique original designs, strict local backup validation.");
