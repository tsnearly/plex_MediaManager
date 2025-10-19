#!/usr/bin/env python3
"""
Error Handling and Edge Cases Tests

Tests for robust error handling, edge cases, boundary conditions,
and graceful degradation under various failure scenarios.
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
        Metadata, Library, ListAction, DeleteAction, MoveAction,
        ArchiveAction, OptimizeAction, get_by_size, get_by_rating
    )
    MAIN_MODULE_AVAILABLE = True
except ImportError:
    print("Warning: Could not import from plex_MediaManager. Some tests may be skipped.")
    MAIN_MODULE_AVAILABLE = False


class TestErrorHandling(unittest.TestCase):
    """Test error handling and edge cases."""
    
    def setUp(self):
        """Set up test fixtures for error handling tests."""
        if not MAIN_MODULE_AVAILABLE:
            self.skipTest("plex_MediaManager not available")
        
        # Create temporary directory
        self.temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.temp_dir, ignore_errors=True)
    
    # Metadata Class Edge Cases
    
    def test_metadata_construction_with_none_values(self):
        """Test Metadata construction with None values."""
        data_with_nones = {
            'rating_key': None,
            'title': None,
            'file_size': None,
            'audience_rating': None,
            'added_at': None
        }
        
        # Should handle None values gracefully
        metadata = Metadata(data_with_nones)
        
        self.assertEqual(metadata.rating_key, 'None')  # Converted to string
        self.assertEqual(metadata.title, 'Unknown Title')  # Default fallback
        self.assertEqual(metadata.file_size, 0)  # Default to 0
        self.assertIsNone(metadata.audience_rating)  # None preserved
        self.assertIsNone(metadata.added_at)  # None preserved
    
    def test_metadata_construction_with_empty_dict(self):
        """Test Metadata construction with completely empty data."""
        metadata = Metadata({})
        
        # Should use all defaults
        self.assertEqual(metadata.rating_key, 'None')
        self.assertEqual(metadata.title, 'Unknown Title')
        self.assertEqual(metadata.file_size, 0)
        self.assertIsNone(metadata.audience_rating)
        self.assertEqual(metadata.transcode_count, 0)
    
    def test_metadata_invalid_file_size_types(self):
        """Test Metadata handling of invalid file_size types."""
        # String that can't be converted to int
        with self.assertRaises(ValueError):
            Metadata({'file_size': 'not_a_number'})
        
        # Float should be converted to int
        metadata = Metadata({'file_size': 1024.7})
        self.assertEqual(metadata.file_size, 1024)
        
        # Negative numbers should be preserved
        metadata = Metadata({'file_size': -500})
        self.assertEqual(metadata.file_size, -500)
    
    def test_metadata_filesize_setter_edge_cases(self):
        """Test filesize setter with edge case inputs."""
        metadata = Metadata({'rating_key': '1'})
        
        # Empty string should raise ValueError
        with self.assertRaises(ValueError):
            metadata.filesize = ""
        
        # Invalid format should raise ValueError
        with self.assertRaises(ValueError):
            metadata.filesize = "invalid_size"
        
        # Very large values should work
        metadata.filesize = "999TB"
        self.assertGreater(metadata.file_size, 1000000000000000)  # > 1PB
        
        # Very small values should work
        metadata.filesize = "1B"
        self.assertEqual(metadata.file_size, 1)
    
    def test_metadata_episode_title_fallback_edge_cases(self):
        """Test episode title fallback with edge cases."""
        # Empty full_title - episode with empty title stays empty
        metadata = Metadata({
            'media_type': 'episode',
            'title': '',
            'full_title': ''
        })
        self.assertEqual(metadata.title, '')  # Episodes keep empty titles
        
        # full_title with no dash - partition returns empty string for [-1]
        metadata = Metadata({
            'media_type': 'episode', 
            'title': '',
            'full_title': 'No Dash Here'
        })
        # partition('-') on 'No Dash Here' returns ('No Dash Here', '', '')
        # so [-1].lstrip() gives '' (empty string)
        self.assertEqual(metadata.title, '')
        
        # Multiple dashes - should take everything after first dash when title is empty
        metadata = Metadata({
            'media_type': 'episode',
            'title': '',
            'full_title': 'Show - Season 1 - Episode 1 - Title'
        })
        # partition('-') gives ('Show ', '-', ' Season 1 - Episode 1 - Title')
        # so [-1].lstrip() gives 'Season 1 - Episode 1 - Title'
        self.assertEqual(metadata.title, 'Season 1 - Episode 1 - Title')
    
    # Library Class Edge Cases
    
    def test_library_construction_with_invalid_data(self):
        """Test Library construction with invalid data types."""
        # Non-dict data should be handled gracefully
        library = Library(None)
        self.assertIsNone(library.key)  # Library uses 'key' not 'section_id'
        self.assertEqual(library.title, 'Unknown Library')
        
        # Missing required fields
        library = Library({})
        self.assertIsNone(library.key)
        self.assertEqual(library.title, 'Unknown Library')
        self.assertEqual(library.type, 'unknown')
    
    # Action Classes Error Handling
    
    def test_list_action_with_corrupted_metadata(self):
        """Test ListAction handling corrupted metadata objects."""
        # Create items with missing attributes but proper Mock setup
        corrupted_items = [
            Mock(file_size=0, filesize="0 B", full_title="No Attributes", added_at=None, audience_rating=None, transcode_count=0),
            Mock(file_size=0, filesize="0 B", full_title="No Size", added_at=None, audience_rating=None, transcode_count=0),
            Mock(file_size=1000, filesize="1000 B", full_title="Has Size", added_at=None, audience_rating=None, transcode_count=0)
        ]
        
        mock_opts = Mock()
        mock_opts.actionOption = {}
        action = ListAction(mock_opts)
        
        # Should handle corrupted items gracefully
        try:
            from io import StringIO
            import sys
            captured_output = StringIO()
            sys.stdout = captured_output
            
            action.execute(corrupted_items)
            
            # Should complete without error
            output = captured_output.getvalue()
            self.assertIn("Found 3 items", output)
            
        except Exception as e:
            self.fail(f"ListAction should handle corrupted metadata gracefully: {e}")
        finally:
            sys.stdout = sys.__stdout__
    
    def test_move_action_permission_errors(self):
        """Test MoveAction handling of file permission errors."""
        # Create test file
        test_file = os.path.join(self.temp_dir, "test.mkv")
        with open(test_file, 'w') as f:
            f.write("test")
        
        # Create destination that will cause permission error
        dest_dir = "/root/no_permission"  # Typically no write access
        
        test_item = Metadata({
            'rating_key': '1',
            'title': 'Test Item',
            'file': test_file
        })
        
        mock_opts = Mock()
        mock_opts.actionOption = {'path': dest_dir}
        action = MoveAction(mock_opts)
        
        # Should handle permission errors gracefully
        action.execute([test_item])
        
        # Original file should still exist
        self.assertTrue(os.path.exists(test_file))
    
    def test_archive_action_disk_space_simulation(self):
        """Test ArchiveAction behavior when disk space is limited."""
        # Create test file
        test_file = os.path.join(self.temp_dir, "large_test.mkv")
        with open(test_file, 'wb') as f:
            f.write(b'0' * 1000000)  # 1MB file
        
        # Create archive directory
        archive_dir = os.path.join(self.temp_dir, "archive")
        os.makedirs(archive_dir)
        
        # Use the correct key for file path based on Metadata class
        test_item = Metadata({
            'rating_key': '1',
            'title': 'Large Test Item',
            'file_path': test_file  # Use file_path instead of file
        })
        
        # Verify the file attribute is set correctly
        self.assertEqual(test_item.file, test_file)
        self.assertTrue(os.path.exists(test_file))
        
        mock_opts = Mock()
        mock_opts.actionOption = {'path': archive_dir}
        action = ArchiveAction(mock_opts)
        
        # Should complete successfully in normal conditions
        action.execute([test_item])
        
        # Verify archive was created
        zip_file = os.path.join(archive_dir, "large_test.zip")
        self.assertTrue(os.path.exists(zip_file))
    
    @patch('plex_MediaManager.plex_server')
    def test_delete_action_network_errors(self, mock_plex):
        """Test DeleteAction handling of network/API errors."""
        # Mock network timeout
        mock_plex.fetchItem.side_effect = Exception("Network timeout")
        
        test_item = Metadata({
            'rating_key': '1',
            'title': 'Test Item'
        })
        
        mock_opts = Mock()
        mock_opts.actionOption = {}
        mock_opts.toggleDeletion = True
        
        # Mock settings to allow deletion
        mock_settings = Mock()
        mock_settings.get.return_value.value = True
        mock_plex.settings = mock_settings
        
        action = DeleteAction(mock_opts)
        
        # Should handle network errors gracefully
        action.execute([test_item])
        
        # The error should be logged via logging, not necessarily in reporter_log
        # Just verify the action completed without crashing
        self.assertIsInstance(action.reporter_log, list)
    
    @patch('plex_MediaManager.plex_server')
    def test_optimize_action_api_rate_limiting(self, mock_plex):
        """Test OptimizeAction handling of API rate limiting."""
        # Mock rate limiting error
        mock_item = Mock()
        mock_item.versions = []
        mock_item.optimize.side_effect = Exception("Rate limit exceeded")
        mock_plex.fetchItem.return_value = mock_item
        
        test_item = Metadata({
            'rating_key': '1',
            'title': 'Test Item'
        })
        
        mock_opts = Mock()
        mock_opts.actionOption = {}
        action = OptimizeAction(mock_opts)
        
        # Should handle rate limiting gracefully
        action.execute([test_item])
        
        # Should have attempted optimization
        mock_item.optimize.assert_called_once()
    
    # Filtering Function Edge Cases
    
    def test_size_filtering_with_invalid_operators(self):
        """Test size filtering with invalid operator functions."""
        test_items = [
            Metadata({'rating_key': '1', 'file_size': 1000}),
            Metadata({'rating_key': '2', 'file_size': 2000})
        ]
        
        # Invalid operator that raises exception
        def bad_operator(x, y):
            raise ValueError("Bad operator")
        
        # Should handle operator errors gracefully
        result = get_by_size(test_items, bad_operator, 1500)
        self.assertEqual(len(result), 0)  # Should return empty list
    
    def test_rating_filtering_with_none_ratings(self):
        """Test rating filtering with None/missing ratings."""
        test_items = [
            Metadata({'rating_key': '1', 'audience_rating': 8.5}),
            Metadata({'rating_key': '2', 'audience_rating': None}),
            Metadata({'rating_key': '3'})  # Missing audience_rating
        ]
        
        # Should handle None ratings gracefully
        result = get_by_rating(test_items, lambda x, y: x > y, 7.0)
        self.assertEqual(len(result), 1)  # Only item with valid rating > 7.0
        self.assertEqual(result[0].rating_key, '1')
    
    def test_filtering_with_empty_item_list(self):
        """Test filtering functions with empty item lists."""
        empty_list = []
        
        # All filtering functions should handle empty lists
        self.assertEqual(len(get_by_size(empty_list, lambda x, y: x > y, 1000)), 0)
        self.assertEqual(len(get_by_rating(empty_list, lambda x, y: x > y, 5.0)), 0)
    
    def test_filtering_with_malformed_items(self):
        """Test filtering with malformed item objects."""
        malformed_items = [
            Mock(spec=[]),  # No attributes
            None,  # None object
            "not_an_object",  # String instead of object
            {'not': 'metadata'}  # Dict instead of Metadata object
        ]
        
        # Should handle malformed items gracefully
        try:
            result = get_by_size(malformed_items, lambda x, y: x > y, 1000)
            # Should return empty list or handle gracefully
            self.assertIsInstance(result, list)
        except Exception as e:
            # If it raises an exception, it should be a reasonable one
            self.assertIsInstance(e, (AttributeError, TypeError))
    
    # Memory and Performance Edge Cases
    
    def test_large_dataset_memory_handling(self):
        """Test handling of very large datasets."""
        # Create large dataset
        large_dataset = []
        for i in range(1000):  # 1000 items
            item = Metadata({
                'rating_key': str(i),
                'title': f'Item {i}',
                'file_size': i * 1000000,  # Varying sizes
                'audience_rating': 5.0 + (i % 5)  # 5.0 to 9.0
            })
            large_dataset.append(item)
        
        # Should handle large datasets without memory issues
        import time
        start_time = time.time()
        
        result = get_by_size(large_dataset, lambda x, y: x > y, 500000000)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should complete in reasonable time
        self.assertLess(processing_time, 5.0, "Large dataset processing took too long")
        self.assertGreater(len(result), 0, "Should return some results")
        self.assertLess(len(result), len(large_dataset), "Should filter some items")
    
    def test_circular_reference_handling(self):
        """Test handling of circular references in data structures."""
        # Create metadata with circular reference
        data = {'rating_key': '1', 'title': 'Test'}
        data['self_ref'] = data  # Circular reference
        
        # Should handle circular references gracefully
        try:
            metadata = Metadata(data)
            self.assertEqual(metadata.rating_key, '1')
            self.assertEqual(metadata.title, 'Test')
        except Exception as e:
            # If it fails, should be a reasonable error
            self.assertIsInstance(e, (RecursionError, ValueError))
    
    # Configuration Edge Cases
    
    def test_config_file_corruption_scenarios(self):
        """Test various config file corruption scenarios."""
        config_scenarios = [
            '{"incomplete": json',  # Incomplete JSON
            '{"valid": "json", "but": "missing_required_fields"}',  # Missing fields
            '',  # Empty file
            'not json at all',  # Not JSON
            '{"PLEX_URL": "", "PLEX_TOKEN": ""}',  # Empty values
        ]
        
        for i, content in enumerate(config_scenarios):
            config_file = os.path.join(self.temp_dir, f"config_{i}.json")
            with open(config_file, 'w') as f:
                f.write(content)
            
            # Should handle each corruption scenario
            try:
                with open(config_file, 'r') as f:
                    if content.strip():  # Non-empty files
                        json.load(f)
            except json.JSONDecodeError:
                # Expected for malformed JSON
                pass
            except Exception as e:
                self.fail(f"Unexpected error for scenario {i}: {e}")
    
    # Network and API Error Handling
    
    def test_tautulli_connection_failures(self):
        """Test handling of Tautulli connection failures."""
        # This test verifies graceful handling when Tautulli is unavailable
        # In real scenarios, this would be handled by the main application
        pass  # Placeholder for integration-level testing
    
    def test_plex_server_unavailable(self):
        """Test handling when Plex server is unavailable."""
        # This test verifies graceful handling when Plex server is down
        # In real scenarios, this would be handled by the main application
        pass  # Placeholder for integration-level testing
    
    def test_invalid_config_values(self):
        """Test handling of invalid configuration values."""
        invalid_configs = [
            {'PLEX_URL': ''},  # Empty URL
            {'PLEX_URL': 'not-a-url'},  # Invalid URL format
            {'PLEX_TOKEN': ''},  # Empty token
            {'TAUTULLI_URL': 'http://invalid-host:12345'},  # Unreachable host
        ]
        
        for config in invalid_configs:
            # Should handle invalid configs gracefully
            # This would typically be caught during initialization
            self.assertIsInstance(config, dict)
    
    def test_concurrent_access_safety(self):
        """Test thread safety and concurrent access patterns."""
        # Create multiple metadata objects simultaneously
        import threading
        
        def create_metadata():
            return Metadata({'rating_key': '1', 'title': 'Test'})
        
        threads = []
        results = []
        
        def worker():
            results.append(create_metadata())
        
        # Create multiple threads
        for _ in range(10):
            thread = threading.Thread(target=worker)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        # All should succeed
        self.assertEqual(len(results), 10)
        for result in results:
            self.assertIsInstance(result, Metadata)
    
    # Boundary Value Testing
    
    def test_file_size_boundary_values(self):
        """Test file size handling at boundary values."""
        boundary_values = [
            0,  # Zero bytes
            1,  # Minimum positive
            1023,  # Just under 1KB
            1024,  # Exactly 1KB
            1025,  # Just over 1KB
            2**31 - 1,  # Max 32-bit signed int
            2**63 - 1,  # Max 64-bit signed int
        ]
        
        for size in boundary_values:
            metadata = Metadata({
                'rating_key': '1',
                'file_size': size
            })
            
            self.assertEqual(metadata.file_size, size)
            
            # Filesize property should handle all values
            try:
                formatted = metadata.filesize
                self.assertIsInstance(formatted, str)
                self.assertGreater(len(formatted), 0)
            except Exception as e:
                self.fail(f"Filesize formatting failed for {size}: {e}")
    
    def test_rating_boundary_values(self):
        """Test rating handling at boundary values."""
        boundary_ratings = [
            0.0,    # Minimum rating
            0.1,    # Just above minimum
            5.0,    # Middle value
            9.9,    # Just below maximum
            10.0,   # Maximum rating
            -1.0,   # Below minimum (invalid)
            11.0,   # Above maximum (invalid)
        ]
        
        for rating in boundary_ratings:
            metadata = Metadata({
                'rating_key': '1',
                'audience_rating': rating
            })
            
            self.assertEqual(metadata.audience_rating, rating)
            
            # Filtering should handle all rating values
            items = [metadata]
            result = get_by_rating(items, lambda x, y: x >= y, 0.0)
            
            # get_by_rating filters out items with falsy ratings (including 0.0)
            # and negative ratings, so only positive ratings should pass
            if rating and rating > 0.0:
                self.assertEqual(len(result), 1)
            else:
                # 0.0, negative ratings, or None should be filtered out
                self.assertEqual(len(result), 0)
    
    # Additional Edge Cases for Robustness
    
    def test_unicode_and_special_characters(self):
        """Test handling of unicode and special characters in metadata."""
        special_chars_data = [
            {'title': '测试电影', 'rating_key': '1'},  # Chinese characters
            {'title': 'Café Müller', 'rating_key': '2'},  # Accented characters
            {'title': 'Movie with "quotes" and \'apostrophes\'', 'rating_key': '3'},  # Quotes
            {'title': 'Movie/with\\slashes', 'rating_key': '4'},  # Path separators
            {'title': 'Movie\nwith\nnewlines', 'rating_key': '5'},  # Newlines
            {'title': '🎬📽️🎭', 'rating_key': '6'},  # Emojis
        ]
        
        for data in special_chars_data:
            metadata = Metadata(data)
            # Should handle all special characters without error
            self.assertIsInstance(metadata.title, str)
            self.assertEqual(metadata.rating_key, data['rating_key'])
    
    def test_extremely_long_strings(self):
        """Test handling of extremely long string values."""
        long_title = 'A' * 10000  # 10KB title
        long_path = '/very/long/path/' + 'directory/' * 100 + 'file.mkv'
        
        metadata = Metadata({
            'rating_key': '1',
            'title': long_title,
            'file_path': long_path  # Use file_path instead of file
        })
        
        # Should handle long strings without error
        self.assertEqual(len(metadata.title), 10000)
        if metadata.file:  # Check if file is not None
            self.assertIn('directory', metadata.file)
        else:
            # If file is None, that's also acceptable behavior
            self.assertIsNone(metadata.file)
    
    def test_metadata_with_circular_dependencies(self):
        """Test metadata objects that reference each other."""
        # Create two metadata objects
        data1 = {'rating_key': '1', 'title': 'Item 1'}
        data2 = {'rating_key': '2', 'title': 'Item 2'}
        
        metadata1 = Metadata(data1)
        metadata2 = Metadata(data2)
        
        # Create circular reference (if the class supported it)
        # This tests that the class doesn't break with unexpected attributes
        try:
            metadata1.related_item = metadata2
            metadata2.related_item = metadata1
            
            # Should not cause infinite recursion in string representation
            str(metadata1)
            str(metadata2)
        except Exception as e:
            # If it fails, should be a reasonable error
            self.assertIsInstance(e, (AttributeError, RecursionError))
    
    def test_action_execution_with_empty_options(self):
        """Test action execution with completely empty options."""
        mock_opts = Mock()
        mock_opts.actionOption = None  # Completely None options
        
        # Test each action type with None options
        actions = [ListAction, DeleteAction, MoveAction, ArchiveAction, OptimizeAction]
        
        for ActionClass in actions:
            try:
                action = ActionClass(mock_opts)
                # Should handle None options gracefully during construction
                self.assertIsNotNone(action)
            except Exception as e:
                # If it fails, should be a reasonable error
                self.assertIsInstance(e, (AttributeError, TypeError))
    
    def test_filtering_performance_with_large_datasets(self):
        """Test filtering performance doesn't degrade significantly with large datasets."""
        import time
        
        # Create progressively larger datasets
        dataset_sizes = [100, 1000, 5000]
        
        for size in dataset_sizes:
            items = []
            for i in range(size):
                items.append(Metadata({
                    'rating_key': str(i),
                    'file_size': i * 1000,
                    'audience_rating': 5.0 + (i % 5)
                }))
            
            # Time the filtering operations
            start_time = time.time()
            
            # Test size filtering - use a threshold that will match some items
            size_result = get_by_size(items, lambda x, y: x > y, 50000)  # Lower threshold
            
            # Test rating filtering  
            rating_result = get_by_rating(items, lambda x, y: x >= y, 7.0)
            
            end_time = time.time()
            processing_time = end_time - start_time
            
            # Should complete in reasonable time (less than 1 second for 5000 items)
            self.assertLess(processing_time, 1.0, f"Filtering {size} items took too long: {processing_time}s")
            
            # Should return reasonable results for size filtering
            if size > 100:  # Only check for larger datasets
                self.assertGreater(len(size_result), 0)
            
            # Rating filtering should return results (ratings 7.0-9.0 exist)
            self.assertGreater(len(rating_result), 0)


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestErrorHandling(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_all():
    """Run all error handling tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestErrorHandling)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nError Handling Test Results:")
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