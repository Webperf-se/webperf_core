# -*- coding: utf-8 -*-
"""
Offline unit tests for how the software test keeps the CMS of the tested
website apart from CMS found on other domains (iframes, embedded files).

No network access is needed. Run from the repository root:

    python -m unittest unittests.test_software_own_domain_cms
"""
import json
import os
import sys
import unittest

# Make the repository root importable when run as `python -m unittest ...`.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from tests import software  # noqa: E402  pylint: disable=wrong-import-position


def get_cms_content_rules():
    """Returns the episerver content rules that can capture a host."""
    rules_path = os.path.join(REPO_ROOT, 'defaults', 'software-rules.json')
    with open(rules_path, encoding='utf-8') as file:
        rules = json.load(file)
    return {'contents': [
        rule for rule in rules['contents']
        if '?P<host>' in rule['match']
    ]}


def cms_names(result, category):
    """Returns sorted CMS names for category in a converted result."""
    return sorted(result.get(category, {}).keys())


class TestOwnDomains(unittest.TestCase):
    """get_own_domains() and is_own_domain()."""

    def test_www_is_stripped_and_subdomains_match(self):
        own = software.get_own_domains('www.tjorn.se', [])
        self.assertEqual(own, {'tjorn.se'})
        self.assertTrue(software.is_own_domain('www.tjorn.se', own))
        self.assertTrue(software.is_own_domain('tjorn.se', own))
        self.assertTrue(software.is_own_domain('karta.tjorn.se', own))
        self.assertFalse(software.is_own_domain('www.vastsverige.com', own))
        self.assertFalse(software.is_own_domain('nottjorn.se', own))

    def test_final_host_after_redirect_is_own(self):
        data = [
            {'url': 'https://kommun.se/', 'status': 301, 'matches': []},
            {'url': 'https://www.kommunen.se/', 'status': 200, 'matches': []},
            {'url': 'https://cdn.example.net/a.js', 'status': 200, 'matches': []},
        ]
        own = software.get_own_domains('kommun.se', data)
        self.assertEqual(own, {'kommun.se', 'kommunen.se'})

    def test_idna_hostname(self):
        own = software.get_own_domains('www.åre.se', [])
        self.assertTrue(software.is_own_domain('www.xn--re-xia.se', own))


class TestConvertCms(unittest.TestCase):
    """convert_item_to_domain_data() with own_domains."""

    def test_cms_on_other_domain_is_external(self):
        data = [
            {'url': 'https://www.tjorn.se/sitevision/x.js', 'matches': [
                software.get_default_info(
                    'https://www.tjorn.se/sitevision/x.js',
                    'url', 0.4, 'cms', 'sitevision', None)]},
            {'url': 'https://www.vastsverige.com/contentassets/a/b.webp', 'matches': [
                software.get_default_info(
                    'https://www.vastsverige.com/contentassets/a/b.webp',
                    'url', 0.4, 'cms', 'episerver', None)]},
        ]
        result = software.convert_item_to_domain_data(data, {'tjorn.se'})
        self.assertEqual(cms_names(result, 'cms'), ['sitevision'])
        self.assertEqual(cms_names(result, 'cms_external'), ['episerver'])

    def test_without_own_domains_nothing_changes(self):
        data = [
            {'url': 'https://www.vastsverige.com/contentassets/a/b.webp', 'matches': [
                software.get_default_info(
                    'https://www.vastsverige.com/contentassets/a/b.webp',
                    'url', 0.4, 'cms', 'episerver', None)]},
        ]
        result = software.convert_item_to_domain_data(data)
        self.assertEqual(cms_names(result, 'cms'), ['episerver'])
        self.assertNotIn('cms_external', result)


class TestContentRuleHost(unittest.TestCase):
    """Content rules use the host of an absolute url as domain."""

    def lookup(self, html):
        """Runs the episerver content rules on html from www.tjorn.se."""
        item = {'url': 'https://www.tjorn.se/', 'matches': []}
        software.lookup_response_content(
            item, 'text/html', html, get_cms_content_rules())
        return {
            match['domain'] for match in item['matches']
            if match['category'] == 'cms'
        }

    def test_absolute_link_to_other_site(self):
        html = '<img src="https://www.vastsverige.com/contentassets/a7/x.webp">'
        self.assertEqual(self.lookup(html), {'www.vastsverige.com'})

    def test_url_encoded_link_to_other_site(self):
        html = '<img src="/img?u=https%3A%2F%2Fwww.vastsverige.com%2Fglobalassets%2Fx.jpg">'
        self.assertEqual(self.lookup(html), {'www.vastsverige.com'})

    def test_relative_link_is_the_page(self):
        html = '<a href="/link/0123456789abcdef0123456789abcdef.aspx">x</a>'
        self.assertEqual(self.lookup(html), {'www.tjorn.se'})


if __name__ == '__main__':
    unittest.main()
