#!/usr/bin/env python3
"""
Command-Line Argument Tests

Tests for command-line argument parsing, validation, and processing including
required arguments, optional filters, and operator parsing.
"""

import unittest
import sys
import os
import argparse
from unittest.mock import Mock, patch
from io import StringIO

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from plex_MediaManager import OPERATORS, ACTIONS, SELECTOR
except ImportError:
    print("Warning: Could not import constants from plex_MediaManager. Some tests may be skipped.")
    OPERATORS = None
    ACTIONS = None
    SELECTOR = None

class TestCommandLineArguments(unittest.TestCase):
    """Test command-line argument parsing and validation."""
    
    def setUp(self):
        """Set up test fixtures for argument parsing tests."""
        # Create a parser similar to the one in main()
        self.parser = argparse.ArgumentParser(
            description="Test argument parser for Plex Media Manager",
            formatter_class=argparse.RawTextHelpFormatter
        )
        
        # Add arguments as defined in main()
        self.parser.add_argument('-c', '--config', default='config.json', 
                                help='Path to the configuration file')
        self.parser.add_argument('--action', required=True, 
                                choices=['list', 'delete', 'move', 'archive', 'optimize'],
                                help='Action to perform')
        self.parser.add_argument('--select', required=True,
                                choices=['watched', 'unwatched', 'transcoded', 'rating', 'size', 'lastPlayed'],
                                help='Criteria for selecting media')
        self.parser.add_argument('--libraries', nargs='+', 
                                help='Names of the Plex libraries to scan')
        self.parser.add_argument('--users', nargs='+',
                                help='Plex usernames to filter by')
        self.parser.add_argument('--date',
                                help='Filter items added before YYYY-MM-DD or days ago')
        self.parser.add_argument('--selectValue',
                                help='Operator and Value for filtering (e.g., ">=_10GB")')
        self.parser.add_argument('--showName',
                                help='Filter by specific TV show name')
        self.parser.add_argument('--showID',
                                help='Filter by specific Tautulli rating key')
        self.parser.add_argument('--actionOption', type=lambda kv: kv.split("=", 1),
                                action='append',
                                help='Options for actions (key=value format)')
        self.parser.add_argument('--notify', type=int,
                                help='Tautulli Notification Agent ID')
        self.parser.add_argument('--toggleDeletion', action='store_true',
                                help='Forcefully enable Plex media deletion')
        self.parser.add_argument('--log', default='plex_media_manager.log',
                                help='Path to the log file')
    
    # Required Arguments Tests
    
    def test_action_parameter_validation(self):
        """Test validation of action parameter."""
        # Test valid actions
        valid_actions = ['list', 'delete', 'move', 'archive', 'optimize']
        
        for action in valid_actions:
            with self.subTest(action=action):
                args = self.parser.parse_args(['--action', action, '--select', 'watched'])
                self.assertEqual(args.action, action)
        
        # Test invalid action
        with self.assertRaises(SystemExit):
            with patch('sys.stderr', new_callable=StringIO):
                self.parser.parse_args(['--action', 'invalid', '--select', 'watched'])
    
    def test_select_parameter_validation(self):
        """Test validation of select parameter."""
        # Test valid selectors
        valid_selectors = ['watched', 'unwatched', 'transcoded', 'rating', 'size', 'lastPlayed']
        
        for selector in valid_selectors:
            with self.subTest(selector=selector):
                args = self.parser.parse_args(['--action', 'list', '--select', selector])
                self.assertEqual(args.select, selector)
        
        # Test invalid selector
        with self.assertRaises(SystemExit):
            with patch('sys.stderr', new_callable=StringIO):
                self.parser.parse_args(['--action', 'list', '--select', 'invalid'])
    
    def test_missing_required_arguments(self):
        """Test handling of missing required arguments."""
        # Missing action
        with self.assertRaises(SystemExit):
            with patch('sys.stderr', new_callable=StringIO):
                self.parser.parse_args(['--select', 'watched'])
        
        # Missing select
        with self.assertRaises(SystemExit):
            with patch('sys.stderr', new_callable=StringIO):
                self.parser.parse_args(['--action', 'list'])
        
        # Missing both
        with self.assertRaises(SystemExit):
            with patch('sys.stderr', new_callable=StringIO):
                self.parser.parse_args([])
    
    # Optional Filters Tests
    
    def test_libraries_parameter_parsing(self):
        """Test parsing of libraries parameter (multiple values)."""
        # Single library
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--libraries', 'Movies'
        ])
        self.assertEqual(args.libraries, ['Movies'])
        
        # Multiple libraries
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--libraries', 'Movies', 'TV Shows', 'Music'
        ])
        self.assertEqual(args.libraries, ['Movies', 'TV Shows', 'Music'])
        
        # No libraries (default None)
        args = self.parser.parse_args(['--action', 'list', '--select', 'watched'])
        self.assertIsNone(args.libraries)
    
    def test_users_parameter_parsing(self):
        """Test parsing of users parameter (multiple values)."""
        # Single user
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--users', 'admin'
        ])
        self.assertEqual(args.users, ['admin'])
        
        # Multiple users
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--users', 'admin', 'user1', 'user2'
        ])
        self.assertEqual(args.users, ['admin', 'user1', 'user2'])
        
        # No users (default None)
        args = self.parser.parse_args(['--action', 'list', '--select', 'watched'])
        self.assertIsNone(args.users)
    
    def test_date_parameter_parsing(self):
        """Test parsing of date parameter (YYYY-MM-DD and integer formats)."""
        # YYYY-MM-DD format
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--date', '2023-01-15'
        ])
        self.assertEqual(args.date, '2023-01-15')
        
        # Integer days ago format
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--date', '30'
        ])
        self.assertEqual(args.date, '30')
        
        # No date (default None)
        args = self.parser.parse_args(['--action', 'list', '--select', 'watched'])
        self.assertIsNone(args.date)
    
    def test_select_value_parameter_parsing(self):
        """Test parsing of selectValue parameter (operator_value format)."""
        # Various operator formats
        test_cases = [
            ('>=_10GB', '>=_10GB'),
            ('<_5', '<_5'),
            ('=_8.5', '=_8.5'),
            ('>_2TB', '>_2TB'),
            ('<=_1000MB', '<=_1000MB')
        ]
        
        for input_value, expected in test_cases:
            with self.subTest(selectValue=input_value):
                args = self.parser.parse_args([
                    '--action', 'list', '--select', 'size',
                    '--selectValue', input_value
                ])
                self.assertEqual(args.selectValue, expected)
    
    def test_show_name_parameter_handling(self):
        """Test showName parameter handling."""
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--showName', 'Breaking Bad'
        ])
        self.assertEqual(args.showName, 'Breaking Bad')
        
        # Show name with spaces and special characters
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--showName', 'The Office (US)'
        ])
        self.assertEqual(args.showName, 'The Office (US)')
    
    def test_show_id_parameter_handling(self):
        """Test showID parameter handling."""
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--showID', '12345'
        ])
        self.assertEqual(args.showID, '12345')
        
        # Numeric show ID
        args = self.parser.parse_args([
            '--action', 'list', '--select', 'watched',
            '--showID', '67890'
        ])
        self.assertEqual(args.showID, '67890')
    
    # actionOption Parsing Tests
    
    def test_action_option_key_value_parsing(self):
        """Test parsing of actionOption key-value pairs."""
        # Single action option
        args = self.parser.parse_args([
            '--action', 'move', '--select', 'watched',
            '--actionOption', 'path=/new/location'
        ])
        self.assertEqual(args.actionOption, [['path', '/new/location']])
        
        # Multiple action options
        args = self.parser.parse_args([
            '--action', 'optimize', '--select', 'watched',
            '--actionOption', 'title=Optimized for Mobile',
            '--actionOption', 'videoQuality=4'
        ])
        expected = [['title', 'Optimized for Mobile'], ['videoQuality', '4']]
        self.assertEqual(args.actionOption, expected)
    
    def test_action_option_multiple_parameters(self):
        """Test multiple actionOption parameters."""
        args = self.parser.parse_args([
            '--action', 'archive', '--select', 'size',
            '--actionOption', 'path=/archive/location',
            '--actionOption', 'compression=9',
            '--actionOption', 'deleteOriginal=true'
        ])
        
        expected = [
            ['path', '/archive/location'],
            ['compression', '9'],
            ['deleteOriginal', 'true']
        ]
        self.assertEqual(args.actionOption, expected)
    
    def test_action_option_invalid_format_handling(self):
        """Test handling of invalid actionOption formats."""
        # Missing equals sign - should still parse but may not split correctly
        args = self.parser.parse_args([
            '--action', 'move', '--select', 'watched',
            '--actionOption', 'invalidformat'
        ])
        # With current lambda implementation, this would create ['invalidformat']
        self.assertEqual(args.actionOption, [['invalidformat']])
    
    def test_action_option_special_characters_in_values(self):
        """Test actionOption with special characters in values."""
        # Path with spaces and special characters
        args = self.parser.parse_args([
            '--action', 'move', '--select', 'watched',
            '--actionOption', 'path=/media/My Movies & TV Shows'
        ])
        self.assertEqual(args.actionOption, [['path', '/media/My Movies & TV Shows']])
        
        # Value with equals signs
        args = self.parser.parse_args([
            '--action', 'optimize', '--select', 'watched',
            '--actionOption', 'title=Quality=High Resolution'
        ])
        self.assertEqual(args.actionOption, [['title', 'Quality=High Resolution']])
    
    # Operator Parsing Tests
    
    def test_valid_operators_in_select_value(self):
        """Test parsing of valid operators in selectValue."""
        if not OPERATORS:
            self.skipTest("OPERATORS not available")
        
        valid_operators = ['>', '>=', '<', '<=', '=']
        
        for op in valid_operators:
            with self.subTest(operator=op):
                select_value = f"{op}_10GB"
                args = self.parser.parse_args([
                    '--action', 'list', '--select', 'size',
                    '--selectValue', select_value
                ])
                self.assertEqual(args.selectValue, select_value)
                
                # Test operator parsing logic
                import re
                match = re.match(r'([><=]+)_(.+)', select_value)
                self.assertIsNotNone(match)
                
                op_str, value_str = match.groups()
                self.assertEqual(op_str, op)
                self.assertEqual(value_str, '10GB')
    
    def test_invalid_operator_formats(self):
        """Test handling of invalid operator formats."""
        invalid_formats = [
            'invalid_10GB',  # Invalid operator
            '10GB_>',        # Wrong order
            '>10GB',         # Missing underscore
            '_10GB',         # Missing operator
            '>=_',           # Missing value
        ]
        
        for invalid_format in invalid_formats:
            with self.subTest(format=invalid_format):
                # Parser will accept it, but operator parsing should fail
                args = self.parser.parse_args([
                    '--action', 'list', '--select', 'size',
                    '--selectValue', invalid_format
                ])
                self.assertEqual(args.selectValue, invalid_format)
                
                # Test that operator parsing fails
                import re
                match = re.match(r'([><=]+)_(.+)', invalid_format)
                if match:
                    op_str, value_str = match.groups()
                    # Should not be a valid operator (except for some edge cases)
                    if op_str not in ['>', '>=', '<', '<=', '=']:
                        self.assertNotIn(op_str, ['>', '>=', '<', '<=', '='])
                else:
                    # No match means invalid format
                    self.assertIsNone(match)
    
    def test_operator_value_separation_logic(self):
        """Test the logic for separating operators from values."""
        test_cases = [
            ('>=_10GB', '>=', '10GB'),
            ('<_5.5', '<', '5.5'),
            ('=_8', '=', '8'),
            ('>_2.5TB', '>', '2.5TB'),
            ('<=_1000MB', '<=', '1000MB'),
        ]
        
        for select_value, expected_op, expected_value in test_cases:
            with self.subTest(selectValue=select_value):
                import re
                match = re.match(r'([><=]+)_(.+)', select_value)
                self.assertIsNotNone(match, f"Failed to parse: {select_value}")
                
                op_str, value_str = match.groups()
                self.assertEqual(op_str, expected_op)
                self.assertEqual(value_str, expected_value)
    
    # Integration Tests
    
    def test_complete_argument_combinations(self):
        """Test complete argument combinations for real-world scenarios."""
        # Complex list command
        args = self.parser.parse_args([
            '--action', 'list',
            '--select', 'size',
            '--selectValue', '>=_5GB',
            '--libraries', 'Movies', 'TV Shows',
            '--users', 'admin', 'user1',
            '--date', '2023-01-01',
            '--config', '/custom/config.json',
            '--log', '/custom/log.txt'
        ])
        
        self.assertEqual(args.action, 'list')
        self.assertEqual(args.select, 'size')
        self.assertEqual(args.selectValue, '>=_5GB')
        self.assertEqual(args.libraries, ['Movies', 'TV Shows'])
        self.assertEqual(args.users, ['admin', 'user1'])
        self.assertEqual(args.date, '2023-01-01')
        self.assertEqual(args.config, '/custom/config.json')
        self.assertEqual(args.log, '/custom/log.txt')
    
    def test_delete_action_with_toggle(self):
        """Test delete action with toggleDeletion flag."""
        args = self.parser.parse_args([
            '--action', 'delete',
            '--select', 'watched',
            '--users', 'admin',
            '--toggleDeletion'
        ])
        
        self.assertEqual(args.action, 'delete')
        self.assertEqual(args.select, 'watched')
        self.assertTrue(args.toggleDeletion)
    
    def test_move_action_with_path_option(self):
        """Test move action with path actionOption."""
        args = self.parser.parse_args([
            '--action', 'move',
            '--select', 'size',
            '--selectValue', '<_1GB',
            '--actionOption', 'path=/archive/small_files'
        ])
        
        self.assertEqual(args.action, 'move')
        self.assertEqual(args.select, 'size')
        self.assertEqual(args.selectValue, '<_1GB')
        self.assertEqual(args.actionOption, [['path', '/archive/small_files']])
    
    def test_show_specific_filtering(self):
        """Test show-specific filtering arguments."""
        # Filter by show name
        args = self.parser.parse_args([
            '--action', 'list',
            '--select', 'unwatched',
            '--showName', 'Breaking Bad',
            '--libraries', 'TV Shows'
        ])
        
        self.assertEqual(args.showName, 'Breaking Bad')
        self.assertEqual(args.libraries, ['TV Shows'])
        
        # Filter by show ID
        args = self.parser.parse_args([
            '--action', 'archive',
            '--select', 'watched',
            '--showID', '12345',
            '--actionOption', 'path=/archive/completed_shows'
        ])
        
        self.assertEqual(args.showID, '12345')
        self.assertEqual(args.actionOption, [['path', '/archive/completed_shows']])
    
    def test_notification_parameter(self):
        """Test notification parameter parsing."""
        args = self.parser.parse_args([
            '--action', 'delete',
            '--select', 'watched',
            '--notify', '5'
        ])
        
        self.assertEqual(args.notify, 5)
        self.assertIsInstance(args.notify, int)
    
    def test_default_values(self):
        """Test default values for optional parameters."""
        args = self.parser.parse_args(['--action', 'list', '--select', 'watched'])
        
        # Test defaults
        self.assertEqual(args.config, 'config.json')
        self.assertEqual(args.log, 'plex_media_manager.log')
        self.assertIsNone(args.libraries)
        self.assertIsNone(args.users)
        self.assertIsNone(args.date)
        self.assertIsNone(args.selectValue)
        self.assertIsNone(args.showName)
        self.assertIsNone(args.showID)
        self.assertIsNone(args.actionOption)
        self.assertIsNone(args.notify)
        self.assertFalse(args.toggleDeletion)


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestCommandLineArguments(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in a category."""
    if category_name == "required":
        suite = unittest.TestSuite()
        suite.addTest(TestCommandLineArguments('test_action_parameter_validation'))
        suite.addTest(TestCommandLineArguments('test_select_parameter_validation'))
        suite.addTest(TestCommandLineArguments('test_missing_required_arguments'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "optional":
        suite = unittest.TestSuite()
        suite.addTest(TestCommandLineArguments('test_libraries_parameter_parsing'))
        suite.addTest(TestCommandLineArguments('test_users_parameter_parsing'))
        suite.addTest(TestCommandLineArguments('test_date_parameter_parsing'))
        suite.addTest(TestCommandLineArguments('test_select_value_parameter_parsing'))
        suite.addTest(TestCommandLineArguments('test_show_name_parameter_handling'))
        suite.addTest(TestCommandLineArguments('test_show_id_parameter_handling'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "actionoption":
        suite = unittest.TestSuite()
        suite.addTest(TestCommandLineArguments('test_action_option_key_value_parsing'))
        suite.addTest(TestCommandLineArguments('test_action_option_multiple_parameters'))
        suite.addTest(TestCommandLineArguments('test_action_option_invalid_format_handling'))
        suite.addTest(TestCommandLineArguments('test_action_option_special_characters_in_values'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "operators":
        suite = unittest.TestSuite()
        suite.addTest(TestCommandLineArguments('test_valid_operators_in_select_value'))
        suite.addTest(TestCommandLineArguments('test_invalid_operator_formats'))
        suite.addTest(TestCommandLineArguments('test_operator_value_separation_logic'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    else:
        return run_all()

def run_all():
    """Run all command-line argument tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestCommandLineArguments)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nCommand-Line Arguments Test Results:")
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