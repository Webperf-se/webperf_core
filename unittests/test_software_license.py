# -*- coding: utf-8 -*-
"""
Offline unit tests for how the software test reads license files when
stealth mode is off (tests.software.stealth.use = false).

No network access is needed. Run from the repository root:

    python -m unittest unittests.test_software_license
"""
import os
import sys
import unittest
from unittest import mock

# Make the repository root importable when run as `python -m unittest ...`.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from helpers.models import DefaultInfo  # noqa: E402  pylint: disable=wrong-import-position
from tests import software  # noqa: E402  pylint: disable=wrong-import-position

LICENSE_URL = 'https://example.se/js/lity.license.txt'

RULES = {
    'contents': [{
        'use': True,
        'type': 'javascript',
        'match': r'(?P<name>lity) v(?P<version>[0-9.]+)',
        'results': [{'category': 'js', 'precision': 0.9}],
    }]
}


def _item():
    # Matches are DefaultInfo objects in real runs, not dicts.
    match = DefaultInfo('example.se', 'url', 0.5, 'js', 'lity', None)
    match['license-txt'] = LICENSE_URL
    match['mime-type'] = 'application/javascript'
    return {'url': 'https://example.se/', 'matches': [match]}


def _config(stealth):
    def get_config(name):
        if name == 'tests.software.stealth.use':
            return stealth
        raise KeyError(name)
    return get_config


class EnrichDataFromJavascriptTests(unittest.TestCase):
    """enrich_data_from_javascript() with and without stealth."""

    def test_license_file_is_matched_when_stealth_is_off(self):
        item = _item()
        with mock.patch.object(software, 'get_config', _config(False)), \
                mock.patch.object(software, 'get_http_content',
                                  return_value='/*! lity v2.4.1 */') as fetch:
            software.enrich_data_from_javascript(item, RULES)

        fetch.assert_called_once_with(LICENSE_URL, allow_redirects=True)
        found = [m for m in item['matches'][1:] if m['version'] == '2.4.1']
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['name'], 'lity')
        self.assertEqual(found[0]['domain'], 'example.se')

    def test_unreachable_license_file_adds_nothing(self):
        item = _item()
        with mock.patch.object(software, 'get_config', _config(False)), \
                mock.patch.object(software, 'get_http_content', return_value=''):
            software.enrich_data_from_javascript(item, RULES)

        self.assertEqual(len(item['matches']), 1)

    def test_nothing_is_fetched_when_stealth_is_on(self):
        item = _item()
        with mock.patch.object(software, 'get_config', _config(True)), \
                mock.patch.object(software, 'get_http_content') as fetch:
            software.enrich_data_from_javascript(item, RULES)

        fetch.assert_not_called()
        self.assertEqual(len(item['matches']), 1)


if __name__ == '__main__':
    unittest.main()
