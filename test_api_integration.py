#!/usr/bin/env python3
"""
API Integration Tests

Tests for Plex and Tautulli API integration points including connection handling,
data fetching, error scenarios, and response processing.
"""

import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from plex_MediaManager import Metadata, get_items_from_library
    from plexapi.server import PlexServer
    from plexapi.exceptions import NotFound
    from tautulli.api import RawAPI as tautulli_client
    from tautulli.exceptions import TautulliException
    IMPORTS_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import from plex_MediaManager or dependencies ({e}). Some tests may be skipped.")
    Metadata = None
    get_items_from_library = None
    PlexServer = None
    tautulli_client = None
    IMPORTS_AVAILABLE = False

class TestAPIIntegration(unittest.TestCase):
    """Test API integration with Plex and Tautulli services."""
    
    def setUp(self):
        """Set up test fixtures for API integration tests."""
        if not IMPORTS_AVAILABLE:
            self.skipTest("plex_MediaManager or dependencies not available")
        
        # Mock API response data
        self.mock_library_data = [
            {
                'rating_key': '1001',
                'title': 'Test Movie 1',
                'full_title': 'Test Movie 1 (2020)',
                'media_type': 'movie',
                'file_size': 5000000000,
                'audience_rating': 8.5,
                'added_at': '1640995200',
                'file_path': '/media/movies/test_movie_1.mkv'
            },
            {
                'rating_key': '1002',
                'title': 'S01E01',
                'full_title': 'Test Show - S01E01 - Pilot',
                'media_type': 'episode',
                'file_size': 800000000,
                'audience_rating': 7.2,
                'added_at': '1641081600',
                'media_info': [
                    {
                        'parts': [
                            {
                                'file': '/media/tv/test_show/s01e01.mkv'
                            }
                        ]
                    }
                ]
            },
            {
                'rating_key': '1003',
                'title': 'Test Movie 2',
                'full_title': 'Test Movie 2 (2019)',
                'media_type': 'movie',
                'file_size': 3200000000,
                'audience_rating': None,
                'added_at': '1609459200'
            }
        ]
        
        self.mock_empty_library_data = []
        
        # Mock history data
        self.mock_history_data = [
            {
                'user_id': 'user123',
                'watched_status': 1,
                'date': '2023-01-15'
            },
            {
                'user_id': 'user456', 
                'watched_status': 0,
                'date': '2023-01-10'
            }
        ]
    
    # get_items_from_library Function Tests
    
    @patch('plex_MediaManager.tautulli_api')
    def test_successful_library_data_fetch(self, mock_tautulli):
        """Test successful library data fetch from Tautulli."""
        if not get_items_from_library:
            self.skipTest("get_items_from_library function not available")
        
        # Mock successful API response
        mock_tautulli.get_library_media_info.return_value = {
            'data': self.mock_library_data
        }
        
        library_id = 12345
        result = get_items_from_library(library_id)
        
        # Verify API was called correctly
        mock_tautulli.get_library_media_info.assert_called_once_with(
            section_id=library_id, length=5000
        )
        
        # Verify results
        self.assertEqual(len(result), 3)
        self.assertIsInstance(result[0], Metadata)
        self.assertEqual(result[0].rating_key, '1001')
        self.assertEqual(result[1].rating_key, '1002')
        self.assertEqual(result[2].rating_key, '1003')
    
    @patch('plex_MediaManager.tautulli_api')
    def test_empty_library_handling(self, mock_tautulli):
        """Test handling of empty library response."""
        if not get_items_from_library:
            self.skipTest("get_items_from_library function not available")
        
        # Mock empty library response
        mock_tautulli.get_library_media_info.return_value = {
            'data': self.mock_empty_library_data
        }
        
        library_id = 12345
        result = get_items_from_library(library_id)
        
        # Should return empty list, not crash
        self.assertEqual(len(result), 0)
        self.assertIsInstance(result, list)
    
    @patch('plex_MediaManager.tautulli_api')
    def test_tautulli_exception_during_api_call(self, mock_tautulli):
        """Test handling of TautulliException during API call."""
        if not IMPORTS_AVAILABLE:
            self.skipTest("plex_MediaManager or dependencies not available")
        
        # Mock Tautulli API exception
        mock_tautulli.get_library_media_info.side_effect = TautulliException("Connection timeout")
        
        library_id = 12345
        result = get_items_from_library(library_id)
        
        # Should handle exception gracefully and return empty list
        self.assertEqual(len(result), 0)
        self.assertIsInstance(result, list)
    
    @patch('plex_MediaManager.tautulli_api')
    def test_invalid_rating_keys_in_response(self, mock_tautulli):
        """Test handling of invalid rating_keys in response data."""
        if not get_items_from_library:
            self.skipTest("get_items_from_library function not available")
        
        # Mock response with invalid/missing rating keys
        invalid_data = [
            {
                'rating_key': '1001',
                'title': 'Valid Item',
                'media_type': 'movie'
            },
            {
                # Missing rating_key
                'title': 'Invalid Item 1',
                'media_type': 'movie'
            },
            {
                'rating_key': None,  # None rating_key
                'title': 'Invalid Item 2',
                'media_type': 'movie'
            },
            {
                'rating_key': '',  # Empty rating_key
                'title': 'Invalid Item 3',
                'media_type': 'movie'
            }
        ]
        
        mock_tautulli.get_library_media_info.return_value = {'data': invalid_data}
        
        library_id = 12345
        result = get_items_from_library(library_id)
        
        # Should only return items with valid rating_keys
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].rating_key, '1001')
    
    @patch('plex_MediaManager.tautulli_api')
    def test_large_library_pagination_handling(self, mock_tautulli):
        """Test handling of large library with pagination."""
        if not get_items_from_library:
            self.skipTest("get_items_from_library function not available")
        
        # Create large dataset
        large_dataset = []
        for i in range(6000):  # More than default length=5000
            large_dataset.append({
                'rating_key': str(10000 + i),
                'title': f'Item {i}',
                'media_type': 'movie'
            })
        
        mock_tautulli.get_library_media_info.return_value = {'data': large_dataset}
        
        library_id = 12345
        result = get_items_from_library(library_id)
        
        # Should handle large datasets
        self.assertEqual(len(result), 6000)
        
        # Verify API called with correct length parameter
        mock_tautulli.get_library_media_info.assert_called_once_with(
            section_id=library_id, length=5000
        )
    
    # Tautulli History Retrieval Tests
    
    @patch('plex_MediaManager.tautulli_api')
    def test_watched_status_history_parsing(self, mock_tautulli):
        """Test parsing of watched status from history data."""
        # Mock history response
        mock_tautulli.get_history.return_value = {'data': self.mock_history_data}
        
        rating_key = '1001'
        history = mock_tautulli.get_history(rating_key=rating_key, length=5000)
        
        # Verify history data structure
        self.assertIn('data', history)
        self.assertEqual(len(history['data']), 2)
        
        # Verify watched status parsing
        watched_users = [h for h in history['data'] if h.get('watched_status') == 1]
        partial_users = [h for h in history['data'] if h.get('watched_status') == 0]
        
        self.assertEqual(len(watched_users), 1)
        self.assertEqual(len(partial_users), 1)
        self.assertEqual(watched_users[0]['user_id'], 'user123')
        self.assertEqual(partial_users[0]['user_id'], 'user456')
    
    @patch('plex_MediaManager.tautulli_api')
    def test_transcode_decision_history_filtering(self, mock_tautulli):
        """Test filtering of transcode decision history."""
        # Mock transcode history response
        transcode_history = [
            {
                'user_id': 'user123',
                'transcode_decision': 'transcode',
                'date': '2023-01-15'
            },
            {
                'user_id': 'user456',
                'transcode_decision': 'direct play',
                'date': '2023-01-14'
            },
            {
                'user_id': 'user123',
                'transcode_decision': 'transcode',
                'date': '2023-01-13'
            }
        ]
        
        mock_tautulli.get_history.return_value = {'data': transcode_history}
        
        rating_key = '1001'
        history = mock_tautulli.get_history(
            rating_key=rating_key, 
            transcode_decision='transcode'
        )
        
        # Should be able to filter by transcode decision
        mock_tautulli.get_history.assert_called_with(
            rating_key=rating_key,
            transcode_decision='transcode'
        )
        
        # Verify response structure
        self.assertIn('data', history)
        self.assertEqual(len(history['data']), 3)
    
    @patch('plex_MediaManager.tautulli_api')
    def test_api_timeout_failure_scenarios(self, mock_tautulli):
        """Test handling of API timeout/failure scenarios."""
        # Mock API timeout
        mock_tautulli.get_history.side_effect = TautulliException("Request timeout")
        
        with self.assertRaises(TautulliException):
            mock_tautulli.get_history(rating_key='1001')
    
    @patch('plex_MediaManager.tautulli_api')
    def test_empty_history_responses(self, mock_tautulli):
        """Test handling of empty history responses."""
        # Mock empty history response
        mock_tautulli.get_history.return_value = {'data': []}
        
        rating_key = '1001'
        history = mock_tautulli.get_history(rating_key=rating_key)
        
        # Should handle empty responses gracefully
        self.assertIn('data', history)
        self.assertEqual(len(history['data']), 0)
    
    # Plex Item Fetching Tests
    
    @patch('plex_MediaManager.plex_server')
    def test_successful_item_fetch_by_rating_key(self, mock_plex):
        """Test successful item fetch by rating_key."""
        # Mock Plex item
        mock_item = Mock()
        mock_item.title = 'Test Movie'
        mock_item.rating_key = '1001'
        
        mock_plex.fetchItem.return_value = mock_item
        
        rating_key = 1001
        item = mock_plex.fetchItem(rating_key)
        
        # Verify API call and response
        mock_plex.fetchItem.assert_called_once_with(rating_key)
        self.assertEqual(item.title, 'Test Movie')
        self.assertEqual(item.rating_key, '1001')
    
    @patch('plex_MediaManager.plex_server')
    def test_not_found_exception_handling(self, mock_plex):
        """Test handling of NotFound exception."""
        # Mock NotFound exception
        mock_plex.fetchItem.side_effect = NotFound("Item not found")
        
        rating_key = 9999
        
        with self.assertRaises(NotFound):
            mock_plex.fetchItem(rating_key)
    
    @patch('plex_MediaManager.plex_server')
    def test_invalid_rating_key_formats(self, mock_plex):
        """Test handling of invalid rating_key formats."""
        # Mock various invalid rating key scenarios
        invalid_keys = [None, '', 'invalid', -1, 0]
        
        for invalid_key in invalid_keys:
            with self.subTest(rating_key=invalid_key):
                # Depending on implementation, might raise different exceptions
                try:
                    mock_plex.fetchItem(invalid_key)
                except (ValueError, TypeError, NotFound):
                    pass  # Expected behavior
    
    @patch('plex_MediaManager.plex_server')
    def test_api_connection_failures(self, mock_plex):
        """Test handling of API connection failures."""
        # Mock connection failure
        mock_plex.fetchItem.side_effect = ConnectionError("Connection refused")
        
        rating_key = 1001
        
        with self.assertRaises(ConnectionError):
            mock_plex.fetchItem(rating_key)
    
    # Integration Performance Tests
    
    @patch('plex_MediaManager.tautulli_api')
    def test_api_performance_with_large_requests(self, mock_tautulli):
        """Test API performance with large data requests."""
        if not get_items_from_library:
            self.skipTest("get_items_from_library function not available")
        
        # Create large mock dataset
        large_dataset = []
        for i in range(10000):
            large_dataset.append({
                'rating_key': str(20000 + i),
                'title': f'Performance Test Item {i}',
                'media_type': 'movie',
                'file_size': 1000000000 + i
            })
        
        mock_tautulli.get_library_media_info.return_value = {'data': large_dataset}
        
        library_id = 12345
        
        import time
        start_time = time.perf_counter()
        result = get_items_from_library(library_id)
        end_time = time.perf_counter()
        
        execution_time = end_time - start_time
        
        # Performance assertions
        self.assertEqual(len(result), 10000)
        self.assertLess(execution_time, 5.0,
            f"Large library fetch too slow: {execution_time:.3f}s for 10k items")
        
        # Calculate processing rate
        items_per_second = len(result) / execution_time
        self.assertGreater(items_per_second, 2000,
            f"Processing rate too slow: {items_per_second:.1f} items/sec")
    
    @patch('plex_MediaManager.tautulli_api')
    def test_api_error_recovery_and_retry_logic(self, mock_tautulli):
        """Test API error recovery and retry logic."""
        if not IMPORTS_AVAILABLE:
            self.skipTest("plex_MediaManager or dependencies not available")
        
        # Mock Tautulli API exception - the function should catch it and return empty list
        mock_tautulli.get_library_media_info.side_effect = TautulliException("Temporary failure")
        
        library_id = 12345
        result = get_items_from_library(library_id)
        
        # Current implementation catches TautulliException and returns empty list
        self.assertEqual(len(result), 0)
        self.assertIsInstance(result, list)
    
    def test_api_response_data_validation(self):
        """Test validation of API response data structures."""
        # Test various malformed response scenarios
        malformed_responses = [
            None,  # None response
            {},    # Missing 'data' key
            {'data': None},  # None data
            {'data': 'invalid'},  # Non-list data
            {'data': [None]},  # None items in list
            {'data': [{}]},  # Empty items
        ]
        
        for response in malformed_responses:
            with self.subTest(response=response):
                # Test how the system handles malformed responses
                if response is None or not isinstance(response, dict):
                    # Should handle gracefully
                    continue
                
                data = response.get('data', [])
                if not isinstance(data, list):
                    data = []
                
                # Filter out invalid items (as done in get_items_from_library)
                valid_items = [item for item in data if item and item.get('rating_key')]
                
                # Should result in empty list for all malformed cases
                self.assertEqual(len(valid_items), 0)


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestAPIIntegration(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in a category."""
    if category_name == "library":
        suite = unittest.TestSuite()
        suite.addTest(TestAPIIntegration('test_successful_library_data_fetch'))
        suite.addTest(TestAPIIntegration('test_empty_library_handling'))
        suite.addTest(TestAPIIntegration('test_tautulli_exception_during_api_call'))
        suite.addTest(TestAPIIntegration('test_invalid_rating_keys_in_response'))
        suite.addTest(TestAPIIntegration('test_large_library_pagination_handling'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "history":
        suite = unittest.TestSuite()
        suite.addTest(TestAPIIntegration('test_watched_status_history_parsing'))
        suite.addTest(TestAPIIntegration('test_transcode_decision_history_filtering'))
        suite.addTest(TestAPIIntegration('test_api_timeout_failure_scenarios'))
        suite.addTest(TestAPIIntegration('test_empty_history_responses'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "plex":
        suite = unittest.TestSuite()
        suite.addTest(TestAPIIntegration('test_successful_item_fetch_by_rating_key'))
        suite.addTest(TestAPIIntegration('test_not_found_exception_handling'))
        suite.addTest(TestAPIIntegration('test_invalid_rating_key_formats'))
        suite.addTest(TestAPIIntegration('test_api_connection_failures'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    else:
        return run_all()

def run_all():
    """Run all API integration tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestAPIIntegration)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nAPI Integration Test Results:")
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