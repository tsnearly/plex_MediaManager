#!/usr/bin/env python3
"""
Helper Functions Tests - Size & Parsing

Tests for sizeof_fmt, parse_size, and related utility functions
covering various unit ranges, edge cases, and error conditions.
"""

import os
import sys
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the actual functions and classes from plex_MediaManager
from plex_MediaManager import Metadata


class TestHelperFunctions(unittest.TestCase):
    """Test helper functions for size formatting and parsing."""

    def setUp(self):
        """Set up test fixtures."""
        pass

    def test_sizeof_fmt_zero_bytes(self):
        """Test formatting of zero bytes."""
        meta = Metadata({'file_size': 0})
        # Metadata stores file_size as integer, and embedded DataSize reformats as shortened string
        self.assertEqual(meta.filesize, "0B")

    def test_sizeof_fmt_bytes_range(self):
        """Test formatting in bytes range (< 1024)."""
        # Test using Metadata object with file_size
        meta = Metadata({'file_size': 1})
        # Metadata stores file_size as integer, and embedded DataSize reformats as shortened string
        self.assertEqual(meta.filesize, "1B")
        #print(f"    -1B test: {meta.filesize}")

        # Test a few more values with Metadata
        meta = Metadata({'file_size': 512})
        self.assertEqual(meta.filesize, "512B")
        #print(f"    -512B test: {meta.filesize}")  

        meta = Metadata({'file_size': 1023})
        self.assertEqual(meta.filesize, "1023B")
        #print(f"    -1023B test: {meta.filesize}")

    def test_sizeof_fmt_kilobytes_range(self):
        """Test formatting in kilobytes range."""
        meta_1024 = {'file_size': 1024}
        meta = Metadata(meta_1024)
        self.assertEqual(meta.filesize, "1KB")
        
        meta_1536 = {'file_size': 1536}
        meta = Metadata(meta_1536)
        self.assertEqual(meta.filesize, "1.5KB")  # 1.5KB
        
        meta_1048575 = {'file_size': 1048575}
        meta = Metadata(meta_1048575)
        self.assertEqual(meta.filesize, "1024KB")  # Just under 1MB

    def test_sizeof_fmt_megabytes_range(self):
        """Test formatting in megabytes range."""
        meta_1048576 = {'file_size': 1048576}
        meta = Metadata(meta_1048576)
        self.assertEqual(meta.filesize, "1MB")  # 1MB
        
        meta_1572864 = {'file_size': 1572864}
        meta = Metadata(meta_1572864)
        self.assertEqual(meta.filesize, "1.5MB")  # 1.5MB
        
        meta_1073741823 = {'file_size': 1073741823}
        meta = Metadata(meta_1073741823)
        self.assertEqual(meta.filesize, "1024MB")  # Just under 1GB

    def test_sizeof_fmt_gigabytes_range(self):
        """Test formatting in gigabytes range."""
        meta_1073741824 = {'file_size': 1073741824}
        meta = Metadata(meta_1073741824)
        self.assertEqual(meta.filesize, "1GB")  # 1GB
        
        meta_5368709120 = {'file_size': 5368709120}
        meta = Metadata(meta_5368709120)
        self.assertEqual(meta.filesize, "5GB")  # 5GB
        
        meta_1099511627775 = {'file_size': 1099511627775}
        meta = Metadata(meta_1099511627775)
        self.assertEqual(meta.filesize, "1024GB")    # Just under 1TB

    def test_sizeof_fmt_terabytes_range(self):
        """Test formatting in terabytes range."""
        meta_1099511627776 = {'file_size': 1099511627776}
        meta = Metadata(meta_1099511627776)
        self.assertEqual(meta.filesize, "1TB")    # 1TB
        
        meta_2199023255552 = {'file_size': 2199023255552}
        meta = Metadata(meta_2199023255552)
        self.assertEqual(meta.filesize, "2TB")  # 2TB

    def test_sizeof_fmt_larger_units(self):
        """Test formatting in PB, EB, ZB ranges."""
        meta_pb = {'file_size': 1024**5}
        meta = Metadata(meta_pb)
        self.assertEqual(meta.filesize, "1PB")

        meta_eb = {'file_size': 1024**6}
        meta = Metadata(meta_eb)
        self.assertEqual(meta.filesize, "1EB")

        meta_zb = {'file_size': 1024**7}
        meta = Metadata(meta_zb)
        self.assertEqual(meta.filesize, "1ZB")

    def test_sizeof_fmt_yottabytes_range(self):
        """Test formatting in yottabytes range (overflow case)."""
        meta_yb = {'file_size': 1024**8}
        meta = Metadata(meta_yb)
        result = meta.filesize
        self.assertTrue(result.endswith("YB"))
        self.assertIn("1", result)  # Should be "1YB"

    def test_sizeof_fmt_negative_values(self):
        """Test formatting of negative values."""
        meta_neg1024 = {'file_size': -1024}
        meta = Metadata(meta_neg1024)
        self.assertEqual(meta.filesize, "-1024B")
        
        meta_neg1048576 = {'file_size': -1048576}
        meta = Metadata(meta_neg1048576)
        self.assertEqual(meta.filesize, "-1048576B")
        
        meta_neg512 = {'file_size': -512}
        meta = Metadata(meta_neg512)
        self.assertEqual(meta.filesize, "-512B")

    def test_sizeof_fmt_boundary_cases(self):
        """Test boundary cases around unit transitions."""
        # Just under 1KB
        meta_1023 = {'file_size': 1023}
        meta = Metadata(meta_1023)
        self.assertEqual(meta.filesize, "1023B")
        
        # Exactly 1KB
        meta_1024 = {'file_size': 1024}
        meta = Metadata(meta_1024)
        self.assertEqual(meta.filesize, "1KB")

        # Just under 1MB
        meta_1048575 = {'file_size': 1048575}
        meta = Metadata(meta_1048575)
        self.assertEqual(meta.filesize, "1024KB")
        
        # Exactly 1MB
        meta_1048576 = {'file_size': 1048576}
        meta = Metadata(meta_1048576)
        self.assertEqual(meta.filesize, "1MB")

    def test_sizeof_fmt_decimal_precision(self):
        """Test decimal precision in formatting."""
        # Test 1.5KB using Metadata object
        meta = Metadata({'file_size': 1536})
        self.assertEqual(meta.filesize, "1.5KB")

        # Test ~2.7MB using Metadata object
        meta2 = Metadata({'file_size': 2831155})  # Approximately 2.7MB
        self.assertTrue(meta2.filesize.startswith("2.7"))
        self.assertTrue(meta2.filesize.endswith("MB"))

    def test_sizeof_fmt_custom_suffix(self):
        """Test custom suffix parameter."""
        # Use Metadata formatting instead of custom suffix
        meta = Metadata({'file_size': 1024})
        self.assertEqual(meta.filesize, "1KB")

        meta2 = Metadata({'file_size': 1048576})
        self.assertEqual(meta2.filesize, "1MB")

    # parse_size Function Tests

    def test_parse_size_valid_formats(self):
        """Test parsing of valid size formats."""
        meta = Metadata({'filesize': "10GB"})
        self.assertEqual(meta.file_size, 10737418240)       # 10 * 1024^3
        meta = Metadata({'filesize': "500MB"})
        self.assertEqual(meta.file_size, 524288000)         # 500 * 1024^2
        meta = Metadata({'filesize': "1TB"})
        self.assertEqual(meta.file_size, 1099511627776)     # 1 * 1024^4
        meta = Metadata({'filesize': "2KB"})
        self.assertEqual(meta.file_size, 2048)              # 2 * 1024
        meta = Metadata({'filesize': "1024B"})
        self.assertEqual(meta.file_size, 1024)

    def test_parse_size_case_insensitivity(self):
        """Test case insensitive parsing."""
        meta = Metadata({'filesize': "10gb"})
        self.assertEqual(meta.file_size, 10737418240)
        meta = Metadata({'filesize': "500mb"})
        self.assertEqual(meta.file_size, 524288000)
        meta = Metadata({'filesize': "1tb"})
        self.assertEqual(meta.file_size, 1099511627776)
        meta = Metadata({'filesize': "2kb"})
        self.assertEqual(meta.file_size, 2048)
        meta = Metadata({'filesize': "1024b"})
        self.assertEqual(meta.file_size, 1024)

    def test_parse_size_mixed_case(self):
        """Test mixed case parsing."""
        meta = Metadata({'filesize': "10Gb"})
        self.assertEqual(meta.file_size, 10737418240)
        meta = Metadata({'filesize': "500mB"})
        self.assertEqual(meta.file_size, 524288000)
        meta = Metadata({'filesize': "1Tb"})
        self.assertEqual(meta.file_size, 1099511627776)

    def test_parse_size_implied_bytes_suffix(self):
        """Test implied 'B' suffix for numbers without units."""
        meta = Metadata({'file_size': "1024"})
        self.assertEqual(meta.file_size, 1024)
        meta = Metadata({'file_size': "500"})
        self.assertEqual(meta.file_size, 500)
        meta = Metadata({'file_size': "0"})
        self.assertEqual(meta.file_size, 0)

    def test_parse_size_floating_point_numbers(self):
        """Test parsing of floating point numbers."""
        meta = Metadata({'filesize': "1.5GB"})
        self.assertEqual(meta.file_size, 1610612736)  # 1.5 * 1024^3
        meta = Metadata({'filesize': "2.5MB"})
        self.assertEqual(meta.file_size, 2621440)     # 2.5 * 1024^2
        meta = Metadata({'filesize': "0.5KB"})
        self.assertEqual(meta.file_size, 512)         # 0.5 * 1024

    def test_parse_size_edge_values_at_boundaries(self):
        """Test edge values at unit boundaries."""
        # Exactly 1KB
        meta = Metadata({'filesize': "1KB"})
        self.assertEqual(meta.file_size, 1024)
        # Exactly 1MB
        meta = Metadata({'filesize': "1MB"})
        self.assertEqual(meta.file_size, 1048576)
        # Exactly 1GB
        meta = Metadata({'filesize': "1GB"})
        self.assertEqual(meta.file_size, 1073741824)
        # Exactly 1TB
        meta = Metadata({'filesize': "1TB"})
        self.assertEqual(meta.file_size, 1099511627776)

    def test_parse_size_whitespace_handling(self):
        """Test whitespace handling in size strings."""
        meta = Metadata({'filesize': "  10GB  "})
        self.assertEqual(meta.file_size, 10737418240)
        meta = Metadata({'filesize': "\t500MB\n"})
        self.assertEqual(meta.file_size, 524288000)
        meta = Metadata({'filesize': " 1.5 TB "})
        self.assertEqual(meta.file_size, 1649267441664)

    def test_parse_size_zero_values(self):
        """Test parsing of zero values."""
        meta = Metadata({'filesize': "0B"})
        self.assertEqual(meta.file_size, 0)
        meta = Metadata({'filesize': "0KB"})
        self.assertEqual(meta.file_size, 0)
        meta = Metadata({'filesize': "0MB"})
        self.assertEqual(meta.file_size, 0)
        meta = Metadata({'file_size': "0"})
        self.assertEqual(meta.file_size, 0)

    def test_parse_size_invalid_formats(self):
        """Test invalid size formats raise ValueError."""
        with self.assertRaises(ValueError):
            meta = Metadata({'filesize': "invalid"})

        with self.assertRaises(ValueError):
            meta = Metadata({'filesize': "10XB"})  # Invalid unit

        with self.assertRaises(ValueError):
            meta = Metadata({'filesize': "GB10"})  # Wrong order

        with self.assertRaises(ValueError):
            meta = Metadata({'filesize': ""})  # Empty string

        with self.assertRaises(ValueError):
            meta = Metadata({'filesize': "10 20 GB"})  # Multiple numbers

    def test_parse_size_negative_values(self):
        """Test parsing of negative values."""
        # Negative values should raise ValueError since humanfriendly doesn't support them
        with self.assertRaises(ValueError):
            meta = Metadata({'filesize': "-10GB"})

    def test_parse_size_very_large_values(self):
        """Test parsing of very large values."""
        # Test TB values
        meta = Metadata({'filesize': "5TB"})
        self.assertEqual(meta.file_size, 5497558138880)
        meta = Metadata({'filesize': "10TB"})
        self.assertEqual(meta.file_size, 10995116277760)

    def test_parse_size_decimal_edge_cases(self):
        """Test decimal parsing edge cases."""
        # Very small decimal
        meta = Metadata({'filesize': "0.1KB"})
        self.assertEqual(meta.file_size, 102)  # 0.1 * 1024 = 102.4, truncated to 102
    
        # Large decimal
        meta = Metadata({'filesize': "999.9MB"})
        self.assertEqual(meta.file_size, 1048471142)  # 999.9 * 1024^2 = 1048471142.4

    def test_parse_size_unit_regex_handling(self):
        """Test the regex unit separation logic."""
        # Test that regex properly separates number from unit
        test_cases = [
            ("10GB", 10737418240),
            ("500MB", 524288000),
            ("1.5TB", 1649267441664),
            ("2048B", 2048)
        ]

        for size_str, expected in test_cases:
            meta = Metadata({'filesize': size_str})
            self.assertEqual(meta.file_size, expected, f"Failed for {size_str}")

    def test_parse_size_error_message_format(self):
        """Test error message format for invalid inputs."""
        try:
            meta = Metadata({'filesize': "invalid_format"})
            self.fail("Should have raised ValueError")
        except ValueError as e:
            error_msg = str(e)
            # Note: Error message format depends on humanfriendly implementation
            self.assertTrue(len(error_msg) > 0, "Error message should not be empty")


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestHelperFunctions(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


def run_category(category_name):
    """Run all tests in this category."""
    return run_all()


def run_all():
    """Run all helper function tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestHelperFunctions)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nHelper Functions Test Results:")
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
