import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PolicyDistributionTests(unittest.TestCase):
    def test_mutation_target_and_developer_choice(self):
        for name in ('SKILL.md', 'BROWSER-PROMPT.md', 'GLOBAL-DEVELOPMENT-POLICY.md'):
            with self.subTest(name=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                self.assertIn('75% mutation score', text)
                self.assertIn('developer selects', text)
                self.assertIn('Do not impose a universal test matrix', text)
                self.assertIn('Never report an unmet target as passed', text)

    def test_workspace_cleanup_safety(self):
        for name in ('SKILL.md', 'BROWSER-PROMPT.md', 'GLOBAL-DEVELOPMENT-POLICY.md'):
            with self.subTest(name=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                self.assertIn('Before declaring its ticket complete', text)
                self.assertIn('Remove only the agent', text)
                self.assertIn('no uncommitted or unique unmerged work would be lost', text)
                self.assertIn('do not force-remove', text)
                self.assertIn('record the cleanup debt', text)

    def test_unit_tests_and_test_cleanup(self):
        for name in ('SKILL.md', 'BROWSER-PROMPT.md', 'GLOBAL-DEVELOPMENT-POLICY.md'):
            with self.subTest(name=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                self.assertIn('Run relevant unit tests', text)
                self.assertIn('After each test run (including failure, cancellation or interruption)', text)
                self.assertIn('Preserve required logs, reports, failure evidence and shared resources', text)
