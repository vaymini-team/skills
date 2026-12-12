import unittest
from dataclasses import replace
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import Mock
from controller.completion_quality import ReducedClosure, reduced_closure_valid, plan_reduced_close
from controller.continuous_run import Tick, run_slice, after_verified_close
from controller.compact_output import page_file
from controller.delivery_progress import ClosureReceipt, closure_breakdown
from controller.execution import ExecutionDecision, queue_gate, dispatch_one, execute_cycle
from test_delivery_v18 import A,Q,B,C
from test_governance import ALIGNED
from test_execution_v20 import adapter

G=replace(ALIGNED,stage='TEST')
O=ReducedClosure(A.repository,A.ticket,G.candidate.revision,('source','live'),('source',),('live',),'owner:approved','issue:debt','owner',True,True,True,True,True,True)

class ReducedTests(unittest.TestCase):
    def test_valid(self): self.assertTrue(reduced_closure_valid(O,A.repository,A.ticket))
    def test_no_approval(self): self.assertFalse(reduced_closure_valid(replace(O,exact_owner_approval=False),A.repository,A.ticket))
    def test_no_open_debt(self): self.assertFalse(reduced_closure_valid(replace(O,debt_open_verified=False),A.repository,A.ticket))
    def test_missing_criteria(self): self.assertFalse(reduced_closure_valid(replace(O,original_ids=('source','live','native')),A.repository,A.ticket))
    def test_original_ledger_not_rewritten(self): self.assertFalse(reduced_closure_valid(O,A.repository,A.ticket,original_ids=('source','live','native')))
    def test_foreign_candidate(self): self.assertFalse(reduced_closure_valid(O,A.repository,A.ticket,'0'*40))
    def test_wrong_ticket(self): self.assertFalse(reduced_closure_valid(O,A.repository,'other'))
    def test_no_owner(self): self.assertFalse(reduced_closure_valid(replace(O,debt_owner=''),A.repository,A.ticket))
    def test_no_scope_approval(self): self.assertEqual(plan_reduced_close(G,O,original_ids=O.original_ids).action,'RECONCILE_REDUCED_SCOPE')
    def test_stop(self): self.assertEqual(plan_reduced_close(replace(G,stopped=True),O,original_ids=O.original_ids,assignment_verified=True).action,'STOP')
    def test_explicit_reduced_close(self): self.assertEqual(plan_reduced_close(G,O,original_ids=O.original_ids,assignment_verified=True).action,'CLOSE_REDUCED_SCOPE')
    def test_direct_reduced_without_evidence(self):
        a=adapter(); self.assertEqual(dispatch_one(a,ExecutionDecision('CLOSE_REDUCED_SCOPE',repository=A.repository,ticket=A.ticket)).action,'RECONCILE_REDUCED_SCOPE'); a.execute_allowed.assert_not_called()
    def test_reduced_not_full(self): self.assertEqual(queue_gate(replace(Q,items=(replace(A,closure_kind='REDUCED',reduced_closure=O),))).action,'RECONCILE_REMAINING_REQUIREMENTS')
    def test_unknown_closure(self): self.assertEqual(queue_gate(replace(Q,items=(replace(A,closure_kind='UNKNOWN'),))).action,'RECONCILE_REDUCED_SCOPE')
    def test_valid_reduced_continues(self):
        b=replace(B,closed_verified=False,issue_closed=False,board_closed=False,stage='TEST')
        q=replace(Q,assignment=replace(Q.assignment,tickets=Q.assignment.tickets+((b.repository,b.ticket),)),items=(replace(A,closure_kind='REDUCED',reduced_closure=O),b))
        d=after_verified_close(q,A.repository,A.ticket); self.assertEqual((d.action,d.ticket,d.source_ticket),('CLAIM_NEXT',b.ticket,A.ticket))
    def test_selector_refresh(self):
        self.assertEqual(queue_gate(replace(Q,selector_scoped=True)).action,'RECONCILE_QUEUE')
        self.assertEqual(queue_gate(replace(Q,selector_scoped=True,selector_matches=((A.repository,'new'),))).action,'RECONCILE_QUEUE')
        self.assertEqual(queue_gate(replace(Q,selector_scoped=True,selector_matches=())).action,'GOAL_COMPLETE')
    def test_attribution(self):
        x=ClosureReceipt('r','1','task','agent','op1',True,True,True,True,closure_kind="FULL")
        y=replace(x,ticket='2',operation_id='op2',closure_kind='REDUCED')
        keys=[('r','1'),('r','2'),('r','3')]
        self.assertEqual(closure_breakdown(keys,[],keys,[x,y],assignment_id='task',actor='agent'),(1,1,1))
        self.assertEqual(closure_breakdown(keys,[],keys,[x,y,replace(x,operation_id='op3',closure_kind='REDUCED')],assignment_id='task',actor='agent'),(0,1,2))

class ContinuationTests(unittest.TestCase):
    def test_sequence(self):
        a=adapter(); from controller.execution_boundary import FullClosure, OriginalRequirements, BoardClosure; proof=FullClosure(ALIGNED,('B',),('B',),True); close=ExecutionDecision('CLOSE_TICKET',repository=ALIGNED.repository,ticket=ALIGNED.ticket,candidate=ALIGNED.candidate,closure_evidence=proof); a.read_full_closure_evidence.return_value=proof; a.read_original_requirements.return_value=OriginalRequirements(ALIGNED.repository,ALIGNED.ticket,('B',),'source',True); a.plan_tick.side_effect=[Tick(close),Tick(replace(close,action='SET_CLOSED_STATUS',closure_evidence=BoardClosure(proof,True,True)))]+[Tick(ExecutionDecision(n)) for n in ('CLAIM_NEXT','RUN_REQUIRED_CHECKS')]+[Tick(queue_gate(Q))]; a.read_board_closure_evidence.return_value=BoardClosure(proof,True,True); a.read_completion_evidence.return_value=Q; from controller.operational_debt import OperationalDebt; a.read_operational_debt.return_value=OperationalDebt('task',True,workspace_inventory_verified=True,independent_work_remaining=False)
        r=run_slice(a); self.assertEqual((r.action,r.ticks,r.may_finish),('GOAL_COMPLETE',5,True)); self.assertEqual(a.execute_allowed.call_count,4); self.assertEqual(a.persist_tick.call_count,5)
    def test_slice_yield_not_completion(self):
        a=adapter(); a.plan_tick.return_value=Tick(ExecutionDecision('RUN_REQUIRED_CHECKS')); r=run_slice(a,max_ticks=2)
        self.assertEqual((r.action,r.may_finish),('YIELD_CONTINUE',False))
    def test_uncertain_not_repeated(self):
        a=adapter(); a.plan_tick.return_value=Tick(ExecutionDecision('RECONCILE')); a.verify_effect.return_value=False
        r=run_slice(a); self.assertEqual((r.action,r.may_finish),('RECONCILE',False)); self.assertEqual(a.execute_allowed.call_count,1)
    def test_local_complete_not_global(self):
        a=adapter(); a.plan_tick.return_value=Tick(ExecutionDecision('COMPLETE')); self.assertFalse(run_slice(a).may_finish)
    def test_final_slack_event(self):
        a=adapter(); execute_cycle(a,ExecutionDecision('GOAL_COMPLETE'),cadence=replace(C,pending_lifecycle_event='closed:1'))
        a.enqueue_notification.assert_called_once(); self.assertEqual(a.enqueue_notification.call_args.args[0],'POST_SLACK_LIFECYCLE')
    def test_no_slack_at_stop(self):
        a=adapter(); execute_cycle(a,ExecutionDecision('STOP'),cadence=replace(C,pending_lifecycle_event='closed:1')); a.enqueue_notification.assert_not_called()

class CompactTests(unittest.TestCase):
    def test_unicode_pages(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'log.txt'; raw='abc\n日本語🙂'*900; p.write_bytes(raw.encode('utf-8')); offset=0; chunks=[]
            for _ in range(len(raw)+1):
                r=page_file(p,offset,100); self.assertLessEqual(r['payload_bytes'],100); chunks.append(r['text']); next_offset=r['next_offset']
                if next_offset is None: break
                self.assertGreater(next_offset,offset); offset=next_offset
            else: self.fail('paging did not terminate')
            self.assertEqual(''.join(chunks),raw)
    def test_crlf_and_unicode_byte_boundaries(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'log.txt'; raw='a\r\n日本語🙂\r\n'; p.write_bytes(raw.encode('utf-8')); offset=0; chunks=[]
            for _ in range(len(raw)+1):
                r=page_file(p,offset,4); chunks.append(r['text']); self.assertLessEqual(r['payload_bytes'],4)
                if r['next_offset'] is None: break
                self.assertGreater(r['next_offset'],offset); offset=r['next_offset']
            else: self.fail('paging did not terminate')
            self.assertEqual(''.join(chunks),raw)
    def test_invalid_offset(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'log.txt'; p.write_text('x'); self.assertRaises(ValueError,page_file,p,100)
