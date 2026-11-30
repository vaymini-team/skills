import unittest
from dataclasses import replace
from controller.standing_authority import StandingGrant, resolve, FULL, DEV, TEST
from controller.branch_policy import dev_write, deploy, closure, assignment_complete
from controller.lifecycle_policy import transition
from test_governance import BASE, TEST as TEST_G, APPROVED, PROD, ALIGNED, CLOSED, CAND, prom

G=StandingGrant('grant-1',BASE.repository,BASE.ticket,BASE.owner,BASE.policy_digest,'FULL',FULL,True,'STANDING','sample-prod',frozenset(CAND.tickets))

def resolved(g=APPROVED,grant=G,**kwargs):
    return resolve(g,grant,**({'host_permitted':FULL,'policy_permitted':FULL,'release_conditions_verified':True}|kwargs))

class StandingTests(unittest.TestCase):
    def test_commit_from_assignment(self):
        v,g=resolved(replace(BASE,permissions=frozenset())); self.assertTrue(v.allowed); self.assertTrue(dev_write(g,'sample-dev','commit').allowed)
    def test_merge_from_assignment(self):
        _,g=resolved(replace(BASE,permissions=frozenset())); self.assertTrue(dev_write(g,'sample-dev','merge').allowed)
    def test_test_promotion(self):
        _,g=resolved(BASE); self.assertTrue(prom(g))
    def test_standing_promotion_without_manual_approval(self):
        _,g=resolved(replace(APPROVED,approval_current=False,approval_candidate=None,approval_target=None)); self.assertTrue(prom(g,'sample-test','sample-prod'))
    def test_standing_transition(self):
        _,g=resolved(replace(APPROVED,approval_current=False,refs={**APPROVED.refs,'sample-prod':CAND.revision})); self.assertTrue(transition(g,'PROD').allowed)
    def test_standing_deploy(self):
        _,g=resolved(replace(PROD,approval_current=False)); self.assertTrue(deploy(g).allowed)
    def test_standing_closure(self):
        _,g=resolved(replace(ALIGNED,approval_current=False)); self.assertTrue(closure(g).allowed)
    def test_standing_closed_completion(self):
        _,g=resolved(replace(CLOSED,approval_current=False)); self.assertTrue(assignment_complete(g).allowed)
    def test_no_candidate_conditions(self):
        _,g=resolved(release_conditions_verified=False); self.assertFalse(prom(g,'sample-test','sample-prod'))
    def test_missing_review(self):
        _,g=resolved(replace(APPROVED,review_coverage_verified=False)); self.assertFalse(g.approval_current)
    def test_missing_test(self):
        _,g=resolved(replace(APPROVED,test_verified=False)); self.assertFalse(g.approval_current)
    def test_unapproved_bundled_ticket(self):
        _,g=resolved(grant=replace(G,eligible_tickets=frozenset({BASE.ticket}))); self.assertFalse(g.approval_current)
    def test_wrong_release_target(self):
        _,g=resolved(grant=replace(G,release_target='elsewhere')); self.assertFalse(g.approval_current)
    def test_manual_stays_manual(self):
        _,g=resolved(replace(APPROVED,approval_current=False),replace(G,release_mode='MANUAL')); self.assertFalse(g.approval_current)
    def test_manual_valid_retained(self):
        _,g=resolved(APPROVED,replace(G,release_mode='MANUAL')); self.assertTrue(prom(g,'sample-test','sample-prod'))
    def test_revoke(self):
        v,g=resolved(grant=replace(G,current_verified=False)); self.assertFalse(v.allowed); self.assertFalse(g.permissions)
    def test_policy_changed(self):
        v,_=resolved(grant=replace(G,policy_digest='0'*64)); self.assertFalse(v.allowed)
    def test_other_ticket(self):
        v,_=resolved(grant=replace(G,ticket='other')); self.assertFalse(v.allowed)
    def test_other_repo(self):
        v,_=resolved(grant=replace(G,repository='other/repo')); self.assertFalse(v.allowed)
    def test_other_owner(self):
        v,_=resolved(grant=replace(G,owner='other')); self.assertFalse(v.allowed)
    def test_explicit_stop(self):
        v,_=resolved(replace(APPROVED,stopped=True)); self.assertFalse(v.allowed)
    def test_no_actual_authority(self):
        v,_=resolved(replace(APPROVED,authority_current=False)); self.assertFalse(v.allowed)
    def test_narrower_assignment(self):
        _,g=resolved(replace(BASE,boundary='DEV')); self.assertFalse('promote_test' in g.permissions); self.assertFalse(g.approval_current)
    def test_narrower_grant(self):
        _,g=resolved(grant=replace(G,boundary='TEST',operations=TEST)); self.assertFalse(g.approval_current); self.assertNotIn('deploy',g.permissions)
    def test_invalid_grant_boundary(self):
        v,_=resolved(grant=replace(G,boundary='DEV')); self.assertFalse(v.allowed)
    def test_host_denied(self):
        _,g=resolved(host_permitted=FULL-{'promote_prod'}); self.assertFalse(prom(g,'sample-test','sample-prod'))
    def test_policy_denied(self):
        _,g=resolved(policy_permitted=FULL-{'promote_prod'}); self.assertFalse(prom(g,'sample-test','sample-prod'))
    def test_destructive_scope_rejected(self):
        v,_=resolved(grant=replace(G,operations=FULL|{'force_push','delete_branch'})); self.assertFalse(v.allowed)
    def test_unknown_operation(self):
        v,_=resolved(replace(APPROVED,unknown_operation=True)); self.assertFalse(v.allowed)
    def test_missing_integration_owner(self):
        _,g=resolved(replace(BASE,integration_owner_current=False)); self.assertFalse(dev_write(g,'sample-dev','merge').allowed)
