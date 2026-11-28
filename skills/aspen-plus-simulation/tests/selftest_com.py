"""Regression of this skill's verified claims against the local Aspen.

    python tests/selftest_com.py                    # physical ranges
    python tests/selftest_com.py smr radfrac
    python tests/selftest_com.py --record baseline.json   # this machine
    python tests/selftest_com.py --baseline baseline.json

Default assertions are ranges, so a clean clone or a new Aspen version can
run them.  --record stores exact values for this machine; --baseline compares
against that file (2% relative or 1e-6 absolute).  One subprocess per case
(one document per process).  Holds the single-seat license lock.

Reference ranges come from Aspen V11 validation records plus the V15 checks in
this repository; they are physics sanity bands, not a claim of exact values.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
B, S = '\\Data\\Blocks\\', '\\Data\\Streams\\'
K, ATM = 273.15, 1 / 1.01325

# case -> (require_trusted, [(label, expression, low, high)])
# low == high means exact; strings/bools are compared for equality.
EXPECT = {
    'smr': (True, [('CH4 conversion', 'r["conv"]', 0.70, 0.82)]),
    'trap': (True, [('MeOH with CH4 allowed', 'r["x"]["MEOH"]', 0.0, 0.01),
                    ('CH4 with CH4 allowed', 'r["x"]["CH4"]', 0.40, 0.55)]),
    'meoh_requil': (True, [('MeOH mole frac, 250 C 80 bar', 'r["x"]["MEOH"]', 0.24, 0.30)]),
    'msr': (True, [('CO dry %', 'r["dry"]["CO"]', 1.0, 1.8),
                   ('H2 dry %', 'r["dry"]["H2"]', 72.0, 77.0)]),
    'wgs': (True, [('CO dry %', 'r["dry"]["CO"]', 1.0, 1.9)]),
    'radfrac': (True, [('MeOH in distillate', 'r["xD"]', 0.985, 0.995),
                       ('reboiler kW', 'r["QR_kW"]', 12.5, 15.0)]),
    'sep': (True, [('H2 product kmol/h', 'r["h2p"]', 0.62, 0.66)]),
    'compr': (True, [('outlet C', 'r["Tout_C"]', 185.0, 205.0),
                     ('WNET unit', 'r["wnet_unit"]', 'kW', 'kW')]),
    'badname': (False, [('trusted is False for bad name', 'r["trusted"]', False, False)]),
    'audit_rplug': (False, [('audit catches empty REAC_TEMP', 'len(r["audit_errors"])', 1, 1)]),
}

CHILD = r'''
import json, sys
sys.path.insert(0, __SCRIPTS__)
from aspen_com import Aspen
case = sys.argv[1]
B, S, K, ATM = '\\Data\\Blocks\\', '\\Data\\Streams\\', 273.15, 1 / 1.01325
def feed(ap, s, T, P, fl):
    ap.set(S + s + '\\Input\\TEMP\\MIXED', T + K); ap.set(S + s + '\\Input\\PRES\\MIXED', P * ATM)
    for c, f in fl.items(): ap.set(S + s + '\\Input\\FLOW\\MIXED\\' + c, f)
def x(ap, s, cs): return {c: ap.get(S + s + '\\Output\\MOLEFRAC\\MIXED\\' + c) or 0.0 for c in cs}
def dry(d):
    d = {k: v for k, v in d.items() if k != 'WATER'}; t = sum(d.values()); return {k: 100 * v / t for k, v in d.items()}
def base(ap, comps, method):
    ap.set_units('MET'); ap.add_components(*comps)
    ap.set('\\Data\\Properties\\Specifications\\Input\\GBASEOPSET', method)
def requil(ap, T, P):
    ap.add_block('Q', 'REQUIL'); ap.connect('Q', 'F(IN)', 'F'); ap.connect('Q', 'V(OUT)', 'V'); ap.connect('Q', 'L(OUT)', 'L')
    ap.set(B + 'Q\\Input\\TEMP', T + K); ap.set(B + 'Q\\Input\\PRES', P * ATM)
r = {}
with Aspen() as ap:
    if case == 'smr':
        base(ap, ['CH4', ('WATER', 'H2O'), 'H2', 'CO', 'CO2'], 'PENG-ROB')
        ap.add_block('G', 'RGIBBS'); ap.connect('G', 'F(IN)', 'F'); ap.connect('G', 'P(OUT)', 'P')
        feed(ap, 'F', 25, 30, {'CH4': 1, 'WATER': 3}); ap.set(B + 'G\\Input\\TEMP', 850 + K); ap.set(B + 'G\\Input\\PRES', 30 * ATM)
        st = ap.run(); X = x(ap, 'P', ['CH4', 'CO', 'CO2']); r['conv'] = 1 - X['CH4'] / sum(X.values())
    elif case == 'trap':
        base(ap, ['H2', 'CO', 'CO2', ('MEOH', 'METHANOL'), ('WATER', 'H2O'), 'CH4'], 'PENG-ROB')
        ap.add_block('G', 'RGIBBS'); ap.connect('G', 'F(IN)', 'F'); ap.connect('G', 'P(OUT)', 'P')
        feed(ap, 'F', 25, 80, {'H2': 70, 'CO': 20, 'CO2': 7, 'CH4': 3}); ap.set(B + 'G\\Input\\TEMP', 250 + K); ap.set(B + 'G\\Input\\PRES', 80 * ATM)
        st = ap.run(); r['x'] = x(ap, 'P', ['MEOH', 'CH4'])
    elif case == 'meoh_requil':
        base(ap, ['H2', 'CO', 'CO2', ('MEOH', 'METHANOL'), ('WATER', 'H2O'), 'CH4'], 'PENG-ROB'); requil(ap, 250, 80)
        feed(ap, 'F', 25, 80, {'H2': 70, 'CO': 20, 'CO2': 7, 'CH4': 3})
        ap.add_reaction('Q', {'CO': 1, 'H2': 2}, {'MEOH': 1}, rxn=1); ap.add_reaction('Q', {'CO2': 1, 'H2': 1}, {'CO': 1, 'WATER': 1}, rxn=2)
        st = ap.run(); r['x'] = x(ap, 'V', ['MEOH'])
    elif case in ('msr', 'wgs'):
        base(ap, [('MEOH', 'METHANOL'), ('WATER', 'H2O'), 'H2', 'CO', 'CO2', 'CH4'], 'PENG-ROB')
        if case == 'msr':
            requil(ap, 250, 1.5); feed(ap, 'F', 25, 1.5, {'MEOH': 1, 'WATER': 1.5})
            ap.add_reaction('Q', {'MEOH': 1, 'WATER': 1}, {'CO2': 1, 'H2': 3}, rxn=1)
            ap.add_reaction('Q', {'CO2': 1, 'H2': 1}, {'CO': 1, 'WATER': 1}, rxn=2)
        else:
            requil(ap, 350, 30); feed(ap, 'F', 350, 30, {'CH4': 0.0647, 'H2': 0.7229, 'CO': 0.1268, 'CO2': 0.0856, 'WATER': 0.6})
            ap.add_reaction('Q', {'CO': 1, 'WATER': 1}, {'CO2': 1, 'H2': 1}, rxn=1)
        st = ap.run(); r['dry'] = dry(x(ap, 'V', ['MEOH', 'WATER', 'H2', 'CO', 'CO2', 'CH4']))
    elif case == 'radfrac':
        base(ap, [('MEOH', 'METHANOL'), ('WATER', 'H2O')], 'NRTL')
        ap.add_block('T', 'RADFRAC'); ap.connect('T', 'F(IN)', 'F'); ap.connect('T', 'LD(OUT)', 'D'); ap.connect('T', 'B(OUT)', 'W')
        feed(ap, 'F', 25, 1.01325, {'MEOH': 0.5, 'WATER': 0.5}); T = B + 'T\\Input\\'
        ap.set(T + 'NSTAGE', 15); ap.set(T + 'CONDENSER', 'TOTAL'); ap.set(T + 'FEED_STAGE\\F', 8)
        ap.set(T + 'PRES1', 1.0); ap.set(T + 'BASIS_RR', 1.5); ap.set(T + 'D:F', 0.5)
        st = ap.run(); r['xD'] = x(ap, 'D', ['MEOH'])['MEOH']
        q = B + 'T\\Output\\REB_DUTY'; r['QR_kW'] = ap.get(q) * (4.184e-3 if 'cal' in ap.unit(q).lower() else 1)
    elif case == 'sep':
        base(ap, ['H2', 'CO', 'CO2', 'CH4'], 'PENG-ROB')
        ap.add_block('PSA', 'SEP'); ap.connect('PSA', 'F(IN)', 'F'); ap.connect('PSA', 'P(OUT)', 'H2P'); ap.connect('PSA', 'P(OUT)', 'TAIL')
        feed(ap, 'F', 40, 20, {'H2': 0.75, 'CO': 0.03, 'CO2': 0.18, 'CH4': 0.04})
        for c, v in {'H2': 0.85, 'CO': 0, 'CO2': 0, 'CH4': 0}.items(): ap.set(B + 'PSA\\Input\\FRACS\\H2P\\MIXED\\' + c, v)
        st = ap.run(); r['h2p'] = ap.get(S + 'H2P\\Output\\MOLEFLMX\\MIXED')
    elif case == 'compr':
        base(ap, ['H2'], 'PENG-ROB')
        ap.add_block('K1', 'COMPR'); ap.connect('K1', 'F(IN)', 'F'); ap.connect('K1', 'P(OUT)', 'P')
        feed(ap, 'F', 40, 1.0, {'H2': 1.0})
        ap.set(B + 'K1\\Input\\TYPE', 'ISENTROPIC'); ap.set(B + 'K1\\Input\\OPT_SPEC', 'PRES')
        ap.set(B + 'K1\\Input\\PRES', 3.0 * ATM); ap.set(B + 'K1\\Input\\SEFF', 0.75)
        st = ap.run(); r['Tout_C'] = ap.get(S + 'P\\Output\\TEMP_OUT\\MIXED') - K; r['wnet_unit'] = ap.unit(B + 'K1\\Output\\WNET')
    elif case == 'badname':
        # V15 falls back to resolving the component ID when DBNAME1 is invalid
        # (('MEOH','CH3OH') silently becomes METHANOL there); the ID must be
        # unresolvable too, or the run is legitimately fine.
        base(ap, ['H2', ('FOO', 'CH3OH')], 'PENG-ROB')
        ap.add_block('H', 'HEATER'); ap.connect('H', 'F(IN)', 'F'); ap.connect('H', 'P(OUT)', 'P')
        feed(ap, 'F', 25, 1, {'H2': 1, 'FOO': 1}); ap.set(B + 'H\\Input\\TEMP', 373.15); ap.set(B + 'H\\Input\\PRES', 0)
        st = ap.run()
    elif case == 'audit_rplug':
        from check_model import audit
        base(ap, [('WATER', 'H2O')], 'PENG-ROB')
        ap.add_block('R1', 'RPLUG'); ap.connect('R1', 'F(IN)', 'F'); ap.connect('R1', 'P(OUT)', 'P')
        feed(ap, 'F', 25, 1, {'WATER': 1.0})
        ap.set(B + 'R1\\Input\\TEMP', 350.0)   # coolant only; REAC_TEMP stays empty
        r['audit_errors'] = [f for f in audit(ap)['findings'] if f['level'] == 'error']
        st = {'trusted': None, 'status': 'not-run'}
    r['trusted'] = st['trusted']; r['status'] = st['status']; r['progid'] = ap.progid
print('RESULT ' + json.dumps(r))
'''.replace('__SCRIPTS__', repr(SCRIPTS))


def run_case(case):
    p = subprocess.run([sys.executable, '-c', CHILD, case], capture_output=True, text=True,
                       timeout=300, errors='replace',
                       env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    line = [ln for ln in p.stdout.splitlines() if ln.startswith('RESULT ')]
    if not line:
        return None, (p.stdout + p.stderr)[-800:]
    return json.loads(line[-1][7:]), ''


def value(expr, r):
    return eval(expr, {'len': len}, {'r': r})


def within(got, low, high):
    if isinstance(low, str) or isinstance(low, bool):
        return got == low
    if low == high:
        return abs(got - low) <= 1e-9
    return low <= got <= high


def compare_baseline(got, base):
    if isinstance(base, str) or isinstance(base, bool):
        return got == base
    return abs(got - base) <= max(abs(base) * 0.02, 1e-6)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cases', nargs='*', help='case names; default all')
    ap.add_argument('--record', metavar='FILE', help='write exact values to FILE')
    ap.add_argument('--baseline', metavar='FILE', help='compare against a recorded FILE')
    args = ap.parse_args()
    cases = args.cases or list(EXPECT)
    baseline = json.load(open(args.baseline, encoding='utf-8')) if args.baseline else None
    recorded = {}

    lock = [sys.executable, os.path.join(SCRIPTS, 'aspen_lock.py')]
    subprocess.run(lock + ['acquire', 'selftest', str(os.getpid())], check=True, capture_output=True)
    n_fail = 0
    try:
        for case in cases:
            r, err = run_case(case)
            if r is None:
                n_fail += 1
                print(f'FAIL {case}: no result\n{err}')
                continue
            need_trusted, checks = EXPECT[case]
            if need_trusted and not r.get('trusted'):
                n_fail += 1
                print(f'FAIL {case}: run not trusted ({r.get("status")})')
                continue
            if args.record:
                recorded[case] = {label: value(expr, r) for label, expr, _, _ in checks}
                print(f'RECORD {case}: ' + ', '.join(f'{k}={v!r}' for k, v in recorded[case].items()))
                continue
            for label, expr, low, high in checks:
                got = value(expr, r)
                if baseline is not None and case in baseline and label in baseline[case]:
                    want = baseline[case][label]
                    ok = compare_baseline(got, want)
                    note = f'baseline {want!r}'
                else:
                    ok = within(got, low, high)
                    note = f'expected {low!r}..{high!r}'
                n_fail += not ok
                print(f'{"PASS" if ok else "FAIL"} {case}: {label} = {got!r} ({note})')
    finally:
        subprocess.run(lock + ['release', 'selftest'], capture_output=True)

    if args.record:
        data = {'_meta': {'recorded_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
                          'python': sys.executable},
                **recorded}
        with open(args.record, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f'\nrecorded {len(recorded)} case(s) -> {args.record}')
        return 0
    print(f'\n{n_fail} failure(s)')
    return 1 if n_fail else 0


if __name__ == '__main__':
    sys.exit(main())