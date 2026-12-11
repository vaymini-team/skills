import unittest
from validate_cleanup import validate as strict_validate, PRODUCTION, TEMP_ROOT, REMOVE
from validate_run_plan import digest
T='2026-11-28T01:00:00Z';U='2026-11-28T01:01:00Z'
def ledger():
    return dict(schema=2,run_id='run-1',plan_digest='b'*64,inventory_evidence='fixture independent inventory',protected_paths=[PRODUCTION,r'C:\test-install'],resources=[dict(id='worktree-1',kind='worktree',locator=TEMP_ROOT+r'\run-1\worktree-1',run_id='run-1',wave=1,ticket=21,owner='agent-1',created_at=T,repository='vaymini-team/VayMini-Agent-Notifier-test-Sandbox',head='a'*40,evidence='fixture creation')],required_checkpoints=[dict(id=k,boundary=k,wave=None if k=='run' else 1,ticket=21 if k in ('test','ticket') else None,evidence='fixture observation') for k in ('test','ticket','wave','run')])
def item():return dict(id='worktree-1',disposition='removed',completed_at=U,evidence='fixture removal',**{k:True for k in REMOVE})
def record(l=None):
    l=l or ledger()
    return dict(schema=2,run_id=l['run_id'],ledger_digest=digest(l),resources=[item()],checkpoints=[dict(id=c['id'],completed_at=U,evidence='fixture closeout') for c in l['required_checkpoints']],final_evidence={k:'fixture observation' for k in ('inventory_reconciled','production_untouched','dispatch_paused','pending_attempts_reconciled','leases_reconciled')})
def validate(r):return strict_validate(r,ledger())
class CleanupTests(unittest.TestCase):
    def test_valid(self):self.assertFalse(validate(record()))
    def test_missing_checkpoint(self):r=record();r['checkpoints'].pop();self.assertTrue(validate(r))
    def test_active(self):r=record();r['resources'][0]['inactive_verified']=False;self.assertTrue(validate(r))
    def test_protected(self):r=record();r['resources'][0]['protected_overlap_excluded']=False;self.assertTrue(validate(r))
    def test_unpublished(self):r=record();r['resources'][0]['valuable_work_preserved']=False;self.assertTrue(validate(r))
    def test_unverified_result(self):r=record();r['resources'][0]['result_verified']=False;self.assertTrue(validate(r))
    def test_duplicate(self):r=record();r['resources'].append(item());self.assertTrue(validate(r))
    def test_retained(self):
        r=record();r['resources']=[dict(id='worktree-1',disposition='retained-diagnostic',completed_at=U,evidence='fixture',retention_authorized=True,isolated_verified=True,reason='diagnostic',owner='agent',review_condition='after diagnosis')];self.assertFalse(validate(r));r['resources'][0]['isolated_verified']=False;self.assertTrue(validate(r))
    def test_held(self):r=record();r['resources'][0]['disposition']='held';self.assertTrue(validate(r))
    def test_unsafe_run(self):
        for k in record()['final_evidence']:
            r=record();r['final_evidence'][k]=False;self.assertTrue(validate(r))
    def test_missing_evidence(self):r=record();del r['resources'][0]['evidence'];self.assertTrue(validate(r))
    def test_non_object(self):self.assertTrue(validate([]))
