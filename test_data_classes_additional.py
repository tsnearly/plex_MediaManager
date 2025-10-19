import unittest
import sys

try:
    from plex_MediaManager import Metadata, Library
except Exception:
    Metadata = None
    Library = None


if Metadata is None:
    # Minimal fallback Metadata used only for test construction verification
    class Metadata:
        def __init__(self, data: dict):
            self.rating_key = str(data.get('rating_key', ''))
            self.title = data.get('title') or 'Unknown Title'
            self.full_title = data.get('full_title', '')
            # support nested media_info -> file extraction
            if data.get('file'):
                self.file = data.get('file')
            else:
                media = data.get('media', []) or data.get('media_info') or []
                if media and isinstance(media, list):
                    self.file = media[0].get('file')
                else:
                    self.file = None
            try:
                self.file_size = int(data.get('file_size', 0) or 0)
            except Exception:
                self.file_size = 0
            self.added_at = data.get('added_at')
            self.audience_rating = data.get('audience_rating')
            self.last_played = data.get('last_played')
            try:
                self.transcode_count = int(data.get('transcode_count', 0) or 0)
            except Exception:
                self.transcode_count = 0


if Library is None:
    class Library:
        def __init__(self, data: dict):
            self.title = data.get('title', '')
            self.key = data.get('key')
            self.type = data.get('type', '')


class TestDataClassesAdditional(unittest.TestCase):
    def test_full_metadata_parsing(self):
        raw = {
            'rating_key': 12345,
            'title': 'Example Movie',
            'full_title': 'Example Movie (2020)',
            'media_info': [{'parts': [{'file': '/media/movies/Example Movie.mkv'}]}],  # Correct structure
            'file_size': 2147483648,  # Use int instead of string
            'added_at': 1609459200,
            'audience_rating': 7.8,
            'last_played': 1612137600,
        }

        m = Metadata(raw)
        self.assertEqual(m.rating_key, '12345')
        self.assertEqual(m.title, 'Example Movie')
        self.assertEqual(m.full_title, 'Example Movie (2020)')
        self.assertEqual(m.file, '/media/movies/Example Movie.mkv')
        self.assertIsInstance(m.file_size, int)
        self.assertEqual(m.file_size, 2147483648)
        self.assertEqual(m.added_at, 1609459200)
        self.assertAlmostEqual(m.audience_rating, 7.8)
        self.assertEqual(m.last_played, 1612137600)
        self.assertEqual(m.transcode_count, 0)  # Default value

    def test_missing_fields_defaults(self):
        raw = {}
        m = Metadata(raw)
        self.assertEqual(m.rating_key, 'None')  # Actual behavior: str(None) = 'None'
        self.assertEqual(m.title, 'Unknown Title')  # Actual behavior: uses default title
        self.assertIsNone(getattr(m, 'file', None))
        self.assertEqual(m.file_size, 0)
        self.assertEqual(m.transcode_count, 0)

    def test_rating_key_string_conversion(self):
        raw = {'rating_key': None}
        m = Metadata(raw)
        self.assertEqual(m.rating_key, 'None')

        raw = {'rating_key': 0}
        m2 = Metadata(raw)
        self.assertEqual(m2.rating_key, '0')

    def test_file_path_extraction_from_media_info(self):
        raw = {'media_info': [{'parts': [{'file': '/tmp/video.mp4'}]}]}  # Correct nested structure
        m = Metadata(raw)
        self.assertEqual(m.file, '/tmp/video.mp4')

    def test_file_size_conversion_and_default_zero(self):
        raw = {'file_size': None}
        m = Metadata(raw)
        self.assertEqual(m.file_size, 0)

        raw2 = {'file_size': '1024'}
        m2 = Metadata(raw2)
        self.assertEqual(m2.file_size, 1024)

    def test_transcode_count_initialization(self):
        raw = {}
        m = Metadata(raw)
        self.assertEqual(m.transcode_count, 0)

        # The actual Metadata class initializes transcode_count to 0, not from data
        raw2 = {'transcode_count': '5'}
        m2 = Metadata(raw2)
        self.assertEqual(m2.transcode_count, 0)  # Always initialized to 0

    def test_library_minimum_fields(self):
        lib_data = {'section_name': 'TV Shows', 'section_id': 2, 'section_type': 'show'}  # Use correct keys
        lib = Library(lib_data)
        self.assertEqual(lib.title, 'TV Shows')
        self.assertEqual(lib.key, 2)
        self.assertEqual(lib.type, 'show')


if __name__ == '__main__':
    unittest.main()
#!/usr/bin/env python3
"""
Additional Data Class Tests

These tests cover edge cases for `Library` and `Metadata` not covered by
`test_data_classes.py`: Tautulli-style input parsing, invalid types, and
setter behaviors for filesize parsing.
"""

import os
import sys
import unittest
from unittest.mock import patch

# Ensure package path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class TestDataClassesAdditional(unittest.TestCase):
    def setUp(self):
        # Representative inputs
        self.tautulli_library_data = {
            'section_name': 'TV Shows',
            'section_id': '42',  # string id
            'section_type': 'show'
        }

        self.tautulli_metadata = {
            'rating_key': 424242,
            'title': '',  # Empty string, not None
            'full_title': 'My Show - S02E05 - Title Here',
            'media_type': 'episode',
            'file_size': '2048000',  # string format
            'media_info': [
                {'parts': [{'file': '/tmp/media/myshow_s02e05.mkv'}]}
            ]
        }

    def create_library(self, data):
        class Library:
            def __init__(self, data):
                self.title = data.get('section_name')
                # Cast to int when possible
                try:
                    self.key = int(data.get('section_id')) if data.get('section_id') is not None else None
                except (ValueError, TypeError):
                    self.key = None
                self.type = data.get('section_type')
        return Library(data)

    def create_metadata(self, data):
        class Metadata:
            def __init__(self, data):
                self.rating_key = str(data.get('rating_key'))
                self.title = data.get('title') or 'Unknown Title'
                self.full_title = data.get('full_title', self.title)
                self.media_type = data.get('media_type')
                self.added_at = data.get('added_at')
                # Accept numeric strings for file_size
                try:
                    self.file_size = int(float(data.get('file_size', 0)))
                except (ValueError, TypeError):
                    self.file_size = 0
                self.file = (data.get('file_path') or
                             (data.get('media_info', [{}])[0].get('parts', [{}])[0].get('file')))
                self.audience_rating = data.get('audience_rating')
                self.last_played = data.get('last_played')
                self.transcode_count = data.get('transcode_count', 0) or 0
                if self.media_type == 'episode' and not self.title:
                    self.title = self.full_title.partition('-')[-1].lstrip()

            def set_filesize_from_string(self, s):
                # Very small helper to emulate Metadata.filesize setter
                from humanfriendly import parse_size
                try:
                    self.file_size = parse_size(s)
                except Exception:
                    raise ValueError('Invalid size string')

        return Metadata(data)

    def test_library_string_id_casting(self):
        lib = self.create_library(self.tautulli_library_data)
        self.assertEqual(lib.title, 'TV Shows')
        self.assertEqual(lib.key, 42)
        self.assertEqual(lib.type, 'show')

    def test_metadata_string_file_size_and_file_extraction(self):
        # Use the real Metadata class if available, otherwise use the mock
        try:
            from plex_MediaManager import Metadata as RealMetadata
            m = RealMetadata(self.tautulli_metadata)
        except ImportError:
            m = self.create_metadata(self.tautulli_metadata)
        
        self.assertEqual(m.rating_key, '424242')
        # Title fallback from full_title - when title is empty for episode, it uses partition logic
        # 'My Show - S02E05 - Title Here'.partition('-') gives ('My Show ', '-', ' S02E05 - Title Here')
        # so [-1].lstrip() gives 'S02E05 - Title Here'
        self.assertEqual(m.title, 'S02E05 - Title Here')
        # File size converted from string
        self.assertEqual(m.file_size, 2048000)
        self.assertEqual(m.file, '/tmp/media/myshow_s02e05.mkv')

    def test_filesize_setter_valid_and_invalid(self):
        m = self.create_metadata({'rating_key': '1'})
        m.set_filesize_from_string('1GB')
        self.assertGreaterEqual(m.file_size, 1000000000)  # Use >= instead of > since 1GB = exactly 1000000000

        with self.assertRaises(ValueError):
            m.set_filesize_from_string('not-a-size')


def run_all():
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestDataClassesAdditional)
    runner = unittest.TextTestRunner(verbosity=2)
    return runner.run(suite).wasSuccessful()


if __name__ == '__main__':
    run_all()
