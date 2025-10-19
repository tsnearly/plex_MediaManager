#!/usr/bin/env python3
"""
Integration Workflow Tests

Tests for complete end-to-end workflows combining multiple components:
configuration loading, API connections, filtering, and action execution.
"""

import unittest
import tempfile
import os
import sys
import json
import shutil
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from plex_MediaManager import (
        Metadata, ListAction, DeleteAction, MoveAction,
        get_by_size, get_by_rating, get_watched_unwatched
    )
    MAIN_MODULE_AVAILABLE = True
except ImportError:
    print("Warning: Could not import from plex_MediaManager. Some tests may be skipped.")
    MAIN_MODULE_AVAILABLE = False


class TestIntegrationWorkflow(unittest.TestCase):
    """Test complete end-to-end workflows."""
    
    def setUp(self):
        """Set up test fixtures for integration tests."""
        if not MAIN_MODULE_AVAILABLE:
            self.skipTest("plex_MediaManager not available")
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.temp_dir, ignore_errors=True)
        
        # Create test config file
        self.config_file = os.path.join(self.temp_dir, "test_config.json")
        self.test_config = {
            "PLEX_URL": "http://localhost:32400",
            "PLEX_TOKEN": "test_token_123",
            "TAUTULLI_URL": "http://localhost:8181",
            "TAUTULLI_APIKEY": "test_api_key_456"
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(self.test_config, f)
        
        # Create test media items
        self.test_items = [
            Metadata({
                'rating_key': '2001',
                'title': 'Large Movie',
                'full_title': 'Large Movie (2023)',
                'media_type': 'movie',
                'file_size': 5368709120,  # 5GB
                'audience_rating': 8.5,
                'added_at': '1672531200'  # Jan 1, 2023
            }),
            Metadata({
                'rating_key': '2002', 
                'title': 'Small Movie',
                'full_title': 'Small Movie (2022)',
                'media_type': 'movie',
                'file_size': 1073741824,  # 1GB
                'audience_rating': 6.2,
                'added_at': '1640995200'  # Jan 1, 2022
            }),
            Metadata({
                'rating_key': '2003',
                'title': 'S01E01',
                'full_title': 'Great Show - S01E01 - Pilot',
                'media_type': 'episode',
                'file_size': 2147483648,  # 2GB
                'audience_rating': 9.1,
                'added_at': '1609459200'  # Jan 1, 2021
            })
        ]
    
    def test_config_load_and_validation_workflow(self):
        """Test complete configuration loading and validation workflow."""
        # Test valid config loading
        with open(self.config_file, 'r') as f:
            config = json.load(f)
        
        # Validate required fields
        required_fields = ['PLEX_URL', 'PLEX_TOKEN', 'TAUTULLI_URL', 'TAUTULLI_APIKEY']
        for field in required_fields:
            self.assertIn(field, config)
            self.assertIsNotNone(config[field])
        
        # Test malformed config handling
        malformed_config = os.path.join(self.temp_dir, "malformed.json")
        with open(malformed_config, 'w') as f:
            f.write('{"invalid": json}')
        
        with self.assertRaises(json.JSONDecodeError):
            with open(malformed_config, 'r') as f:
                json.load(f)
    
    def test_filter_chain_workflow(self):
        """Test chaining multiple filters together."""
        # Start with all items
        items = self.test_items.copy()
        
        # Filter by size > 1.5GB
        size_filtered = get_by_size(items, lambda x, y: x > y, 1610612736)  # 1.5GB
        self.assertEqual(len(size_filtered), 2)  # Large Movie and Episode
        
        # Chain with rating filter > 8.0
        rating_filtered = get_by_rating(size_filtered, lambda x, y: x > y, 8.0)
        self.assertEqual(len(rating_filtered), 2)  # Both have rating > 8.0
        
        # Verify final results
        titles = [item.title for item in rating_filtered]
        self.assertIn('Large Movie', titles)
        self.assertIn('S01E01', titles)
        self.assertNotIn('Small Movie', titles)
    
    @patch('plex_MediaManager.tautulli_api')
    @patch('plex_MediaManager.plex_server')
    def test_watched_status_integration_workflow(self, mock_plex, mock_tautulli):
        """Test complete watched status determination workflow."""
        # Mock Plex server account
        mock_account = Mock()
        mock_account.id = 1
        mock_plex.myPlexAccount.return_value = mock_account
        
        # Mock user lookup
        mock_user = Mock()
        mock_user.id = 123
        mock_user.title = 'testuser'
        mock_plex.myPlexAccount().users.return_value = [mock_user]
        
        # Mock Tautulli history responses
        def mock_get_history(rating_key, length):
            if rating_key == '2001':  # Large Movie - watched by user
                return {
                    'data': [{
                        'user_id': 123,
                        'percent_complete': 95,
                        'watched_status': 1
                    }]
                }
            elif rating_key == '2002':  # Small Movie - not watched
                return {'data': []}
            else:  # Episode - partially watched
                return {
                    'data': [{
                        'user_id': 123,
                        'percent_complete': 45,
                        'watched_status': 0
                    }]
                }
        
        mock_tautulli.get_history.side_effect = mock_get_history
        
        # Test watched items
        watched_items = get_watched_unwatched(self.test_items, ['testuser'], watched=True)
        self.assertEqual(len(watched_items), 1)
        self.assertEqual(watched_items[0].title, 'Large Movie')
        
        # Test unwatched items
        unwatched_items = get_watched_unwatched(self.test_items, ['testuser'], watched=False)
        self.assertEqual(len(unwatched_items), 2)  # Small Movie and Episode
    
    def test_list_action_integration_workflow(self):
        """Test complete list action workflow with filtering."""
        # Filter items first
        large_items = get_by_size(self.test_items, lambda x, y: x > y, 2000000000)  # > 2GB
        
        # Execute list action
        mock_opts = Mock()
        mock_opts.actionOption = {}
        
        action = ListAction(mock_opts)
        
        # Capture output
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(large_items)
            output = captured_output.getvalue()
            
            # Verify output contains expected information
            self.assertIn("Found 2 items", output)
            self.assertIn("Large Movie", output)
            self.assertIn("S01E01", output)
            self.assertIn("Total Size", output)
            
            # Verify reporter log
            self.assertGreater(len(action.reporter_log), 0)
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_move_action_integration_workflow(self):
        """Test complete move action workflow with file operations."""
        # Create source files
        source_files = []
        for i, item in enumerate(self.test_items):
            source_file = os.path.join(self.temp_dir, f"source_{i}.mkv")
            with open(source_file, 'wb') as f:
                f.write(b'0' * 1000)  # 1KB test file
            source_files.append(source_file)
            item.file = source_file  # Update file path
        
        # Create destination directory
        dest_dir = os.path.join(self.temp_dir, "moved")
        os.makedirs(dest_dir)
        
        # Execute move action
        mock_opts = Mock()
        mock_opts.actionOption = {'path': dest_dir}
        
        action = MoveAction(mock_opts)
        action.execute(self.test_items)
        
        # Verify files were moved
        for i in range(len(self.test_items)):
            source_file = source_files[i]
            dest_file = os.path.join(dest_dir, f"source_{i}.mkv")
            
            self.assertFalse(os.path.exists(source_file))  # Source removed
            self.assertTrue(os.path.exists(dest_file))     # Destination exists
        
        # Verify reporter log
        self.assertGreater(len(action.reporter_log), 0)
    
    @patch('plex_MediaManager.plex_server')
    def test_delete_action_integration_workflow(self, mock_plex):
        """Test complete delete action workflow with Plex API."""
        # Mock Plex server settings - deletion enabled
        mock_settings = Mock()
        mock_settings.get.return_value.value = True
        mock_plex.settings = mock_settings
        
        # Mock Plex items
        mock_plex_items = []
        for item in self.test_items:
            mock_item = Mock()
            mock_item.title = item.title
            mock_item.delete = Mock()
            mock_plex_items.append(mock_item)
        
        mock_plex.fetchItem.side_effect = mock_plex_items
        
        # Execute delete action
        mock_opts = Mock()
        mock_opts.actionOption = {}
        mock_opts.toggleDeletion = False
        
        action = DeleteAction(mock_opts)
        action.execute(self.test_items)
        
        # Verify delete was called for each item
        for mock_item in mock_plex_items:
            mock_item.delete.assert_called_once()
        
        # Verify reporter log
        self.assertGreater(len(action.reporter_log), 0)
    
    def test_multi_step_filtering_workflow(self):
        """Test complex multi-step filtering workflow."""
        # Step 1: Start with all items
        items = self.test_items.copy()
        self.assertEqual(len(items), 3)
        
        # Step 2: Filter by media type (movies only)
        movies = [item for item in items if item.media_type == 'movie']
        self.assertEqual(len(movies), 2)
        
        # Step 3: Filter by file size > 2GB
        large_movies = get_by_size(movies, lambda x, y: x > y, 2147483648)
        self.assertEqual(len(large_movies), 1)
        self.assertEqual(large_movies[0].title, 'Large Movie')
        
        # Step 4: Verify final item meets all criteria
        final_item = large_movies[0]
        self.assertEqual(final_item.media_type, 'movie')
        self.assertGreater(final_item.file_size, 2147483648)
        self.assertEqual(final_item.title, 'Large Movie')
    
    def test_error_recovery_workflow(self):
        """Test workflow error recovery and graceful degradation."""
        # Test with mixed valid/invalid items
        mixed_items = self.test_items.copy()
        
        # Add item with missing data
        invalid_item = Metadata({
            'rating_key': '9999',
            'title': 'Invalid Item'
            # Missing file_size, audience_rating
        })
        mixed_items.append(invalid_item)
        
        # Size filtering should handle missing file_size gracefully
        try:
            size_filtered = get_by_size(mixed_items, lambda x, y: x > y, 1000000000)
            # Should return valid items only
            self.assertLessEqual(len(size_filtered), 3)
            
            # All returned items should have valid file_size
            for item in size_filtered:
                self.assertIsNotNone(item.file_size)
                self.assertGreater(item.file_size, 0)
                
        except Exception as e:
            self.fail(f"Size filtering should handle invalid items gracefully: {e}")
    
    def test_performance_integration_workflow(self):
        """Test performance with realistic dataset sizes."""
        # Generate larger dataset
        large_dataset = []
        for i in range(100):
            item = Metadata({
                'rating_key': str(3000 + i),
                'title': f'Test Item {i}',
                'media_type': 'movie' if i % 2 == 0 else 'episode',
                'file_size': 1000000000 + (i * 100000000),  # 1GB to 11GB
                'audience_rating': 5.0 + (i % 5),  # 5.0 to 9.0
                'added_at': str(1640995200 + (i * 86400))  # Daily increments
            })
            large_dataset.append(item)
        
        # Test filtering performance
        import time
        
        start_time = time.time()
        size_filtered = get_by_size(large_dataset, lambda x, y: x > y, 5000000000)  # > 5GB
        size_time = time.time() - start_time
        
        start_time = time.time()
        rating_filtered = get_by_rating(size_filtered, lambda x, y: x > y, 7.0)
        rating_time = time.time() - start_time
        
        # Performance should be reasonable
        self.assertLess(size_time, 1.0, "Size filtering took too long")
        self.assertLess(rating_time, 1.0, "Rating filtering took too long")
        
        # Results should be correct
        self.assertGreater(len(size_filtered), 0)
        self.assertGreaterEqual(len(size_filtered), len(rating_filtered))


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestIntegrationWorkflow(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_all():
    """Run all integration workflow tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestIntegrationWorkflow)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nIntegration Workflow Test Results:")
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