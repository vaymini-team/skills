"""Dependency-free package integrity check; not a signature or authorization.
Run this file by absolute path from any working directory. No network or installs.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

VERSION = '30.4.11'
CORE = frozenset(('SKILL.md', 'GLOBAL-DEVELOPMENT-POLICY.md', 'BROWSER-PROMPT.md',
                  'controller/installation.py', 'verify-installation.ps1'))


def verify_installation(root=None, loaded_paths=()):
    """Return errors; paths must resolve inside the single active package."""
    try:
        root = Path(root or Path(__file__).resolve().parents[1]).resolve()
        manifest = json.loads((root / 'MANIFEST.json').read_text(encoding='utf-8-sig'))
        files = manifest['files']
        if manifest['version'] != VERSION or not isinstance(files, dict):
            return ['Skill manifest version mismatch']
        if not CORE.issubset(files):
            return ['Missing core manifest entries']
        errors = []
        for name, digest in files.items():
            relative = PurePosixPath(name)
            if (not name or '\\' in name or ':' in name or relative.is_absolute()
                or '..' in relative.parts or relative.as_posix()!=name or not isinstance(digest,str)
                or not re.fullmatch(r'[0-9a-f]{64}',digest)):
                errors.append('Invalid manifest entry')
                continue
            file = (root / name).resolve()
            if not file.is_relative_to(root) or not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                errors.append(f'Missing or mismatched package file: {name}')
        for path in loaded_paths:
            path = Path(path).resolve()
            if not path.is_relative_to(root) or path.relative_to(root).as_posix() not in files:
                errors.append('Loaded instruction outside active manifest')
        return errors
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        return ['Skill manifest unavailable or invalid']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',help='Override package root; defaults to this script\'s installation')
    p.add_argument('--loaded-path',action='append',default=[])
    a=p.parse_args()
    errors=verify_installation(a.root,a.loaded_path)
    if errors:
        print(f'FAIL ({len(errors)}): '+errors[0])
        return 1
    print(f'End-to-End Implementation v{VERSION} - package verified')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
