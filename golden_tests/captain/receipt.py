import json,os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import judge_checks, IDS, expected
n=json.loads(os.environ['CHECKS']);parts=os.environ['BRANCH'].split('/')
case=parts[-1];slot=n['budget']['outputs'].get('slot');ids=IDS.get(case,[])
outputs=n.get('verify',{}).get('outputs',{})
observed=[i for i in outputs.get('passed_ids','').split(',') if i]
required=[n.get(k,{}).get('result') for k in ('budget','verify')]
if case=='file-a':required.append(outputs.get('db'))
ok=judge_checks(required) and bool(ids) and observed==ids
# On a failed second check the job stops even if the failure was infrastructure.
if not ok:
    if n['budget']['result']!='success':verdict='FAIL: budget did not admit verification; see repair-budget'
    elif outputs.get('mismatch')!='yes':verdict='FAIL: incomplete or unavailable verification; task BLOCKED, no automatic retry'
    elif slot=='2':verdict='Failed after one repair'
    else:verdict='FAIL: see assertion record before allowing any repair'
elif case in ('file-a','file-x','best-ad'):verdict=expected(case)
elif case=='benzi':verdict='PASS: eight Benzi cases'
else:verdict='FAIL: impossible success';ok=False
result={'job_id':parts[1] if len(parts)==3 else None,'case':case,'attempt':slot,
        'candidate_sha':os.environ['SHA'],'rule_sha':os.environ['BASE'],
        'required_test_ids':ids,'passed_test_ids':observed if ok else [],'verdict':verdict,
        'run':f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"}
out=json.dumps(result,sort_keys=True)
print(out)
with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f: print('```json\n'+out+'\n```',file=f)
sys.exit(0 if ok else 1)
