// Shared public Actions status model; no credentials or account data in snapshots.
export const REPOSITORY = 'GameXOS/OneiOS';
export const BRANCH = 'port/gamexos-dual-preview';
export const RUNS_URL = `https://api.github.com/repos/${REPOSITORY}/actions/runs?branch=${encodeURIComponent(BRANCH)}&per_page=100`;
export const WORKFLOWS = [
  {key:'portal', title:'Release Center', file:'gamexos-portal.yml'},
  {key:'manager', title:'GameXOS Manager', file:'gamexos-dual.yml'},
  {key:'pc', title:'GameXOS PC Desktop + Device Tools', file:'gamexos-tablet-pc.yml'},
];
const resultStates = new Set(['success','failure','cancelled','timed_out','action_required','neutral','skipped','stale','startup_failure']);
const activeStates = new Set(['queued','in_progress','waiting','requested','pending']);
export function emptyStatus(source='offline') {
  return {repository:REPOSITORY,branch:BRANCH,checkedAt:null,source,services:WORKFLOWS.map(w=>({key:w.key,state:'unknown',run:null}))};
}
function iso(value) {return typeof value==='string'&&Number.isFinite(Date.parse(value));}
export function normalizeRuns(raw, checkedAt=new Date().toISOString()) {
  if (!Array.isArray(raw?.workflow_runs) || !iso(checkedAt)) throw new Error('Invalid Actions response');
  const services = WORKFLOWS.map(w=>{
    const row = raw.workflow_runs.filter(r=>typeof r?.path==='string'&&r.path.split('@')[0]===`.github/workflows/${w.file}` && r.head_branch===BRANCH && Number.isSafeInteger(r.id)&&r.id>0&&iso(r.created_at)&&iso(r.updated_at))
      .sort((a,b)=>Date.parse(b.created_at)-Date.parse(a.created_at)||b.id-a.id)[0];
    if(!row) return {key:w.key,state:'unknown',run:null};
    const state = row.status==='completed' ? (resultStates.has(row.conclusion)?row.conclusion:'unknown') : (activeStates.has(row.status)?row.status:'unknown');
    return {key:w.key,state,run:{id:row.id,url:`https://github.com/${REPOSITORY}/actions/runs/${row.id}`,createdAt:row.created_at,updatedAt:row.updated_at}};
  });
  return {repository:REPOSITORY,branch:BRANCH,checkedAt,source:'github-actions',services};
}
export function validateStatus(s) {
  if(s?.repository!==REPOSITORY||s.branch!==BRANCH||!['offline','unavailable','github-actions'].includes(s.source)||!Array.isArray(s.services)||s.services.length!==WORKFLOWS.length) throw new Error('Invalid status data');
  if(s.source==='github-actions'?!iso(s.checkedAt):s.checkedAt!==null) throw new Error('Invalid status timestamp');
  for(const [i,item] of s.services.entries()) {
    if(item.key!==WORKFLOWS[i].key||(!resultStates.has(item.state)&&!activeStates.has(item.state)&&item.state!=='unknown')) throw new Error('Invalid status service');
    if(item.run!==null) {
      const r=item.run;
      if(s.source!=='github-actions'||!Number.isSafeInteger(r?.id)||r.id<1||r.url!==`https://github.com/${REPOSITORY}/actions/runs/${r.id}`||!iso(r.createdAt)||!iso(r.updatedAt)) throw new Error('Invalid status run');
    } else if(item.state!=='unknown') throw new Error('Missing status run');
  }
  return s;
}
export async function fetchStatus({token,signal}={}) {
  const response=await fetch(RUNS_URL,{headers:{Accept:'application/vnd.github+json',...(token?{Authorization:`Bearer ${token}`}:{})},credentials:'omit',redirect:'error',signal:signal??AbortSignal.timeout(15000),cache:'no-store'});
  if(!response.ok) throw new Error(`GitHub status HTTP ${response.status}`);
  return validateStatus(normalizeRuns(await response.json()));
}
