"""Refusal isolation must retain declared same-class dependencies."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from native_round_trip import first_error, required_variants, run_ibcmd


class NativeWorkspace(unittest.TestCase):
    def run_command(self, args):
        done = SimpleNamespace(returncode=0, stdout='ok', stderr='')
        with patch('native_round_trip.subprocess.run', return_value=done) as native:
            self.assertEqual(run_ibcmd(args, 'native', Path('fresh-work'),
                                      'infobase', 'create', '--db-path=fresh-base'), (True, 'ok'))
        return native.call_args.args[0]

    def test_default_workspace_remains_under_fresh_work(self):
        for args in [SimpleNamespace(), SimpleNamespace(ibcmd_data=None)]:
            command = self.run_command(args)
            self.assertEqual(command[-1], '--data=' + str(Path('fresh-work') / 'ibcmd-data'))

    def test_explicit_workspace_does_not_change_fresh_base_or_command(self):
        command = self.run_command(SimpleNamespace(ibcmd_data=Path('completed runtime cache')))
        self.assertEqual(command, ['native', 'infobase', 'create', '--db-path=fresh-base',
                                   '--data=completed runtime cache'])


class Dependencies(unittest.TestCase):
    def test_public_diagnostic_removes_both_path_spellings_before_truncation(self):
        root = 'F:/scratch/' + 'long-' * 80
        output = '[ERROR] ' + root.replace('/', '\\') + '/Form.xml: invalid enum'
        self.assertEqual(first_error(output, [root]), '[ERROR] <work>/Form.xml: invalid enum')

    def test_dependencies_are_explicit_and_known(self):
        self.assertEqual(required_variants({}, ['Template', 'One']), set())
        self.assertEqual(required_variants({'required_variants': ['One']}, ['Template', 'One']), {'One'})
        with self.assertRaises(SystemExit):
            required_variants({'required_variants': ['Missing']}, ['Template', 'One'])
        with self.assertRaises(SystemExit):
            required_variants({'required_variants': 'One'}, ['Template', 'One'])


if __name__ == '__main__':
    unittest.main()
