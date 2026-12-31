"""Build one domain list into two equivalent binary formats."""
import json
import re
import subprocess
from pathlib import Path


KINDS = {'domain', 'domain_suffix'}


def run(*args):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT).stdout


def entries(rule):
    if not isinstance(rule, dict) or set(rule) - KINDS:
        raise ValueError('Only simple domain / domain_suffix rules are supported')
    result = set()
    for kind, values in rule.items():
        if isinstance(values, str):
            values = [values]
        if not isinstance(values, list):
            raise ValueError('Invalid domain list')
        for value in values:
            name = value.lower().removesuffix('.')
            if len(name) > 253 or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label)
                                           for label in name.split('.')):
                raise ValueError(f'Invalid domain or unsupported suffix: {value!r}')
            result.add((kind, name))
    return result


def decode(path):
    if path.suffix == '.srs':
        output = path.with_suffix('.decoded.json')
        run('sing-box', 'rule-set', 'decompile', path, '-o', output)
        path = output
    rules = json.loads(path.read_bytes())['rules']
    if not isinstance(rules, list) or not rules:
        raise ValueError(f'Empty source: {path.name}')
    result = set()
    for rule in rules:
        values = entries(rule)
        if not values:
            raise ValueError(f'Empty rule: {path.name}')
        result.update(values)
    return result


def normalize(values):
    # A bare suffix matches itself and every label below it.
    suffixes = {d for k, d in values if k == 'domain_suffix'}
    out = set()
    for kind, domain in values:
        labels = domain.split('.')
        if kind == 'domain' and domain in suffixes:
            continue
        if not any('.'.join(labels[i:]) in suffixes for i in range(1, len(labels))):
            out.add((kind, domain))
    return out


def build(cfg, sources, work):
    merged = entries(cfg.get('include', {}))
    for source in sources:
        merged.update(decode(source))
    merged = normalize(merged - entries(cfg.get('exclude', {})))
    if not merged:
        raise ValueError('Empty result')
    rule = {k: sorted(n for t, n in merged if t == k) for k in sorted(KINDS)}
    text = sorted(('+.' if t == 'domain_suffix' else '') + n for t, n in merged)
    src, lines = work / 'out.json', work / 'out.txt'
    src.write_text(json.dumps({'version': 2, 'rules': [rule]}))
    lines.write_text('\n'.join(text) + '\n')
    name = cfg['name']
    srs, mrs = work / f'{name}.srs', work / f'{name}.mrs'
    run('sing-box', 'rule-set', 'compile', src, '-o', srs)
    run('mihomo', 'convert-ruleset', 'domain', 'text', lines, mrs)
    back = work / 'back.txt'
    run('mihomo', 'convert-ruleset', 'domain', 'mrs', mrs, back)
    if decode(srs) != merged or sorted(back.read_text().splitlines()) != text:
        raise ValueError('Binary round-trip mismatch')
    for expected, key in [(True, 'match'), (False, 'reject')]:
        for host in cfg['tests'][key]:
            output = run('sing-box', 'rule-set', 'match', '-f', 'binary', srs, host)
            if ('match rules.[' in output) != expected:
                raise ValueError(f'Unexpected {key} result: {host}')
    print(name, {k: len(v) for k, v in rule.items()}, 'round-trip + match OK')
    return [(srs, Path('sing-box') / srs.name), (mrs, Path('mihomo') / mrs.name)]
