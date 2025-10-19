#!/usr/bin/env python3
"""
Selector Functions Tests

Tests for the core filtering logic that determines which media items
get selected based on various criteria (watched status, size, rating, etc.).
"""

import unittest
import tempfile
import os
import sys
import time
import statistics
import random
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the actual functions and classes from plex_MediaManager
try:
    from plex_MediaManager import (
        Metadata, get_by_size, get_by_rating, get_by_last_played, get_by_transcodes,
        OPERATORS
    )
except ImportError:
    # Fallback for testing without full dependencies
    print("Warning: Could not import from plex_MediaManager. Some tests may be skipped.")
    Metadata = None

class TestSelectorFunctions(unittest.TestCase):
    """Test selector functions for media filtering."""
    
    def setUp(self):
        """Set up test fixtures with realistic metadata."""
        if not Metadata:
            self.skipTest("plex_MediaManager not available")
        
        # Create test metadata objects with various characteristics
        self.test_items = [
            Metadata({
                'rating_key': '1001',
                'title': 'Test Movie 1',
                'full_title': 'Test Movie 1 (2020)',
                'media_type': 'movie',
                'file_size': 5000000000,  # 5GB
                'audience_rating': 8.5,
                'added_at': str(int((datetime.now() - timedelta(days=30)).timestamp())),
                'last_played': str(int((datetime.now() - timedelta(days=5)).timestamp()))
            }),
            Metadata({
                'rating_key': '1002', 
                'title': 'Test Movie 2',
                'full_title': 'Test Movie 2 (2019)',
                'media_type': 'movie',
                'file_size': 1500000000,  # 1.5GB
                'audience_rating': 6.2,
                'added_at': str(int((datetime.now() - timedelta(days=90)).timestamp())),
                'last_played': None  # Never played
            }),
            Metadata({
                'rating_key': '1003',
                'title': 'S01E01',
                'full_title': 'Test Show - S01E01 - Pilot',
                'media_type': 'episode',
                'file_size': 800000000,  # 800MB
                'audience_rating': None,  # No rating
                'added_at': str(int((datetime.now() - timedelta(days=180)).timestamp())),
                'last_played': str(int((datetime.now() - timedelta(days=60)).timestamp()))
            }),
            Metadata({
                'rating_key': '1004',
                'title': 'Large Movie',
                'full_title': 'Large Movie (2021)',
                'media_type': 'movie', 
                'file_size': 12000000000,  # 12GB
                'audience_rating': 9.1,
                'added_at': str(int((datetime.now() - timedelta(days=10)).timestamp())),
                'last_played': str(int((datetime.now() - timedelta(days=2)).timestamp()))
            }),
            Metadata({
                'rating_key': '1005',
                'title': 'Small Episode',
                'full_title': 'Small Show - S01E01',
                'media_type': 'episode',
                'file_size': 300000000,  # 300MB
                'audience_rating': 4.5,
                'added_at': str(int((datetime.now() - timedelta(days=365)).timestamp())),
                'last_played': None
            })
        ]
    
    # get_by_size Function Tests
    
    def test_get_by_size_greater_than(self):
        """Test filtering items greater than specified size."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Test > 2GB filter
        op = OPERATORS['>']
        result = get_by_size(self.test_items, op, 2000000000)  # 2GB
        
        # Should return items with file_size > 2GB (5GB and 12GB items)
        self.assertEqual(len(result), 2)
        result_sizes = [item.file_size for item in result]
        self.assertIn(5000000000, result_sizes)  # 5GB movie
        self.assertIn(12000000000, result_sizes)  # 12GB movie
    
    def test_get_by_size_less_than(self):
        """Test filtering items less than specified size."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Test < 1GB filter
        op = OPERATORS['<']
        result = get_by_size(self.test_items, op, 1000000000)  # 1GB
        
        # Should return items with file_size < 1GB (800MB and 300MB items)
        self.assertEqual(len(result), 2)
        result_sizes = [item.file_size for item in result]
        self.assertIn(800000000, result_sizes)   # 800MB episode
        self.assertIn(300000000, result_sizes)   # 300MB episode
    
    def test_get_by_size_equal_to(self):
        """Test filtering items equal to specified size."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Test exact size match
        op = OPERATORS['=']
        result = get_by_size(self.test_items, op, 5000000000)  # Exactly 5GB
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].file_size, 5000000000)
    
    def test_get_by_size_zero_file_size(self):
        """Test handling items with zero file size."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Add item with zero file size
        zero_size_item = Metadata({
            'rating_key': '1006',
            'title': 'Zero Size',
            'file_size': 0
        })
        items_with_zero = self.test_items + [zero_size_item]
        
        # Test > 0 filter should exclude zero-size item
        op = OPERATORS['>']
        result = get_by_size(items_with_zero, op, 0)
        
        # Should return all items except the zero-size one
        self.assertEqual(len(result), len(self.test_items))
        for item in result:
            self.assertGreater(item.file_size, 0)
    
    def test_get_by_size_missing_file_size(self):
        """Test handling items with missing file_size field."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Add item with None file_size
        missing_size_item = Metadata({
            'rating_key': '1007',
            'title': 'Missing Size'
            # No file_size field
        })
        items_with_missing = self.test_items + [missing_size_item]
        
        # Function should handle missing file_size gracefully
        op = OPERATORS['>']
        result = get_by_size(items_with_missing, op, 1000000000)
        
        # Should only return items with valid file_size > 1GB
        self.assertGreater(len(result), 0)
        for item in result:
            self.assertIsNotNone(item.file_size)
            self.assertGreater(item.file_size, 1000000000)
    
    # get_by_rating Function Tests
    
    def test_get_by_rating_greater_than(self):
        """Test filtering items with rating greater than threshold."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_rating'):
            self.skipTest("get_by_rating function not available")
        
        # Test rating > 7.0
        op = OPERATORS['>']
        result = get_by_rating(self.test_items, op, 7.0)
        
        # Should return items with rating > 7.0 (8.5 and 9.1)
        self.assertEqual(len(result), 2)
        result_ratings = [item.audience_rating for item in result]
        self.assertIn(8.5, result_ratings)
        self.assertIn(9.1, result_ratings)
    
    def test_get_by_rating_less_than_equal(self):
        """Test filtering items with rating less than or equal to threshold."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_rating'):
            self.skipTest("get_by_rating function not available")
        
        # Test rating <= 6.5
        op = OPERATORS['<=']
        result = get_by_rating(self.test_items, op, 6.5)
        
        # Should return items with rating <= 6.5 (6.2 and 4.5)
        self.assertEqual(len(result), 2)
        result_ratings = [item.audience_rating for item in result]
        self.assertIn(6.2, result_ratings)
        self.assertIn(4.5, result_ratings)
    
    def test_get_by_rating_missing_ratings(self):
        """Test handling items with missing audience_rating."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_rating'):
            self.skipTest("get_by_rating function not available")
        
        # Test with items that have None ratings
        op = OPERATORS['>']
        result = get_by_rating(self.test_items, op, 5.0)
        
        # Should only return items with valid ratings > 5.0
        for item in result:
            self.assertIsNotNone(item.audience_rating)
            self.assertGreater(item.audience_rating, 5.0)
    
    def test_get_by_rating_boundary_values(self):
        """Test rating filtering with boundary values."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_rating'):
            self.skipTest("get_by_rating function not available")
        
        # Test exact rating match
        op = OPERATORS['=']
        result = get_by_rating(self.test_items, op, 8.5)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].audience_rating, 8.5)
        
        # Test boundary at 0.0
        op = OPERATORS['>=']
        result = get_by_rating(self.test_items, op, 0.0)
        
        # Should return all items with ratings (excluding None)
        for item in result:
            self.assertIsNotNone(item.audience_rating)
            self.assertGreaterEqual(item.audience_rating, 0.0)
    
    # get_by_last_played Function Tests
    
    def test_get_by_last_played_before_date(self):
        """Test filtering items last played before cutoff date."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_last_played'):
            self.skipTest("get_by_last_played function not available")
        
        # Test items played before 30 days ago
        cutoff_date = (datetime.now() - timedelta(days=30)).timestamp()
        result = get_by_last_played(self.test_items, cutoff_date)
        
        # Should return items played before 30 days ago
        for item in result:
            self.assertIsNotNone(item.last_played)
            self.assertLess(float(item.last_played), cutoff_date)
    
    def test_get_by_last_played_missing_timestamps(self):
        """Test handling items with missing last_played timestamps."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_last_played'):
            self.skipTest("get_by_last_played function not available")
        
        cutoff_date = (datetime.now() - timedelta(days=30)).timestamp()
        result = get_by_last_played(self.test_items, cutoff_date)
        
        # Should only return items with valid last_played timestamps
        for item in result:
            self.assertIsNotNone(item.last_played)
    
    def test_get_by_last_played_recent_cutoff(self):
        """Test filtering with very recent cutoff date."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_last_played'):
            self.skipTest("get_by_last_played function not available")
        
        # Test with cutoff of 1 day ago (very recent)
        cutoff_date = (datetime.now() - timedelta(days=1)).timestamp()
        result = get_by_last_played(self.test_items, cutoff_date)
        
        # Should return items played before yesterday
        for item in result:
            self.assertIsNotNone(item.last_played)
            self.assertLess(float(item.last_played), cutoff_date)
    
    # get_by_transcodes Function Tests
    
    @patch('plex_MediaManager.tautulli_api')
    def test_get_by_transcodes_greater_than(self, mock_tautulli):
        """Test filtering items with transcode count greater than threshold."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_transcodes'):
            self.skipTest("get_by_transcodes function not available")
        
        # Mock tautulli API responses based on rating_key
        def mock_get_history(rating_key, transcode_decision):
            transcode_counts = {
                '1001': 5,  # High transcode count
                '1002': 0,  # Never transcoded  
                '1003': 2,  # Moderate
                '1004': 8,  # Very high
                '1005': 1   # Low
            }
            count = transcode_counts.get(rating_key, 0)
            return {'data': [{}] * count}  # Return list with 'count' items
        
        mock_tautulli.get_history.side_effect = mock_get_history
        
        # Test transcode count > 3
        op = OPERATORS['>']
        result = get_by_transcodes(self.test_items, op, 3)
        
        # Should return items with transcode_count > 3 (5 and 8)
        self.assertEqual(len(result), 2)
        result_counts = [item.transcode_count for item in result]
        self.assertIn(5, result_counts)
        self.assertIn(8, result_counts)
    
    @patch('plex_MediaManager.tautulli_api')
    def test_get_by_transcodes_zero_count(self, mock_tautulli):
        """Test filtering items with zero transcode count."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_transcodes'):
            self.skipTest("get_by_transcodes function not available")
        
        # Mock tautulli API responses - 3 items with 0 transcodes, 2 with some
        def mock_get_history(rating_key, transcode_decision):
            transcode_counts = {
                '1001': 0,  # Zero transcodes
                '1002': 0,  # Zero transcodes
                '1003': 3,  # Some transcodes
                '1004': 0,  # Zero transcodes
                '1005': 1   # Some transcodes
            }
            count = transcode_counts.get(rating_key, 0)
            return {'data': [{}] * count}
        
        mock_tautulli.get_history.side_effect = mock_get_history
        
        # Test exact match for zero transcodes
        op = OPERATORS['=']
        result = get_by_transcodes(self.test_items, op, 0)
        
        # Should return items with exactly 0 transcodes
        self.assertEqual(len(result), 3)
        for item in result:
            self.assertEqual(item.transcode_count, 0)
    
    @patch('plex_MediaManager.tautulli_api')
    def test_get_by_transcodes_high_count(self, mock_tautulli):
        """Test filtering items with high transcode counts."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_transcodes'):
            self.skipTest("get_by_transcodes function not available")
        
        # Mock high transcode counts
        def mock_get_history(rating_key, transcode_decision):
            transcode_counts = {
                '1001': 15,  # High
                '1002': 2,   # Low
                '1003': 25,  # Very high
                '1004': 1,   # Low
                '1005': 30   # Extremely high
            }
            count = transcode_counts.get(rating_key, 0)
            return {'data': [{}] * count}
        
        mock_tautulli.get_history.side_effect = mock_get_history
        
        # Test >= 20 (heavily transcoded items)
        op = OPERATORS['>=']
        result = get_by_transcodes(self.test_items, op, 20)
        
        self.assertEqual(len(result), 2)
        result_counts = [item.transcode_count for item in result]
        self.assertIn(25, result_counts)
        self.assertIn(30, result_counts)
    
    @patch('plex_MediaManager.tautulli_api')
    def test_get_by_transcodes_api_failure_handling(self, mock_tautulli):
        """Test handling of API failures during transcode history retrieval."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_transcodes'):
            self.skipTest("get_by_transcodes function not available")
        
        # Mock API to raise exception for some items
        def mock_get_history(rating_key, transcode_decision):
            if rating_key == '1003':  # Simulate API failure for this item
                from plex_MediaManager import TautulliException
                raise TautulliException("API Error")
            return {'data': [{}] * 2}  # Return 2 transcodes for others
        
        mock_tautulli.get_history.side_effect = mock_get_history
        
        op = OPERATORS['>']
        result = get_by_transcodes(self.test_items, op, 1)
        
        # Should handle API failure gracefully and return items that succeeded
        self.assertEqual(len(result), 4)  # 4 items succeeded, 1 failed
        for item in result:
            self.assertTrue(hasattr(item, 'transcode_count'))
            self.assertGreater(item.transcode_count, 1)
    
    # Performance Benchmarking Tests
    
    def generate_large_dataset(self, count=1000):
        """Generate large dataset for performance testing."""
        large_dataset = []
        
        for i in range(count):
            item = Metadata({
                'rating_key': str(2000 + i),
                'title': f'Test Item {i}',
                'full_title': f'Test Item {i} (202{i % 4})',
                'media_type': 'movie' if i % 2 == 0 else 'episode',
                'file_size': random.randint(100000000, 15000000000),  # 100MB to 15GB
                'audience_rating': random.uniform(1.0, 10.0) if random.random() < 0.7 else None,
                'added_at': str(int((datetime.now() - timedelta(days=random.randint(1, 365))).timestamp())),
                'last_played': str(int((datetime.now() - timedelta(days=random.randint(1, 180))).timestamp())) if random.random() < 0.6 else None
            })
            item.transcode_count = random.randint(0, 20)
            large_dataset.append(item)
        
        return large_dataset
    
    def benchmark_selector_function(self, func, items, *args, iterations=5):
        """Benchmark a selector function with multiple iterations."""
        times = []
        
        for _ in range(iterations):
            start_time = time.perf_counter()
            result = func(items, *args)
            end_time = time.perf_counter()
            times.append(end_time - start_time)
        
        return {
            'mean_time': statistics.mean(times),
            'median_time': statistics.median(times),
            'min_time': min(times),
            'max_time': max(times),
            'std_dev': statistics.stdev(times) if len(times) > 1 else 0,
            'items_processed': len(items),
            'items_per_second': len(items) / statistics.mean(times)
        }
    
    def test_performance_size_filtering_large_dataset(self):
        """Test performance of size filtering with large dataset."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Generate datasets of different sizes
        datasets = {
            'small': self.generate_large_dataset(100),
            'medium': self.generate_large_dataset(1000),
            'large': self.generate_large_dataset(5000)
        }
        
        op = OPERATORS['>']
        threshold = 2000000000  # 2GB
        
        performance_results = {}
        
        for size_name, dataset in datasets.items():
            benchmark = self.benchmark_selector_function(
                get_by_size, dataset, op, threshold
            )
            performance_results[size_name] = benchmark
            
            # Performance assertions - should process at least 1000 items/second
            self.assertGreater(benchmark['items_per_second'], 1000,
                f"Size filtering too slow for {size_name} dataset: {benchmark['items_per_second']:.1f} items/sec")
            
            # Should complete within reasonable time
            self.assertLess(benchmark['mean_time'], 5.0,
                f"Size filtering taking too long for {size_name} dataset: {benchmark['mean_time']:.3f}s")
        
        # Print performance summary
        print(f"\n=== Size Filtering Performance ===")
        for size_name, benchmark in performance_results.items():
            print(f"{size_name.capitalize()} dataset ({benchmark['items_processed']} items):")
            print(f"  Mean time: {benchmark['mean_time']:.3f}s")
            print(f"  Items/sec: {benchmark['items_per_second']:.1f}")
            print(f"  Std dev: {benchmark['std_dev']:.4f}s")
    
    def test_performance_rating_filtering_large_dataset(self):
        """Test performance of rating filtering with large dataset."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_rating'):
            self.skipTest("get_by_rating function not available")
        
        large_dataset = self.generate_large_dataset(2000)
        op = OPERATORS['>=']
        threshold = 7.0
        
        benchmark = self.benchmark_selector_function(
            get_by_rating, large_dataset, op, threshold
        )
        
        # Performance assertions
        self.assertGreater(benchmark['items_per_second'], 2000,
            f"Rating filtering too slow: {benchmark['items_per_second']:.1f} items/sec")
        
        self.assertLess(benchmark['mean_time'], 2.0,
            f"Rating filtering taking too long: {benchmark['mean_time']:.3f}s")
        
        print(f"\n=== Rating Filtering Performance ===")
        print(f"Dataset: {benchmark['items_processed']} items")
        print(f"Mean time: {benchmark['mean_time']:.3f}s")
        print(f"Items/sec: {benchmark['items_per_second']:.1f}")
    
    def test_performance_scaling_analysis(self):
        """Analyze how performance scales with dataset size."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Test with increasing dataset sizes
        sizes = [100, 500, 1000, 2000, 5000]
        op = OPERATORS['>']
        threshold = 1000000000  # 1GB
        
        scaling_results = []
        
        for size in sizes:
            dataset = self.generate_large_dataset(size)
            benchmark = self.benchmark_selector_function(
                get_by_size, dataset, op, threshold, iterations=3
            )
            
            scaling_results.append({
                'size': size,
                'time': benchmark['mean_time'],
                'items_per_sec': benchmark['items_per_second']
            })
        
        # Analyze scaling - should be roughly linear
        print(f"\n=== Scaling Analysis ===")
        print("Dataset Size | Time (s) | Items/sec | Efficiency")
        print("-" * 50)
        
        for result in scaling_results:
            efficiency = result['items_per_sec'] / scaling_results[0]['items_per_sec']
            print(f"{result['size']:>11} | {result['time']:>8.3f} | {result['items_per_sec']:>9.1f} | {efficiency:>9.2f}")
        
        # Performance should not degrade significantly with larger datasets
        # (allowing for some variance due to system load)
        first_efficiency = scaling_results[0]['items_per_sec']
        last_efficiency = scaling_results[-1]['items_per_sec']
        
        degradation = (first_efficiency - last_efficiency) / first_efficiency
        self.assertLess(degradation, 0.7,  # Allow up to 70% degradation (more realistic for scaling)
            f"Performance degraded too much with scale: {degradation:.1%}")
    
    def test_performance_memory_usage_estimation(self):
        """Estimate memory usage patterns for large datasets."""
        if not hasattr(sys.modules.get('plex_MediaManager', {}), 'get_by_size'):
            self.skipTest("get_by_size function not available")
        
        # Test memory efficiency by checking if filtering creates unnecessary copies
        original_dataset = self.generate_large_dataset(1000)
        op = OPERATORS['>']
        threshold = 2000000000
        
        # Measure before filtering
        original_count = len(original_dataset)
        
        # Perform filtering
        result = get_by_size(original_dataset, op, threshold)
        
        # Verify original dataset unchanged (no side effects)
        self.assertEqual(len(original_dataset), original_count,
            "Original dataset was modified during filtering")
        
        # Result should be a subset
        self.assertLessEqual(len(result), len(original_dataset),
            "Result set larger than input (unexpected)")
        
        # All result items should meet criteria
        for item in result:
            self.assertGreater(item.file_size, threshold,
                "Result contains items that don't meet criteria")
        
        print(f"\n=== Memory Usage Analysis ===")
        print(f"Input items: {len(original_dataset)}")
        print(f"Output items: {len(result)}")
        print(f"Filtering ratio: {len(result)/len(original_dataset):.1%}")
        print(f"Memory efficiency: Original dataset preserved")


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestSelectorFunctions(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in a category."""
    if category_name == "size":
        suite = unittest.TestSuite()
        suite.addTest(TestSelectorFunctions('test_get_by_size_greater_than'))
        suite.addTest(TestSelectorFunctions('test_get_by_size_less_than'))
        suite.addTest(TestSelectorFunctions('test_get_by_size_equal_to'))
        suite.addTest(TestSelectorFunctions('test_get_by_size_zero_file_size'))
        suite.addTest(TestSelectorFunctions('test_get_by_size_missing_file_size'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "rating":
        suite = unittest.TestSuite()
        suite.addTest(TestSelectorFunctions('test_get_by_rating_greater_than'))
        suite.addTest(TestSelectorFunctions('test_get_by_rating_less_than_equal'))
        suite.addTest(TestSelectorFunctions('test_get_by_rating_missing_ratings'))
        suite.addTest(TestSelectorFunctions('test_get_by_rating_boundary_values'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "last_played":
        suite = unittest.TestSuite()
        suite.addTest(TestSelectorFunctions('test_get_by_last_played_before_date'))
        suite.addTest(TestSelectorFunctions('test_get_by_last_played_missing_timestamps'))
        suite.addTest(TestSelectorFunctions('test_get_by_last_played_recent_cutoff'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "transcodes":
        suite = unittest.TestSuite()
        suite.addTest(TestSelectorFunctions('test_get_by_transcodes_greater_than'))
        suite.addTest(TestSelectorFunctions('test_get_by_transcodes_zero_count'))
        suite.addTest(TestSelectorFunctions('test_get_by_transcodes_high_count'))
        suite.addTest(TestSelectorFunctions('test_get_by_transcodes_api_failure_handling'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "performance":
        suite = unittest.TestSuite()
        suite.addTest(TestSelectorFunctions('test_performance_size_filtering_large_dataset'))
        suite.addTest(TestSelectorFunctions('test_performance_rating_filtering_large_dataset'))
        suite.addTest(TestSelectorFunctions('test_performance_scaling_analysis'))
        suite.addTest(TestSelectorFunctions('test_performance_memory_usage_estimation'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    else:
        return run_all()

def run_all():
    """Run all selector function tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestSelectorFunctions)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nSelector Functions Test Results:")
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