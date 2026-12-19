# -*- coding: utf-8 -*-
"""
Offline unit tests for the tests.sitespeed.proxy setting.

No network or Docker access is needed. Run from the repository root:

    python -m unittest unittests.test_sitespeed_proxy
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


class ProxyArgsTests(unittest.TestCase):
    """Chrome gets --proxy-server only when the setting is given."""

    def setUp(self):
        self._saved = dict(setting_helper.config)

    def tearDown(self):
        setting_helper.config.clear()
        setting_helper.config.update(self._saved)

    def _set(self, name, value):
        self.assertTrue(setting_helper.set_config_from_cmd(f'{name}={value}'))

    def test_no_proxy_by_default(self):
        setting_helper.config.pop('tests.sitespeed.proxy', None)
        self.assertEqual(sitespeed.get_proxy_args(), '')

    def test_empty_proxy_gives_no_args(self):
        self._set('tests.sitespeed.proxy', '')
        self.assertEqual(sitespeed.get_proxy_args(), '')

    def test_proxy_is_passed_to_chrome(self):
        self._set('tests.sitespeed.proxy', 'http://host.docker.internal:3128')
        self.assertEqual(
            sitespeed.get_proxy_args(),
            '--browsertime.chrome.args proxy-server=http://host.docker.internal:3128 ')

    def test_short_alias_works(self):
        self._set('sitespeedproxy', 'http://127.0.0.1:8080')
        self.assertIn('proxy-server=http://127.0.0.1:8080',
                      sitespeed.get_proxy_args())

    def test_proxy_with_space_is_rejected(self):
        setting_helper.config['tests.sitespeed.proxy'] = 'http://a b:1'
        with self.assertRaises(ValueError):
            sitespeed.get_proxy_args()

    def test_proxy_reaches_desktop_and_mobile_runs(self):
        self._set('tests.sitespeed.proxy', 'http://host.docker.internal:3128')
        calls = []

        def fake_get_result(arg, mode=None):
            calls.append((mode, arg))
            return ''

        with mock.patch.object(sitespeed, 'get_result', side_effect=fake_get_result), \
                mock.patch.object(sitespeed, 'get_result_dict', return_value={}):
            sitespeed.validate_on_desktop('https://example.com/')
            sitespeed.validate_on_mobile('https://example.com/')
            config = {'name': 'x', 'use_reference': False}
            sitespeed.validate_on_desktop_using_validator('https://example.com/', config)
            sitespeed.validate_on_mobile_using_validator('https://example.com/', config)

        self.assertEqual(len(calls), 4)
        for mode, arg in calls:
            self.assertIn('proxy-server=http://host.docker.internal:3128', arg, mode)
            # get_result splits on whitespace, so the value must stay one token
            self.assertIn('proxy-server=http://host.docker.internal:3128', arg.split())


if __name__ == '__main__':
    unittest.main()
