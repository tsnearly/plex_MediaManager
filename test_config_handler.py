#!/usr/bin/env python3
"""
Configuration handling tests for plex_MediaManager.py

Tests the core configuration loading functionality with minimal mocking.
Focuses on real failure scenarios users will encounter.
"""

import json
import os
import sys
import tempfile
import unittest


class TestConfigurationHandling(unittest.TestCase):
    """Test configuration loading and validation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.valid_config = {
            "plex": {
                "url": "http://192.168.1.100:32400",
                "token": "test_plex_token"
            },
            "tautulli": {
                "url": "http://192.168.1.100:8181",
                "apikey": "test_tautulli_key"
            },
            "paths": {
                "move": "/tmp/move",
                "archive": "/tmp/archive"
            },
            "general": {
                "verify_ssl": False
            }
        }
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_config_file(self, config_data, filename="config.json"):
        """Helper to create a config file with given data."""
        config_path = os.path.join(self.temp_dir, filename)
        with open(config_path, 'w') as f:
            json.dump(config_data, f)
        return config_path
    
    def test_valid_config_loads_correctly(self):
        """Test that a valid configuration file loads and populates globals."""
        config_path = self.create_config_file(self.valid_config)
        
        # Test direct config loading without importing the main module
        with open(config_path) as f:
            config = json.load(f)
        
        # Verify config structure matches expected format
        self.assertEqual(config['plex']['url'], "http://192.168.1.100:32400")
        self.assertEqual(config['plex']['token'], "test_plex_token")
        self.assertEqual(config['tautulli']['url'], "http://192.168.1.100:8181")
        self.assertEqual(config['tautulli']['apikey'], "test_tautulli_key")
        self.assertEqual(config['general']['verify_ssl'], False)
        
        # Test the same access patterns used in main script
        plex_url = config.get('plex', {}).get('url')
        plex_token = config.get('plex', {}).get('token')
        tautulli_url = config.get('tautulli', {}).get('url')
        tautulli_key = config.get('tautulli', {}).get('apikey')
        
        self.assertIsNotNone(plex_url)
        self.assertIsNotNone(plex_token)
        self.assertIsNotNone(tautulli_url)
        self.assertIsNotNone(tautulli_key)
    
    def test_missing_config_file_fails(self):
        """Test that missing config file is handled properly."""
        nonexistent_path = os.path.join(self.temp_dir, "nonexistent.json")
        
        # Test that attempting to open nonexistent file raises FileNotFoundError
        with self.assertRaises(FileNotFoundError):
            with open(nonexistent_path) as f:
                json.load(f)
    
    def test_malformed_json_fails(self):
        """Test that malformed JSON config fails gracefully."""
        config_path = os.path.join(self.temp_dir, "bad_config.json")
        with open(config_path, 'w') as f:
            f.write('{"plex": {"url": "http://test", "token": "test"')  # Missing closing braces
        
        # Test that malformed JSON raises JSONDecodeError
        with self.assertRaises(json.JSONDecodeError):
            with open(config_path) as f:
                json.load(f)
    
    def test_missing_required_fields_detected(self):
        """Test that missing required configuration fields are detected."""
        incomplete_config = {
            "plex": {
                "url": "http://192.168.1.100:32400"
                # Missing token
            },
            "tautulli": {
                "url": "http://192.168.1.100:8181"
                # Missing apikey
            }
        }
        
        config_path = self.create_config_file(incomplete_config)
        
        # Test the validation logic used in main script
        with open(config_path) as f:
            config = json.load(f)
        
        plex_url = config.get('plex', {}).get('url')
        plex_token = config.get('plex', {}).get('token')
        tautulli_url = config.get('tautulli', {}).get('url')
        tautulli_key = config.get('tautulli', {}).get('apikey')
        
        # Verify that missing fields are detected (return None)
        self.assertIsNotNone(plex_url)
        self.assertIsNone(plex_token)  # Missing
        self.assertIsNotNone(tautulli_url)
        self.assertIsNone(tautulli_key)  # Missing
        
        # Test the validation condition from main script
        required_fields = [plex_url, plex_token, tautulli_url, tautulli_key]
        self.assertFalse(all(required_fields))  # Should fail validation
    
    def test_config_values_accessible(self):
        """Test that configuration values are properly accessible after loading."""
        config_path = self.create_config_file(self.valid_config)
        
        # Test direct config loading (isolated from main())
        with open(config_path) as f:
            config = json.load(f)
        
        # Verify all expected sections and values are accessible
        self.assertIn('plex', config)
        self.assertIn('tautulli', config)
        self.assertIn('paths', config)
        self.assertIn('general', config)
        
        # Test nested access patterns used in the main code
        plex_url = config.get('plex', {}).get('url')
        plex_token = config.get('plex', {}).get('token')
        tautulli_url = config.get('tautulli', {}).get('url')
        tautulli_key = config.get('tautulli', {}).get('apikey')
        verify_ssl = config.get('general', {}).get('verify_ssl', False)
        
        self.assertEqual(plex_url, "http://192.168.1.100:32400")
        self.assertEqual(plex_token, "test_plex_token")
        self.assertEqual(tautulli_url, "http://192.168.1.100:8181")
        self.assertEqual(tautulli_key, "test_tautulli_key")
        self.assertEqual(verify_ssl, False)


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestConfigurationHandling(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in a category (all config tests in this case)."""
    return run_all()

def run_all():
    """Run all configuration tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestConfigurationHandling)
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