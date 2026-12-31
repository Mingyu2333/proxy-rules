"""Fetch public GitHub sources and build changed domains only."""
import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from build import build


def fetch(url):
    if not url.startswith('https://api.github.com/repos/'):
        raise ValueError('Expected a public GitHub Contents API URL')
    req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=40) as response:
        data = json.load(response)
    if data.get('encoding') != 'base64' or not 0 < data['size'] <= 1048576:
        raise ValueError('Expected a nonempty file up to 1 MiB')
    raw = base64.b64decode(data['content'])
    if len(raw) != data['size']:
        raise ValueError('Incomplete upstream file')
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force', action='store_true', help='initialize or rebuild all enabled sets')
    parser.add_argument('--ci', action='store_true', help='install pinned tools on changes only')
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parents[1])
    state = Path('.cache/state.json')
    if args.ci and not state.exists() and not args.force:
        raise SystemExit('No baseline: run workflow manually with force=true')
    old = json.loads(state.read_text()) if state.exists() else {}
    updated, pending = {}, []
    Path('.work').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir='.work') as tmp:
        for path in sorted(Path('rules').glob('*.json')):
            cfg = json.loads(path.read_bytes())
            if not cfg.get('enabled', True):
                continue
            name = cfg['name']
            if (not re.fullmatch('[a-z0-9][a-z0-9-]*', name) or name != path.stem
                    or cfg['type'] != 'domain' or not cfg['sources']):
                raise ValueError(f'Invalid rule definition: {path}')
            work = Path(tmp) / name
            work.mkdir()
            inputs, hashes = [], []
            for i, src in enumerate(cfg['sources']):
                ext = {'srs': '.srs', 'source': '.json'}[src['format']]
                source = work / f'{i}{ext}'
                raw = fetch(src['url'])
                source.write_bytes(raw)
                hashes.append(hashlib.sha256(raw).hexdigest())
                inputs.append(source)
            updated[name] = hashes
            present = all((Path(folder) / (name + ext)).is_file() for folder, ext in
                          [('sing-box', '.srs'), ('mihomo', '.mrs')])
            if not args.force and hashes == old.get(name) and (args.ci or present):
                print(name, 'unchanged; skipped')
                continue
            pending.append((cfg, inputs, work))
        if not pending:
            return
        if args.ci:
            subprocess.run(['bash', 'scripts/tools.sh'], check=True)
            os.environ['PATH'] = str(Path('.cache/bin').resolve()) + os.pathsep + os.environ['PATH']
        outputs = [pair for job in pending for pair in build(*job)]
        for source, target in outputs:
            target.parent.mkdir(exist_ok=True)
            source.replace(target)
        state.parent.mkdir(exist_ok=True)
        staged = Path(tmp) / 'state.json'
        staged.write_text(json.dumps(updated, sort_keys=True, indent=2) + '\n')
        staged.replace(state)
        if args.ci:
            with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
                print('built=true', file=stream)


if __name__ == '__main__':
    main()
