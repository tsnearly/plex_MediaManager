#!/usr/bin/env python3
"""
Watched/Unwatched Selector Function Tests

Tests for get_watched_unwatched function which filters media items based on
user watch status. This is the most complex selector function as it requires
API calls to Tautulli to retrieve watch history.
"""

import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from plex_MediaManager import Metadata, get_watched_unwatched
except ImportError:
    print("Warning: Could not import from plex_MediaManager. Some tests may be skipped.")
    Metadata = None
    get_watched_unwatched = None

class TestWatchedUnwatchedSelector(unittest.TestCase):
    """Test get_watched_unwatched function for user watch status filtering."""
    
    def setUp(self):
        """Set up test fixtures with realistic metadata and mock API responses."""
        if not Metadata:
            self.skipTest("plex_MediaManager not available")
        
        # Create test metadata objects
        self.test_items = [
            Metadata({
                'rating_key': '1001',
                'title': 'Fully Watched Movie',
                'full_title': 'Fully Watched Movie (2020)',
                'media_type': 'movie'
            }),
            Metadata({
                'rating_key': '1002', 
                'title': 'Partially Watched Movie',
                'full_title': 'Partially Watched Movie (2019)',
                'media_type': 'movie'
            }),
            Metadata({
                'rating_key': '1003',
                'title': 'Unwatched Movie',
                'full_title': 'Unwatched Movie (2021)',
                'media_type': 'movie'
            }),
            Metadata({
                'rating_key': '1004',
                'title': 'S01E01',
                'full_title': 'Test Show - S01E01 - Pilot',
                'media_type': 'episode'
            })
        ]
        
        # Mock user list
        self.test_users = ['testuser1', 'testuser2', 'admin']
        
        # Mock Plex server and Tautulli API
        self.mock_plex_server = Mock()
        self.mock_tautulli_api = Mock()
        
        # Mock user account data
        mock_account = Mock()
        mock_account.id = 'owner_id_123'
        mock_account.title = 'admin'
        
        mock_user1 = Mock()
        mock_user1.id = 'user1_id_456'
        mock_user1.title = 'testuser1'
        
        mock_user2 = Mock()
        mock_user2.id = 'user2_id_789'
        mock_user2.title = 'testuser2'
        
        mock_account.users.return_value = [mock_user1, mock_user2]
        self.mock_plex_server.myPlexAccount.return_value = mock_account
    
    def create_mock_history(self, rating_key, user_histories):
        """
        Create mock Tautulli history response.
        
        Args:
            rating_key: The rating key for the item
            user_histories: List of dicts with 'user_id' and 'watched_status'
        """
        history_data = []
        for history in user_histories:
            history_data.append({
                'user_id': history['user_id'],
                'watched_status': history['watched_status'],
                'date': '2023-01-01'
            })
        
        return {'data': history_data}
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_all_users_watched_item(self, mock_tautulli, mock_plex):
        """Test filtering when all specified users have watched the item."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock history: all users watched item 1001
        mock_tautulli.get_history.return_value = self.create_mock_history('1001', [
            {'user_id': 'user1_id_456', 'watched_status': 1},  # testuser1 watched
            {'user_id': 'user2_id_789', 'watched_status': 1},  # testuser2 watched
            {'user_id': 'owner_id_123', 'watched_status': 1}   # admin watched
        ])
        
        users = ['testuser1', 'testuser2', 'admin']
        result = get_watched_unwatched([self.test_items[0]], users, watched=True)
        
        # Should return the item since all users watched it
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].rating_key, '1001')
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_no_users_watched_item(self, mock_tautulli, mock_plex):
        """Test filtering when no specified users have watched the item."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock history: no users watched item 1003
        mock_tautulli.get_history.return_value = {'data': []}
        
        users = ['testuser1', 'testuser2']
        result = get_watched_unwatched([self.test_items[2]], users, watched=False)
        
        # Should return the item since no users watched it (unwatched)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].rating_key, '1003')
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_partial_watched_status(self, mock_tautulli, mock_plex):
        """Test filtering when some users watched, some haven't."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock history: only testuser1 watched item 1002
        mock_tautulli.get_history.return_value = self.create_mock_history('1002', [
            {'user_id': 'user1_id_456', 'watched_status': 1},  # testuser1 watched
            # testuser2 and admin have no history (unwatched)
        ])
        
        users = ['testuser1', 'testuser2', 'admin']
        
        # Test for watched=True (all users must have watched)
        result_watched = get_watched_unwatched([self.test_items[1]], users, watched=True)
        self.assertEqual(len(result_watched), 0)  # Not all users watched
        
        # Test for watched=False (no users can have watched)
        result_unwatched = get_watched_unwatched([self.test_items[1]], users, watched=False)
        self.assertEqual(len(result_unwatched), 0)  # Some users watched
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_users_with_partial_incomplete_watches(self, mock_tautulli, mock_plex):
        """Test handling users with partial/incomplete watches (started but didn't finish)."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock history: users started watching but didn't finish (watched_status = 0)
        mock_tautulli.get_history.return_value = self.create_mock_history('1002', [
            {'user_id': 'user1_id_456', 'watched_status': 0},  # Started but didn't finish
            {'user_id': 'user2_id_789', 'watched_status': 0},  # Started but didn't finish
        ])
        
        users = ['testuser1', 'testuser2']
        
        # Partial watches should not count as "watched"
        result_watched = get_watched_unwatched([self.test_items[1]], users, watched=True)
        self.assertEqual(len(result_watched), 0)  # Partial watches don't count as watched
        
        # For unwatched: no specified user can have watched it (watched_status=1)
        # Since users have watched_status=0 (not 1), they haven't "watched" it
        # So this should be considered "unwatched"
        result_unwatched = get_watched_unwatched([self.test_items[1]], users, watched=False)
        self.assertEqual(len(result_unwatched), 1)  # watched_status=0 means not watched
    
    def test_empty_user_list_handling(self):
        """Test handling of empty user list."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        # Empty user list should return empty result with warning
        result = get_watched_unwatched(self.test_items, [], watched=True)
        self.assertEqual(len(result), 0)
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_user_not_found_in_plex_account(self, mock_tautulli, mock_plex):
        """Test handling when specified user is not found in Plex account."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Request filtering for user that doesn't exist
        users = ['nonexistent_user', 'testuser1']
        
        # Mock history for existing user
        mock_tautulli.get_history.return_value = self.create_mock_history('1001', [
            {'user_id': 'user1_id_456', 'watched_status': 1},  # testuser1 watched
        ])
        
        result = get_watched_unwatched([self.test_items[0]], users, watched=True)
        
        # Should handle gracefully - nonexistent user ignored, existing user processed
        # Since nonexistent user is not in user_ids, only existing user matters
        # If existing user watched, item should be returned
        self.assertEqual(len(result), 1)
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_owner_account_handling(self, mock_tautulli, mock_plex):
        """Test proper handling of owner account ID resolution."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock history for owner account
        mock_tautulli.get_history.return_value = self.create_mock_history('1001', [
            {'user_id': 'owner_id_123', 'watched_status': 1},  # Owner watched
        ])
        
        # Request filtering for admin (owner account)
        users = ['admin']
        result = get_watched_unwatched([self.test_items[0]], users, watched=True)
        
        # Should correctly identify owner and return item
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].rating_key, '1001')
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_tautulli_api_failure_during_history_retrieval(self, mock_tautulli, mock_plex):
        """Test handling of Tautulli API failures during history retrieval."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock Tautulli API failure - need to import the actual exception class used in the main module
        try:
            from plex_MediaManager import TautulliException
        except ImportError:
            # If we can't import it, create a compatible one
            class TautulliException(Exception):
                pass
        
        mock_tautulli.get_history.side_effect = TautulliException("API timeout")
        
        users = ['testuser1']
        
        # The function should handle the exception gracefully and return empty list
        result = get_watched_unwatched(self.test_items, users, watched=True)
        
        # Should handle API failure gracefully and return empty list (all items skipped due to errors)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)  # All items should be skipped due to API errors
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_multiple_items_mixed_watch_status(self, mock_tautulli, mock_plex):
        """Test filtering multiple items with mixed watch statuses."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Mock different history for each item
        def mock_get_history(rating_key, **kwargs):
            if rating_key == '1001':
                # All users watched this item
                return self.create_mock_history('1001', [
                    {'user_id': 'user1_id_456', 'watched_status': 1},
                    {'user_id': 'user2_id_789', 'watched_status': 1}
                ])
            elif rating_key == '1002':
                # Only one user watched this item
                return self.create_mock_history('1002', [
                    {'user_id': 'user1_id_456', 'watched_status': 1}
                ])
            elif rating_key == '1003':
                # No users watched this item
                return {'data': []}
            else:
                return {'data': []}
        
        mock_tautulli.get_history.side_effect = mock_get_history
        
        users = ['testuser1', 'testuser2']
        
        # Test for watched items (all users must have watched)
        result_watched = get_watched_unwatched(self.test_items[:3], users, watched=True)
        self.assertEqual(len(result_watched), 1)  # Only item 1001
        self.assertEqual(result_watched[0].rating_key, '1001')
        
        # Test for unwatched items (no users can have watched)
        result_unwatched = get_watched_unwatched(self.test_items[:3], users, watched=False)
        self.assertEqual(len(result_unwatched), 1)  # Only item 1003
        self.assertEqual(result_unwatched[0].rating_key, '1003')
    
    @patch('plex_MediaManager.plex_server')
    @patch('plex_MediaManager.tautulli_api')
    def test_performance_with_large_item_list(self, mock_tautulli, mock_plex):
        """Test performance with large number of items."""
        if not get_watched_unwatched:
            self.skipTest("get_watched_unwatched function not available")
        
        mock_plex.myPlexAccount.return_value = self.mock_plex_server.myPlexAccount.return_value
        
        # Create large item list
        large_item_list = []
        for i in range(100):
            item = Metadata({
                'rating_key': str(2000 + i),
                'title': f'Test Item {i}',
                'media_type': 'movie'
            })
            large_item_list.append(item)
        
        # Mock consistent history response
        mock_tautulli.get_history.return_value = self.create_mock_history('any', [
            {'user_id': 'user1_id_456', 'watched_status': 1}
        ])
        
        users = ['testuser1']
        
        import time
        start_time = time.perf_counter()
        result = get_watched_unwatched(large_item_list, users, watched=True)
        end_time = time.perf_counter()
        
        execution_time = end_time - start_time
        
        # Should complete within reasonable time (allowing for API calls)
        self.assertLess(execution_time, 10.0, 
            f"Watch status filtering too slow for 100 items: {execution_time:.3f}s")
        
        # Should process all items
        self.assertEqual(len(result), 100)  # All items watched by testuser1


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestWatchedUnwatchedSelector(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in this category."""
    return run_all()

def run_all():
    """Run all watched/unwatched selector tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestWatchedUnwatchedSelector)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nWatched/Unwatched Selector Test Results:")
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