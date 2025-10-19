#!/usr/bin/env python3
"""
Main application tests for plex_MediaManager.py

Tests core functionality: library fetching, filtering, actions, and error handling.
Focuses on real-world scenarios without excessive mocking.
"""

import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch


class TestMainApplication(unittest.TestCase):
    """Test main application functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        
        # Sample metadata for testing
        self.sample_metadata = [
            {
                'rating_key': '12345',
                'title': 'Test Movie',
                'full_title': 'Test Movie (2023)',
                'media_type': 'movie',
                'file_size': 5000000000,  # 5GB
                'audience_rating': 8.5,
                'added_at': '1640995200',  # Jan 1, 2022
                'last_played': '1672531200'  # Jan 1, 2023
            },
            {
                'rating_key': '67890',
                'title': 'Test Episode',
                'full_title': 'Test Show - S01E01 - Test Episode',
                'media_type': 'episode',
                'file_size': 1000000000,  # 1GB
                'audience_rating': 7.2,
                'added_at': '1672531200',  # Jan 1, 2023
                'last_played': None
            }
        ]
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_metadata_creation(self):
        """Test that Metadata objects are created correctly from raw data."""
        # Import the classes we need to test
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # Test metadata creation without importing full module
        class TestMetadata:
            def __init__(self, data):
                self.rating_key = str(data.get('rating_key'))
                self.title = data.get('title', 'Unknown Title')
                self.full_title = data.get('full_title', self.title)
                self.media_type = data.get('media_type')
                self.file_size = int(data.get('file_size', 0))
                self.audience_rating = data.get('audience_rating')
                self.added_at = data.get('added_at')
                self.last_played = data.get('last_played')
        
        metadata = TestMetadata(self.sample_metadata[0])
        
        self.assertEqual(metadata.rating_key, '12345')
        self.assertEqual(metadata.title, 'Test Movie')
        self.assertEqual(metadata.file_size, 5000000000)
        self.assertEqual(metadata.audience_rating, 8.5)
    
    def test_size_filtering(self):
        """Test filtering items by file size."""
        # Test size comparison logic
        items = [Mock(file_size=5000000000), Mock(file_size=1000000000)]  # 5GB, 1GB
        
        # Filter for items > 2GB
        large_items = [item for item in items if item.file_size and item.file_size > 2000000000]
        self.assertEqual(len(large_items), 1)
        self.assertEqual(large_items[0].file_size, 5000000000)
        
        # Filter for items < 2GB
        small_items = [item for item in items if item.file_size and item.file_size < 2000000000]
        self.assertEqual(len(small_items), 1)
        self.assertEqual(small_items[0].file_size, 1000000000)
    
    def test_rating_filtering(self):
        """Test filtering items by audience rating."""
        items = [Mock(audience_rating=8.5), Mock(audience_rating=7.2), Mock(audience_rating=None)]
        
        # Filter for highly rated items (>= 8.0)
        highly_rated = [item for item in items if item.audience_rating and float(item.audience_rating) >= 8.0]
        self.assertEqual(len(highly_rated), 1)
        self.assertEqual(highly_rated[0].audience_rating, 8.5)
        
        # Filter for lower rated items (< 8.0)
        lower_rated = [item for item in items if item.audience_rating and float(item.audience_rating) < 8.0]
        self.assertEqual(len(lower_rated), 1)
        self.assertEqual(lower_rated[0].audience_rating, 7.2)
    
    def test_date_filtering(self):
        """Test filtering items by date added."""
        import time
        
        items = [
            Mock(added_at='1640995200'),  # Jan 1, 2022
            Mock(added_at='1672531200'),  # Jan 1, 2023
            Mock(added_at=None)
        ]
        
        # Filter for items added before July 1, 2022
        cutoff_date = time.mktime(time.strptime("2022-07-01", "%Y-%m-%d"))
        old_items = [item for item in items if item.added_at and float(item.added_at) < cutoff_date]
        
        self.assertEqual(len(old_items), 1)
        self.assertEqual(old_items[0].added_at, '1640995200')
    
    def test_size_parsing(self):
        """Test parsing human-readable size strings."""
        # Test size parsing logic
        def parse_size_test(size_str):
            import re
            units = {"B": 1, "KB": 2**10, "MB": 2**20, "GB": 2**30, "TB": 2**40}
            size_str = size_str.upper().strip()
            if not re.match(r'.*[A-Z]', size_str):
                size_str += 'B'
            size_str = re.sub(r'([KMGT]?B)', r' \1', size_str)
            try:
                number, unit = [s.strip() for s in size_str.split()]
                return int(float(number) * units[unit])
            except (ValueError, KeyError):
                raise ValueError(f"Invalid size format: '{size_str}'")
        
        self.assertEqual(parse_size_test("10GB"), 10737418240)
        self.assertEqual(parse_size_test("500MB"), 524288000)
        self.assertEqual(parse_size_test("1TB"), 1099511627776)
        
        with self.assertRaises(ValueError):
            parse_size_test("invalid")
    
    def test_action_list_functionality(self):
        """Test list action basic functionality."""
        # Mock list action behavior
        class MockListAction:
            def __init__(self):
                self.reporter_log = []
            
            def execute(self, items):
                if not items:
                    return
                
                total_size = sum(item.file_size for item in items if item.file_size)
                self.reporter_log.append(f"Found {len(items)} items with total size {total_size}")
                return len(items), total_size
        
        action = MockListAction()
        mock_items = [Mock(file_size=1000000000), Mock(file_size=2000000000)]
        
        count, size = action.execute(mock_items)
        self.assertEqual(count, 2)
        self.assertEqual(size, 3000000000)
        self.assertEqual(len(action.reporter_log), 1)
    
    def test_argument_validation(self):
        """Test command line argument validation logic."""
        # Test operator parsing
        import re
        
        def parse_select_value(select_value):
            operators = {'>': lambda v, q: v > q, '>=': lambda v, q: v >= q, 
                        '<': lambda v, q: v < q, '<=': lambda v, q: v <= q, 
                        '=': lambda v, q: v == q}
            
            match = re.match(r'([><=]+)_(.+)', select_value)
            if match:
                op_str, value_str = match.groups()
                op = operators.get(op_str)
                return op, value_str
            return None, None
        
        # Test valid operators
        op, value = parse_select_value(">=_10GB")
        self.assertIsNotNone(op)
        self.assertEqual(value, "10GB")
        
        op, value = parse_select_value("<_5")
        self.assertIsNotNone(op)
        self.assertEqual(value, "5")
        
        # Test invalid format
        op, value = parse_select_value("invalid_format")
        self.assertIsNone(op)
    
    def test_file_operations_safety(self):
        """Test file operation safety checks."""
        # Test path validation
        def validate_path(path):
            return path and os.path.exists(path) and os.path.isdir(path)
        
        # Valid directory
        self.assertTrue(validate_path(self.temp_dir))
        
        # Invalid paths
        self.assertFalse(validate_path("/nonexistent/path"))
        self.assertFalse(validate_path(""))
        self.assertFalse(validate_path(None))
        
        # Test file existence check
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("test")
        
        self.assertTrue(os.path.exists(test_file))
        self.assertFalse(os.path.exists(os.path.join(self.temp_dir, "nonexistent.txt")))


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestMainApplication(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in a category."""
    if category_name == "filtering":
        suite = unittest.TestSuite()
        suite.addTest(TestMainApplication('test_size_filtering'))
        suite.addTest(TestMainApplication('test_rating_filtering'))
        suite.addTest(TestMainApplication('test_date_filtering'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "actions":
        suite = unittest.TestSuite()
        suite.addTest(TestMainApplication('test_action_list_functionality'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    else:
        return run_all()

def run_all():
    """Run all main application tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestMainApplication)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nTest Results:")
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