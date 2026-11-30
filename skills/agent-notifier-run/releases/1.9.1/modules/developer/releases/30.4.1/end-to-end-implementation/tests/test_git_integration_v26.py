"""Real local Git integration fixture: temporary bare remote and two clones only."""
import shutil, subprocess, tempfile, unittest
from pathlib import Path
from dataclasses import replace
from controller.merge_safety import MergeObservation, merge_gate

@unittest.skipUnless(shutil.which('git'),'Git executable required for local integration fixture')
class RealGitIntegration(unittest.TestCase):
    def git(self, path, *args, ok=True):
        p=subprocess.run(['git','-C',str(path),*args],capture_output=True,text=True,timeout=20)
        if ok: self.assertEqual(p.returncode,0,p.stderr)
        return p
    def test_concurrent_conflict_preserves_both_intents_and_rejects_stale_push(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); remote=root/'remote.git'; a=root/'a'; b=root/'b'
            self.git(root,'init','--bare','--initial-branch=project-dev',str(remote)); self.git(root,'clone',str(remote),str(a))
            for path in [a]:
                self.git(path,'config','user.name','Fixture A');self.git(path,'config','user.email','fixture-a@example.invalid');self.git(path,'config','commit.gpgsign','false')
            f=a/'settings.py'; f.write_text('def settings():\n    return {"left": 0, "right": 0}\n'); self.git(a,'add','settings.py');self.git(a,'commit','-m','baseline');self.git(a,'push','origin','project-dev');base=self.git(a,'rev-parse','HEAD').stdout.strip()
            self.git(root,'clone',str(remote),str(b));self.git(b,'config','user.name','Fixture B');self.git(b,'config','user.email','fixture-b@example.invalid');self.git(b,'config','commit.gpgsign','false')
            f.write_text('def settings():\n    return {"left": 1, "right": 0}\n');self.git(a,'commit','-am','left feature');left=self.git(a,'rev-parse','HEAD').stdout.strip()
            (b/'settings.py').write_text('def settings():\n    return {"left": 0, "right": 2}\n');self.git(b,'commit','-am','right feature');right=self.git(b,'rev-parse','HEAD').stdout.strip();self.git(b,'push','origin','project-dev')
            self.assertNotEqual(self.git(a,'push','origin','project-dev',ok=False).returncode,0)
            self.git(a,'fetch','origin','project-dev');self.assertEqual(self.git(a,'merge-base','HEAD','origin/project-dev').stdout.strip(),base)
            self.assertNotEqual(self.git(a,'merge','--no-edit','origin/project-dev',ok=False).returncode,0)
            self.assertTrue(self.git(a,'ls-files','-u').stdout.strip())
            o=MergeObservation('fixture/repo','1','DEV','DEV',left,right,base,left,verified=True,owner_current=True,authority_current=True,workspace_preserved=True,expected_refs_current=True,contents_reviewed=True,concurrent_work_preserved=True,conflicts_present=True)
            self.assertEqual(merge_gate('fixture/repo','1','DEV','DEV',left,o),'RECONCILE_MERGE_CONFLICTS')
            # Explicit semantic resolution: retain each developer's intended change.
            f.write_text('def settings():\n    return {"left": 1, "right": 2}\n');self.git(a,'add','settings.py');self.assertFalse(self.git(a,'ls-files','-u').stdout.strip());self.git(a,'diff','--cached','--check');self.git(a,'commit','-m','Resolve both changes');merged=self.git(a,'rev-parse','HEAD').stdout.strip()
            namespace={};exec(f.read_text(),namespace);self.assertEqual(namespace['settings'](),{'left':1,'right':2})
            for parent in (left,right): self.git(a,'merge-base','--is-ancestor',parent,merged)
            o=replace(o,result_head=merged,conflicts_resolved=True,resolution_reviewed=True,checks_verified=True,changed_candidate_approved=True,result_contains_both_heads=True)
            self.assertEqual(merge_gate('fixture/repo','1','DEV','DEV',merged,o),'ALLOW')
            self.assertEqual(self.git(a,'ls-remote','origin','refs/heads/project-dev').stdout.split()[0],right)
            self.git(a,'push','origin',f'{merged}:refs/heads/project-dev');self.assertEqual(self.git(a,'ls-remote','origin','refs/heads/project-dev').stdout.split()[0],merged)
            self.git(b,'fetch','origin','project-dev');self.git(b,'merge','--ff-only','origin/project-dev');self.assertEqual((b/'settings.py').read_text(),f.read_text())
