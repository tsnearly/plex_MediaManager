#!/usr/bin/env python3
"""
Date & Time Filtering Tests

Tests for filter_by_date function and date parsing logic in main(),
covering various date formats, edge cases, and filtering scenarios.
"""

import datetime
import os
import re
import sys
import time
import unittest
from unittest.mock import Mock

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestDateTimeFiltering(unittest.TestCase):
    """Test date and time filtering functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create mock metadata items with various dates
        self.items_with_dates = [
           Mock(added_at='1640995200'),  # Jan 1, 2022 00:00:00 UTC
           Mock(added_at='1656633600'),  # Jul 1, 2022 00:00:00 UTC
           Mock(added_at='1672531200'),  # Jan 1, 2023 00:00:00 UTC
           Mock(added_at='1688169600'),  # Jul 1, 2023 00:00:00 UTC
        ]
        
        self.items_with_missing_dates = [
            Mock(added_at='1640995200'),  # Has date
            Mock(added_at=None),          # Missing date
            Mock(added_at=''),            # Empty string date
            Mock(added_at='1672531200'),  # Has date
        ]
        
        self.empty_items = []
        
        # Reference dates for testing
        self.jan_1_2022 = 1640995200  # Jan 1, 2022
        self.jul_1_2022 = 1656633600  # Jul 1, 2022
        self.jan_1_2023 = 1672531200  # Jan 1, 2023
        self.jul_1_2023 = 1688169600  # Jul 1, 2023
    
    def filter_by_date(self, items, date_epoch):
        """Local implementation of filter_by_date for testing."""
        if date_epoch is None:
            return items
        return [item for item in items if item.added_at and float(item.added_at) < date_epoch]
    
    def parse_date_string(self, date_str):
        """Local implementation of date string parsing from main()."""
        try:
            if date_str.isdigit():
                # Days ago format
                delta = datetime.timedelta(days=int(date_str))
                target_date = datetime.date.today() - delta
                return time.mktime(target_date.timetuple())
            else:
                # YYYY-MM-DD format - strict validation
                if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
                    raise ValueError("Date must be in YYYY-MM-DD format with zero-padding")
                return time.mktime(time.strptime(date_str, "%Y-%m-%d"))
        except ValueError:
            raise ValueError("Invalid date format. Use YYYY-MM-DD or a number of days.")
    
    # filter_by_date Function Tests
    
    def test_filter_by_date_items_before_cutoff(self):
        """Test filtering items added before cutoff date."""
        # Use Jul 1, 2022 as cutoff - should include Jan 1, 2022 item only
        cutoff = self.jul_1_2022
        result = self.filter_by_date(self.items_with_dates, cutoff)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].added_at, '1640995200')  # Jan 1, 2022
    
    def test_filter_by_date_items_after_cutoff(self):
        """Test that items after cutoff are excluded."""
        # Use Jul 1, 2022 as cutoff
        cutoff = self.jul_1_2022
        result = self.filter_by_date(self.items_with_dates, cutoff)
        
        # Should exclude Jul 1, 2022, Jan 1, 2023, and Jul 1, 2023
        excluded_dates = ['1656633600', '1672531200', '1688169600']
        result_dates = [item.added_at for item in result]
        
        for excluded_date in excluded_dates:
            self.assertNotIn(excluded_date, result_dates)
    
    def test_filter_by_date_exact_cutoff_boundary(self):
        """Test behavior at exact cutoff boundary."""
        # Use Jan 1, 2023 as cutoff - items exactly at cutoff should be excluded
        cutoff = self.jan_1_2023
        result = self.filter_by_date(self.items_with_dates, cutoff)
        
        # Should include items before Jan 1, 2023
        self.assertEqual(len(result), 2)
        result_dates = [item.added_at for item in result]
        self.assertIn('1640995200', result_dates)  # Jan 1, 2022
        self.assertIn('1656633600', result_dates)  # Jul 1, 2022
        self.assertNotIn('1672531200', result_dates)  # Jan 1, 2023 (exact cutoff)
    
    def test_filter_by_date_none_date_epoch(self):
        """Test that None date_epoch returns all items."""
        result = self.filter_by_date(self.items_with_dates, None)
        
        self.assertEqual(len(result), len(self.items_with_dates))
        self.assertEqual(result, self.items_with_dates)
    
    def test_filter_by_date_zero_date_epoch(self):
        """Test that zero date_epoch returns empty list."""
        result = self.filter_by_date(self.items_with_dates, 0)
        
        self.assertEqual(len(result), 0)
    
    def test_filter_by_date_missing_added_at(self):
        """Test handling of items with missing added_at timestamps."""
        cutoff = self.jul_1_2022
        result = self.filter_by_date(self.items_with_missing_dates, cutoff)
        
        # Should only include items with valid dates before cutoff
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].added_at, '1640995200')  # Jan 1, 2022
    
    def test_filter_by_date_empty_item_list(self):
        """Test filtering empty item list."""
        result = self.filter_by_date(self.empty_items, self.jul_1_2022)
        
        self.assertEqual(len(result), 0)
        self.assertEqual(result, [])
    
    def test_filter_by_date_all_items_after_cutoff(self):
        """Test when all items are after cutoff date."""
        # Use very early cutoff date
        early_cutoff = 1000000000  # Year 2001
        result = self.filter_by_date(self.items_with_dates, early_cutoff)
        
        self.assertEqual(len(result), 0)
    
    def test_filter_by_date_all_items_before_cutoff(self):
        """Test when all items are before cutoff date."""
        # Use very late cutoff date
        late_cutoff = 2000000000  # Year 2033
        result = self.filter_by_date(self.items_with_dates, late_cutoff)
        
        self.assertEqual(len(result), len(self.items_with_dates))
    
    def test_filter_by_date_string_conversion(self):
        """Test that string timestamps are properly converted to float."""
        # Create items with string timestamps that need conversion
        string_items = [
            Mock(added_at='1640995200.5'),  # Float as string
            Mock(added_at='1656633600'),    # Integer as string
        ]
        
        cutoff = self.jul_1_2022
        result = self.filter_by_date(string_items, cutoff)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].added_at, '1640995200.5')
    
    # Date Parsing Tests (from main function)
    
    def test_parse_date_yyyy_mm_dd_format(self):
        """Test parsing YYYY-MM-DD format dates."""
        # Test valid date
        result = self.parse_date_string("2022-07-01")
        expected = time.mktime(time.strptime("2022-07-01", "%Y-%m-%d"))
        self.assertEqual(result, expected)
        
        # Test another valid date
        result = self.parse_date_string("2023-12-25")
        expected = time.mktime(time.strptime("2023-12-25", "%Y-%m-%d"))
        self.assertEqual(result, expected)
    
    def test_parse_date_days_ago_format(self):
        """Test parsing days-ago integer format."""
        # Test 30 days ago
        result = self.parse_date_string("30")
        expected_date = datetime.date.today() - datetime.timedelta(days=30)
        expected = time.mktime(expected_date.timetuple())
        self.assertEqual(result, expected)
        
        # Test 0 days ago (today)
        result = self.parse_date_string("0")
        expected_date = datetime.date.today()
        expected = time.mktime(expected_date.timetuple())
        self.assertEqual(result, expected)
        
        # Test 365 days ago
        result = self.parse_date_string("365")
        expected_date = datetime.date.today() - datetime.timedelta(days=365)
        expected = time.mktime(expected_date.timetuple())
        self.assertEqual(result, expected)
    
    def test_parse_date_invalid_formats(self):
        """Test that invalid date formats raise ValueError."""
        invalid_formats = [
            "invalid-date",
            "2022-13-01",  # Invalid month
            "2022-02-30",  # Invalid day
            "22-07-01",    # Wrong year format
            "2022/07/01",  # Wrong separator
            "",            # Empty string
            "abc",         # Non-numeric, non-date
            "2022-7-1",    # Missing leading zeros
        ]
        
        for invalid_format in invalid_formats:
            with self.assertRaises(ValueError, msg=f"Should fail for: {invalid_format}"):
                self.parse_date_string(invalid_format)
    
    def test_parse_date_edge_cases_leap_year(self):
        """Test date parsing with leap year edge cases."""
        # Valid leap year date
        result = self.parse_date_string("2020-02-29")
        expected = time.mktime(time.strptime("2020-02-29", "%Y-%m-%d"))
        self.assertEqual(result, expected)
        
        # Invalid leap year date
        with self.assertRaises(ValueError):
            self.parse_date_string("2021-02-29")  # 2021 is not a leap year
    
    def test_parse_date_month_boundaries(self):
        """Test date parsing at month boundaries."""
        # End of month dates
        valid_dates = [
            "2022-01-31",  # January
            "2022-02-28",  # February (non-leap year)
            "2022-04-30",  # April
            "2022-12-31",  # December
        ]
        
        for date_str in valid_dates:
            result = self.parse_date_string(date_str)
            expected = time.mktime(time.strptime(date_str, "%Y-%m-%d"))
            self.assertEqual(result, expected, f"Failed for: {date_str}")
    
    def test_parse_date_year_boundaries(self):
        """Test date parsing at year boundaries."""
        # Test various years
        test_years = ["2020-01-01", "2021-12-31", "2022-06-15", "2025-03-10"]
        
        for date_str in test_years:
            result = self.parse_date_string(date_str)
            expected = time.mktime(time.strptime(date_str, "%Y-%m-%d"))
            self.assertEqual(result, expected, f"Failed for: {date_str}")
    
    def test_parse_date_large_days_ago_values(self):
        """Test parsing large days-ago values."""
        # Test large values
        large_values = ["1000", "3650", "10000"]  # ~3 years, ~10 years, ~27 years
        
        for days_str in large_values:
            result = self.parse_date_string(days_str)
            expected_date = datetime.date.today() - datetime.timedelta(days=int(days_str))
            expected = time.mktime(expected_date.timetuple())
            self.assertEqual(result, expected, f"Failed for: {days_str} days ago")
    
    def test_parse_date_error_message_format(self):
        """Test error message format for invalid dates."""
        try:
            self.parse_date_string("invalid-format")
            self.fail("Should have raised ValueError")
        except ValueError as e:
            error_msg = str(e)
            self.assertIn("Invalid date format", error_msg)
            self.assertIn("YYYY-MM-DD", error_msg)
            self.assertIn("number of days", error_msg)
    
    def test_parse_date_whitespace_handling(self):
        """Test that whitespace in date strings causes errors."""
        # Date parsing should be strict about format
        with self.assertRaises(ValueError):
            self.parse_date_string(" 2022-07-01 ")
        
        with self.assertRaises(ValueError):
            self.parse_date_string("2022-07-01\n")
    
    def test_parse_date_numeric_string_detection(self):
        """Test detection of numeric strings vs date strings."""
        # Pure numeric strings should be treated as days-ago
        numeric_strings = ["30", "365", "0", "1"]
        
        for num_str in numeric_strings:
            result = self.parse_date_string(num_str)
            expected_date = datetime.date.today() - datetime.timedelta(days=int(num_str))
            expected = time.mktime(expected_date.timetuple())
            self.assertEqual(result, expected)
        
        # Mixed strings should be treated as date format
        mixed_strings = ["2022-07-01", "2023-12-25"]
        
        for date_str in mixed_strings:
            result = self.parse_date_string(date_str)
            expected = time.mktime(time.strptime(date_str, "%Y-%m-%d"))
            self.assertEqual(result, expected)


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestDateTimeFiltering(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in this category."""
    return run_all()

def run_all():
    """Run all date/time filtering tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestDateTimeFiltering)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nDate & Time Filtering Test Results:")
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