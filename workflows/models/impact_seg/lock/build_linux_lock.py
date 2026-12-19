"""Build the hashed Linux locks for the IMPACT-Seg image from the *.pins.txt files, with pip's own resolver on the
image's platform. Run it INSIDE the pinned base image (Linux x86_64, CPython 3.12), with network access:

    docker run --rm -v "$PWD/workflows/models/impact_seg/lock:/lock" \
        imagingdatacommons/cloudsegmentator-base@sha256:<BASE_DIGEST> python3 -B -I /lock/build_linux_lock.py

For each lock, `pip install --dry-run --ignore-installed --only-binary :all: --report` resolves the pins (PyPI, plus the
PyTorch cu126 index for the inference lock) without installing anything. The report gives every distribution that
would be installed on this platform, the exact file and its SHA-256; that becomes `<lock>.linux.lock.txt`
(`name==version --hash=sha256:...`). The resolver only fills in what the pins leave open, i.e. torch's Linux-only
requirements (nvidia-*-cu12, cuda-toolkit / cuda-bindings, triton), which torch states as ranges; the record lists
them. The build fails unless
  * every pinned distribution resolves to exactly its pinned version,
  * every hash validated on Windows for a pure-Python wheel equals the hash of the file pip selected,
  * no distribution is selected that is neither pinned nor a requirement on Linux of a pinned one.
Outputs (overwritten): <lock>.linux.lock.txt for inference, analysis, system; linux_lock_record.json. The locks are
then proven by the image build: pip install --no-deps --require-hashes --only-binary :all:, then pip check.
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCKS = {'inference': ['--extra-index-url', 'https://download.pytorch.org/whl/cu126'], 'analysis': [], 'system': []}


def norm(n):
    return re.sub(r'[-_.]+', '-', n).lower()


def read_pins(path):
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        m = re.match(r'^([A-Za-z0-9_.\-]+)==(\S+)(?:\s+--hash=sha256:([0-9a-f]{64}))?\s*$', line.strip())
        if m:
            out[norm(m.group(1))] = (m.group(1), m.group(2), m.group(3))
    return out


def resolve(lock, extra):
    pins = read_pins(HERE / f'{lock}.pins.txt')
    with tempfile.TemporaryDirectory() as tmp:
        req = Path(tmp) / 'req.txt'
        req.write_text('\n'.join(f'{n}=={v}' for n, v, _ in pins.values()) + '\n')
        report = Path(tmp) / 'report.json'
        cmd = [sys.executable, '-m', 'pip', 'install', '--dry-run', '--ignore-installed', '--no-cache-dir', '--quiet',
               '--only-binary', ':all:', '--index-url', 'https://pypi.org/simple', *extra, '--report', str(report),
               '-r', str(req)]
        subprocess.run(cmd, check=True)
        rep = json.loads(report.read_text())
    rec = {'pins_sha256': hashlib.sha256((HERE / f'{lock}.pins.txt').read_bytes()).hexdigest(), 'pip_command': cmd[3:],
           'resolved': {}, 'added_by_resolver': {}, 'errors': []}
    lines = [f'# Hashed Linux lock (x86_64, CPython {platform.python_version()}) for the IMPACT-Seg {lock} environment,',
             f'# resolved by pip in the base image from {lock}.pins.txt (build_linux_lock.py). Install only with',
             '# pip install --no-deps --require-hashes --only-binary :all: -r <this file>; then pip check.',
             '# The indexes it was resolved from (the hashes, not the indexes, fix every file):',
             '--index-url https://pypi.org/simple', *[' '.join(extra[i:i + 2]) for i in range(0, len(extra), 2)]]
    for item in sorted(rep['install'], key=lambda i: norm(i['metadata']['name'])):
        name, ver = item['metadata']['name'], item['metadata']['version']
        info = item['download_info']
        url = info['url']
        sha = (info.get('archive_info') or {}).get('hashes', {}).get('sha256') or \
            ((info.get('archive_info') or {}).get('hash') or '').split('=', 1)[-1]
        fname = url.rsplit('/', 1)[-1].split('#')[0]
        if not re.fullmatch(r'[0-9a-f]{64}', sha or ''):
            rec['errors'].append(f'{name}=={ver}: no sha256 in the pip report')
            continue
        if not fname.endswith('.whl'):
            rec['errors'].append(f'{name}=={ver}: not a wheel ({fname})')
        rec['resolved'][f'{name}=={ver}'] = {'file': fname, 'sha256': sha, 'requested': item.get('requested', False)}
        key = norm(name)
        if key in pins:
            _, pv, ph = pins[key]
            if ver != pv:
                rec['errors'].append(f'{name}: resolved {ver}, pinned {pv}')
            if ph and ph != sha:
                rec['errors'].append(f'{name}=={ver}: selected file {fname} sha256 {sha} != validated {ph}')
        else:
            rec['added_by_resolver'][f'{name}=={ver}'] = fname
        lines.append(f'{name}=={ver} --hash=sha256:{sha}')
    missing = sorted(set(pins) - {norm(k.split('==')[0]) for k in rec['resolved']})
    if missing:
        rec['errors'].append(f'pinned but not selected: {missing}')
    (HERE / f'{lock}.linux.lock.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    rec['lock_sha256'] = hashlib.sha256((HERE / f'{lock}.linux.lock.txt').read_bytes()).hexdigest()
    return rec


def main():
    if platform.system() != 'Linux' or platform.machine() != 'x86_64' or sys.version_info[:2] != (3, 12):
        print('refusing: run inside the base image (Linux x86_64, CPython 3.12)')
        return 2
    record = {'utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
              'pip': subprocess.run([sys.executable, '-m', 'pip', '--version'], stdout=subprocess.PIPE,
                                    text=True).stdout.strip(),
              'locks': {lock: resolve(lock, extra) for lock, extra in LOCKS.items()}}
    (HERE / 'linux_lock_record.json').write_text(json.dumps(record, indent=1, sort_keys=True) + '\n',
                                                 encoding='utf-8', newline='\n')
    errors = {l: r['errors'] for l, r in record['locks'].items() if r['errors']}
    print(json.dumps({'added_by_resolver': {l: r['added_by_resolver'] for l, r in record['locks'].items()},
                      'errors': errors}, indent=1))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
