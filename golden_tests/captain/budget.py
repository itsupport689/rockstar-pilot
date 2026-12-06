"""Trusted-base admission. The only writer in this workflow; never checks out candidate code."""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

LIMIT = 'FAILED after one repair — no further attempts'
CASES = ('file-a', 'file-x', 'benzi', 'unfixable', 'best-ad')
UUID = r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'

def admit(job, sha, previous, action, run_id, first_failed, reserve):
    # reserve() is atomic create-if-absent; no update/delete API exists here.
    if len(previous) >= 2:
        raise ValueError(LIMIT)
    if not previous:
        if action != 'opened':
            raise ValueError('HOLD: first event absent; do not reconstruct the counter')
        slot = 1
    else:
        origin = previous[0]
        if origin['branch'] != job or origin['sha'] == sha or action != 'synchronize':
            raise ValueError('HOLD: duplicate or rebound job')
        if origin['case'] not in ('benzi','unfixable') or not first_failed(origin):
            raise ValueError('HOLD: no completed, repairable failed check')
        slot = 2
    if not reserve(slot, run_id):
        raise ValueError('HOLD: attempt already claimed; do not run or retry')
    return slot

def api(path, body=None):
    url=f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    data=None if body is None else json.dumps(body).encode()
    req=urllib.request.Request(url,data,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=12) as r:
        return json.load(r)

def optional_ref(ref):
    try:return api('git/ref/tags/'+ref)
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
        return None

def main():
    event=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    pr=event['pull_request']; head=pr['head']; branch=head['ref']
    m=re.fullmatch('jobs/('+UUID+')/('+'|'.join(CASES)+')',branch)
    if not m:raise ValueError('HOLD: invalid pilot branch')
    jid,case=m.groups(); sha=head['sha']; run=os.environ['GITHUB_RUN_ID']
    repo=os.environ['GITHUB_REPOSITORY']; worker=os.environ.get('ALLOWED_FORK','')
    if not re.fullmatch(r'[0-9a-f]{40}',sha) or not re.fullmatch(r'[0-9]+',run):raise ValueError('bad revision')
    if head['repo']['full_name'] != worker or worker.lower()==repo.lower() or not head['repo']['fork'] or pr['base']['ref']!='main':
        raise ValueError('HOLD: an explicitly approved separate worker fork and main base are required')
    if os.environ['GITHUB_RUN_ATTEMPT']!='1':raise ValueError('HOLD: manual/workflow reruns are not new attempts')
    def name(slot):return f'rvg-budget/{jid}/{slot}'
    prev=[]
    for slot in (1,2):
        ref=optional_ref(name(slot))
        if ref:
            if slot!=len(prev)+1:raise ValueError('HOLD: damaged ledger')
            tag=api('git/tags/'+ref['object']['sha'])
            item=json.loads(tag['message'])
            if item['sha']!=tag['object']['sha'] or item['pr']!=pr['number'] or item['base']!=pr['base']['sha']:
                raise ValueError('HOLD: job rebound to a different PR or rule revision')
            prev.append(item)
    def first_failed(old):
        result=api(f"actions/runs/{old['run']}/attempts/1/jobs?per_page=100")
        jobs=result['jobs']
        if len(jobs)!=result['total_count']:return False
        # A test assertion (not a startup/timeout/permission failure) is necessary.
        steps=[s for j in jobs if j['name']=='pilot-verify' and j['conclusion']=='failure' for s in j['steps'] if s['name']=='Assert candidate']
        return len(steps)==1 and steps[0]['conclusion']=='failure' and any(
            j['name']=='pilot-verify' and any(s['name']=='Repairable assertion recorded' and s['conclusion']=='success' for s in j['steps']) for j in jobs)
    def reserve(slot, run_id):
        item=dict(branch=branch,case=case,sha=sha,base=pr['base']['sha'],pr=pr['number'],run=run_id)
        obj=api('git/tags',{'tag':name(slot),'message':json.dumps(item,sort_keys=True),'object':sha,'type':'commit'})
        try:api('git/refs',{'ref':'refs/tags/'+name(slot),'sha':obj['sha']})
        except urllib.error.HTTPError as e:
            if e.code in (409,422):return False
            raise
        return True
    n=admit(branch,sha,prev,event['action'],run,first_failed,reserve)
    print(f'RESERVED job={jid} slot={n} candidate={sha} test=REPAIR-BUDGET')
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        for k,v in dict(slot=n,job=jid,case=case,sha=sha).items():print(f'{k}={v}',file=f)

if __name__=='__main__':main()
