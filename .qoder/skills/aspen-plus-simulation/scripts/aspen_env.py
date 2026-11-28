"""Capability cache shared by probe_aspen_com.py and aspen_com.py.

The Aspen COM surface differs by machine and version.  Probe once, cache the
result per user, and let the driver pick a channel.  The cache lives outside
the repository; it holds capabilities, never simulation results.
"""
import json
import os
import platform
import sys
import time

SCHEMA = 1


def cache_path():
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    return os.path.join(base, 'aspen-skill', 'capabilities.json')


def _pywin32_version():
    try:
        from importlib.metadata import version
        return version('pywin32')
    except Exception:
        return 'unknown'


def fingerprint():
    """Fields that change when the COM surface may have changed."""
    return {
        'python': os.path.realpath(sys.executable),
        'python_version': platform.python_version(),
        'pywin32': _pywin32_version(),
        'os': platform.platform(),
    }


def load():
    try:
        with open(cache_path(), encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if data.get('schema') != SCHEMA or data.get('fingerprint') != fingerprint():
        return None
    return data


def save(channels, progids, basic=None):
    data = {
        'schema': SCHEMA,
        'fingerprint': fingerprint(),
        'progids': progids,
        'basic': basic or {},
        'channels': channels,
        'verified_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
    }
    path = cache_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    return data


def progid(role='batch'):
    """Return the cached ProgID for a role: batch, gui or inp."""
    data = load()
    if not data:
        raise RuntimeError(
            'No valid Aspen capability cache for this Python/environment. Run:\n'
            '  python scripts/probe_aspen_com.py\n'
            'then retry. Use probe --force after an Aspen upgrade.')
    channel = data.get('channels', {}).get(role) or {}
    if not channel.get('ok'):
        raise RuntimeError(
            f'Aspen channel {role!r} is not available here. '
            f'See {cache_path()} or re-run probe_aspen_com.py --force.')
    return channel['progid']