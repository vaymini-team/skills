import copy, hashlib, json, shutil, tempfile, unittest
from pathlib import Path
import developer_module as m

class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.orig=m.inspect_release(m.ROOT,'30.4.0')
        src=m.resolve_pin(m.ROOT,self.orig)
        self.release=self.root/'modules/developer/releases/30.4.0/end-to-end-implementation'
        shutil.copytree(src,self.release)
        (self.root/m.SELECTION).write_text(json.dumps(self.orig))
    def future(self):
        # Synthetic future descriptor: tests package selection, not future runtime compliance.
        p=self.root/'modules/developer/releases/31.0.0/end-to-end-implementation'
        shutil.copytree(self.release,p)
        d=p/'assignment-capabilities.json'; a=json.loads(d.read_text());a['version']='31.0.0';d.write_text(json.dumps(a))
        i=p/'controller/installation.py';i.write_text(i.read_text().replace("VERSION = '30.4.0'","VERSION = '31.0.0'"))
        c=p/'assignment_contract.py';c.write_text(c.read_text()+'\n# compatible implementation update\n')
        f=p/'MANIFEST.json'; a=json.loads(f.read_text());a['version']='31.0.0'
        for path in (d,i,c):a['files'][path.relative_to(p).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
        f.write_text(json.dumps(a))
        return m.inspect_release(self.root,'31.0.0')
    def test_bundled(self): self.assertEqual(m.selected_pin(self.root),self.orig)
    def test_future_upgrade_and_old_pin(self):
        new=self.future();m.activate(self.root,'31.0.0',new['manifest_sha256'],self.orig['manifest_sha256'])
        self.assertEqual(m.selected_pin(self.root),new);self.assertEqual(m.resolve_pin(self.root,self.orig),self.release)
        m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],new['manifest_sha256']);self.assertEqual(m.selected_pin(self.root),self.orig)
    def test_wrong_candidate(self):
        self.future()
        with self.assertRaises(ValueError):m.activate(self.root,'31.0.0','0'*64,self.orig['manifest_sha256'])
        self.assertEqual(m.selected_pin(self.root),self.orig)
    def test_stale_previous(self):
        new=self.future()
        with self.assertRaises(ValueError):m.activate(self.root,'31.0.0',new['manifest_sha256'],'0'*64)
    def test_tamper(self):
        (self.release/'SKILL.md').write_text('changed')
        with self.assertRaises(ValueError):m.selected_pin(self.root)
    def test_extra(self):
        (self.release/'extra.py').write_text('pass')
        with self.assertRaises(ValueError):m.selected_pin(self.root)
    def test_bad_path(self):
        with self.assertRaises(ValueError):m.module_path(self.root,'../30.4.0')
    def test_locked(self):
        (self.root/'.developer-selection.lock').mkdir()
        with self.assertRaises(FileExistsError):m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],self.orig['manifest_sha256'])
    def test_missing_pin(self):
        pin=copy.deepcopy(self.orig);pin['version']='31.0.0'
        with self.assertRaises(OSError):m.resolve_pin(self.root,pin)
    def test_contract_drift(self):
        p=self.release/'assignment_contract.py';p.write_text('changed')
        with self.assertRaises(ValueError):m.selected_pin(self.root)

    def archive_future(self):
        import zipfile
        pin=self.future(); p=m.module_path(self.root,'31.0.0'); archive=self.root/'future.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            for f in p.rglob('*'):
                if f.is_file():z.write(f,'end-to-end-implementation/'+f.relative_to(p).as_posix())
        shutil.rmtree(p.parent)
        return archive,pin
    def test_install_zip_then_activate(self):
        archive,pin=self.archive_future()
        self.assertEqual(m.install_archive(self.root,archive,pin['manifest_sha256']),pin)
        self.assertEqual(m.selected_pin(self.root),self.orig)
        m.activate(self.root,pin['version'],pin['manifest_sha256'],self.orig['manifest_sha256'])
        self.assertEqual(m.selected_pin(self.root),pin)
        self.assertEqual(m.resolve_pin(self.root,self.orig),self.release)
    def test_wrong_archive_approval(self):
        archive,pin=self.archive_future()
        with self.assertRaises(ValueError):m.install_archive(self.root,archive,'0'*64)
        self.assertEqual(m.selected_pin(self.root),self.orig)
        self.assertFalse((self.root/'modules/developer/releases/31.0.0').exists())
    def test_existing_version_never_overwritten(self):
        archive,pin=self.archive_future();m.install_archive(self.root,archive,pin['manifest_sha256'])
        with self.assertRaises(ValueError):m.install_archive(self.root,archive,pin['manifest_sha256'])
        self.assertEqual(m.inspect_release(self.root,pin['version']),pin)
    def test_zip_unsafe_entries(self):
        import zipfile, stat
        for name in ('../escape','foreign-root/file','end-to-end-implementation/../escape','end-to-end-implementation/CON.txt','end-to-end-implementation/a:stream','end-to-end-implementation/a\\b','end-to-end-implementation/a\x00b','end-to-end-implementation/b.','/absolute'):
            with self.subTest(name=name):
                f=self.root/'unsafe.zip'
                # Write literal hostile names into both ZIP headers even on Windows,
                # where ZipInfo otherwise normalizes backslashes on construction.
                encoded=name.encode('ascii'); safe=encoded.replace(b'\\',b'/').replace(b'\x00',b'_')
                with zipfile.ZipFile(f,'w') as z:z.writestr(safe.decode('ascii'),'bad')
                if encoded != safe:
                    data=f.read_bytes(); self.assertEqual(data.count(safe),2)
                    f.write_bytes(data.replace(safe,encoded))
                with zipfile.ZipFile(f) as z:
                    with self.assertRaises(ValueError):m.safe_members(z)
        f=self.root/'link.zip'
        with zipfile.ZipFile(f,'w') as z:
            i=zipfile.ZipInfo('end-to-end-implementation/link');i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(i,'../outside')
        with zipfile.ZipFile(f) as z:
            with self.assertRaises(ValueError):m.safe_members(z)
    def test_normalized_archive_name_rejected(self):
        import zipfile
        from types import SimpleNamespace
        # Model the Windows ZipInfo read result independently of host OS.
        i=zipfile.ZipInfo('end-to-end-implementation/a/b')
        i.orig_filename='end-to-end-implementation/a\\b'
        with self.assertRaisesRegex(ValueError,'unsafe archive entry'):
            m.safe_members(SimpleNamespace(infolist=lambda:[i]))
    def test_zip_case_collision(self):
        import zipfile
        f=self.root/'duplicate.zip'
        with zipfile.ZipFile(f,'w') as z:
            z.writestr('end-to-end-implementation/Foo','a');z.writestr('end-to-end-implementation/foo','b')
        with zipfile.ZipFile(f) as z:
            with self.assertRaises(ValueError):m.safe_members(z)
    def test_smoke_rejects_broken_controller(self):
        pin=self.future();p=m.module_path(self.root,pin['version']);f=p/'controller/managed_assignment.py';f.write_text('def managed_startup(*a,**kw): return None\n')
        mf=p/'MANIFEST.json';data=json.loads(mf.read_text());data['files']['controller/managed_assignment.py']=hashlib.sha256(f.read_bytes()).hexdigest();mf.write_text(json.dumps(data));pin=m.inspect_release(self.root,pin['version'])
        with self.assertRaisesRegex(ValueError,'smoke failed'):m.activate(self.root,pin['version'],pin['manifest_sha256'],self.orig['manifest_sha256'])
        self.assertEqual(m.selected_pin(self.root),self.orig)
    def test_compatible_contract_hash_can_change(self):
        pin=self.future();self.assertNotEqual(pin['contract_sha256'],self.orig['contract_sha256']);self.assertEqual(m.smoke(self.root,pin['version'],pin)['smoke'],'PASS')
    def test_rollback_damaged_current(self):
        new=self.future();m.activate(self.root,'31.0.0',new['manifest_sha256'],self.orig['manifest_sha256'])
        (m.module_path(self.root,'31.0.0')/'SKILL.md').write_text('corrupt')
        with self.assertRaises(ValueError):m.selected_pin(self.root)
        out=m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],new['manifest_sha256'],rollback=True)
        self.assertFalse(out['previous_healthy']);self.assertEqual(m.selected_pin(self.root),self.orig)
    def test_rollback_missing_current(self):
        new=self.future();m.activate(self.root,'31.0.0',new['manifest_sha256'],self.orig['manifest_sha256'])
        shutil.rmtree(m.module_path(self.root,'31.0.0'))
        with self.assertRaises(ValueError):m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],'0'*64,rollback=True)
        self.assertEqual(m.selection_record(self.root),new)
        out=m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],new['manifest_sha256'],rollback=True)
        self.assertFalse(out['previous_healthy']);self.assertEqual(m.selected_pin(self.root),self.orig)
    def test_rollback_refuses_damaged_target(self):
        new=self.future();m.activate(self.root,'31.0.0',new['manifest_sha256'],self.orig['manifest_sha256'])
        (self.release/'SKILL.md').write_text('corrupt')
        with self.assertRaises(ValueError):m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],new['manifest_sha256'],rollback=True)
        self.assertEqual(m.selected_pin(self.root),new)
    def test_rollback_invalid_selection_metadata(self):
        new=self.future();(self.root/m.SELECTION).write_text('{}')
        with self.assertRaises(ValueError):m.activate(self.root,'30.4.0',self.orig['manifest_sha256'],new['manifest_sha256'],rollback=True)
    def test_selected_new_release_and_prior_rollback_available(self):
        self.assertEqual(m.selected_pin()['version'],'30.4.12')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.11')['version'],'30.4.11')
        self.assertEqual(m.smoke(m.ROOT,'30.4.12',m.selected_pin())['smoke'],'PASS')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.6')['version'],'30.4.6')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.5')['version'],'30.4.5')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.3')['version'],'30.4.3')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.2')['version'],'30.4.2')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.1')['version'],'30.4.1')
        self.assertEqual(m.inspect_release(m.ROOT,'30.4.0'),self.orig)
