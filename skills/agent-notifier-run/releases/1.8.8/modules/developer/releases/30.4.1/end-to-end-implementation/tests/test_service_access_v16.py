import unittest
from controller.service_access import allowed


class TestStandingServiceApproval(unittest.TestCase):
    def check(self, service='github', **overrides):
        opts = dict(in_scope=True, destination_verified=True,
                    host_permitted=True, policy_permitted=True)
        opts.update(overrides)
        return allowed(service, **opts)

    def test_github_read(self): self.assertTrue(self.check())
    def test_slack_read(self): self.assertTrue(self.check('Slack'))
    def test_github_scoped_write(self):
        self.assertTrue(self.check(write=True, read_only=False, operation_authorized=True))
    def test_slack_scoped_coordination(self):
        self.assertTrue(self.check('slack', write=True, read_only=False, operation_authorized=True))
    def test_read_only(self):
        self.assertFalse(self.check(write=True, operation_authorized=True))
    def test_unauthorized_write(self):
        self.assertFalse(self.check(write=True, read_only=False))
    def test_unrelated_scope(self): self.assertFalse(self.check(in_scope=False))
    def test_unknown_destination(self): self.assertFalse(self.check(destination_verified=False))
    def test_denied_host_access(self): self.assertFalse(self.check(host_permitted=False))
    def test_policy_gate(self): self.assertFalse(self.check(policy_permitted=False))
    def test_stopped(self): self.assertFalse(self.check(stopped=True))
    def test_other_service_not_granted(self): self.assertFalse(self.check('other'))
