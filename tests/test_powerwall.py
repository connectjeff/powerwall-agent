import importlib.util
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / 'skills/tesla-powerwall/scripts'
def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
pw = load('powerwall', 'powerwall.py')
login = load('login', 'tesla_login.py')

class PowerwallTests(unittest.TestCase):
    def test_dry_run_never_sends(self):
        args = pw.parser().parse_args(['set-reserve', '--site-id', '123', '--percent', '25'])
        with patch.object(pw, 'request') as req:
            self.assertEqual(pw.run(args)['payload'], {'backup_reserve_percent': 25})
            req.assert_not_called()
    def test_control_payload(self):
        args = pw.parser().parse_args(['storm-mode', '--site-id', '123', '--enabled', 'false', '--execute'])
        with patch.object(pw, 'request', return_value={'response': {'result': True}}) as req:
            pw.run(args)
            self.assertEqual(req.call_args.kwargs['payload'], {'enabled': False})
    def test_invalid_reserve_and_site(self):
        for values in (['set-reserve', '--site-id', '1', '--percent', 'nan'], ['status', '--site-id', '../1']):
            with self.assertRaises(ValueError):
                pw.run(pw.parser().parse_args(values))
    def test_history_query(self):
        args = pw.parser().parse_args(['history', '--site-id', '1', '--period', 'day', '--start-date', 'start', '--end-date', 'end', '--time-zone', 'America/New_York'])
        with patch.object(pw, 'request') as req:
            pw.run(args)
            self.assertEqual(req.call_args.args[3]['time_zone'], 'America/New_York')
    def test_private_token_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'token.json'
            login.save(path, {'access_token': 'secret', 'refresh_token': 'refresh'})
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(json.loads(path.read_text())['access_token'], 'secret')

if __name__ == '__main__': unittest.main()
