"""Probe the Aspen COM surface and cache the result.

    python probe_aspen_com.py            # full probe, writes the cache
    python probe_aspen_com.py --json     # same, machine-readable on stdout
    python probe_aspen_com.py --progid Apwn.Document.IP --progid Apwn.Document.41.0

The probe answers three questions separately:

  batch  can a document be created, built, run and saved without a window?
  gui    does Visible=True create a real window (out-of-process only)?
  inp    can a .inp exported by this Aspen be opened again and run?

Results go to %LOCALAPPDATA%/aspen-skill/capabilities.json and are reused by
aspen_com.py.  Re-run after an Aspen upgrade, Python change or licence change.
The probe never opens a user model; it builds a throw-away water heater in a
temporary directory.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aspen_env

CHILD = r'''
import json, os, sys, time, traceback

mode, progid, tmpdir, inp_path = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
res = {'mode': mode, 'progid': progid, 'ok': False, 'stage': 'start',
       'dispatch_s': None, 'init_s': None, 'run_s': None,
       'status': None, 'units': [], 'blocks': [],
       'save': None, 'inp_export': None,
       'visible_requested': False, 'visible_readback': None,
       'visible_window': False, 'visible_error': None, 'error': None}
t0 = time.time()

def setv(doc, path, value):
    node = doc.Tree.FindNode(path)
    if node is None:
        raise RuntimeError('node not found: ' + path)
    node.Value = value

def snapshot():
    try:
        import win32gui, win32process
    except Exception as e:
        return {'_error': repr(e)}
    out = {}
    def cb(h, _):
        if win32gui.IsWindowVisible(h):
            title = win32gui.GetWindowText(h)
            if title:
                _, pid = win32process.GetWindowThreadProcessId(h)
                out[h] = (pid, title)
        return True
    win32gui.EnumWindows(cb, None)
    return out

try:
    import pythoncom, win32com.client as w
    pythoncom.CoInitialize()
    t = time.time()
    doc = w.Dispatch(progid)
    res['dispatch_s'] = round(time.time() - t, 1)
    res['stage'] = 'dispatch'

    if mode == 'inp':
        t = time.time()
        doc.InitFromFile2(inp_path)
        res['init_s'] = round(time.time() - t, 1)
        res['stage'] = 'init'
        res['blocks'] = [e.Name for e in doc.Tree.FindNode(r'\Data\Blocks').Elements]
        t = time.time()
        doc.Engine.Run2()
        res['run_s'] = round(time.time() - t, 1)
        res['status'] = doc.Tree.FindNode(
            r'\Data\Results Summary\Run-Status\Output\UOSSTAT2').Value
        res['ok'] = res['status'] in (8, 10)
        res['stage'] = 'done'
        raise SystemExit

    t = time.time()
    doc.InitNew2()
    res['init_s'] = round(time.time() - t, 1)
    res['stage'] = 'init'
    res['units'] = [e.Name for e in doc.Tree.FindNode(r'\Data\Setup\Units-Sets').Elements]

    if mode == 'basic':
        res['ok'] = True
        res['stage'] = 'done'
        raise SystemExit

    # full build: one water stream through one heater
    res['stage'] = 'build'
    setv(doc, r'\Data\Setup\Global\Input\INSET', 'MET')
    setv(doc, r'\Data\Setup\Global\Input\OUTSET', 'MET')
    comp = doc.Tree.FindNode(r'\Data\Components\Specifications\Input\TYPE')
    comp.Elements.InsertRow(0, 0)
    comp.Elements.LabelNode(0, 0)[0].Value = 'WATER'
    setv(doc, r'\Data\Components\Specifications\Input\DBNAME1\WATER', 'H2O')
    setv(doc, r'\Data\Properties\Specifications\Input\GBASEOPSET', 'PENG-ROB')
    doc.Tree.FindNode(r'\Data\Blocks').Elements.Add('H1!HEATER')
    doc.Tree.FindNode(r'\Data\Streams').Elements.Add('FEED')
    doc.Tree.FindNode(r'\Data\Blocks\H1\Ports\F(IN)').Elements.Add('FEED')
    doc.Tree.FindNode(r'\Data\Streams').Elements.Add('PROD')
    doc.Tree.FindNode(r'\Data\Blocks\H1\Ports\P(OUT)').Elements.Add('PROD')
    setv(doc, r'\Data\Streams\FEED\Input\TEMP\MIXED', 298.15)
    setv(doc, r'\Data\Streams\FEED\Input\PRES\MIXED', 1.0)
    setv(doc, r'\Data\Streams\FEED\Input\FLOW\MIXED\WATER', 1.0)
    setv(doc, r'\Data\Blocks\H1\Input\TEMP', 350.0)
    setv(doc, r'\Data\Blocks\H1\Input\PRES', 0.0)

    res['stage'] = 'run'
    t = time.time()
    doc.Engine.Run2()
    res['run_s'] = round(time.time() - t, 1)
    res['status'] = doc.Tree.FindNode(
        r'\Data\Results Summary\Run-Status\Output\UOSSTAT2').Value

    res['stage'] = 'export'
    base = os.path.join(tmpdir, 'probe_export')
    doc.Export(4, base)
    if os.path.exists(base + '.inp'):
        res['inp_export'] = base + '.inp'

    res['stage'] = 'save'
    bkp = os.path.join(tmpdir, 'probe_save.bkp')
    doc.SaveAs(bkp)
    res['save'] = {'path': bkp, 'bytes': os.path.getsize(bkp) if os.path.exists(bkp) else 0}

    res['stage'] = 'visible'
    before = snapshot()
    res['visible_requested'] = True
    try:
        doc.Visible = True
        res['visible_readback'] = bool(doc.Visible)
        deadline = time.time() + 10
        while time.time() < deadline:
            time.sleep(0.5)
            after = snapshot()
            if '_error' in after:
                res['visible_error'] = after['_error']
                break
            new = [(pid, title) for h, (pid, title) in after.items()
                   if h not in before and 'aspen' in title.lower()]
            if new:
                res['visible_window'] = True
                break
    except Exception as e:
        res['visible_error'] = repr(e)

    res['ok'] = bool(res['status'] in (8, 10) and res['save'] and res['save']['bytes'] > 0)
    res['stage'] = 'done'
except SystemExit:
    pass
except Exception as e:
    res['error'] = repr(e)
    res['traceback'] = traceback.format_exc(limit=3)
finally:
    try:
        doc.Close()
    except Exception:
        pass

print('RESULT ' + json.dumps(res))
'''


def registered_progids():
    try:
        import winreg
    except ImportError:
        return []
    out = []
    with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, '') as root:
        i = 0
        while True:
            try:
                name = winreg.EnumKey(root, i)
            except OSError:
                break
            if name.lower().startswith('apwn.document'):
                out.append(name)
            i += 1
    return sorted(out)


def running_aspen():
    try:
        txt = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True,
                             text=True, errors='replace').stdout
    except OSError:
        return []
    names = ('aspenplus.exe', 'apmain.exe', 'apwn.exe', 'aspenplusgui.exe')
    return [ln.split(',')[0].strip('"') + ' pid ' + ln.split(',')[1].strip('"')
            for ln in txt.splitlines()
            if ln.split(',')[0].strip('"').lower() in names]


def rank(progid):
    ip = 0 if '.ip' in progid.lower() else 1
    m = re.search(r'\.(\d+)\.0$', progid)
    return ip, -(int(m.group(1)) if m else 0), progid.lower()


def run_child(mode, progid, tmpdir, timeout, inp_path=''):
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
    try:
        p = subprocess.run([sys.executable, '-c', CHILD, mode, progid, tmpdir, inp_path],
                           capture_output=True, text=True, timeout=timeout,
                           errors='replace', env=env, cwd=tmpdir)
        out = (p.stdout + p.stderr).strip()
        line = [ln for ln in p.stdout.splitlines() if ln.startswith('RESULT ')]
        if not line:
            return {'ok': False, 'stage': 'no-result', 'error': out[-800:]}
        return json.loads(line[-1][7:])
    except subprocess.TimeoutExpired as e:
        out = e.stdout or ''
        if isinstance(out, bytes):
            out = out.decode(errors='replace')
        return {'ok': False, 'stage': 'timeout', 'error': out.strip()[-800:]}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--timeout', type=float, default=120, help='seconds per child process')
    ap.add_argument('--progid', action='append', help='probe only these ProgIDs')
    ap.add_argument('--json', action='store_true', help='JSON on stdout, diagnostics on stderr')
    args = ap.parse_args()

    def log(*a):
        print(*a, file=sys.stderr)

    regs = registered_progids()
    procs = running_aspen()
    log('Registered ProgIDs:', ', '.join(regs) or 'none found')
    log('Running Aspen processes:', ', '.join(procs) or 'none')
    if procs:
        log('Note: an open GUI may hold the only licence seat; the probe can fail for that reason.')

    cands = args.progid or sorted(regs, key=rank) or ['Apwn.Document']
    tmpdir = tempfile.mkdtemp(prefix='aspen_probe_')
    basic = {}
    try:
        for progid in cands:
            log(f'\n== {progid} (basic)')
            r = run_child('basic', progid, tmpdir, args.timeout)
            basic[progid] = r
            log(f"  ok={r.get('ok')} dispatch={r.get('dispatch_s')}s "
                f"init={r.get('init_s')}s stage={r.get('stage')}")
            if r.get('error'):
                log('  ' + str(r['error'])[-500:])

        usable = [p for p, r in basic.items() if r.get('ok')]
        ip = next((p for p in usable if '.ip' in p.lower()), None)
        oop = next((p for p in usable if '.ip' not in p.lower()), None)
        full = {}
        for progid in [p for p in (ip, oop) if p]:
            log(f'\n== {progid} (full build + run + save + visible)')
            r = run_child('full', progid, tmpdir, args.timeout)
            full[progid] = r
            log(f"  ok={r.get('ok')} stage={r.get('stage')} status={r.get('status')} "
                f"window={r.get('visible_window')} save={bool(r.get('save'))}")
            if r.get('error'):
                log('  ' + str(r['error'])[-500:])

        def total(r):
            return round(sum(r.get(k) or 0 for k in ('dispatch_s', 'init_s', 'run_s')), 1)

        batch = None
        for progid in (ip, oop):
            if progid and full.get(progid, {}).get('ok'):
                batch = {'progid': progid, 'ok': True, 'seconds': total(full[progid]),
                         'run_status': full[progid].get('status'),
                         'save': bool(full[progid].get('save'))}
                break
        if batch is None and usable:
            first = usable[0]
            batch = {'progid': first, 'ok': False, 'seconds': total(basic[first]),
                     'stage': basic[first].get('stage')}

        gui = {'progid': oop, 'ok': False}
        if oop and full.get(oop, {}).get('visible_window'):
            gui = {'progid': oop, 'ok': True, 'window': True,
                   'seconds': total(full[oop])}

        inp = {'progid': oop, 'ok': False}
        exported = full.get(oop or '', {}).get('inp_export')
        if oop and exported and os.path.exists(exported):
            log(f'\n== {oop} (.inp round-trip)')
            r = run_child('inp', oop, tmpdir, args.timeout, exported)
            inp = {'progid': oop, 'ok': bool(r.get('ok')), 'seconds': total(r),
                   'run_status': r.get('status'), 'stage': r.get('stage')}
            if r.get('error'):
                log('  ' + str(r['error'])[-500:])
            log(f"  ok={inp['ok']} status={inp.get('run_status')} stage={inp.get('stage')}")

        channels = {'batch': batch, 'gui': gui, 'inp': inp}
        data = aspen_env.save(channels, regs, basic={p: {
            'ok': r.get('ok'), 'stage': r.get('stage'),
            'dispatch_s': r.get('dispatch_s'), 'init_s': r.get('init_s')}
            for p, r in basic.items()})
    finally:
        for root, dirs, files in os.walk(tmpdir, topdown=False):
            for f in files:
                try:
                    os.remove(os.path.join(root, f))
                except OSError:
                    pass
            for d in dirs:
                try:
                    os.rmdir(os.path.join(root, d))
                except OSError:
                    pass
        try:
            os.rmdir(tmpdir)
        except OSError:
            pass

    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        log('\n== Result')
        for name, ch in data['channels'].items():
            log(f"  {name:5s} {str(ch.get('ok')):5s} {ch.get('progid') or '-'}")
        log(f"cache: {aspen_env.cache_path()}")
    return 0 if data['channels']['batch'].get('ok') else 2


if __name__ == '__main__':
    sys.exit(main())