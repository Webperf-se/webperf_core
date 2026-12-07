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
            '--connectivity.profile 4g --connectivity.engine throttle ')
        self.assertTrue(sitespeed.uses_throttle_engine())

    def test_custom_profile(self):
        self._set('tests.sitespeed.connectivity.engine', 'throttle')
        self._set('tests.sitespeed.connectivity.desktop', 'custom:20000/5000/20')
        self.assertEqual(
            sitespeed.get_connectivity_args('desktop'),
            '--connectivity.profile custom --connectivity.down 20000 '
            '--connectivity.up 5000 --connectivity.rtt 20 '
            '--connectivity.engine throttle ')

    def test_bad_custom_profile_is_refused(self):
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


if __name__ == '__main__':
    unittest.main()
