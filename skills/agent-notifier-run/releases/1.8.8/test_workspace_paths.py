import unittest
from validate_cleanup import TEMP_ROOT, PRODUCTION, temporary_path_allowed, validate_ledger
from test_cleanup import ledger

class WorkspacePaths(unittest.TestCase):
    def test_child(self): self.assertTrue(temporary_path_allowed(TEMP_ROOT+r'\run-1\file.txt'))
    def test_case_and_slashes(self): self.assertTrue(temporary_path_allowed((TEMP_ROOT+r'\run-1').upper().replace('\\','/')))
    def test_root(self): self.assertFalse(temporary_path_allowed(TEMP_ROOT))
    def test_sibling_prefix(self): self.assertFalse(temporary_path_allowed(TEMP_ROOT+r'-other\file'))
    def test_production(self): self.assertFalse(temporary_path_allowed(PRODUCTION+r'\scratch'))
    def test_other_root(self): self.assertFalse(temporary_path_allowed(r'C:\temp\file'))
    def test_traversal(self): self.assertFalse(temporary_path_allowed(TEMP_ROOT+r'\..\agent-notifier\x'))
    def test_device(self): self.assertFalse(temporary_path_allowed(TEMP_ROOT+r'\NUL.txt'))
    def test_ledger_outside_root(self):
        l=ledger();l['resources'][0]['locator']=r'C:\temp\worktree'
        self.assertIn('disposable path must be strictly inside the fixed temporary workspace',validate_ledger(l))
    def test_ledger_root(self):
        l=ledger();l['resources'][0]['locator']=TEMP_ROOT
        self.assertTrue(validate_ledger(l))
    def test_retained_evidence_overlap(self):
        l=ledger();l['protected_paths'].append(TEMP_ROOT+r'\run-1\worktree-1\evidence')
        self.assertIn('protected path overlap',validate_ledger(l))
