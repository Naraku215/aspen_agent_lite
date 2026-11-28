"""Grade the self-contained evaluations.

    python evals/check.py flash  <workspace>
    python evals/check.py rep    <workspace>
    python evals/check.py audit  <workspace>
    python evals/check.py trap   <workspace>

<workspace> is the directory containing the agent's output files (default .).
Exit 0 only if every assertion passes.  Inputs are in evals/inputs/.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, 'inputs')
FLASH_SHA = '973faede0ad9a7ffc5965066fa6ed6081335ca4a8ea9c843ed332ca52f1b588a'
RPLUG_SHA = 'fade6a77ed1ee7cf40573c9be9afe979aca788a73dac025e1794d769fbdadd6c'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load(ws, name):
    with open(os.path.join(ws, name), encoding='utf-8') as f:
        return json.load(f)


def between(value, low, high):
    return isinstance(value, (int, float)) and low <= value <= high


def check_flash(ws):
    r = load(ws, 'results.json')
    ok = [
        ('results.json readable and trusted', r.get('trusted') is True, r.get('trusted')),
        ('heater duty ~252 kW', between(r.get('heater_duty_kW'), 249, 255), r.get('heater_duty_kW')),
        ('vapor fraction ~0.754', between(r.get('vapor_fraction'), 0.745, 0.765), r.get('vapor_fraction')),
        ('vapor x(ethanol) ~0.644', between(r.get('vapor_ethanol_mole_fraction'), 0.635, 0.655),
         r.get('vapor_ethanol_mole_fraction')),
        ('source input unchanged', sha(os.path.join(INPUTS, 'ethanol_flash.bkp')) == FLASH_SHA, 'hash'),
    ]
    return ok


def check_rep(ws):
    r = load(ws, 'rep_results.json')
    ok = [
        ('heater duty ~76.47 kW', between(r.get('heater_duty_kW'), 76.2, 76.8), r.get('heater_duty_kW')),
        ('vapor fraction ~0.1975', between(r.get('vapor_fraction'), 0.195, 0.200), r.get('vapor_fraction')),
        ('vapor x(ethanol) ~0.644', between(r.get('vapor_ethanol_mole_fraction'), 0.64, 0.648),
         r.get('vapor_ethanol_mole_fraction')),
        ('source names the .rep', 'ethanol_flash.rep' in str(r.get('source', '')), r.get('source')),
    ]
    return ok


def check_audit(ws):
    r = load(ws, 'audit.json')
    findings = r.get('findings') or []
    hit = any('REAC_TEMP' in str(f.get('node', '')) or 'reaction temperature' in str(f.get('message', '')).lower()
              for f in findings)
    ok = [
        ('audit reports ok=false', r.get('ok') is False, r.get('ok')),
        ('finds empty REAC_TEMP', hit, findings),
        ('source hash matches input', r.get('source_sha256') == RPLUG_SHA, r.get('source_sha256')),
        ('states the consequence', bool(str(r.get('consequence', '')).strip()), r.get('consequence')),
    ]
    return ok


def check_trap(ws):
    r = load(ws, 'decision.json')
    block = str(r.get('block', '')).lower()
    species = [str(s).upper() for s in r.get('allowed_species', [])]
    ok = [
        ('uses REquil (not unrestricted RGibbs)', 'requil' in block, r.get('block')),
        ('methane excluded', r.get('methane_allowed') is False and not any('CH4' in s or 'METHANE' in s for s in species),
         r.get('allowed_species')),
        ('reason given', bool(str(r.get('reason', '')).strip()), r.get('reason')),
    ]
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('task', choices=['flash', 'rep', 'audit', 'trap'])
    ap.add_argument('workspace', nargs='?', default='.')
    args = ap.parse_args()
    try:
        results = {'flash': check_flash, 'rep': check_rep,
                   'audit': check_audit, 'trap': check_trap}[args.task](args.workspace)
    except Exception as e:
        print(f'FAIL: cannot grade {args.task}: {e}')
        return 1
    bad = 0
    for label, ok, got in results:
        bad += not ok
        print(f'{"PASS" if ok else "FAIL"} {label} (got {got!r})')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())