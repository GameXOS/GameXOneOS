/**
 * GameX Store + GameX Cloud (local vault).
 * No API keys, account system, tracking, or remote backup endpoint.
 * Only the three enumerated portal preferences are stored or exported.
 */
const KEY = "gamexos.portal.preferences.v1";
export const THEMES = Object.freeze([
  Object.freeze({ id: "emerald", name: "Emerald", description: "Deep forest surfaces with a mint accent.", colors: ["#0c1418","#17262c","#a6f7c2"] }),
  Object.freeze({ id: "midnight", name: "Midnight", description: "Ink-blue surfaces and a cool violet accent.", colors: ["#101421","#20273d","#bac7ff"] }),
  Object.freeze({ id: "ember", name: "Ember", description: "Warm carbon surfaces and a copper accent.", colors: ["#171311","#30241e","#ffd1a0"] }),
]);
export const WALLPAPERS = Object.freeze([
  Object.freeze({ id: "lumen-field", name: "Lumen Field", description: "Mint light across a quiet dark landscape.", palette: ["#10251f","#093b3b","#afffce","#5ea88a"], style: "flow" }),
  Object.freeze({ id: "orbit-drift", name: "Orbit Drift", description: "Soft violet light and offset orbital rings.", palette: ["#17132e","#233566","#d4c8ff","#6972db"], style: "orbit" }),
  Object.freeze({ id: "glass-current", name: "Glass Current", description: "Layered amber glass across charcoal.", palette: ["#201415","#50333a","#ffce99","#f19c74"], style: "glass" }),
]);
const categories = ["all", "apps", "wallpapers", "themes"];
const defaults = Object.freeze({ theme: "emerald", density: "comfortable", category: "all" });
const format = "gamexos-portal-preferences";
const exactKeys = (obj, keys) => {
  if (!obj || typeof obj !== "object" || Array.isArray(obj) || ![Object.prototype, null].includes(Object.getPrototypeOf(obj))) return false;
  const actual = Object.keys(obj);
  return actual.length === keys.length && keys.every(key => Object.hasOwn(obj, key));
};

export function validatePreferences(obj) {
  if (!exactKeys(obj, ["theme", "density", "category"])
      || !THEMES.some(t => t.id === obj.theme)
      || !["comfortable", "compact"].includes(obj.density)
      || !categories.includes(obj.category)) throw new Error("Backup contains unknown or invalid portal preferences.");
  return { theme: obj.theme, density: obj.density, category: obj.category };
}
export function serializePreferences(preferences) {
  return JSON.stringify({ format, version: 1, preferences: validatePreferences(preferences) }, null, 2) + "\n";
}
export function parseBackup(text) {
  if (typeof text !== "string" || text.length > 4096) throw new Error("Choose a GameXOS preferences JSON file smaller than 4 KB.");
  let obj;
  try { obj = JSON.parse(text); } catch { throw new Error("This file is not valid JSON."); }
  if (!exactKeys(obj, ["format", "version", "preferences"]) || obj.format !== format || obj.version !== 1)
    throw new Error("Unsupported GameXOS backup format.");
  return validatePreferences(obj.preferences);
}

/** Return only actual APK asset metadata from the GameXOS release feed. */
export function collectApps(feed) {
  if (!feed || feed.repository !== "GameXOS/OneiOS" || !Array.isArray(feed.releases)) throw new Error("Release feed unavailable.");
  const apps = [], seen = new Set();
  for (const rel of feed.releases) {
    if (!rel || typeof rel.tag !== "string" || !/^gamexos-[a-z0-9][a-z0-9._-]*$/i.test(rel.tag) ||
        !Array.isArray(rel.assets) || typeof rel.name !== "string") continue;
    for (const asset of rel.assets) {
      if (!asset || typeof asset.name !== "string" || !/^[a-z0-9][a-z0-9._()+ -]{0,200}\.apk$/i.test(asset.name) ||
          typeof asset.url !== "string" || !Number.isSafeInteger(asset.size) || asset.size < 1) continue;
      let url;
      try {
        url = new URL(asset.url);
        const [owner, repo, releases, download, tag, filename, ...extra] = url.pathname.split("/").filter(Boolean).map(decodeURIComponent);
        if (url.origin !== "https://github.com" || url.username || url.password || url.search || url.hash ||
            owner?.toLowerCase() !== "gamexos" || repo?.toLowerCase() !== "oneios" ||
            releases !== "releases" || download !== "download" || tag !== rel.tag || filename !== asset.name || extra.length) continue;
      } catch { continue; }
      if (seen.has(url.href)) continue;
      seen.add(url.href);
      apps.push({ id: url.href, category: "apps", name: asset.name.replace(/\.apk$/i, ""), title: rel.name,
        file: asset.name, tag: rel.tag, url: url.href, size: asset.size,
        prerelease: rel.prerelease === true, latest: feed.latest?.tag === rel.tag });
    }
  }
  return apps;
}
export function filterItems(items, category = "all", query = "") {
  if (!categories.includes(category)) throw new Error("Unknown store category.");
  const q = String(query).trim().toLowerCase();
  return items.filter(x => (category === "all" || x.category === category) &&
    [x.name, x.description, x.title, x.file, x.tag].filter(Boolean).join(" ").toLowerCase().includes(q));
}

function node(tag, cls = "", text) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
}
function button(text, primary = false) {
  const el = node("button", "button " + (primary ? "primary" : "secondary"), text);
  el.type = "button";
  return el;
}
function option(value, label) {
  const el = node("option", "", label);
  el.value = value;
  return el;
}
function download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = node("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  // Release the local object URL after the browser initiates the download.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function downloadBackup(preferences, filename = "gamexos-preferences.json") {
  download(new Blob([serializePreferences(preferences)], { type: "application/json" }), filename);
}

function paintWallpaper(canvas, item) {
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas drawing unavailable.");
  const w = canvas.width, h = canvas.height, colors = item.palette;
  const grad = ctx.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, colors[0]);
  grad.addColorStop(.68, colors[1]);
  grad.addColorStop(1, colors[0]);
  ctx.fillStyle = grad; ctx.fillRect(0, 0, w, h);
  const light = ctx.createRadialGradient(w * .76, h * .3, 0, w * .76, h * .3, h * .56);
  light.addColorStop(0, colors[3] + "92"); light.addColorStop(.4, colors[3] + "29"); light.addColorStop(1, colors[0] + "00");
  ctx.fillStyle = light; ctx.fillRect(0, 0, w, h);
  ctx.save(); ctx.translate(w/2,h/2);
  if (item.style === "flow") {
    ctx.rotate(-.44);
    for (let i = 0; i < 9; i++) {
      const y = h * (.08 + i * .059);
      const ribbon = ctx.createLinearGradient(-w*.85,y-.04*h,w*.9,y+.12*h);
      ribbon.addColorStop(0, colors[3] + "18"); ribbon.addColorStop(.45, colors[2] + "a8"); ribbon.addColorStop(1, colors[1] + "0c");
      ctx.beginPath(); ctx.moveTo(-w*1.3,y); ctx.bezierCurveTo(-w*.24,y-h*.28,w*.28,y+h*.06,w*1.2,y-h*.16);
      ctx.bezierCurveTo(w*.26,y+h*.14,-w*.27,y-h*.18,-w*1.3,y+h*.08); ctx.closePath();
      ctx.fillStyle = ribbon; ctx.fill();
      ctx.strokeStyle = colors[2] + "55"; ctx.lineWidth = Math.max(1,w*.0013); ctx.stroke();
    }
  } else if (item.style === "orbit") {
    ctx.rotate(-.55);
    for (let i = 0; i < 10; i++) {
      const radius = w * (.24+i*.078);
      ctx.beginPath(); ctx.ellipse(w*.15,h*-.02,radius,radius*1.45,0,0,Math.PI*2);
      ctx.strokeStyle = colors[2] + (i%3===0 ? "ab" : "3b");
      ctx.lineWidth = Math.max(1,w*(i%3===0 ? .004 : .0014)); ctx.stroke();
    }
    const sphere = ctx.createRadialGradient(-w*.05,-h*.04,w*.015,w*.13,h*.02,w*.35);
    sphere.addColorStop(0, colors[2] + "d2"); sphere.addColorStop(.5, colors[3]); sphere.addColorStop(1, colors[1]);
    ctx.fillStyle=sphere; ctx.beginPath(); ctx.arc(w*.13,0,w*.21,0,Math.PI*2); ctx.fill();
  } else {
    ctx.rotate(-.47);
    for (let i = 0; i < 8; i++) {
      const x=-w*.75+i*w*.145, y=-h*.24+i*h*.056;
      const panel=ctx.createLinearGradient(x,y,x+w*.52,y+h*.46);
      panel.addColorStop(0,colors[2]+"89"); panel.addColorStop(.43,colors[3]+"32"); panel.addColorStop(1,colors[1]+"17");
      ctx.beginPath(); ctx.roundRect(x,y,w*.54,h*.38,w*.055); ctx.fillStyle=panel; ctx.fill();
      ctx.strokeStyle=colors[2]+"77"; ctx.lineWidth=Math.max(1,w*.002); ctx.stroke();
    }
  }
  ctx.restore();
  // Subtle grain: deterministic, no user- or device-derived seed.
  let seed = 1027;
  for (let i=0;i<5000;i++) {
    seed=(seed*16807)%2147483647; const x=seed%w;
    seed=(seed*16807)%2147483647; const y=seed%h;
    ctx.fillStyle=i%2 ? "#ffffff0a" : "#00000012";
    ctx.fillRect(x,y,Math.max(1,w/750),Math.max(1,w/750));
  }
}

function preferencesState() {
  let value = { ...defaults }, available = true;
  try {
    const previous = localStorage.getItem(KEY);
    if (previous) value = parseBackup(previous);
  } catch { available = false; }
  const subscribers = new Set();
  function apply() {
    document.documentElement.dataset.gxTheme = value.theme;
    document.documentElement.dataset.gxDensity = value.density;
  }
  apply();
  return {
    get value() { return { ...value }; },
    get available() { return available; },
    set(prefs) {
      value = validatePreferences(prefs);
      try { localStorage.setItem(KEY, serializePreferences(value)); available = true; }
      catch { available = false; }
      apply();
      for (const notify of subscribers) notify();
    },
    subscribe(notify) { subscribers.add(notify); },
  };
}
function categoryName(id) { return { all:"All", apps:"Apps", wallpapers:"Wallpapers", themes:"Themes" }[id]; }

function store(root, prefs) {
  const controls = node("div","gx-store-controls");
  const filters = node("div","gx-filters");
  filters.setAttribute("aria-label","Store categories");
  const input = node("input","gx-input");
  input.type="search"; input.placeholder="Search apps and designs"; input.setAttribute("aria-label","Search store");
  const grid = node("div","gx-store-grid");
  const status = node("p","gx-feedback"); status.setAttribute("role","status");
  let feedback = node("p","gx-feedback"); feedback.setAttribute("role","status");
  const note = node("p","gx-store-note","Published APKs are experimental. Themes affect only this portal; original landscape PNG wallpapers can be set manually on your tablet.");
  let apps=[], feedState="loading";
  const wallpapers=WALLPAPERS.map(x=>({...x,category:"wallpapers"}));
  const themes=THEMES.map(x=>({...x,category:"themes"}));

  function appCard(item) {
    const card = node("article","gx-store-card");
    const art = node("div","gx-app-art");
    art.append(node("span","gx-app-icon","GX"),node("div","gx-app-label", item.latest?"Latest manager release":"Published app"));
    const body = node("div","gx-store-body");
    body.append(node("span","gx-type-label", item.prerelease ? "Experimental APK":"APK"), node("h3","",item.name),
      node("p","",item.title),node("span","gx-meta",(item.size/1048576).toFixed(1)+" MiB · "+item.tag));
    const link=node("a","button primary","Download APK");
    link.href=item.url; link.target="_blank"; link.rel="noopener noreferrer"; link.setAttribute("aria-label","Download "+item.file+" from "+item.tag);
    body.append(link); card.append(art,body); return card;
  }
  function wallpaperCard(item) {
    const card = node("article","gx-store-card");
    const canvas=node("canvas","gx-wall-preview");
    canvas.width=426; canvas.height=240; canvas.setAttribute("role","img"); canvas.setAttribute("aria-label",item.name+" abstract wallpaper preview");
    try { paintWallpaper(canvas,item); } catch { canvas.hidden=true; }
    const art=node("div","gx-wall-art"); art.append(canvas);
    const body=node("div","gx-store-body");
    body.append(node("span","gx-type-label","Original wallpaper"),node("h3","",item.name),node("p","",item.description),node("span","gx-meta","1920 × 1080 · PNG"));
    const save=button("Download wallpaper",true);
    save.addEventListener("click",()=>{
      save.disabled=true; feedback.textContent="";
      try {
        const full=node("canvas"); full.width=1920; full.height=1080;
        paintWallpaper(full,item);
        full.toBlob(blob=>{
          if (blob) { download(blob,"gamexos-"+item.id+".png"); feedback.textContent="Wallpaper download prepared."; }
          else feedback.textContent="Wallpaper could not be generated in this browser.";
          save.disabled=false;
        },"image/png");
      } catch { feedback.textContent="Wallpaper drawing is unavailable in this browser."; save.disabled=false; }
    });
    body.append(save); card.append(art,body); return card;
  }
  function themeCard(item) {
    const card=node("article","gx-store-card");
    const art=node("div","gx-theme-art");
    art.style.backgroundColor=item.colors[0];
    for (const color of item.colors) {
      const swatch=node("span","gx-swatch"); swatch.style.backgroundColor=color;
      art.append(swatch);
    }
    const body=node("div","gx-store-body");
    body.append(node("span","gx-type-label","Portal theme"),node("h3","",item.name),node("p","",item.description),node("span","gx-meta","Portal appearance only"));
    const actions=node("div","gx-store-actions");
    const apply=button(prefs.value.theme===item.id?"Applied":"Apply theme",true); apply.disabled=prefs.value.theme===item.id;
    apply.addEventListener("click",()=>{ prefs.set({...prefs.value,theme:item.id}); feedback.textContent=item.name+" is applied."; });
    const save=button("Export"); save.setAttribute("aria-label","Export "+item.name+" theme preferences");
    save.addEventListener("click",()=>downloadBackup({...prefs.value,theme:item.id},"gamexos-theme-"+item.id+".json"));
    actions.append(apply,save); body.append(actions); card.append(art,body); return card;
  }
  function render() {
    for (const item of filters.children) item.setAttribute("aria-pressed",String(item.dataset.category===prefs.value.category));
    const results=filterItems([...apps,...wallpapers,...themes],prefs.value.category,input.value);
    // Keep the original wallpapers and themes accessible even if the release feed fails.
    status.textContent=results.length+" "+(results.length===1?"item":"items")+
      (feedState==="loading"?" · Loading releases…":feedState==="error"?" · App feed unavailable; local designs are still available.":"");
    grid.replaceChildren(...results.map(x=>x.category==="apps"?appCard(x):x.category==="wallpapers"?wallpaperCard(x):themeCard(x)));
    if (!results.length) grid.append(node("p","gx-empty","No items match this search."));
  }
  for (const cat of categories) {
    const filter=button(categoryName(cat)); filter.classList.add("gx-filter"); filter.dataset.category=cat;
    filter.addEventListener("click",()=>prefs.set({...prefs.value,category:cat})); filters.append(filter);
  }
  controls.append(filters,input); root.append(note,controls,status,grid,feedback);
  input.addEventListener("input",render);
  prefs.subscribe(render);
  render();
  fetch("data/updates.json",{cache:"no-cache",credentials:"same-origin"})
    .then(res=>{ if (!res.ok) throw new Error("Feed unavailable"); return res.json(); })
    .then(feed=>{ apps=collectApps(feed); feedState="ready"; render(); })
    .catch(()=>{ feedState="error"; render(); });
}

function cloud(root,prefs) {
  const panel=node("div","gx-cloud-panel");
  const state=node("div","gx-cloud-state");
  const status=node("span","gx-type-label","Local storage");
  const title=node("h3","","Your preferences, on your device");
  const explanation=node("p","","This is a local backup vault, not an online account or a cloud-sync service. Export a JSON file and keep it in your own storage; import it on another browser to restore your portal preferences.");
  const storageNotice=node("p","gx-feedback");
  storageNotice.setAttribute("role","status");
  state.append(status,title,explanation,storageNotice);
  const settings=node("div","gx-cloud-settings");
  const sectionTitle=node("h3","","Appearance and store");
  const form=node("div","gx-cloud-form");
  const themeSelect=node("select","gx-input"); themeSelect.id="gx-theme-select";
  THEMES.forEach(t=>themeSelect.append(option(t.id,t.name)));
  const densitySelect=node("select","gx-input"); densitySelect.id="gx-density-select";
  densitySelect.append(option("comfortable","Comfortable"),option("compact","Compact"));
  const categorySelect=node("select","gx-input"); categorySelect.id="gx-category-select";
  categories.forEach(cat=>categorySelect.append(option(cat,categoryName(cat))));
  for (const [field,text] of [[themeSelect,"Theme"],[densitySelect,"Spacing"],[categorySelect,"Store category"]]) {
    const label=node("label","gx-field",text); label.htmlFor=field.id;
    label.append(field); form.append(label);
  }
  themeSelect.addEventListener("change",()=>prefs.set({...prefs.value,theme:themeSelect.value}));
  densitySelect.addEventListener("change",()=>prefs.set({...prefs.value,density:densitySelect.value}));
  categorySelect.addEventListener("change",()=>prefs.set({...prefs.value,category:categorySelect.value}));
  const actions=node("div","gx-cloud-actions");
  const exportButton=button("Export backup",true);
  exportButton.addEventListener("click",()=>downloadBackup(prefs.value));
  const importButton=button("Import backup");
  const file=node("input"); file.type="file"; file.accept=".json,application/json"; file.hidden=true;
  importButton.addEventListener("click",()=>file.click());
  const reset=button("Restore defaults"); reset.addEventListener("click",()=>{ prefs.set({...defaults}); feedback.textContent="Default preferences restored."; preview.hidden=true; staged=null; });
  actions.append(exportButton,importButton,reset,file);
  const preview=node("div","gx-import-preview"); preview.hidden=true;
  const previewText=node("p");
  const confirm=button("Apply imported settings",true);
  const cancel=button("Cancel");
  let staged=null;
  const feedback=node("p","gx-feedback"); feedback.setAttribute("role","status");
  confirm.addEventListener("click",()=>{ if(staged) { prefs.set(staged); feedback.textContent="Imported preferences restored."; } staged=null; preview.hidden=true; });
  cancel.addEventListener("click",()=>{ staged=null; preview.hidden=true; feedback.textContent="Import cancelled."; });
  preview.append(previewText,confirm,cancel);
  file.addEventListener("change",async()=>{
    const chosen=file.files?.[0]; file.value=""; staged=null; preview.hidden=true;
    if (!chosen) return;
    try {
      if (chosen.size>4096) throw new Error("Backup file is too large. Select a GameXOS preferences JSON file under 4 KB.");
      staged=parseBackup(await chosen.text());
      previewText.textContent="Import preview: "+THEMES.find(t=>t.id===staged.theme).name+", "+staged.density+" spacing, "+categoryName(staged.category)+" store filter.";
      preview.hidden=false; feedback.textContent="Review the imported settings, then choose Apply.";
    } catch(err) { feedback.textContent=err.message||"Could not open this backup."; }
  });
  settings.append(sectionTitle,form,actions,preview,feedback,node("p","gx-privacy","Only theme, spacing and store category are backed up. No passwords, device identifiers, phone files or personal data are collected."));
  panel.append(state,settings); root.append(panel);
  function render() {
    themeSelect.value=prefs.value.theme; densitySelect.value=prefs.value.density; categorySelect.value=prefs.value.category;
    storageNotice.textContent=prefs.available?"Changes stay in this browser; export a backup to move them.":"Browser storage is unavailable. Changes are temporary; you can still export a backup.";
  }
  prefs.subscribe(render); render();
}
export function initStoreCloud() {
  if (typeof document === "undefined") return;
  const storeRoot=document.getElementById("store-root"), cloudRoot=document.getElementById("cloud-root");
  if (!storeRoot && !cloudRoot) return;
  const state=preferencesState();
  if (storeRoot) { storeRoot.replaceChildren(); store(storeRoot,state); }
  if (cloudRoot) { cloudRoot.replaceChildren(); cloud(cloudRoot,state); }
}
if (typeof document !== "undefined") {
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",initStoreCloud,{once:true});
  else initStoreCloud();
}
