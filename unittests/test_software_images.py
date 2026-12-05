# -*- coding: utf-8 -*-
"""
Offline unit tests for how the software test reads images when stealth mode
is off (tests.software.stealth.use = false).

No network access is needed. Run from the repository root:

    python -m unittest unittests.test_software_images
"""
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

# Make the repository root importable when run as `python -m unittest ...`.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from helpers.models import DefaultInfo  # noqa: E402  pylint: disable=wrong-import-position
from tests import software  # noqa: E402  pylint: disable=wrong-import-position

EXIF_SOFTWARE = 0x0131
EXIF_HOST_COMPUTER = 0x013C


def _item(url, name):
    # Matches are DefaultInfo objects in real runs, not dicts.
    match = DefaultInfo('example.se', 'url', 0.3, 'img', name, None)
    return {'url': url, 'matches': [match]}


def _jpeg(tags):
    image = Image.new('RGB', (2, 2))
    exif = Image.Exif()
    for tag_id, value in tags.items():
        exif[tag_id] = value
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', exif=exif)
    return buffer.getvalue()


def _config(name):
    if name == 'tests.software.stealth.use':
        return False
    if name == 'general.cache.use':
        return False
    raise KeyError(name)


def _found(tmp_list, category):
    return [(m['name'], m['version']) for m in tmp_list if m['category'] == category]


class EnrichDataFromImagesTests(unittest.TestCase):
    """enrich_data_from_images() must not mix up the rule and regex matches."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)

    def _run(self, item, content):
        tmp_list = []
        with mock.patch.object(software, 'get_config', _config), \
                mock.patch.object(software, 'get_http_content',
                                  return_value=content):
            software.enrich_data_from_images(tmp_list, item, self.folder)
        return tmp_list

    def _whisper(self, tmp_list, name):
        return [m for m in tmp_list if m['name'] == name]

    def test_exif_software_without_version(self):
        item = _item('https://example.se/a.jpg', 'jpg')
        tmp_list = self._run(item, _jpeg({EXIF_SOFTWARE: 'Adobe Photoshop'}))

        whisper = self._whisper(tmp_list, 'whisper.img.app')
        self.assertEqual(len(whisper), 1)
        # Precision comes from the image rule match, not the EXIF regex.
        self.assertEqual(whisper[0]['precision'], 0.3)

    def test_exif_software_with_version_and_os(self):
        item = _item('https://example.se/a.jpg', 'jpg')
        tmp_list = self._run(
            item, _jpeg({EXIF_SOFTWARE: 'Adobe Photoshop 25.0 (Windows)'}))

        self.assertIn(('adobe-photoshop', '25.0'), _found(tmp_list, 'img.software'))
        self.assertIn(('windows', None), _found(tmp_list, 'img.os'))
        self.assertEqual(len(self._whisper(tmp_list, 'whisper.img.app')), 1)
        self.assertEqual(len(self._whisper(tmp_list, 'whisper.img.os')), 1)

    def test_exif_host_computer(self):
        item = _item('https://example.se/a.jpg', 'jpg')
        tmp_list = self._run(item, _jpeg({EXIF_HOST_COMPUTER: 'iPhone 15'}))

        self.assertEqual(len(self._whisper(tmp_list, 'whisper.img.device')), 1)

    def test_svg_generator_without_version(self):
        item = _item('https://example.se/a.svg', 'svg')
        tmp_list = self._run(
            item, '<?xml version="1.0"?><!-- Generator: Sketch --><svg/>')

        self.assertIn('sketch', [name for name, _ in _found(tmp_list, 'img.software')])
        self.assertEqual(len(self._whisper(tmp_list, 'whisper.img.app')), 1)


if __name__ == '__main__':
    unittest.main()
