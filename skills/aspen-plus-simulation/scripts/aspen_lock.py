"""Queue for a single-seat Aspen license shared by parallel agents or scripts.

    python aspen_lock.py acquire <run-id> [pid]   # blocks until the seat is free
    python aspen_lock.py release <run-id>
    python aspen_lock.py status

The owner file records run-id, pid, host and time.  Pass the PID of the
long-running job when it differs from the caller's parent; otherwise the
parent process is recorded.  A live PID is never stolen, however old the
lock is.  A dead PID is reclaimed after 60 s; a legacy lock without a PID is
reclaimed after 30 min.

The lock is a cooperation mechanism, not a machine-level security boundary.
Every job that uses Aspen should take it, including probe and selftest.
ASPEN_LOCK_DIR overrides the location for testing.
"""
import csv
import io
import json
import os
import socket
import subprocess
import sys
import time

BASE = os.environ.get('ASPEN_LOCK_DIR') or os.path.dirname(os.path.abspath(__file__))
D = os.path.join(BASE, '.aspen_lock')
OWNER = os.path.join(D, 'owner')
LOG = os.path.join(BASE, 'aspen_lock.log')
STALE = 30 * 60
DEAD_GRACE = 60


def log(msg):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + msg + '\n')


def pid_alive(pid):
    if not pid or pid <= 0:
        return False
    try:
        out = subprocess.run(['tasklist', '/fi', f'PID eq {pid}', '/fo', 'csv', '/nh'],
                             capture_output=True, text=True, errors='replace').stdout
    except OSError:
        return True  # cannot check: assume alive rather than steal
    for row in csv.reader(io.StringIO(out)):
        if len(row) > 1 and row[1].strip('"') == str(pid):
            return True
    return False


def read_owner():
    try:
        with open(OWNER, encoding='utf-8') as f:
            raw = f.read().strip()
    except OSError:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return {'rid': raw, 'pid': 0, 'host': '', 'time': 0}


def age():
    try:
        return time.time() - os.path.getmtime(D)
    except OSError:
        return 0


def remove_lock():
    try:
        os.remove(OWNER)
    except OSError:
        pass
    try:
        os.rmdir(D)
    except OSError:
        pass


def acquire(rid, pid):
    t0 = time.time()
    while True:
        try:
            os.mkdir(D)
            with open(OWNER, 'w', encoding='utf-8') as f:
                json.dump({'rid': rid, 'pid': pid, 'host': socket.gethostname(),
                           'time': time.time()}, f)
            log(f'acquire {rid} pid {pid} after {time.time() - t0:.0f}s')
            print(f'lock acquired by {rid} (pid {pid})')
            return 0
        except FileExistsError:
            info = read_owner()
            a = age()
            if info is None:
                stale = a > DEAD_GRACE
            else:
                p = info.get('pid') or 0
                stale = ((not pid_alive(p)) and a > DEAD_GRACE) if p else (a > STALE)
            if stale:
                log(f'stale lock of {info} taken by {rid}')
                remove_lock()
                continue
            time.sleep(5)


def release(rid):
    info = read_owner()
    if info and info.get('rid') == rid:
        remove_lock()
        log(f'release {rid}')
        print('released')
        return 0
    if info:
        print(f"lock held by {info.get('rid')}, not {rid}; nothing released")
    else:
        print('no lock held')
    return 1


def status():
    info = read_owner()
    if not info:
        print('no lock held')
        return 0
    print(json.dumps({**info, 'age_s': round(age())}, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    cmd = sys.argv[1]
    if cmd == 'acquire':
        rid = sys.argv[2]
        pid = int(sys.argv[3]) if len(sys.argv) > 3 else os.getppid()
        sys.exit(acquire(rid, pid))
    if cmd == 'release':
        sys.exit(release(sys.argv[2]))
    if cmd == 'status':
        sys.exit(status())
    raise SystemExit(__doc__)