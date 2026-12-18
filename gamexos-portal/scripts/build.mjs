#!/usr/bin/env node
// Build the static portal from its checked-in site sources. Default: verify
// the latest published manager APK against its official public release assets.
// --offline: copy the checked-in snapshot without making live test claims.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createReadStream, createWriteStream, constants } from 'node:fs';
import { access, chmod, cp, mkdir, mkdtemp, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';
import { Readable, Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { emptyStatus, fetchStatus, validateStatus } from '../site/ecosystem/status-model.mjs';

export const REPO = 'GameXOS/OneiOS';
export const PORTAL = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const site = join(PORTAL, 'site');
const dist = join(PORTAL, 'dist');
const tagPattern = /^gamexos-[a-z0-9][a-z0-9.-]{0,159}$/;
const assetPattern = /^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$/;
const managerPattern = /^(?:GameXOS-Manager-|OneOS-GameXOS-)[A-Za-z0-9._-]+\.apk$/;
const maxApkBytes = 1024 * 1024 * 1024;
const maxChecksumBytes = 1024 * 1024;
const checkNames = ['Release metadata', 'APK download', 'SHA-256 checksum', 'APK archive', 'APK signature', 'Physical device boot/navigation'];

function demand(condition, message) {
  if (!condition) throw new Error(message);
}

export function assetUrl(tag, name) {
  demand(tagPattern.test(tag), 'Invalid GameXOS release tag');
  demand(assetPattern.test(name), 'Invalid release asset name');
  return `https://github.com/${REPO}/releases/download/${tag}/${name}`;
}
export function releaseUrl(tag) {
  demand(tagPattern.test(tag), 'Invalid GameXOS release tag');
  return `https://github.com/${REPO}/releases/tag/${tag}`;
}
export function isManager(asset) {
  return typeof asset?.name === 'string' && managerPattern.test(asset.name);
}
function validDate(value) {
  return typeof value === 'string' && value.length > 0 && Number.isFinite(Date.parse(value));
}
function normalizeRelease(raw) {
  demand(raw && raw.prerelease === true && raw.draft === false, 'Only published prereleases qualify');
  demand(typeof raw.tag_name === 'string' && tagPattern.test(raw.tag_name), 'Invalid release tag');
  demand(validDate(raw.published_at), 'Release is missing a publish date');
  demand(raw.html_url === releaseUrl(raw.tag_name), 'Unexpected release URL');
  demand(Array.isArray(raw.assets), 'Invalid asset list');
  const names = new Set();
  const assets = raw.assets.map(row => {
    demand(typeof row.name === 'string' && assetPattern.test(row.name), 'Invalid asset filename');
    demand(!names.has(row.name), 'Duplicate asset name'); names.add(row.name);
    demand(row.browser_download_url === assetUrl(raw.tag_name, row.name), 'Unexpected public asset URL');
    demand(Number.isSafeInteger(row.size) && row.size > 0, 'Invalid release asset size');
    const item = { name: row.name, url: row.browser_download_url, size: row.size };
    if (row.digest) {
      demand(typeof row.digest === 'string' && /^sha256:[a-f0-9]{64}$/i.test(row.digest), 'Invalid asset digest');
      item.digest = row.digest.toLowerCase();
    }
    return item;
  });
  return {
    tag: raw.tag_name, name: raw.name || raw.tag_name, url: raw.html_url,
    publishedAt: raw.published_at, prerelease: true, assets,
    notes: typeof raw.body === 'string' ? raw.body : ''
  };
}
export function selectLatest(releases) {
  demand(Array.isArray(releases) && releases.length > 0, 'No GameXOS prereleases found');
  const sorted = [...releases].sort((a,b) => Date.parse(b.publishedAt) - Date.parse(a.publishedAt));
  const release = sorted.find(row => row.assets.some(isManager));
  demand(release, 'No manager APK found in published GameXOS prereleases');
  const managers = release.assets.filter(isManager);
  demand(managers.length === 1, 'Latest manager release has ambiguous APK assets');
  const managerAsset = managers[0];
  const checksumAsset = release.assets.find(a => a.name === managerAsset.name + '.sha256')
    || release.assets.find(a => a.name === 'SHA256SUMS.sha256')
    || release.assets.find(a => a.name === 'SHA256SUMS');
  demand(checksumAsset, 'Latest manager release has no matching checksum asset');
  return { ...release, managerAsset, checksumAsset };
}

export function validateUpdates(data) {
  demand(data?.repository === REPO, 'Unexpected release repository');
  demand(validDate(data.generatedAt), 'Invalid release timestamp');
  demand(Array.isArray(data.releases) && data.releases.length > 0, 'Empty release feed');
  const tags = new Set();
  let lastDate = Infinity;
  for (const row of data.releases) {
    demand(row.prerelease === true && typeof row.name === 'string' && row.name.trim(), 'Invalid prerelease entry');
    demand(typeof row.tag === 'string' && tagPattern.test(row.tag) && !tags.has(row.tag), 'Duplicate or invalid release tag');
    tags.add(row.tag);
    demand(row.url === releaseUrl(row.tag), 'Invalid release URL');
    demand(validDate(row.publishedAt) && Date.parse(row.publishedAt) <= lastDate, 'Unsorted or invalid release date');
    lastDate = Date.parse(row.publishedAt);
    demand(typeof row.notes === 'string', 'Invalid release notes');
    demand(Array.isArray(row.assets), 'Invalid assets');
    const names = new Set();
    for (const a of row.assets) {
      demand(a.url === assetUrl(row.tag,a.name) && !names.has(a.name), 'Invalid or duplicate asset link');
      names.add(a.name);
      demand(Number.isSafeInteger(a.size) && a.size > 0, 'Invalid asset size');
      demand(!a.digest || /^sha256:[a-f0-9]{64}$/i.test(a.digest), 'Invalid SHA-256 digest');
    }
  }
  const selected = selectLatest(data.releases);
  demand(JSON.stringify(selected) === JSON.stringify(data.latest), 'Latest must be the exact newest published manager with matching checksum');
  return data;
}

async function loadReleases() {
  const repo = process.env.GITHUB_REPOSITORY || REPO;
  demand(repo.toLowerCase() === REPO.toLowerCase(), 'Build can only read the approved GameXOS/OneiOS repository');
  const token = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
  const headers = {
    Accept: 'application/vnd.github+json',
    'User-Agent': 'GameXOS-Portal-Builder',
    'X-GitHub-Api-Version': '2022-11-28',
    ...(token ? { Authorization: `Bearer ${token}` } : {})
  };
  // Keep the feed bounded to the public repo's recent history (up to 500 releases).
  const raw = [];
  for (let page = 1; page <= 5; page++) {
    const response = await fetch(`https://api.github.com/repos/${REPO}/releases?per_page=100&page=${page}`, {
      headers, redirect: 'error', signal: AbortSignal.timeout(45_000)
    });
    demand(response.ok, `GitHub release API returned HTTP ${response.status}`);
    const body = await response.json();
    demand(Array.isArray(body), 'Unexpected GitHub release API response');
    raw.push(...body);
    if (body.length < 100) break;
  }
  const releases = raw.filter(row => row?.draft === false && row?.prerelease === true &&
    typeof row?.tag_name === 'string' && tagPattern.test(row.tag_name))
    .map(normalizeRelease)
    .sort((a,b) => Date.parse(b.publishedAt) - Date.parse(a.publishedAt));
  const latest = selectLatest(releases);
  return validateUpdates({generatedAt: new Date().toISOString(), repository: REPO, latest, releases});
}

async function responseForAsset(tag, asset, maxBytes) {
  const requested = assetUrl(tag, asset.name);
  demand(asset.url === requested, 'Unexpected asset download URL');
  demand(asset.size > 0 && asset.size <= maxBytes, `Asset too large for verifier: ${asset.name}`);
  let current = new URL(requested);
  for (let hops = 0; hops <= 5; hops++) {
    // No Authorization header is used for public binaries or their signed CDN redirects.
    demand(current.protocol === 'https:' && !current.username && !current.password &&
      !current.port && (current.hostname === 'github.com' || current.hostname.endsWith('.githubusercontent.com')),
      'Rejected unexpected public asset CDN origin');
    const response = await fetch(current, {
      redirect: 'manual', headers: { 'User-Agent': 'GameXOS-Portal-Builder' },
      signal: AbortSignal.timeout(300_000)
    });
    if (response.status >= 300 && response.status < 400) {
      const next = response.headers.get('location');
      await response.body?.cancel();
      demand(next, 'Asset redirect omitted its target');
      current = new URL(next, current);
      continue;
    }
    demand(response.ok && response.body, `Public asset download failed (HTTP ${response.status}): ${asset.name}`);
    const length = response.headers.get('content-length');
    demand(length === null || (Number.isSafeInteger(Number(length)) &&
      Number(length) === asset.size && Number(length) <= maxBytes), `Unexpected advertised length: ${asset.name}`);
    return response;
  }
  throw new Error('Too many release asset redirects');
}

async function downloadAsset(tag, asset, file, maxBytes) {
  const response = await responseForAsset(tag, asset, maxBytes);
  let actual = 0;
  const guard = new Transform({ transform(chunk, encoding, callback) {
    actual += chunk.length;
    if (actual > maxBytes || actual > asset.size) callback(new Error(`Asset exceeds declared size: ${asset.name}`));
    else callback(null, chunk);
  }});
  await pipeline(Readable.fromWeb(response.body), guard, createWriteStream(file, {flags:'wx'}));
  demand(actual === asset.size && (await stat(file)).size === asset.size, `Asset byte count mismatch: ${asset.name}`);
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  const hex = hash.digest('hex');
  demand(!asset.digest || asset.digest.toLowerCase() === 'sha256:' + hex, `GitHub asset digest mismatch: ${asset.name}`);
  return hex;
}

export function parseChecksum(contents, filename, singleFile = false) {
  const entries = [];
  for (const line of contents.split(/\r?\n/)) {
    if (!line.trim()) continue;
    const matched = line.match(/^([a-f0-9]{64})[ \t]+\*?(?:\.\/)?([^\r\n]+)$/i);
    if (matched && matched[2] === filename) entries.push(matched[1].toLowerCase());
    else if (singleFile && /^[a-f0-9]{64}$/i.test(line.trim())) entries.push(line.trim().toLowerCase());
  }
  demand(entries.length === 1, 'Checksum file must identify exactly one SHA-256 for the manager APK');
  return entries[0];
}

function checkedCommand(command, args) {
  const result = spawnSync(command, args, { encoding:'utf8', timeout:120_000, maxBuffer:8 * 1024 * 1024, windowsHide:true });
  if (result.error || result.status !== 0) {
    throw new Error(`Verification command failed: ${basename(command)}${result.status === null ? '' : ` (exit ${result.status})`}`);
  }
  return result.stdout || '';
}
async function findApksigner() {
  for (const root of [...new Set([process.env.ANDROID_HOME, process.env.ANDROID_SDK_ROOT].filter(Boolean))]) {
    try {
      const buildTools = join(root,'build-tools');
      const versions = (await readdir(buildTools)).sort((a,b)=>b.localeCompare(a, undefined,{numeric:true}));
      for (const version of versions) {
        const executable = join(buildTools,version,'apksigner');
        try { await access(executable,constants.X_OK); return executable; } catch {}
      }
    } catch {}
  }
  const installed = spawnSync('apksigner',['version'],{encoding:'utf8',timeout:15_000,windowsHide:true});
  if (installed.error?.code === 'ENOENT') return null;
  demand(!installed.error && installed.status === 0, 'Installed apksigner could not start');
  return 'apksigner';
}

async function verifyManager(data) {
  const tag = data.latest.tag;
  const {managerAsset, checksumAsset} = data.latest;
  const checks = [{name:'Release metadata',status:'pass',detail:`Public GitHub prerelease ${tag} selected; ${data.releases.length} matching release entries validated.`}];
  const work = await mkdtemp(join(tmpdir(),'gamexos-portal-verify-'));
  try {
    const apkPath = join(work, managerAsset.name);
    const sumPath = join(work, checksumAsset.name);
    const checksumHash = await downloadAsset(tag,checksumAsset,sumPath,maxChecksumBytes);
    const fileHash = await downloadAsset(tag,managerAsset,apkPath,maxApkBytes);
    checks.push({name:'APK download',status:'pass',detail:`Downloaded the public ${managerAsset.name}; ${managerAsset.size.toLocaleString('en-US')} bytes confirmed.`});
    const expected = parseChecksum(await readFile(sumPath,'utf8'),managerAsset.name,checksumAsset.name === managerAsset.name + '.sha256');
    demand(fileHash === expected, 'SHA-256 mismatch: manager is not the expected release content');
    checks.push({name:'SHA-256 checksum',status:'pass',detail:`Matched the published checksum: ${fileHash}. Checksum asset SHA-256: ${checksumHash}.`});
    checkedCommand('unzip',['-tq',apkPath]);
    const contents = checkedCommand('unzip',['-Z1',apkPath]).split(/\r?\n/);
    demand(contents.includes('AndroidManifest.xml'), 'APK archive is missing AndroidManifest.xml');
    checks.push({name:'APK archive',status:'pass',detail:'Full ZIP integrity test and AndroidManifest.xml entry check passed. Archive was not extracted.'});
    const signer = await findApksigner();
    if (signer) {
      checkedCommand(signer,['verify','--verbose',apkPath]);
      checks.push({name:'APK signature',status:'pass',detail:'Android build-tools apksigner accepted the downloaded APK signature.'});
    } else {
      checks.push({name:'APK signature',status:'not-tested',detail:'No apksigner was available on this runner. Signature verification was not attempted.'});
    }
    checks.push({name:'Physical device boot/navigation',status:'not-tested',detail:'No physical device boot or navigation test was performed by this portal workflow.'});
    const runId = process.env.GITHUB_RUN_ID || '';
    return {checkedAt:new Date().toISOString(),
      sourceRun:/^[1-9][0-9]*$/.test(runId) ? `https://github.com/${REPO}/actions/runs/${runId}` : null,
      checks,hardware:'not-tested'};
  } finally {
    await rm(work,{recursive:true,force:true});
  }
}

export function validateReport(report) {
  demand(report?.hardware === 'not-tested', 'Portal checks cannot assert hardware boot');
  demand(report.checkedAt === null || validDate(report.checkedAt), 'Invalid report timestamp');
  demand(report.sourceRun === null || /^https:\/\/github\.com\/GameXOS\/OneiOS\/actions\/runs\/[1-9][0-9]*$/.test(report.sourceRun), 'Invalid workflow source URL');
  demand(Array.isArray(report.checks) && report.checks.length === checkNames.length, 'Invalid report check list');
  for (const [i, check] of report.checks.entries()) {
    demand(check.name === checkNames[i], 'Unexpected or unordered check name');
    demand(['pass','not-tested'].includes(check.status), 'Invalid check status');
    demand(typeof check.detail === 'string' && check.detail.trim().length > 0, 'Missing check detail');
  }
  demand(report.checks.at(-1).status === 'not-tested', 'Physical test must remain not-tested');
  if (report.checkedAt === null) {
    demand(report.sourceRun === null && report.checks.every(x=>x.status === 'not-tested'), 'Offline report may not claim verification');
  } else {
    demand(report.checks.slice(0,4).every(x=>x.status === 'pass'), 'Online verification must pass mandatory artifact checks');
  }
  return report;
}

async function main() {
  const args = process.argv.slice(2);
  demand(args.length === 0 || (args.length === 1 && args[0] === '--offline'), 'Usage: node gamexos-portal/scripts/build.mjs [--offline]');
  const offline = args.includes('--offline');
  await mkdir(PORTAL,{recursive:true});
  const staged = await mkdtemp(join(PORTAL,'.site-'));
  try {
    await cp(site,staged,{recursive:true,force:true});
    await chmod(staged,0o755);
    const dataDir = join(staged,'data');
    let updates, report, status;
    if (offline) {
      updates = validateUpdates(JSON.parse(await readFile(join(dataDir,'updates.json'),'utf8')));
      report = validateReport(JSON.parse(await readFile(join(dataDir,'test-report.json'),'utf8')));
      demand(report.checkedAt === null, 'Offline snapshot must not contain live test results');
      status = validateStatus(JSON.parse(await readFile(join(dataDir,'status.json'),'utf8')));
      demand(status.source === 'offline', 'Offline build cannot claim online status');
    } else {
      updates = await loadReleases();
      report = validateReport(await verifyManager(updates));
      // The optional public status snapshot never substitutes for the mandatory APK verification.
      try { status = await fetchStatus(); }
      catch { status = emptyStatus('unavailable'); }
    }
    await writeFile(join(dataDir,'updates.json'),JSON.stringify(updates,null,2)+'\n');
    await writeFile(join(dataDir,'test-report.json'),JSON.stringify(report,null,2)+'\n');
    await writeFile(join(dataDir,'status.json'),JSON.stringify(validateStatus(status),null,2)+'\n');
    await rm(dist,{recursive:true,force:true});
    await rename(staged,dist);
    console.log(`${offline ? 'Offline snapshot (no live validation)' : 'Verified public release'}: ${updates.latest.tag}`);
    console.log(`Portal output: ${dist}`);
  } finally {
    await rm(staged,{recursive:true,force:true});
  }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main().catch(error => { console.error(`Portal build failed: ${error.message}`); process.exitCode=1; });
}
