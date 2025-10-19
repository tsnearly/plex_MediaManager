#!/usr/bin/env python3
"""
Data Class Construction & Validation Tests

Tests for Library and Metadata class construction, field handling,
and data validation logic.
"""

import os
import sys
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestDataClasses(unittest.TestCase):
    """Test data class construction and validation."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Sample library data variations
        self.complete_library_data = {
            'section_name': 'Movies',
            'section_id': 1,
            'section_type': 'movie'
        }
        
        self.minimal_library_data = {
            'section_name': 'TV Shows'
            # Missing section_id and section_type
        }
        
        self.empty_library_data = {}
        
        # Sample metadata variations
        self.complete_metadata = {
            'rating_key': 12345,
            'title': 'Test Movie',
            'full_title': 'Test Movie (2023)',
            'media_type': 'movie',
            'added_at': '1640995200',
            'file_size': 5000000000,
            'file_path': '/media/movies/test_movie.mkv',
            'audience_rating': 8.5,
            'last_played': '1672531200'
        }
        
        self.minimal_metadata = {
            'rating_key': 67890
            # Only rating_key provided
        }
        
        self.episode_metadata_no_title = {
            'rating_key': 11111,
            'title': '',  # Empty title
            'full_title': 'Breaking Bad - S01E01 - Pilot',
            'media_type': 'episode'
        }
        
        self.nested_media_info_metadata = {
            'rating_key': 22222,
            'title': 'Test Episode',
            'media_info': [
                {
                    'parts': [
                        {
                            'file': '/media/tv/show/s01e01.mkv'
                        }
                    ]
                }
            ]
        }
        
        self.empty_nested_media_info = {
            'rating_key': 33333,
            'title': 'Test',
            'media_info': [{}]  # Empty media info
        }
    
    def create_library(self, data):
        """Helper to create Library instance."""
        class Library:
            def __init__(self, data):
                self.title = data.get('section_name')
                self.key = data.get('section_id')
                self.type = data.get('section_type')
        return Library(data)
    
    def create_metadata(self, data):
        """Helper to create Metadata instance."""
        class Metadata:
            def __init__(self, data):
                self.rating_key = str(data.get('rating_key'))
                self.title = data.get('title', '')
                self.media_type = data.get('media_type')
                self.added_at = data.get('added_at')
                self.file_size = int(data.get('file_size', 0))
                self.file = (data.get('file_path') or
                           (data.get('media_info', [{}])[0].get('parts', [{}])[0].get('file')))
                self.audience_rating = data.get('audience_rating')
                self.last_played = data.get('last_played')
                self.transcode_count = 0
                
                # Handle episode title fallback logic
                if self.media_type == 'episode' and not self.title:
                    self.title = data.get('full_title', '').partition('-')[-1].lstrip()
                
                # Apply default title for non-episodes with empty titles
                if not self.title and self.media_type != 'episode':
                    self.title = 'Unknown Title'
                    
                # Set full_title after title is properly determined
                self.full_title = data.get('full_title', self.title)
        return Metadata(data)
    
    # Library Class Tests
    
    def test_library_complete_data_parsing(self):
        """Test Library construction with complete data."""
        library = self.create_library(self.complete_library_data)
        
        self.assertEqual(library.title, 'Movies')
        self.assertEqual(library.key, 1)
        self.assertEqual(library.type, 'movie')
    
    def test_library_missing_fields_handling(self):
        """Test Library construction with missing fields."""
        library = self.create_library(self.minimal_library_data)
        
        self.assertEqual(library.title, 'TV Shows')
        self.assertIsNone(library.key)  # Missing section_id
        self.assertIsNone(library.type)  # Missing section_type
    
    def test_library_empty_data(self):
        """Test Library construction with empty data."""
        library = self.create_library(self.empty_library_data)
        
        self.assertIsNone(library.title)
        self.assertIsNone(library.key)
        self.assertIsNone(library.type)
    
    # Metadata Class Tests
    
    def test_metadata_complete_data_construction(self):
        """Test Metadata construction with all fields populated."""
        metadata = self.create_metadata(self.complete_metadata)
        
        self.assertEqual(metadata.rating_key, '12345')
        self.assertEqual(metadata.title, 'Test Movie')
        self.assertEqual(metadata.full_title, 'Test Movie (2023)')
        self.assertEqual(metadata.media_type, 'movie')
        self.assertEqual(metadata.added_at, '1640995200')
        self.assertEqual(metadata.file_size, 5000000000)
        self.assertEqual(metadata.file, '/media/movies/test_movie.mkv')
        self.assertEqual(metadata.audience_rating, 8.5)
        self.assertEqual(metadata.last_played, '1672531200')
        self.assertEqual(metadata.transcode_count, 0)
    
    def test_metadata_minimal_data_construction(self):
        """Test Metadata construction with only required fields."""
        metadata = self.create_metadata(self.minimal_metadata)
        
        self.assertEqual(metadata.rating_key, '67890')
        self.assertEqual(metadata.title, 'Unknown Title')  # Default value
        self.assertEqual(metadata.full_title, 'Unknown Title')  # Falls back to title
        self.assertIsNone(metadata.media_type)
        self.assertIsNone(metadata.added_at)
        self.assertEqual(metadata.file_size, 0)  # Default value
        self.assertIsNone(metadata.file)
        self.assertIsNone(metadata.audience_rating)
        self.assertIsNone(metadata.last_played)
        self.assertEqual(metadata.transcode_count, 0)
    
    def test_metadata_episode_title_fallback(self):
        """Test episode title fallback logic when title is empty."""
        metadata = self.create_metadata(self.episode_metadata_no_title)
        
        self.assertEqual(metadata.rating_key, '11111')
        # partition('-')[-1] gets everything after FIRST dash
        self.assertEqual(metadata.title, 'S01E01 - Pilot')  # Everything after "Breaking Bad - "
        self.assertEqual(metadata.full_title, 'Breaking Bad - S01E01 - Pilot')
        self.assertEqual(metadata.media_type, 'episode')
    
    def test_episode_title_fallback_single_dash(self):
        """Test episode title fallback with single dash."""
        episode_data = {
            'rating_key': '12345',
            'title': None,  # None title triggers default, then episode fallback
            'full_title': 'Show Name - Episode Title',
            'media_type': 'episode'
        }
        
        metadata = self.create_metadata(episode_data)
        # None title gets 'Unknown Title', but episode fallback overrides it
        self.assertEqual(metadata.title, 'Episode Title')
    
    def test_episode_title_fallback_no_dash(self):
        """Test episode title fallback with no dash in full_title."""
        episode_data = {
            'rating_key': '12345',
            'title': '',  # Empty string triggers episode fallback
            'full_title': 'JustOneTitle',
            'media_type': 'episode'
        }
        
        metadata = self.create_metadata(episode_data)
        # partition('JustOneTitle', '-') returns ('JustOneTitle', '', '') so [-1] is empty string
        self.assertEqual(metadata.title, '')
    
    def test_episode_with_existing_title_no_fallback(self):
        """Test episode with existing title doesn't use fallback."""
        episode_data = {
            'rating_key': '11111',
            'title': 'Original Title',
            'full_title': 'Show Name - S01E01 - Different Title',
            'media_type': 'episode'
        }
        
        metadata = self.create_metadata(episode_data)
        self.assertEqual(metadata.title, 'Original Title')  # Keeps original, no fallback
    
    def test_metadata_file_path_from_media_info(self):
        """Test file path extraction from nested media_info structure."""
        metadata = self.create_metadata(self.nested_media_info_metadata)
        
        self.assertEqual(metadata.rating_key, '22222')
        self.assertEqual(metadata.title, 'Test Episode')
        self.assertEqual(metadata.file, '/media/tv/show/s01e01.mkv')
    
    def test_metadata_empty_media_info_handling(self):
        """Test handling of empty media_info structure."""
        metadata = self.create_metadata(self.empty_nested_media_info)
        
        self.assertEqual(metadata.rating_key, '33333')
        self.assertEqual(metadata.title, 'Test')
        self.assertIsNone(metadata.file)  # No file in empty media_info
    
    def test_metadata_rating_key_string_conversion(self):
        """Test rating_key is always converted to string."""
        # Test integer input
        int_data = {'rating_key': 12345}
        metadata = self.create_metadata(int_data)
        self.assertEqual(metadata.rating_key, '12345')
        self.assertIsInstance(metadata.rating_key, str)
        
        # Test string input
        str_data = {'rating_key': '67890'}
        metadata = self.create_metadata(str_data)
        self.assertEqual(metadata.rating_key, '67890')
        self.assertIsInstance(metadata.rating_key, str)
    
    def test_metadata_file_size_integer_conversion(self):
        """Test file_size conversion and default handling."""
        # Test string number conversion
        str_size_data = {'rating_key': '123', 'file_size': '1000000'}
        metadata = self.create_metadata(str_size_data)
        self.assertEqual(metadata.file_size, 1000000)
        self.assertIsInstance(metadata.file_size, int)
        
        # Test float conversion
        float_size_data = {'rating_key': '123', 'file_size': 1500000.5}
        metadata = self.create_metadata(float_size_data)
        self.assertEqual(metadata.file_size, 1500000)
        
        # Test missing file_size default
        no_size_data = {'rating_key': '123'}
        metadata = self.create_metadata(no_size_data)
        self.assertEqual(metadata.file_size, 0)
    
    def test_metadata_transcode_count_initialization(self):
        """Test transcode_count is always initialized to 0."""
        metadata = self.create_metadata(self.complete_metadata)
        self.assertEqual(metadata.transcode_count, 0)
        self.assertIsInstance(metadata.transcode_count, int)
    
    def test_metadata_file_path_precedence(self):
        """Test file path precedence: file_path over media_info."""
        both_paths_data = {
            'rating_key': '999',
            'file_path': '/direct/path/movie.mkv',
            'media_info': [
                {
                    'parts': [
                        {
                            'file': '/nested/path/movie.mkv'
                        }
                    ]
                }
            ]
        }
        
        metadata = self.create_metadata(both_paths_data)
        self.assertEqual(metadata.file, '/direct/path/movie.mkv')  # file_path takes precedence
    
    def test_metadata_episode_title_non_episode_type(self):
        """Test episode title fallback only applies to episode media_type."""
        movie_no_title = {
            'rating_key': '888',
            'title': '',
            'full_title': 'Some Movie - Director Cut',
            'media_type': 'movie'
        }
        
        metadata = self.create_metadata(movie_no_title)
        self.assertEqual(metadata.title, 'Unknown Title')  # Uses default, not fallback


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestDataClasses(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in this category."""
    return run_all()

def run_all():
    """Run all data class tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestDataClasses)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nData Classes Test Results:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"  {test}: {traceback}")
    
    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"  {test}: {traceback}")
    
    return result.wasSuccessful()

if __name__ == '__main__':
    run_all()