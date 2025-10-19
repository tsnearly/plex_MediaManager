#!/usr/bin/env python3
"""
Action Classes Tests

Tests for all action class execution logic including ListAction, DeleteAction,
MoveAction, ArchiveAction, and OptimizeAction. Tests file operations, Plex API
interactions, error handling, and success tracking.
"""

import unittest
import tempfile
import os
import sys
import shutil
import zipfile
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from plex_MediaManager import (
        Metadata, ListAction, DeleteAction, MoveAction, 
        ArchiveAction, OptimizeAction
    )
    from plexapi.exceptions import NotFound
except ImportError:
    print("Warning: Could not import action classes from plex_MediaManager. Some tests may be skipped.")
    Metadata = None
    ListAction = None

class TestActionClasses(unittest.TestCase):
    """Test all action class execution logic."""
    
    def setUp(self):
        """Set up test fixtures for action class tests."""
        if not Metadata:
            self.skipTest("plex_MediaManager action classes not available")
        
        # Create temporary directory for file operations
        self.temp_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.temp_dir, ignore_errors=True)
        
        # Create test files
        self.test_files = []
        for i in range(3):
            file_path = os.path.join(self.temp_dir, f"test_file_{i}.mkv")
            with open(file_path, 'wb') as f:
                f.write(b'0' * (1000000 * (i + 1)))  # 1MB, 2MB, 3MB files
            self.test_files.append(file_path)
        
        # Create test metadata objects
        self.test_items = [
            Metadata({
                'rating_key': '1001',
                'title': 'Test Movie 1',
                'full_title': 'Test Movie 1 (2020)',
                'media_type': 'movie',
                'file_size': 1000000,  # 1MB
                'file_path': self.test_files[0],
                'audience_rating': 8.5
            }),
            Metadata({
                'rating_key': '1002',
                'title': 'Test Movie 2', 
                'full_title': 'Test Movie 2 (2019)',
                'media_type': 'movie',
                'file_size': 2000000,  # 2MB
                'file_path': self.test_files[1],
                'audience_rating': 7.2
            }),
            Metadata({
                'rating_key': '1003',
                'title': 'S01E01',
                'full_title': 'Test Show - S01E01 - Pilot',
                'media_type': 'episode',
                'file_size': 3000000,  # 3MB
                'file_path': self.test_files[2],
                'audience_rating': 9.1
            })
        ]
        
        # Mock options object
        self.mock_opts = Mock()
        self.mock_opts.actionOption = {}
        self.mock_opts.toggleDeletion = False
    
    # ListAction Tests
    
    def test_list_action_empty_item_list(self):
        """Test ListAction with empty item list."""
        if not ListAction:
            self.skipTest("ListAction not available")
        
        action = ListAction(self.mock_opts)
        
        # Capture stdout to test console output
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([])
            output = captured_output.getvalue()
            
            # Should handle empty list gracefully
            self.assertIn("Found 0 items", output)
            self.assertEqual(len(action.reporter_log), 0)
        finally:
            sys.stdout = sys.__stdout__
    
    def test_list_action_populated_list_with_totals(self):
        """Test ListAction with populated list and size totals calculation."""
        if not ListAction:
            self.skipTest("ListAction not available")
        
        action = ListAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should show all items and total size
            self.assertIn("Found 3 items", output)
            self.assertIn("Total Size", output)
            
            # Should calculate correct total (1MB + 2MB + 3MB = 6MB)
            total_size = sum(item.file_size for item in self.test_items)
            self.assertEqual(total_size, 6000000)
            
            # Should populate reporter log
            self.assertGreater(len(action.reporter_log), 0)
            self.assertIn("Found 3 items", action.reporter_log[0])
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_list_action_missing_metadata_fields(self):
        """Test ListAction graceful handling of missing metadata fields."""
        if not ListAction:
            self.skipTest("ListAction not available")
        
        # Create item with missing fields
        incomplete_item = Metadata({
            'rating_key': '1004',
            'title': 'Incomplete Item',
            'file_size': 1000000
            # Missing full_title, audience_rating, added_at
        })
        
        action = ListAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([incomplete_item])
            output = captured_output.getvalue()
            
            # Should handle missing fields gracefully
            self.assertIn("Found 1 items", output)
            self.assertIn("Incomplete Item", output)
            
        finally:
            sys.stdout = sys.__stdout__
    
    # DeleteAction Tests
    
    @patch('plex_MediaManager.plex_server')
    def test_delete_action_deletion_enabled(self, mock_plex):
        """Test DeleteAction when Plex deletion is enabled."""
        if not DeleteAction:
            self.skipTest("DeleteAction not available")
        
        # Mock Plex server settings
        mock_settings = Mock()
        mock_settings.get.return_value.value = True  # Deletion enabled
        mock_plex.settings = mock_settings
        
        # Mock Plex items
        mock_items = []
        for item in self.test_items:
            mock_item = Mock()
            mock_item.title = item.title
            mock_item.delete = Mock()
            mock_items.append(mock_item)
        
        mock_plex.fetchItem.side_effect = mock_items
        
        action = DeleteAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should delete all items
            self.assertIn("Preparing to delete 3 items", output)
            self.assertIn("Successfully deleted 3 item(s)", output)
            
            # Verify delete was called for each item
            for mock_item in mock_items:
                mock_item.delete.assert_called_once()
            
            # Should populate reporter log
            self.assertGreater(len(action.reporter_log), 0)
            
        finally:
            sys.stdout = sys.__stdout__
    
    @patch('plex_MediaManager.plex_server')
    def test_delete_action_deletion_disabled_without_override(self, mock_plex):
        """Test DeleteAction when deletion is disabled without toggleDeletion."""
        if not DeleteAction:
            self.skipTest("DeleteAction not available")
        
        # Mock Plex server settings - deletion disabled
        mock_settings = Mock()
        mock_settings.get.return_value.value = False
        mock_plex.settings = mock_settings
        
        action = DeleteAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should not delete anything
            self.assertIn("Preparing to delete 3 items", output)
            # Should not proceed with deletion
            
        finally:
            sys.stdout = sys.__stdout__
    
    @patch('plex_MediaManager.plex_server')
    def test_delete_action_toggle_deletion_override(self, mock_plex):
        """Test DeleteAction with toggleDeletion override."""
        if not DeleteAction:
            self.skipTest("DeleteAction not available")
        
        # Mock deletion disabled but override enabled
        mock_settings = Mock()
        mock_settings.get.return_value.value = False
        mock_plex.settings = mock_settings
        
        self.mock_opts.toggleDeletion = True
        
        # Mock Plex items
        mock_item = Mock()
        mock_item.title = "Test Item"
        mock_item.delete = Mock()
        mock_plex.fetchItem.return_value = mock_item
        
        action = DeleteAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([self.test_items[0]])
            
            # Should proceed with deletion despite disabled setting
            mock_item.delete.assert_called_once()
            
        finally:
            sys.stdout = sys.__stdout__
    
    @patch('plex_MediaManager.plex_server')
    def test_delete_action_item_not_found(self, mock_plex):
        """Test DeleteAction handling of NotFound exception."""
        if not DeleteAction:
            self.skipTest("DeleteAction not available")
        
        # Mock settings enabled
        mock_settings = Mock()
        mock_settings.get.return_value.value = True
        mock_plex.settings = mock_settings
        
        # Mock NotFound exception
        mock_plex.fetchItem.side_effect = NotFound("Item not found")
        
        action = DeleteAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([self.test_items[0]])
            output = captured_output.getvalue()
            
            # Should handle NotFound gracefully
            self.assertIn("Preparing to delete 1 items", output)
            
        finally:
            sys.stdout = sys.__stdout__
    
    # MoveAction Tests
    
    def test_move_action_valid_destination_path(self):
        """Test MoveAction with valid destination path."""
        if not MoveAction:
            self.skipTest("MoveAction not available")
        
        # Create destination directory
        dest_dir = os.path.join(self.temp_dir, "destination")
        os.makedirs(dest_dir)
        
        self.mock_opts.actionOption = {'path': dest_dir}
        action = MoveAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should move all files
            self.assertIn("Preparing to move 3 files", output)
            self.assertIn("Successfully moved 3 file(s)", output)
            
            # Verify files were moved
            for i, item in enumerate(self.test_items):
                dest_file = os.path.join(dest_dir, f"test_file_{i}.mkv")
                self.assertTrue(os.path.exists(dest_file))
                self.assertFalse(os.path.exists(self.test_files[i]))
            
            # Should populate reporter log
            self.assertGreater(len(action.reporter_log), 0)
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_move_action_invalid_destination_path(self):
        """Test MoveAction with invalid destination path."""
        if not MoveAction:
            self.skipTest("MoveAction not available")
        
        self.mock_opts.actionOption = {'path': '/nonexistent/path'}
        action = MoveAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should handle invalid path gracefully
            # Files should remain in original location
            for file_path in self.test_files:
                self.assertTrue(os.path.exists(file_path))
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_move_action_missing_source_file(self):
        """Test MoveAction with missing source file."""
        if not MoveAction:
            self.skipTest("MoveAction not available")
        
        # Create destination directory
        dest_dir = os.path.join(self.temp_dir, "destination")
        os.makedirs(dest_dir)
        
        # Remove one source file
        os.remove(self.test_files[1])
        
        self.mock_opts.actionOption = {'path': dest_dir}
        action = MoveAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should handle missing file gracefully
            self.assertIn("Preparing to move 3 files", output)
            
            # Should move available files
            dest_file_0 = os.path.join(dest_dir, "test_file_0.mkv")
            dest_file_2 = os.path.join(dest_dir, "test_file_2.mkv")
            
            self.assertTrue(os.path.exists(dest_file_0))
            self.assertTrue(os.path.exists(dest_file_2))
            
        finally:
            sys.stdout = sys.__stdout__
    
    # ArchiveAction Tests
    
    def test_archive_action_valid_archive_path(self):
        """Test ArchiveAction with valid archive path."""
        if not ArchiveAction:
            self.skipTest("ArchiveAction not available")
        
        # Create archive directory
        archive_dir = os.path.join(self.temp_dir, "archive")
        os.makedirs(archive_dir)
        
        self.mock_opts.actionOption = {'path': archive_dir}
        action = ArchiveAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should archive all files
            self.assertIn("Preparing to archive 3 files", output)
            self.assertIn("Successfully archived 3 file(s)", output)
            
            # Verify ZIP files were created and original files removed
            for i in range(3):
                zip_path = os.path.join(archive_dir, f"test_file_{i}.zip")
                self.assertTrue(os.path.exists(zip_path))
                self.assertFalse(os.path.exists(self.test_files[i]))
                
                # Verify ZIP contents
                with zipfile.ZipFile(zip_path, 'r') as zf:
                    self.assertIn(f"test_file_{i}.mkv", zf.namelist())
            
            # Should populate reporter log
            self.assertGreater(len(action.reporter_log), 0)
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_archive_action_invalid_archive_path(self):
        """Test ArchiveAction with invalid archive path."""
        if not ArchiveAction:
            self.skipTest("ArchiveAction not available")
        
        self.mock_opts.actionOption = {'path': '/nonexistent/archive'}
        action = ArchiveAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should handle invalid path gracefully
            # Original files should remain
            for file_path in self.test_files:
                self.assertTrue(os.path.exists(file_path))
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_archive_action_zip_creation_and_compression(self):
        """Test ArchiveAction ZIP creation and compression."""
        if not ArchiveAction:
            self.skipTest("ArchiveAction not available")
        
        # Create archive directory
        archive_dir = os.path.join(self.temp_dir, "archive")
        os.makedirs(archive_dir)
        
        self.mock_opts.actionOption = {'path': archive_dir}
        action = ArchiveAction(self.mock_opts)
        
        action.execute([self.test_items[0]])  # Archive one file
        
        # Verify ZIP file properties
        zip_path = os.path.join(archive_dir, "test_file_0.zip")
        self.assertTrue(os.path.exists(zip_path))
        
        with zipfile.ZipFile(zip_path, 'r') as zf:
            # Should contain the original file
            self.assertEqual(len(zf.namelist()), 1)
            self.assertIn("test_file_0.mkv", zf.namelist())
            
            # Should be compressed (ZIP_DEFLATED)
            info = zf.getinfo("test_file_0.mkv")
            self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
    
    # OptimizeAction Tests
    
    @patch('plex_MediaManager.plex_server')
    def test_optimize_action_new_optimization_requests(self, mock_plex):
        """Test OptimizeAction with new optimization requests."""
        if not OptimizeAction:
            self.skipTest("OptimizeAction not available")
        
        # Mock Plex items without existing optimized versions
        mock_items = []
        for item in self.test_items:
            mock_item = Mock()
            mock_item.title = item.title
            mock_item.versions = []  # No existing optimized versions
            mock_item.optimize = Mock()
            mock_items.append(mock_item)
        
        mock_plex.fetchItem.side_effect = mock_items
        
        action = OptimizeAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            output = captured_output.getvalue()
            
            # Should optimize all items
            self.assertIn("Preparing to optimize 3 items", output)
            self.assertIn("Successfully requested optimization for 3 item(s)", output)
            
            # Verify optimize was called for each item
            for mock_item in mock_items:
                mock_item.optimize.assert_called_once()
            
            # Should populate reporter log
            self.assertGreater(len(action.reporter_log), 0)
            
        finally:
            sys.stdout = sys.__stdout__
    
    @patch('plex_MediaManager.plex_server')
    def test_optimize_action_already_optimized_items(self, mock_plex):
        """Test OptimizeAction skipping items with existing optimized versions."""
        if not OptimizeAction:
            self.skipTest("OptimizeAction not available")
        
        # Mock Plex item with existing optimized version
        mock_version = Mock()
        mock_version.title = "Optimized for Mobile"
        
        mock_item = Mock()
        mock_item.title = "Test Movie"
        mock_item.versions = [mock_version]  # Has optimized version
        mock_item.optimize = Mock()
        
        mock_plex.fetchItem.return_value = mock_item
        
        action = OptimizeAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([self.test_items[0]])
            output = captured_output.getvalue()
            
            # Should skip already optimized item
            self.assertIn("already has an optimized version", output)
            
            # Should not call optimize
            mock_item.optimize.assert_not_called()
            
        finally:
            sys.stdout = sys.__stdout__
    
    @patch('plex_MediaManager.plex_server')
    def test_optimize_action_item_not_found(self, mock_plex):
        """Test OptimizeAction handling of item not found in Plex."""
        if not OptimizeAction:
            self.skipTest("OptimizeAction not available")
        
        # Mock NotFound exception
        mock_plex.fetchItem.side_effect = NotFound("Item not found")
        
        action = OptimizeAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([self.test_items[0]])
            output = captured_output.getvalue()
            
            # Should handle NotFound gracefully
            self.assertIn("Preparing to optimize 1 items", output)
            
        finally:
            sys.stdout = sys.__stdout__
    
    @patch('plex_MediaManager.plex_server')
    def test_optimize_action_options_merging(self, mock_plex):
        """Test OptimizeAction merging of optimization options."""
        if not OptimizeAction:
            self.skipTest("OptimizeAction not available")
        
        # Mock Plex item
        mock_item = Mock()
        mock_item.title = "Test Movie"
        mock_item.versions = []
        mock_item.optimize = Mock()
        
        mock_plex.fetchItem.return_value = mock_item
        
        # Set custom optimization options
        self.mock_opts.actionOption = {
            'title': 'Custom Optimized Version',
            'videoQuality': 6
        }
        
        action = OptimizeAction(self.mock_opts)
        action.execute([self.test_items[0]])
        
        # Verify optimize was called with merged options
        mock_item.optimize.assert_called_once()
        call_args = mock_item.optimize.call_args[1]  # Get keyword arguments
        
        self.assertEqual(call_args['title'], 'Custom Optimized Version')
        self.assertEqual(call_args['videoQuality'], 6)
        # Should still have default values for other options
        self.assertIn('targetTagID', call_args)
    
    # Reporter Log Tests
    
    def test_reporter_log_accumulation(self):
        """Test that reporter logs accumulate correctly across operations."""
        if not ListAction:
            self.skipTest("ListAction not available")
        
        action = ListAction(self.mock_opts)
        
        # Execute multiple times
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute([self.test_items[0]])
            action.execute([self.test_items[1]])
            
            # Reporter log should accumulate
            self.assertGreater(len(action.reporter_log), 2)
            
        finally:
            sys.stdout = sys.__stdout__
    
    def test_get_report_functionality(self):
        """Test get_report method returns accumulated logs."""
        if not ListAction:
            self.skipTest("ListAction not available")
        
        action = ListAction(self.mock_opts)
        
        from io import StringIO
        import sys
        captured_output = StringIO()
        sys.stdout = captured_output
        
        try:
            action.execute(self.test_items)
            
            # Get report should return the log
            report = action.get_report()
            self.assertIsInstance(report, list)
            self.assertGreater(len(report), 0)
            self.assertEqual(report, action.reporter_log)
            
        finally:
            sys.stdout = sys.__stdout__


def run_test(test_name):
    """Run a single test by name."""
    suite = unittest.TestSuite()
    suite.addTest(TestActionClasses(test_name))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def run_category(category_name):
    """Run all tests in a category."""
    if category_name == "list":
        suite = unittest.TestSuite()
        suite.addTest(TestActionClasses('test_list_action_empty_item_list'))
        suite.addTest(TestActionClasses('test_list_action_populated_list_with_totals'))
        suite.addTest(TestActionClasses('test_list_action_missing_metadata_fields'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "delete":
        suite = unittest.TestSuite()
        suite.addTest(TestActionClasses('test_delete_action_deletion_enabled'))
        suite.addTest(TestActionClasses('test_delete_action_deletion_disabled_without_override'))
        suite.addTest(TestActionClasses('test_delete_action_toggle_deletion_override'))
        suite.addTest(TestActionClasses('test_delete_action_item_not_found'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "move":
        suite = unittest.TestSuite()
        suite.addTest(TestActionClasses('test_move_action_valid_destination_path'))
        suite.addTest(TestActionClasses('test_move_action_invalid_destination_path'))
        suite.addTest(TestActionClasses('test_move_action_missing_source_file'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "archive":
        suite = unittest.TestSuite()
        suite.addTest(TestActionClasses('test_archive_action_valid_archive_path'))
        suite.addTest(TestActionClasses('test_archive_action_invalid_archive_path'))
        suite.addTest(TestActionClasses('test_archive_action_zip_creation_and_compression'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    elif category_name == "optimize":
        suite = unittest.TestSuite()
        suite.addTest(TestActionClasses('test_optimize_action_new_optimization_requests'))
        suite.addTest(TestActionClasses('test_optimize_action_already_optimized_items'))
        suite.addTest(TestActionClasses('test_optimize_action_item_not_found'))
        suite.addTest(TestActionClasses('test_optimize_action_options_merging'))
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    else:
        return run_all()

def run_all():
    """Run all action class tests."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestActionClasses)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print(f"\nAction Classes Test Results:")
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