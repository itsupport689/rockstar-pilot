"""Run the actual receipt command against good, missing, skipped and terminal synthetic jobs."""
import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import IDS
HERE=Path(__file__).resolve().parent
class Receipts(unittest.TestCase):
    def receipt(self,case,verify='success',budget='success',slot='1',**over):
        outputs={'passed_ids':','.join(IDS[case]),'db':'success','mismatch':''}|over
        checks={'budget':{'result':budget,'outputs':{'slot':slot}},'verify':{'result':verify,'outputs':outputs}}
        with tempfile.TemporaryDirectory() as d:
            env=dict(os.environ,CHECKS=json.dumps(checks),BRANCH='jobs/demo/'+case,SHA='c'*40,BASE='b'*40,
                     GITHUB_REPOSITORY='synthetic/pilot',GITHUB_RUN_ID='123',GITHUB_STEP_SUMMARY=d+'/summary')
            cp=subprocess.run([sys.executable,'-IB',str(HERE/'receipt.py')],env=env,capture_output=True,text=True)
            return cp.returncode,json.loads(cp.stdout)
    def test_model_cannot_turn_held_into_pass(self):
        for case in ('file-x','best-ad'):
            status,r=self.receipt(case)
            self.assertEqual((status,r['verdict']['status']),(0,'HOLD'))
    def test_incomplete_receipt_fails(self):
        for kwargs in ({'verify':'neutral'},{'budget':'skipped'},{'passed_ids':''},{'db':'skipped'},{'verify':'cancelled'}):
            with self.subTest(kwargs=kwargs):
                s,r=self.receipt('file-a',**kwargs);self.assertNotEqual(s,0);self.assertFalse(r['passed_test_ids'])
    def test_candidate_version_and_terminal_failure(self):
        s,r=self.receipt('file-a');self.assertEqual(s,0);self.assertNotEqual(r['candidate_sha'],r['rule_sha'])
        s,r=self.receipt('unfixable',verify='failure',slot='2',mismatch='yes',passed_ids='')
        self.assertNotEqual(s,0);self.assertEqual(r['verdict'],'Failed after one repair')
if __name__=='__main__':unittest.main()
