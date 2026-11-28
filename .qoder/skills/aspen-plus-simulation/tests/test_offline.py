"""Offline tests: no Aspen, no license, no pywin32 required.

    python -m unittest tests.test_offline -v
    python tests/test_offline.py
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), 'scripts')
sys.path.insert(0, SCRIPTS)

import aspen_env
import probe_aspen_com
from parse_rep_template import Rep, to_float


class TestNumbers(unittest.TestCase):
    def test_fortran_numbers(self):
        self.assertAlmostEqual(to_float('7.6976-02'), 0.076976)
        self.assertAlmostEqual(to_float('-2.3300+04'), -23300.0)
        self.assertAlmostEqual(to_float('1.2D+03'), 1200.0)
        self.assertEqual(to_float('0.0'), 0.0)


class TestRep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = Rep(os.path.join(HERE, 'fixtures', 'mini.rep'))

    def test_blocks(self):
        self.assertGreaterEqual(len(self.rep.blocks), 4)
        self.assertIn('RADFRAC', self.rep.blocks)
        self.assertEqual(self.rep.blocks['RADFRAC']['model'], 'RADFRAC')

    def test_streams(self):
        self.assertTrue(self.rep.streams)
        s = self.rep.stream('PRODUCT')
        self.assertIn('STATE VARIABLES', s)
        self.assertTrue(any(k.startswith('TEMP') for k in s['STATE VARIABLES']))

    def test_status(self):
        self.assertIn('PROBLEM STATUS', self.rep.text)
        self.assertTrue(self.rep.status())


class TestCache(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='aspen_cache_test_')
        self.old = os.environ.get('LOCALAPPDATA')
        os.environ['LOCALAPPDATA'] = self.tmp

    def tearDown(self):
        if self.old is None:
            os.environ.pop('LOCALAPPDATA', None)
        else:
            os.environ['LOCALAPPDATA'] = self.old

    def test_roundtrip(self):
        self.assertIsNone(aspen_env.load())
        aspen_env.save({'batch': {'progid': 'X', 'ok': True}}, ['X'])
        data = aspen_env.load()
        self.assertEqual(data['channels']['batch']['progid'], 'X')
        self.assertEqual(aspen_env.progid('batch'), 'X')

    def test_fingerprint_mismatch(self):
        aspen_env.save({'batch': {'progid': 'X', 'ok': True}}, ['X'])
        path = aspen_env.cache_path()
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        data['fingerprint']['python'] = 'other'
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        self.assertIsNone(aspen_env.load())


class TestProgidRank(unittest.TestCase):
    def test_inproc_first_then_newest(self):
        order = sorted(['Apwn.Document', 'Apwn.Document.41.0', 'Apwn.Document.IP',
                        'Apwn.Document.IP.41.0'], key=probe_aspen_com.rank)
        self.assertEqual(order[0], 'Apwn.Document.IP.41.0')
        self.assertEqual(order[1], 'Apwn.Document.IP')
        self.assertEqual(order[-1], 'Apwn.Document')


class TestLock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='aspen_lock_test_')
        self.env = {**os.environ, 'ASPEN_LOCK_DIR': self.tmp}
        self.cmd = [sys.executable, os.path.join(SCRIPTS, 'aspen_lock.py')]

    def run_lock(self, *args):
        return subprocess.run(self.cmd + list(args), env=self.env,
                              capture_output=True, text=True, errors='replace')

    def test_acquire_release(self):
        self.assertEqual(self.run_lock('acquire', 'job1').returncode, 0)
        self.assertIn('job1', self.run_lock('status').stdout)
        self.assertEqual(self.run_lock('release', 'job1').returncode, 0)
        self.assertIn('no lock', self.run_lock('status').stdout)

    def test_dead_owner_is_reclaimed(self):
        d = os.path.join(self.tmp, '.aspen_lock')
        os.mkdir(d)
        with open(os.path.join(d, 'owner'), 'w', encoding='utf-8') as f:
            json.dump({'rid': 'dead', 'pid': 999999, 'host': 'x', 'time': 0}, f)
        old = time.time() - 7200
        os.utime(d, (old, old))
        self.assertEqual(self.run_lock('acquire', 'job2').returncode, 0)
        self.assertIn('job2', self.run_lock('status').stdout)
        self.run_lock('release', 'job2')


if __name__ == '__main__':
    unittest.main(verbosity=2)