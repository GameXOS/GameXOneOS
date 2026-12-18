#!/usr/bin/env node
// The deployment job calls this only after Pages deployment and artifact checks succeed.
// No chat reads, subscriber enumeration, or per-user notifications are performed.
import { readFile } from 'node:fs/promises';

const CHAT_ID = '@gamexoschat';
const REPOSITORY = 'GameXOS/OneiOS';
const DATA = new URL('../dist/data/', import.meta.url);

class SafeError extends Error {}
function requireCondition(condition, message) {
  if (!condition) throw new SafeError(message);
}

async function readJson(name) {
  try {
    return JSON.parse(await readFile(new URL(name, DATA), 'utf8'));
  } catch {
    throw new SafeError('Missing or invalid deployment data: ' + name);
  }
}

function safeRepository(value) {
  requireCondition(typeof value === 'string' && value.toLowerCase() === REPOSITORY.toLowerCase(),
    'GITHUB_REPOSITORY must identify the GameXOS/OneiOS repository.');
  return REPOSITORY;
}

function safeSiteUrl(value) {
  let url;
  try { url = new URL(value); } catch { throw new SafeError('Missing or invalid Pages deployment URL.'); }
  requireCondition(url.protocol === 'https:' && !url.username && !url.password && !url.search && !url.hash &&
    url.hostname.toLowerCase() === 'gamexos.github.io' &&
    /^\/oneios\/?$/i.test(url.pathname) && url.port === '',
    'The deployment URL must identify the GameXOS/OneiOS GitHub Pages site.');
  return url.href;
}

function releaseFrom(data) {
  requireCondition(typeof data?.repository === 'string' && data.repository.toLowerCase() === REPOSITORY.toLowerCase(),
    'Update manifest repository does not match the deployment.');
  const release = data?.latest;
  requireCondition(release && typeof release.tag === 'string' && release.tag.length > 0 &&
    typeof release.name === 'string' && release.name.trim() && Array.isArray(release.assets) &&
    release.assets.some(asset => typeof asset.name === 'string' && /\.apk$/i.test(asset.name)),
    'The update manifest does not contain a published manager release.');
  let link;
  try { link = new URL(release.url); } catch { throw new SafeError('Invalid release link.'); }
  requireCondition(link.protocol === 'https:' && link.hostname === 'github.com' && !link.port &&
    !link.username && !link.password && !link.search && !link.hash &&
    /^\/gamexos\/oneios\/releases\/tag\/.+/i.test(link.pathname),
    'The release link must belong to GameXOS/OneiOS.');
  const name = release.name.replace(/\s+/g, ' ').trim().slice(0, 180);
  return {name, url: link.href, prerelease: release.prerelease === true};
}

function validateEvidence(report, dryRun) {
  requireCondition(report?.hardware === 'not-tested' && Array.isArray(report.checks) &&
    report.checks.length > 0 && report.checks.every(check =>
      typeof check.name === 'string' && (check.status === 'pass' || check.status === 'not-tested')),
    'The Test Lab report is missing, invalid, or contains a failed check.');
  const passed = report.checks.filter(check => check.status === 'pass');
  const verificationNames = ['Release metadata', 'APK download', 'SHA-256 checksum', 'APK archive'];
  const verified = verificationNames.every(name => passed.some(check => check.name === name));
  const runId = process.env.GITHUB_RUN_ID || '';
  if (!dryRun) {
    requireCondition(process.env.GITHUB_ACTIONS === 'true' && /^\d+$/.test(runId) &&
      report.sourceRun === 'https://github.com/' + REPOSITORY + '/actions/runs/' + runId,
      'Live notification blocked: the check report must come from this Actions run.');
  }
  // Offline fixtures can be inspected in dry-run mode but never trigger a real notice.
  requireCondition(dryRun || verified, 'Live notification blocked: release metadata, APK download, checksum and APK archive verification are required.');
  return verified;
}

async function main() {
  const args = process.argv.slice(2);
  requireCondition(args.length === 0 || (args.length === 1 && args[0] === '--dry-run'),
    'Usage: node gamexos-portal/scripts/announce.mjs [--dry-run]');
  const dryRun = args[0] === '--dry-run';
  const token = process.env.TELEGRAM_BOT_TOKEN || '';
  if (!dryRun && !token) {
    console.log('Telegram announcement skipped: TELEGRAM_BOT_TOKEN is not configured.');
    return;
  }

  const repository = safeRepository(process.env.GITHUB_REPOSITORY);
  const sha = process.env.GITHUB_SHA || '';
  requireCondition(/^[a-f0-9]{40}$/i.test(sha), 'GITHUB_SHA must be a 40-character commit SHA.');
  const site = safeSiteUrl(process.env.GAME_XOS_SITE_URL);
  const data = await readJson('updates.json');
  const release = releaseFrom(data);
  const tabletTag = 'gamexos-tablet-pc-preview-3';
  const tabletUrl = 'https://github.com/' + REPOSITORY + '/releases/tag/' + tabletTag;
  const requiredAssets = ["GameXOS-PC-Desktop.apk","GameXOS-Device-Tools.apk","GameXOS-PC-bootanimation.zip","GameXOS-PC-Android-Product-Layer.zip","GameXOS-PC-Companion-Apps.zip","GameXOS-PC-Original-System-Layer.img.gz","GameXOS-PC-System-Builder.zip","GameXOS-PC-System-Candidate-info.json","SHA256SUMS.sha256"];
  const tablet = data.releases?.find(r => r.tag === tabletTag && r.url === tabletUrl && r.prerelease === true && requiredAssets.every(name => r.assets?.some(a => a.name === name && a.url === 'https://github.com/' + REPOSITORY + '/releases/download/' + tabletTag + '/' + name && Number.isSafeInteger(a.size) && a.size > 0)));
  const verified = validateEvidence(await readJson('test-report.json'), dryRun);
  const commit = 'https://github.com/' + repository + '/commit/' + sha;
  const status = verified ? 'APK archive and published checksum verified.' :
    'Offline preview only; release verification not performed.';
  const message = tablet ? [
    'GameXOS PC — Open Edition System Preview 3',
    '',
    'Actual offline LineageOS-based Android 17 system candidate verified. Original compact desktop, input detection, 10 distinctive companion apps, original ext4 additions, builder and candidate report published. The full base image is not redistributed or registered for tablet boot.',
    '16 exact OneOS Galaxy Tab candidates including A9 Wi-Fi and cellular; all remain experimental. Original ColorOS apps are preserved. Native DeX and physical boot/animation playback are not verified.',
    'Downloads and published checksums: ' + tabletUrl,
    'Manager: ' + release.url,
    'Source: ' + commit,
  ].join('\n') : [
    'GameXOS Portal update',
    '',
    'Explore Downloads, Update Center, Test Lab, Bug Reporter, DevLog and Wiki in one place.',
    '',
    'Latest manager: ' + release.name + (release.prerelease ? ' (experimental)' : ''),
    status,
    'Physical-device testing is not verified.',
    'Source: ' + commit,
  ].join('\n');
  const payload = {
    chat_id: CHAT_ID,
    text: message,
    link_preview_options: {is_disabled: true},
    reply_markup: {inline_keyboard: [
      [{text: 'Open GameXOS Portal', url: site}],
      [{text: tablet ? 'Tablet preview downloads' : 'Manager release', url: tablet ? tabletUrl : release.url}],
    ]},
  };

  if (dryRun) {
    // The payload never contains a bot token or private user details.
    console.log(JSON.stringify(payload, null, 2));
    return;
  }

  requireCondition(/^\d+:[A-Za-z0-9_-]+$/.test(token), 'Invalid Telegram token format.');
  let response;
  try {
    response = await fetch('https://api.telegram.org/bot' + token + '/sendMessage', {
      method: 'POST',
      redirect: 'error',
      headers: {'content-type': 'application/json'},
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(20_000),
    });
  } catch {
    // Fetch errors can contain a URL, which would expose the token.
    throw new SafeError('Telegram announcement failed: network error or timeout.');
  }
  if (!response.ok) {
    // Do not include the response body, URL, request headers or token in logs.
    throw new SafeError('Telegram announcement rejected: HTTP ' + response.status + '.');
  }
  let result;
  try { result = await response.json(); } catch { throw new SafeError('Telegram returned an invalid response.'); }
  requireCondition(result?.ok === true && Number.isInteger(result?.result?.message_id),
    'Telegram did not confirm announcement delivery.');
  console.log('Telegram deployment announcement delivered.');
}

main().catch(error => {
  console.error(error instanceof SafeError ? error.message : 'Telegram announcement failed unexpectedly.');
  process.exitCode = 1;
});
