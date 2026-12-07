# -*- coding: utf-8 -*-
"""
Offline unit tests for the Sitespeed connectivity settings.

No network or Docker access is needed. Run from the repository root:

    python -m unittest unittests.test_sitespeed_connectivity
"""
# pylint: disable=missing-function-docstring
import os
import sys
import unittest
from unittest import mock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from helpers import setting_helper  # noqa: E402  pylint: disable=wrong-import-position
from tests import performance_sitespeed_io as sitespeed  # noqa: E402  pylint: disable=wrong-import-position


class ConnectivityArgsTests(unittest.TestCase):
    """The profile and engine come from settings."""

    def setUp(self):
        self._saved = dict(setting_helper.config)

    def tearDown(self):
        setting_helper.config.clear()
        setting_helper.config.update(self._saved)

    def _set(self, name, value):
        self.assertTrue(setting_helper.set_config_from_cmd(f'{name}={value}'))

    def test_defaults_keep_current_behaviour(self):
        self._set('tests.sitespeed.connectivity.engine', '')
        self._set('tests.sitespeed.connectivity.mobile', '')
        self._set('tests.sitespeed.connectivity.desktop', '')
        self.assertEqual(sitespeed.get_connectivity_args('mobile'),
                         '--connectivity.profile 3gfast ')
        self.assertEqual(sitespeed.get_connectivity_args('desktop'),
                         '--connectivity.profile native ')
        self.assertFalse(sitespeed.uses_throttle_engine())

    def test_named_profile_with_throttle_engine(self):
        self._set('tests.sitespeed.connectivity.engine', 'throttle')
        self._set('tests.sitespeed.connectivity.mobile', '4g')
        self.assertEqual(
            sitespeed.get_connectivity_args('mobile'),
            '--browsertime.connectivity.profile 4g '
            '--browsertime.connectivity.engine throttle ')
        self.assertTrue(sitespeed.uses_throttle_engine())

    def test_custom_profile(self):
        self._set('tests.sitespeed.connectivity.engine', 'throttle')
        self._set('tests.sitespeed.connectivity.desktop', 'custom:20000/5000/20')
        self.assertEqual(
            sitespeed.get_connectivity_args('desktop'),
            '--browsertime.connectivity.profile custom '
            '--browsertime.connectivity.down 20000 '
            '--browsertime.connectivity.up 5000 '
            '--browsertime.connectivity.rtt 20 '
            '--browsertime.connectivity.engine throttle ')

    def test_bad_custom_profile_is_refused(self):
        self._set('tests.sitespeed.connectivity.engine', 'throttle')
        self._set('tests.sitespeed.connectivity.desktop', 'custom:fast')
        with self.assertRaises(ValueError):
            sitespeed.get_connectivity_args('desktop')

    def test_docker_gets_net_admin_only_with_throttle(self):
        self._set('tests.sitespeed.docker.use', 'true')
        self._set('tests.sitespeed.connectivity.engine', 'throttle')
        with mock.patch.object(sitespeed, 'get_dependency_version', return_value='43.0.0'), \
                mock.patch.object(sitespeed.subprocess, 'Popen') as popen:
            popen.return_value.__enter__.return_value.communicate.return_value = (b'', b'')
            sitespeed.get_result('https://example.com')
            command = popen.call_args[0][0]
        self.assertIn('--cap-add=NET_ADMIN', command)

        self._set('tests.sitespeed.connectivity.engine', '')
        with mock.patch.object(sitespeed, 'get_dependency_version', return_value='43.0.0'), \
                mock.patch.object(sitespeed.subprocess, 'Popen') as popen:
            popen.return_value.__enter__.return_value.communicate.return_value = (b'', b'')
            sitespeed.get_result('https://example.com')
            command = popen.call_args[0][0]
        self.assertNotIn('--cap-add=NET_ADMIN', command)

    def test_profile_without_engine_is_unchanged(self):
        self._set('tests.sitespeed.connectivity.engine', '')
        self._set('tests.sitespeed.connectivity.mobile', 'lte')
        self.assertEqual(sitespeed.get_connectivity_args('mobile'),
                         '--connectivity.profile lte ')

    def test_failed_throttle_throws_the_result_away(self):
        output = ('INFO: [browsertime.connectivity] Setting connectivity profile 3g\n'
                  'ERROR: Command failed: sudo ip link add ifb0 type ifb\n'
                  'INFO: https://example.com 10 requests, TTFB: 100ms')
        self._set('tests.sitespeed.docker.use', 'true')
        self._set('tests.sitespeed.connectivity.engine', 'throttle')
        with mock.patch.object(sitespeed, 'get_dependency_version', return_value='43.0.0'), \
                mock.patch.object(sitespeed.subprocess, 'Popen') as popen:
            popen.return_value.__enter__.return_value.communicate.return_value = (
                output.encode(), b'')
            self.assertEqual(sitespeed.get_result('https://example.com'), '')

        # Without throttle the same text is not a reason to throw anything away
        self._set('tests.sitespeed.connectivity.engine', '')
        self.assertFalse(sitespeed.throttle_failed(output))


    def test_chrome_engine_uses_prescript_with_profile_values(self):
        self._set('tests.sitespeed.connectivity.engine', 'chrome')
        self._set('tests.sitespeed.connectivity.mobile', 'lte')
        self._set('tests.sitespeed.connectivity.desktop', 'custom:20000/5000/20')
        self.assertEqual(
            sitespeed.get_connectivity_args('mobile'),
            '--preScript chrome-network.cjs '
            '--browsertime.webperf.networkDown 12000 '
            '--browsertime.webperf.networkUp 12000 '
            '--browsertime.webperf.networkRtt 35 ')
        self.assertEqual(
            sitespeed.get_connectivity_args('desktop'),
            '--preScript chrome-network.cjs '
            '--browsertime.webperf.networkDown 20000 '
            '--browsertime.webperf.networkUp 5000 '
            '--browsertime.webperf.networkRtt 20 ')
        self.assertFalse(sitespeed.uses_throttle_engine())

    def test_chrome_engine_native_is_not_shaped(self):
        self._set('tests.sitespeed.connectivity.engine', 'chrome')
        self._set('tests.sitespeed.connectivity.desktop', 'native')
        self.assertEqual(sitespeed.get_connectivity_args('desktop'), '')
        self.assertFalse(sitespeed.throttle_failed('no marker', 'desktop'))

    def test_chrome_engine_unknown_profile_is_refused(self):
        self._set('tests.sitespeed.connectivity.engine', 'chrome')
        self._set('tests.sitespeed.connectivity.mobile', '5g')
        with self.assertRaises(ValueError):
            sitespeed.get_connectivity_args('mobile')

    def test_chrome_engine_needs_the_shaped_line(self):
        self._set('tests.sitespeed.connectivity.engine', 'chrome')
        self._set('tests.sitespeed.connectivity.mobile', 'lte')
        self.assertTrue(sitespeed.throttle_failed('INFO: https://x TTFB: 1ms', 'mobile'))
        self.assertFalse(sitespeed.throttle_failed(
            'INFO: WEBPERF NETWORK SHAPED: 12000/12000/35\nINFO: https://x', 'mobile'))


if __name__ == '__main__':
    unittest.main()
