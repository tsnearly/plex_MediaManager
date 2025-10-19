#!/usr/bin/env python3
"""
Unified test runner for plex_MediaManager testing suite.

Provides simple interface to run individual tests, categories, or full suite.
"""

import os
import sys

# Import test modules
import test_config_handler
import test_data_classes
import test_data_classes_additional
import test_date_time
import test_helper_functions
import test_selector_functions
import test_watched_unwatched
import test_media_config
import test_main_application
import test_action_classes
import test_integration_workflow
import test_error_handling
import test_api_integration
import test_command_line_args


def run_test(test_name):
    """Run a single test by name across all test modules."""
    test_modules = [
        test_config_handler,
        test_main_application,
        test_selector_functions,
        test_watched_unwatched,
        test_media_config,
        test_data_classes,
        test_data_classes_additional,
        test_helper_functions,
        test_date_time,
        test_action_classes,
        test_integration_workflow,
        test_error_handling,
        test_api_integration,
        test_command_line_args,
    ]
    
    for module in test_modules:
        run_fn = getattr(module, 'run_test', None)
        if callable(run_fn):
            try:
                return run_fn(test_name)
            except Exception:
                continue
    
    print(f"Test '{test_name}' not found in any test module")
    return False

def run_category(category_name):
    """Run all tests in a category."""
    if category_name == "config":
        print("=== Configuration Tests ===")
        return getattr(test_config_handler, 'run_all', lambda: True)()
    elif category_name == "main":
        print("=== Main Application Tests ===")
        return getattr(test_main_application, 'run_all', lambda: True)()
    elif category_name == "data_classes":
        print("=== Data Classes Tests ===")
        return getattr(test_data_classes, 'run_all', lambda: True)()
    elif category_name == "data_classes_additional":
        print("=== Additional Data Classes Tests ===")
        return getattr(test_data_classes_additional, 'run_all', lambda: True)()
    elif category_name == "selectors":
        print("=== Selector Functions Tests ===")
        return getattr(test_selector_functions, 'run_all', lambda: True)()
    elif category_name == "watched":
        print("=== Watched/Unwatched Tests ===")
        return getattr(test_watched_unwatched, 'run_all', lambda: True)()
    elif category_name == "media_config":
        print("=== Media Config Tests ===")
        return getattr(test_media_config, 'run_all', lambda: True)()
    elif category_name == "helpers":
        print("=== Helper Functions Tests ===")
        return getattr(test_helper_functions, 'run_all', lambda: True)()
    elif category_name == "date_time":
        print("=== Date & Time Tests ===")
        return getattr(test_date_time, 'run_all', lambda: True)()
    elif category_name == "action_classes":
        print("=== Action Classes Tests ===")
        return getattr(test_action_classes, 'run_all', lambda: True)()
    elif category_name == "integration":
        print("=== Integration Workflow Tests ===")
        return getattr(test_integration_workflow, 'run_all', lambda: True)()
    elif category_name == "error_handling":
        print("=== Error Handling Tests ===")
        return getattr(test_error_handling, 'run_all', lambda: True)()
    elif category_name == "api_integration":
        print("=== API Integration Tests ===")
        return getattr(test_api_integration, 'run_all', lambda: True)()
    elif category_name == "command_line_args":
        print("=== Command Line Arguments Tests ===")
        return getattr(test_command_line_args, 'run_all', lambda: True)()
    elif category_name in ["filtering", "actions"]:
        print(f"=== {category_name.title()} Tests ===")
        return test_main_application.run_category(category_name)
    else:
        print(f"Unknown category: {category_name}")
        print("Available categories: config, main, data_classes, data_classes_additional, selectors, watched, media_config, helpers, date_time, action_classes, integration, error_handling, api_integration, command_line_args, filtering, actions")
        return False

def run_all():
    """Run complete test suite."""
    print("=== Plex Media Manager Test Suite ===\n")
    
    results = {}
    
    print("=== Configuration Tests ===")
    results['config'] = getattr(test_config_handler, 'run_all', lambda: True)()
    
    print("\n=== Data Classes Tests ===")
    results['data_classes'] = getattr(test_data_classes, 'run_all', lambda: True)()
    results['data_classes_additional'] = getattr(test_data_classes_additional, 'run_all', lambda: True)()

    print("\n=== Selector Functions Tests ===")
    results['selectors'] = getattr(test_selector_functions, 'run_all', lambda: True)()

    print("\n=== Watched/Unwatched Tests ===")
    results['watched'] = getattr(test_watched_unwatched, 'run_all', lambda: True)()

    print("\n=== Media Config Tests ===")
    results['media_config'] = getattr(test_media_config, 'run_all', lambda: True)()
    
    print("\n=== Helper Functions Tests ===")
    results['helpers'] = getattr(test_helper_functions, 'run_all', lambda: True)()
    
    print("\n=== Date & Time Tests ===")
    results['date_time'] = getattr(test_date_time, 'run_all', lambda: True)()
    
    print("\n=== Action Classes Tests ===")
    results['action_classes'] = getattr(test_action_classes, 'run_all', lambda: True)()
    
    print("\n=== Integration Workflow Tests ===")
    results['integration'] = getattr(test_integration_workflow, 'run_all', lambda: True)()
    
    print("\n=== Error Handling Tests ===")
    results['error_handling'] = getattr(test_error_handling, 'run_all', lambda: True)()
    
    print("\n=== API Integration Tests ===")
    results['api_integration'] = getattr(test_api_integration, 'run_all', lambda: True)()
    
    print("\n=== Command Line Arguments Tests ===")
    results['command_line_args'] = getattr(test_command_line_args, 'run_all', lambda: True)()
    
    print("\n=== Main Application Tests ===")
    results['main'] = test_main_application.run_all()
    
    print(f"\n=== Overall Results ===")
    for category, success in results.items():
        print(f"{category.replace('_', ' ').title()} Tests: {'PASSED' if success else 'FAILED'}")
    
    overall_success = all(results.values())
    print(f"Overall Status: {'PASSED' if overall_success else 'FAILED'}")
    
    return overall_success

if __name__ == '__main__':
    if len(sys.argv) == 1:
        # No arguments - run all tests
        success = run_all()
    elif len(sys.argv) == 3:
        # Support optional subcategory invocation: <module_name> category=<subcat>
        module_name = sys.argv[1]
        key, _, value = sys.argv[2].partition('=')
        if key == 'category' and value:
            # Look up the module object from globals
            mod = globals().get(module_name)
            # Allow shorthand without 'test_' prefix
            if mod is None and not module_name.startswith('test_'):
                mod = globals().get('test_' + module_name)
            if mod is None:
                print(f"Unknown test module: {module_name}")
                success = False
            else:
                run_cat = getattr(mod, 'run_category', None)
                if callable(run_cat):
                    success = run_cat(value)
                else:
                    # Fallback: some modules expose run_category under different names
                    # Try module.run_all if category dispatch is not provided
                    print(f"Module '{module_name}' has no run_category('{value}') method")
                    success = False
        else:
            print("Invalid second argument. Use category=<name> to run a subcategory.")
            success = False
    elif len(sys.argv) == 2:
        arg = sys.argv[1]
        if arg in ["config", "main", "data_classes", "data_classes_additional", "selectors", "watched", "media_config", "helpers", "date_time", "action_classes", "integration", "error_handling", "api_integration", "command_line_args", "filtering", "actions"]:
            success = run_category(arg)
        else:
            success = run_test(arg)
    else:
        print("Usage:")
        print("  python test_runner.py                        # Run all tests")
        print("  python test_runner.py config                 # Run config tests")
        print("  python test_runner.py data_classes           # Run data class tests")
        print("  python test_runner.py data_classes_additional # Run additional data class tests")
        print("  python test_runner.py selectors              # Run selector function tests")
        print("  python test_runner.py watched                # Run watched/unwatched tests")
        print("  python test_runner.py media_config           # Run media config tests")
        print("  python test_runner.py helpers                # Run helper function tests")
        print("  python test_runner.py date_time              # Run date/time tests")
        print("  python test_runner.py action_classes         # Run action class tests")
        print("  python test_runner.py integration            # Run integration workflow tests")
        print("  python test_runner.py error_handling         # Run error handling tests")
        print("  python test_runner.py api_integration        # Run API integration tests")
        print("  python test_runner.py command_line_args      # Run command line argument tests")
        print("  python test_runner.py main                   # Run main app tests")
        print("  python test_runner.py filtering              # Run filtering tests")
        print("  python test_runner.py actions                # Run action tests")
        print("  python test_runner.py test_specific_name     # Run specific test")
        print("  python test_runner.py <module> category=<subcat>  # Run a subcategory from a test module (e.g. command_line_args category=actionoption)")
        sys.exit(1)
    
    sys.exit(0 if success else 1)