"""Local developer ZIP installation, selection and approved compatibility smoke.
No network or service writes are implemented. Candidate Python is trusted code, not sandboxed.
"""
import argparse
import json
import os
import stat
import tempfile
import subprocess
import sys
import zipfile
import shutil
import re
import ntpath
from pathlib import Path
from assignment_contract import inspect_package, validate_pin, version, read

ROOT = Path(__file__).resolve().parent
SELECTION = 'developer-selection.json'


def _plain(path):
    s = path.lstat()
    if path.is_symlink() or getattr(s, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
        raise ValueError('linked/reparse module path: ' + str(path))
    return s


def module_path(root, release):
    if not version(release):
        raise ValueError('invalid developer release version')
    p = Path(root).resolve()
    for part in ('modules', 'developer', 'releases', release, 'end-to-end-implementation'):
        p = p / part
        if not stat.S_ISDIR(_plain(p).st_mode):
            raise ValueError('module path is not a directory')
    return p


def inspect_tree(p, release):
    actual = set()
    for directory, dirs, files in os.walk(p, followlinks=False):
        for n in dirs:
            if not stat.S_ISDIR(_plain(Path(directory)/n).st_mode):
                raise ValueError('invalid module directory')
        for n in files:
            f = Path(directory)/n
            if not stat.S_ISREG(_plain(f).st_mode):
                raise ValueError('invalid module file')
            actual.add(f.relative_to(p).as_posix())
    manifest = read(p/'MANIFEST.json')
    if actual != set(manifest['files']) | {'MANIFEST.json'}:
        raise ValueError('unlisted or missing module files; keep release immutable; use python -B')
    pin = inspect_package(p)
    if pin['version'] != release:
        raise ValueError('release directory/descriptor mismatch')
    return pin


def inspect_release(root, release):
    return inspect_tree(module_path(root,release),release)

def resolve_pin(root, pin):
    if validate_pin(pin) or inspect_release(root, pin['version']) != pin:
        raise ValueError('pinned developer release missing, changed or incompatible')
    return module_path(root, pin['version'])


def selection_record(root=ROOT):
    f = Path(root)/SELECTION
    if not stat.S_ISREG(_plain(f).st_mode):raise ValueError('selection is not a regular file')
    pin = read(f)
    if validate_pin(pin):raise ValueError('invalid selection record; reconcile independently')
    return pin


def selected_pin(root=ROOT):
    pin = selection_record(root)
    resolve_pin(root, pin)
    return pin


def smoke(root, release, pin):
    # Python isolation flags do NOT sandbox code. Host must independently trust the
    # exact package and provide restricted execution without live credentials/network.
    p=resolve_pin(root,pin)
    if pin['version']!=release:raise ValueError('smoke release/pin mismatch')
    return smoke_tree(p,pin)


def scratch_parent():
    if os.name=='nt':
        from assignment_contract import TEMP_ROOT
        p=Path(TEMP_ROOT)
        for ancestor in (*reversed(p.parents),p):
            if not stat.S_ISDIR(_plain(ancestor).st_mode):raise ValueError('scratch must be a verified directory')
        return p
    return None  # portable fixture environment only


def smoke_tree(p,pin):
    with tempfile.TemporaryDirectory(prefix='developer-smoke-',dir=scratch_parent()) as d:
        env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','LANG','LC_ALL')}
        env.update(TEMP=d,TMP=d,TMPDIR=d,HOME=d,USERPROFILE=d)
        r=subprocess.run([sys.executable,'-I','-B',str(ROOT/'module_smoke.py'),str(p),json.dumps(pin),str(ROOT/'assignment.example.json')],cwd=d,env=env,capture_output=True,text=True,timeout=45)
        if r.returncode:raise ValueError('developer compatibility smoke failed: '+r.stderr[-1500:])
        if json.loads(r.stdout)!={'smoke':'PASS','version':pin['version'],'speed':['FAST']}:raise ValueError('invalid smoke receipt')
    if inspect_tree(p,pin['version'])!=pin:raise ValueError('module changed during smoke')
    return {'smoke':'PASS','speed':['FAST']}


def safe_members(z):
    seen=set(); total=0; files=[]
    for i in z.infolist():
        # ZipInfo normalizes Windows separators and truncates NULs. Validate the raw name.
        if i.orig_filename != i.filename:
            raise ValueError('unsafe archive entry: '+repr(i.orig_filename))
        name=i.filename.rstrip('/'); parts=name.split('/')
        if (not name or parts[0]!='end-to-end-implementation' or len(parts)<2 and not i.is_dir()
            or any(not x or x in ('.','..') or x.endswith((' ','.')) or any(ord(c)<32 or c in '\\:*?"<>|' for c in x) or re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',x) for x in parts)
            or name.casefold() in seen or i.flag_bits&1 or (stat.S_IFMT(i.external_attr>>16) not in (0,stat.S_IFREG,stat.S_IFDIR))):raise ValueError('unsafe archive entry: '+name)
        seen.add(name.casefold());total+=i.file_size
        if total>64*1024*1024 or len(seen)>3000:raise ValueError('archive limits exceeded')
        if not i.is_dir():files.append(i)
    if not files:raise ValueError('empty archive')
    return files


def install_archive(root,archive,expected_manifest):
    """Stage, verify, smoke and install an independently approved ZIP. Never activates."""
    root=Path(root).resolve(); releases=root
    for part in ('modules','developer','releases'):
        releases=releases/part
        if not stat.S_ISDIR(_plain(releases).st_mode):raise ValueError('invalid release store')
    with tempfile.TemporaryDirectory(prefix='developer-install-',dir=scratch_parent()) as d:
        with zipfile.ZipFile(archive) as z:
            for i in safe_members(z):
                dest=Path(d)/i.filename;dest.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as source,dest.open('xb') as target:shutil.copyfileobj(source,target)
        p=Path(d)/'end-to-end-implementation'; release=read(p/'assignment-capabilities.json')['version']
        if not version(release):raise ValueError('invalid release version')
        pin=inspect_tree(p,release)
        if pin['manifest_sha256']!=expected_manifest:raise ValueError('archive is not independently approved')
        dest=releases/release
        if dest.exists() or dest.is_symlink():raise ValueError('release already exists; never overwrite')
        smoke_tree(p,pin)
        dest.mkdir() # exclusive; never replace existing immutable release
        try:
            # Stage is on the designated scratch volume; rename only, no unsafe partial copy.
            p.rename(dest/'end-to-end-implementation')
        except BaseException:
            dest.rmdir();raise
        if inspect_release(root,release)!=pin:raise ValueError('installed package differs from approved pin')
        return pin


def activate(root, release, expected_manifest, previous_manifest, *, rollback=False):
    """Explicit owner/authorized administrator action, for future assignments only.
    CAS protects against stale selections. Existing assignment pins remain unchanged.
    Caller must ensure dispatch is paused/settled and journal the change with authority.
    """
    root = Path(root).resolve()
    lock = root/'.developer-selection.lock'
    lock.mkdir()  # fail closed on concurrent or interrupted activation
    tmp = None
    try:
        old = selection_record(root) if rollback else selected_pin(root)
        if old['manifest_sha256'] != previous_manifest:
            raise ValueError('selection changed; inspect again')
        old_healthy = True
        if rollback:
            if release == old['version']:raise ValueError('rollback requires a different retained release')
            try:resolve_pin(root,old)
            except (ValueError,OSError,KeyError,TypeError):old_healthy=False
        new = inspect_release(root, release)
        if new['manifest_sha256'] != expected_manifest:
            raise ValueError('candidate differs from independently approved manifest')
        smoke(root,release,new)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=root, prefix='.developer-selection-', delete=False) as f:
            tmp = Path(f.name)
            json.dump(new, f, indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, root/SELECTION)
        tmp = None
        return {'previous': old, 'selected': new, 'previous_healthy':old_healthy}
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
        lock.rmdir()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command', required=True)
    st=sub.add_parser('status'); st.add_argument('--state',action='append',default=[])
    pre=sub.add_parser('inspect-zip'); pre.add_argument('archive')
    ins=sub.add_parser('install'); ins.add_argument('archive'); ins.add_argument('--manifest',required=True); ins.add_argument('--approved-restricted-execution',action='store_true',required=True)
    a0=sub.add_parser('rollback'); a0.add_argument('release'); a0.add_argument('--manifest',required=True); a0.add_argument('--previous-manifest',required=True); a0.add_argument('--approved-settled-boundary',action='store_true',required=True); a0.add_argument('--approved-restricted-execution',action='store_true',required=True)
    i=sub.add_parser('inspect'); i.add_argument('release')
    a=sub.add_parser('activate'); a.add_argument('release'); a.add_argument('--manifest',required=True); a.add_argument('--previous-manifest',required=True); a.add_argument('--approved-settled-boundary',action='store_true',required=True); a.add_argument('--approved-restricted-execution',action='store_true',required=True)
    r=sub.add_parser('resolve'); r.add_argument('pin_file')
    args=p.parse_args()
    try:
        if args.command=='status':
            pin=selection_record(); out={'selected':pin,'path':None,'selected_health':'INVALID','managed_speeds':[],'installed':[],'referenced_assignments':[]}
            try:
                out['path']=str(resolve_pin(ROOT,pin));out['selected_health']='VALID';out['managed_speeds']=['FAST']
            except (ValueError,OSError,KeyError,TypeError) as exc:out['selected_error']=str(exc)
            for d in sorted((ROOT/'modules/developer/releases').iterdir()):
                try:out['installed'].append(inspect_release(ROOT,d.name))
                except (ValueError,OSError,KeyError,TypeError):out['installed'].append({'release':d.name,'status':'invalid'})
            for f in args.state:
                state=read(f)
                if state.get('schema')!=2:raise ValueError('legacy state requires original pinned skill')
                for w in state['waves']:
                    for slot in w['slots']:
                        if slot['assignment_record']:
                            a=slot['assignment_record']['assignment'];out['referenced_assignments'].append({'assignment_id':a['assignment_id'],'ticket':a['ticket'],'outcome':slot['outcome'],'pin':a['developer_pin']})
            out['coverage']='supplied state files only; host reconciles all live assignments'
        elif args.command=='inspect-zip':
            with zipfile.ZipFile(args.archive) as z:
                entries=safe_members(z); manifest=z.read('end-to-end-implementation/MANIFEST.json'); import hashlib
                out={'archive':str(args.archive),'manifest_sha256':hashlib.sha256(manifest).hexdigest(),'entries':len(entries),'warning':'inspection only; independently review and approve package before executing or installing'}
        elif args.command=='install':out={'installed':install_archive(ROOT,args.archive,args.manifest),'activated':False}
        elif args.command=='inspect': out=inspect_release(ROOT,args.release)
        elif args.command in ('activate','rollback'): out=activate(ROOT,args.release,args.manifest,args.previous_manifest,rollback=args.command=='rollback')
        else: out={'path':str(resolve_pin(ROOT,read(args.pin_file)))}
        print(json.dumps(out,indent=2))
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile, subprocess.TimeoutExpired) as e:
        p.exit(1, f'Module selection refused: {e}\n')

if __name__=='__main__': main()
