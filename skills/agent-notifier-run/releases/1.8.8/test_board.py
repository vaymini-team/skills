"""Discover and verify the board configured in the existing Windows TEST Supervisor."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

PROFILE = Path(__file__).with_name('test-profile.json')
STAGES = ['DEV', 'TEST', 'PROD', 'CLOSED']


def verify(supervisor_root, *, profile_path=PROFILE, run=subprocess.run):
    if sys.platform != 'win32':
        raise ValueError('Board preflight requires the existing native Windows TEST Supervisor')
    profile = json.loads(profile_path.read_text(encoding='utf-8'))
    allowed = Path(profile['temporary_workspace_root']).resolve(strict=True)
    root = Path(supervisor_root).absolute()
    if root != root.resolve(strict=True) or root == allowed or not root.is_relative_to(allowed):
        raise ValueError('Use the existing unredirected isolated TEST Supervisor under the designated workspace')
    paths = [root / name for name in
             ('notify-supervisor-board-lifecycle.js', 'notify-instance.json', 'notify-config.json')]
    if any(not f.is_file() or f.resolve() != f for f in paths):
        raise ValueError('The isolated Supervisor does not have the supported board preflight and configuration')
    result = run(['node', str(paths[0]), 'verify-test', str(paths[1]), str(paths[2])],
                 cwd=root, capture_output=True, text=True, timeout=180, check=False)
    if result.returncode:
        raise ValueError('Isolated Supervisor could not verify the configured TEST board: ' + result.stderr.strip())
    receipt = json.loads(result.stdout)
    if (receipt.get('verified') is not True or receipt.get('private') is not True or
            receipt.get('repo') != profile['repository'].lower() or receipt.get('status') != STAGES or
            receipt.get('credentialKind') not in {'project-token', 'sandbox-project-token', 'github-app'}):
        raise ValueError('TEST board receipt does not match the fixed sandbox and four exact statuses')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--supervisor-root', required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.supervisor_root), ensure_ascii=True))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
