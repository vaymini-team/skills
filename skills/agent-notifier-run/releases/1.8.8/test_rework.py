import copy,tempfile,unittest,json
from pathlib import Path
from test_run_plan import binding,valid
from test_assignment_contract import fixture
from validate_run_plan import digest
from run_state import initialize,checkpoint,save_new,validate,report

class ReworkTests(unittest.TestCase):
    def setUp(self):
        self.p=valid();self.b=binding();self.s=initialize(self.p,self.b)
        self.s['waves'][0]['capacity_observed']=dict(sessions=2,host_capacity=2,evidence='fixture')
        a=dict(fixture(),ticket=21,agent_id='a1',session_id='s1',run_plan_digest=digest(self.p))
        self.slot(self.s).update(issue_number=21,outcome='active',agent='a1',session='s1',stages={k:'original '+k for k in ('intake','ack','implementation','tests','commit','pr')},attempts_settled=True,test_checkpoint_ids=['test1'],assignment_record=dict(assignment=a,digest=digest(a)))
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'state.json';save_new(self.path,self.s)
        self.assertEqual(validate(self.s,self.p,self.b),[])
    def slot(self,s):return s['waves'][0]['slots'][0]
    def proposed(self):
        n=copy.deepcopy(self.s);n['revision']+=1;x=self.slot(n)
        x['stage_revisions']=[dict(previous_sha='1'*40,replacement_sha='2'*40,reason='verified fix',at='2026-11-28T10:00:00Z',superseded_stages={k:v for k,v in x['stages'].items() if k not in ('intake','ack')})]
        x['stages']={k:v for k,v in x['stages'].items() if k in ('intake','ack')};x['attempts_settled']=False
        return n
    def write(self,n):checkpoint(self.path,n,self.p,self.b)
    def test_rework_and_replace_receipts(self):
        n=self.proposed();self.write(n)
        self.assertEqual(report(n)['waves'][0]['stage_counts']['tests'],0)
        m=copy.deepcopy(n);m['revision']+=1;x=self.slot(m);x['stages'].update(implementation=dict(sha='2'*40,evidence='fresh implementation'),tests=dict(sha='2'*40,evidence='fresh tests'),commit=dict(sha='2'*40,evidence='new commit'));x['test_checkpoint_ids'].append('test2');self.write(m)
        self.assertEqual(report(m)['waves'][0]['stage_counts']['tests'],1)
        self.assertEqual(self.slot(json.loads(self.path.read_text()))['stage_revisions'][0]['superseded_stages']['tests'],'original tests')
        m['revision']+=1;self.slot(m)['stage_revisions'][0]['reason']='altered history'
        with self.assertRaises(ValueError):self.write(m)
    def test_stale_receipts_rejected(self):
        n=self.proposed();self.write(n);n['revision']+=1;self.slot(n)['stages']['implementation']=dict(sha='1'*40,evidence='old')
        with self.assertRaises(ValueError):self.write(n)
    def test_erased_evidence_rejected(self):
        n=self.proposed();self.slot(n)['stage_revisions'][0]['superseded_stages'].pop('pr')
        with self.assertRaises(ValueError):self.write(n)
    def test_revision_without_new_test_cleanup_rejected(self):
        n=self.proposed();self.write(n);n['revision']+=1;self.slot(n)['stages'].update(implementation=dict(sha='2'*40,evidence='new'),tests=dict(sha='2'*40,evidence='new'))
        with self.assertRaises(ValueError):self.write(n)
    def test_merged_cannot_reset(self):
        self.slot(self.s)['stages']['merge']='merged';self.path.write_text(json.dumps(self.s));n=self.proposed()
        with self.assertRaises(ValueError):self.write(n)
    def test_second_revision_preserves_chain(self):
        n=self.proposed();self.write(n);m=copy.deepcopy(n);m['revision']+=1;x=self.slot(m);x['stages']['implementation']=dict(sha='2'*40,evidence='new');x['attempts_settled']=True;self.write(m)
        r=copy.deepcopy(m);r['revision']+=1;x=self.slot(r);x['stage_revisions'].append(dict(previous_sha='2'*40,replacement_sha='3'*40,reason='second fix',at='2026-11-28T10:01:00Z',superseded_stages={'implementation':x['stages'].pop('implementation')}));x['attempts_settled']=False;self.write(r)
        self.assertEqual(len(self.slot(r)['stage_revisions']),2)
    def test_no_same_sha_rework(self):
        n=self.proposed();self.slot(n)['stage_revisions'][0]['replacement_sha']='1'*40
        with self.assertRaises(ValueError):self.write(n)
    def test_no_rework_unsettled_attempt(self):
        self.slot(self.s)['attempts_settled']=False;self.path.write_text(json.dumps(self.s));n=self.proposed()
        with self.assertRaises(ValueError):self.write(n)

    def retry(self, state=None, sha='1'*40):
        state=self.s if state is None else state
        n=copy.deepcopy(state);n['revision']+=1;x=self.slot(n)
        x.setdefault('stage_revisions',[]).append(dict(kind='test-retry',previous_sha=sha,replacement_sha=sha,reason='service recovered; same source',at='2026-11-28T10:02:00Z',superseded_stages={k:v for k,v in x['stages'].items() if k not in ('intake','ack')}))
        x['stages']={k:v for k,v in x['stages'].items() if k in ('intake','ack')};x['outcome']='active';x['attempts_settled']=False
        return n
    def fresh(self,n,sha='1'*40,evidence='new test run',cleanup='test2'):
        m=copy.deepcopy(n);m['revision']+=1;x=self.slot(m)
        x['stages'].update(implementation=dict(sha=sha,evidence='reverified same implementation'),tests=dict(sha=sha,evidence=evidence),commit=dict(sha=sha,evidence='reverified existing commit'))
        x['test_checkpoint_ids'].append(cleanup);x['attempts_settled']=True
        return m
    def test_same_sha_retry_preserves_evidence_and_reuses_commit(self):
        x=self.slot(self.s);x['outcome']='failed';x['hold_evidence']='service unavailable';self.path.write_text(json.dumps(self.s))
        n=self.retry();self.write(n);self.assertEqual(report(n)['waves'][0]['stage_counts']['tests'],0)
        m=self.fresh(n);self.write(m);self.assertEqual(report(m)['waves'][0]['stage_counts']['tests'],1)
        x=self.slot(json.loads(self.path.read_text()));self.assertEqual(x['stage_revisions'][0]['superseded_stages']['tests'],'original tests');self.assertEqual(x['stages']['commit']['sha'],'1'*40);self.assertEqual(x['test_checkpoint_ids'],['test1','test2'])
    def test_same_sha_retry_twice(self):
        n=self.retry();self.write(n);m=self.fresh(n);self.write(m)
        r=self.retry(m);self.write(r);q=self.fresh(r,evidence='third attempt',cleanup='test3');self.write(q)
        self.assertEqual(len(self.slot(q)['stage_revisions']),2)
    def test_retry_rejects_reused_evidence(self):
        n=self.retry();self.write(n)
        with self.assertRaisesRegex(ValueError,'fresh test evidence'):self.write(self.fresh(n,evidence='original tests'))
    def test_retry_rejects_missing_new_cleanup(self):
        n=self.retry();self.write(n);m=self.fresh(n);self.slot(m)['test_checkpoint_ids'].pop()
        with self.assertRaisesRegex(ValueError,'new cleanup checkpoint'):self.write(m)
    def test_retry_requires_same_sha(self):
        n=self.retry();self.slot(n)['stage_revisions'][0]['replacement_sha']='2'*40
        with self.assertRaises(ValueError):self.write(n)
    def test_retry_requires_prior_test(self):
        x=self.slot(self.s);x['stages']={k:v for k,v in x['stages'].items() if k in ('intake','ack','implementation')};self.path.write_text(json.dumps(self.s))
        with self.assertRaises(ValueError):self.write(self.retry())
    def test_retry_after_changed_candidate(self):
        n=self.proposed();self.write(n);m=self.fresh(n,sha='2'*40);self.write(m)
        r=self.retry(m,sha='2'*40);self.write(r);self.write(self.fresh(r,sha='2'*40,evidence='same SHA rerun',cleanup='test3'))
    def test_retry_cannot_change_existing_history(self):
        n=self.retry();self.write(n);m=self.fresh(n);self.slot(m)['stage_revisions'][0]['reason']='rewritten'
        with self.assertRaises(ValueError):self.write(m)
    def test_retry_cannot_reset_merged(self):
        self.slot(self.s)['stages']['merge']='merged';self.path.write_text(json.dumps(self.s))
        with self.assertRaises(ValueError):self.write(self.retry())
    def test_retry_cannot_reset_unsettled_attempt(self):
        self.slot(self.s)['attempts_settled']=False;self.path.write_text(json.dumps(self.s))
        with self.assertRaises(ValueError):self.write(self.retry())
    def test_retry_rejects_receipt_for_wrong_sha(self):
        n=self.retry();self.write(n)
        with self.assertRaises(ValueError):self.write(self.fresh(n,sha='2'*40))

    def return_to_original_sha(self):
        n=self.proposed();self.write(n);m=self.fresh(n,sha='2'*40,evidence='B test run');self.write(m)
        r=copy.deepcopy(m);r['revision']+=1;x=self.slot(r)
        x['stage_revisions'].append(dict(previous_sha='2'*40,replacement_sha='1'*40,reason='restore original candidate',at='2026-11-28T10:03:00Z',superseded_stages={k:v for k,v in x['stages'].items() if k not in ('intake','ack')}))
        x['stages']={k:v for k,v in x['stages'].items() if k in ('intake','ack')};x['attempts_settled']=False
        self.write(r);return r
    def test_return_to_sha_rejects_archived_rework_receipt(self):
        r=self.return_to_original_sha()
        with self.assertRaisesRegex(ValueError,'fresh test evidence'):self.write(self.fresh(r,evidence='original tests',cleanup='test3'))
    def test_retry_after_return_rejects_original_receipt(self):
        r=self.return_to_original_sha();m=self.fresh(r,evidence='new A test',cleanup='test3');self.write(m)
        q=self.retry(m);self.write(q)
        with self.assertRaisesRegex(ValueError,'fresh test evidence'):self.write(self.fresh(q,evidence='original tests',cleanup='test4'))
        self.write(self.fresh(q,evidence='another A test',cleanup='test4'))
    def test_retry_rejects_archived_cross_sha_receipt(self):
        r=self.return_to_original_sha();m=self.fresh(r,evidence='new A test',cleanup='test3');self.write(m)
        q=self.retry(m);self.write(q)
        with self.assertRaisesRegex(ValueError,'fresh test evidence'):self.write(self.fresh(q,evidence=' B test run ',cleanup='test4'))
    def test_existing_history_with_duplicate_receipt_is_invalid(self):
        r=self.return_to_original_sha();m=self.fresh(r,evidence='new A test',cleanup='test3');self.write(m)
        q=self.retry(m);self.write(q)
        self.slot(q)['stage_revisions'][-1]['superseded_stages']['tests']['evidence']='original tests'
        self.assertTrue(any('fresh test evidence' in e for e in validate(q,self.p,self.b)))
