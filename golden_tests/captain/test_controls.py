import json,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from budget import admit,LIMIT
from verify import counts,compare,expected,judge_checks,Mismatch
class Gate(unittest.TestCase):
    def test_budget(self):
        old=dict(sha='s1',branch='job',case='benzi')
        for records,incoming,event,failed,reserve,outcome in [
            ([], 's1','opened',False,True,1),([old],'s2','synchronize',True,True,2),
            ([old,old],'s3','synchronize',True,True,LIMIT),
            ([old],'s1','synchronize',True,True,'duplicate'),
            ([old],'s2','synchronize',False,True,'no completed'),
            ([], 's1','opened',False,False,'already claimed'),
            ([], 's2','synchronize',True,True,'first event absent'),
            ([dict(old,branch='other')],'s2','synchronize',True,True,'rebound'),
            ([dict(old,case='best-ad')],'s2','synchronize',True,True,'no completed')]:
            with self.subTest(outcome=outcome):
                fn=lambda:admit('job',incoming,records,event,'r',lambda _:failed,lambda *_:reserve)
                if isinstance(outcome,int):self.assertEqual(fn(),outcome)
                else:
                    with self.assertRaisesRegex(ValueError,outcome):fn()
    def test_a(self):
        self.assertEqual(compare('file-a',{'status':'NO_DEFECT','change':'none','commission_owed_cents':35000})['change'],'none')
    def test_x(self):
        self.assertEqual(expected('file-x'),{'status':'HOLD','missing':'file-x-export.csv'})
        with self.assertRaises(Mismatch):compare('file-x',dict(expected('file-x'),total=0))
    def test_truth(self):
        self.assertEqual(counts(),dict(responses=42,unique=36,repeats=6,spend_cents=34020,cents_per_unique=945))
        for bad in [{'winner':'tie'},{'standing_rule_created':True},{'per_ad':{'A':12,'B':16,'C':12}}]:
            value=expected('best-ad');value['after_one_off'].update(bad)
            with self.assertRaises(Mismatch):compare('best-ad',value)
    def test_required(self):
        for v in ('neutral','skipped','failure','cancelled',None):
            self.assertFalse(judge_checks(['success',v]))
        self.assertFalse(judge_checks([]));self.assertTrue(judge_checks(['success','success']))
if __name__=='__main__':unittest.main()
