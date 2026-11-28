"""Audit required inputs that Aspen's run status does not check.

    python check_model.py model.bkp [--json]
    python check_model.py model.bkp --require work.bkp work.inp result.json
    python check_model.py model.bkp --expect-sha256 <hash-of-original>

Exit code 0 means no errors (warnings allowed), 1 means it must not be
delivered.  --require fails the check if a delivery artifact is missing or
empty; --expect-sha256 proves the opened file is the original, not a modified
copy.  The audit is deliberately heuristic and small: it only checks nodes
that are present, so it works across block types without a model-type table.  The known failure it exists for is an RPlug whose Input\\REAC_TEMP is
empty while Input\\TEMP (the coolant temperature) is set: Aspen runs, returns
status 8 and plausible numbers, but the GUI shows "required input incomplete".

The COM work runs in a child process so engine diagnostics on stdout cannot
corrupt --json output.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from aspen_com import Aspen, _sha256


def _empty(value):
    return value is None or value == '' or value == []


def _children(ap, path):
    try:
        return [e.Name for e in ap.node(path).Elements]
    except Exception:
        return []


def audit(ap):
    findings = []

    def add(level, block, node, message):
        findings.append({'level': level, 'block': block, 'node': node, 'message': message})

    n_comp = len(_children(ap, r'\Data\Components\Specifications\Input\TYPE'))
    if not n_comp:
        add('error', '', r'\Data\Components', 'no components defined')
    if _empty(ap.get(r'\Data\Properties\Specifications\Input\GBASEOPSET')):
        add('error', '', r'\Data\Properties\Specifications\Input\GBASEOPSET',
            'no global property method selected')

    blocks = [b for b in _children(ap, r'\Data\Blocks') if not b.startswith('$')]
    for block in blocks:
        inp = rf'\Data\Blocks\{block}\Input'
        names = set(_children(ap, inp))
        if not names:
            add('warning', block, inp, 'block has no Input section (empty block?)')
            continue

        if 'REAC_TEMP' in names and _empty(ap.get(inp + r'\REAC_TEMP')):
            add('error', block, inp + r'\REAC_TEMP',
                'RPlug reaction temperature is empty; Input\\TEMP is the coolant, not the spec')

        if 'NSTAGE' in names:
            for key in ('NSTAGE', 'CONDENSER'):
                if _empty(ap.get(inp + '\\' + key)):
                    add('error', block, inp + '\\' + key, f'RadFrac {key} is empty')
            if not _children(ap, inp + r'\FEED_STAGE'):
                add('error', block, inp + r'\FEED_STAGE', 'RadFrac has no feed stage')
            if _empty(ap.get(inp + r'\PRES1')) and _empty(ap.get(inp + r'\PRES')):
                add('warning', block, inp + r'\PRES1', 'no column pressure specified')

        if 'CONV' in names and 'COEF' in names:
            vals = []
            try:
                vals = [e.Value for e in ap.node(inp + r'\CONV').Elements]
            except Exception:
                pass
            if not any(isinstance(v, (int, float)) and v > 0 for v in vals):
                add('error', block, inp + r'\CONV', 'RStoic has no conversion')

        if 'TEMP' in names and 'DUTY' in names and 'VFRAC' in names:
            if _empty(ap.get(inp + r'\TEMP')) and _empty(ap.get(inp + r'\DUTY')) \
                    and _empty(ap.get(inp + r'\VFRAC')):
                add('warning', block, inp, 'heater has no TEMP, DUTY or VFRAC spec')

    return {
        'ok': not any(f['level'] == 'error' for f in findings),
        'source_sha256': ap.source_sha256,
        'components': n_comp,
        'blocks': blocks,
        'findings': findings,
    }


def _run_child(model):
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
    p = subprocess.run([sys.executable, os.path.abspath(__file__), '--child', model],
                       capture_output=True, text=True, timeout=300, errors='replace', env=env)
    line = [ln for ln in p.stdout.splitlines() if ln.startswith('RESULT ')]
    if not line:
        raise RuntimeError((p.stdout + p.stderr)[-1200:])
    return json.loads(line[-1][7:])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model', help='.bkp or .inp to audit (opened read-only)')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--require', nargs='*', default=[], metavar='FILE',
                    help='delivery files that must exist and be non-empty')
    ap.add_argument('--expect-sha256', metavar='HASH',
                    help='fail unless the opened file has this SHA-256')
    ap.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.child:
        work = tempfile.mkdtemp(prefix='aspen_audit_')
        old = os.getcwd()
        try:
            os.chdir(work)
            with Aspen(args.model) as doc:
                result = audit(doc)
        finally:
            os.chdir(old)
            shutil.rmtree(work, ignore_errors=True)
        if os.path.exists(args.model) and _sha256(os.path.abspath(args.model)) != result['source_sha256']:
            result['ok'] = False
            result['findings'].append({'level': 'error', 'block': '', 'node': '',
                                       'message': 'source file changed while it was open'})
        print('RESULT ' + json.dumps(result, ensure_ascii=False))
        return 0 if result['ok'] else 1

    try:
        result = _run_child(os.path.abspath(args.model))
    except Exception as e:
        print(f'audit failed: {e}', file=sys.stderr)
        return 2

    for path in args.require:
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            result['ok'] = False
            result['findings'].append({'level': 'error', 'block': '', 'node': '',
                                       'message': f'required artifact missing or empty: {path}'})

    if args.expect_sha256 and result.get('source_sha256') != args.expect_sha256.lower():
        result['ok'] = False
        result['findings'].append({'level': 'error', 'block': '', 'node': '',
                                   'message': f"source hash {result.get('source_sha256')} "
                                              f"does not match expected {args.expect_sha256}"})

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for f in result['findings']:
            where = f['block'] or '-'
            print(f"{f['level'].upper():7s} {where:12s} {f['message']}")
        print(f"{'OK' if result['ok'] else 'FAIL'}: {result['components']} components, "
              f"{len(result['blocks'])} blocks, {len(result['findings'])} finding(s)")
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())