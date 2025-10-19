# Plex Media Manager

A comprehensive Python tool for managing Plex media libraries with advanced filtering and automated actions. This project provides a unified interface to analyze, organize, and maintain your Plex media collection using data from both Plex and Tautulli.

## Overview

Plex Media Manager is an enhanced media management utility that allows you to:
- **Analyze** your media library with detailed filtering options
- **Delete** unwanted or old media based on various criteria
- **Move** media files to different storage locations
- **Archive** media into compressed ZIP files
- **Optimize** media for mobile devices and bandwidth-constrained scenarios

The tool integrates with both Plex Media Server and Tautulli to provide comprehensive metadata and usage analytics for intelligent media management decisions.

## Key Features

### Advanced Filtering
- **Watch Status**: Filter by watched/unwatched status for specific users
- **File Size**: Find large files consuming storage space
- **Ratings**: Filter by audience ratings and user scores
- **Date-based**: Target media added before specific dates
- **Transcode History**: Identify frequently transcoded content
- **Last Played**: Find media not accessed recently

### Automated Actions
- **List**: Display detailed information about matching media
- **Delete**: Remove media from Plex library (with safety checks)
- **Move**: Relocate media files to different directories
- **Archive**: Compress media into ZIP files and move to archive storage
- **Optimize**: Request Plex to create mobile-optimized versions

### Safety & Reliability
- Comprehensive error handling and logging
- Dry-run capabilities through list action
- Configurable safety checks for destructive operations
- Detailed reporting and notification support

## Project Structure

```
plex_MediaManager/
├── plex_MediaManager.py     # Main application with all core functionality
├── config.json             # Configuration template for Plex/Tautulli connections
├── requirements.txt         # Python dependencies
├── API_DOCUMENTATION.md     # Detailed API reference
├── test_specification.md    # Comprehensive testing strategy
├── test_*.py               # Individual test modules (203+ test cases across 14 modules)
├── test_runner.py          # Test execution framework
├── generate_test_media.py  # Generate actual media files to be used for simulated real-world testing
└── test/                   # Test configuration and logs
    ├── config.ini          # Test environment configuration
    ├── purge-plex-media.zsh # Routine purge maintenance example script
    ├── shows.tsv           # Purge maintenance tv shows configuration
    └── Logs/               # Test execution logs
```

## Installation

### Prerequisites
- Python 3.11 or higher
- Plex Media Server with API access
- Tautulli installation with API enabled
- Network access to both services

### Setup Steps

1. **Clone or download the project files**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your environment:**
   ```bash
   cp config.json config.json.backup
   # Edit config.json with your Plex and Tautulli details
   ```

4. **Update configuration file:**
   ```json
   {
       "plex": {
           "url": "http://your-plex-server:32400",
           "token": "your-plex-token"
       },
       "tautulli": {
           "url": "http://your-tautulli-server:8181",
           "apikey": "your-tautulli-api-key"
       },
       "paths": {
           "move": "/path/for/moved/media",
           "archive": "/path/for/archived/zips"
       },
       "general": {
           "verify_ssl": false
       }
   }
   ```

## Usage Examples

### Basic Operations

**List all unwatched movies for specific users:**
```bash
python plex_MediaManager.py --action list --select unwatched --users "john" "jane" --libraries "Movies"
```

**Delete TV episodes watched by all family members and older than 30 days:**
```bash
python plex_MediaManager.py --action delete --select watched --users "john" "jane" "kids" --libraries "TV Shows" --date 30
```

**Move large files (>10GB) to external storage:**
```bash
python plex_MediaManager.py --action move --select size --selectValue ">=_10GB" --actionOption path="/external/storage"
```

**Archive old, low-rated content:**
```bash
python plex_MediaManager.py --action archive --select rating --selectValue "<_5" --date 90 --actionOption path="/archive/storage"
```

**Optimize frequently transcoded content for mobile:**
```bash
python plex_MediaManager.py --action optimize --select transcoded --selectValue ">_5" --actionOption title="Mobile Optimized"
```

### Advanced Filtering

**Target specific shows:**
```bash
# By show name
python plex_MediaManager.py --action list --select unwatched --showName "The Office" --libraries "TV Shows"

# By Plex rating key
python plex_MediaManager.py --action delete --select watched --showID "12345" --users "john"
```

**Combine multiple filters:**
```bash
python plex_MediaManager.py --action list --select size --selectValue ">=_5GB" --date 60 --libraries "Movies" "TV Shows"
```

### Notification Integration

**Send results to Tautulli notification agent:**
```bash
python plex_MediaManager.py --action delete --select watched --users "family" --notify 1 --date 30
```

## Configuration Options

### Command Line Arguments

| Argument | Description | Example |
|----------|-------------|---------|
| `--action` | Action to perform | `list`, `delete`, `move`, `archive`, `optimize` |
| `--select` | Selection criteria | `watched`, `unwatched`, `size`, `rating`, `transcoded`, `lastPlayed` |
| `--libraries` | Target libraries | `"Movies" "TV Shows"` |
| `--users` | Plex usernames | `"john" "jane"` |
| `--date` | Date filter | `30` (days ago) or `2024-01-01` |
| `--selectValue` | Operator and value | `">=_10GB"`, `"<_5"`, `">_10"` |
| `--showName` | Specific show name | `"Breaking Bad"` |
| `--showID` | Plex rating key | `"12345"` |
| `--actionOption` | Action-specific options | `path="/new/location"` |
| `--notify` | Tautulli notification ID | `1` |
| `--toggleDeletion` | Override Plex deletion safety | (flag) |

### Action Options

**Move Action:**
- `path`: Destination directory for moved files

**Archive Action:**
- `path`: Destination directory for ZIP archives

**Optimize Action:**
- `title`: Custom title for optimized version
- `targetTagID`: Optimization profile (default: "Mobile")
- `videoQuality`: Quality setting (default: 4 for 720p 2Mbps)

## How It Works

### Architecture

The application follows a modular, object-oriented design:

1. **Data Classes**: `Library` and `Metadata` classes encapsulate Plex/Tautulli data
2. **Selector Functions**: Filter media based on various criteria
3. **Action Classes**: Execute operations on filtered media sets
4. **Helper Functions**: Provide utilities for size formatting, date parsing, etc.

### Workflow

1. **Configuration Loading**: Parse config file and command-line arguments
2. **API Initialization**: Connect to Plex and Tautulli services
3. **Library Discovery**: Identify target libraries for scanning
4. **Media Retrieval**: Fetch comprehensive metadata from Tautulli
5. **Filtering**: Apply selection criteria to narrow down media list
6. **Action Execution**: Perform requested operation on filtered items
7. **Reporting**: Log results and send notifications if configured

### Data Sources

- **Plex Media Server**: Direct API access for media operations (delete, optimize, move)
- **Tautulli**: Rich metadata and usage analytics (watch history, transcode data, file information)

## Testing

The project includes a comprehensive test suite with 60+ test cases covering:

- Data class construction and validation
- Helper function accuracy
- Selector function logic
- Action execution scenarios
- API integration points
- Error handling and edge cases
- End-to-end workflow validation

**Run tests:**
```bash
python test_runner.py run_all()
```

**Run specific test categories:**
```bash
python test_runner.py run_category("data_classes")
python test_runner.py run_category("actions")
```

## Safety Considerations

### Destructive Operations
- **Delete action** requires Plex media deletion to be enabled or `--toggleDeletion` flag
- **Move and Archive actions** physically relocate files - ensure destination paths are correct
- Always test with `--action list` first to verify your filters

### Backup Recommendations
- Backup your Plex database before bulk operations
- Test operations on a small subset first
- Verify destination paths have sufficient storage space
- Consider using `--notify` to track all operations

## Troubleshooting

### Common Issues

**"Plex media deletion is not enabled"**
- Enable deletion in Plex settings or use `--toggleDeletion` flag

**"Library not found"**
- Verify library names match exactly (case-sensitive)
- Check Tautulli can access the library

**"Failed to initialize service clients"**
- Verify URLs and API keys in config.json
- Check network connectivity to Plex and Tautulli
- Ensure SSL settings match your server configuration

**"No items found matching criteria"**
- Verify your filter criteria aren't too restrictive
- Use `--action list` to see what items are available
- Check that specified users exist in Plex

### Logging
All operations are logged to `plex_media_manager.log` by default. Use `--log custom.log` to specify a different log file.

## Credits

This project is derived from and inspired by **blacktwin's JBOPS: Just a Bunch of Plex Scripts**, specifically the `utility/media_manager` component. The original JBOPS project provides a collection of useful Plex automation scripts and served as the foundation for this enhanced, integrated media management tool.

**Original JBOPS Project**: https://github.com/blacktwin/JBOPS

The current implementation has been significantly expanded and refactored to provide:
- Object-oriented architecture with integrated action classes
- Enhanced error handling and safety features
- Comprehensive test coverage
- Improved configuration management
- Extended filtering and action capabilities

## License

This project maintains compatibility with the original JBOPS licensing terms. Please refer to the original project for specific license information.

## Contributing

Contributions are welcome! Please ensure:
- All new features include appropriate test coverage
- Code follows the existing architectural patterns
- Documentation is updated for new functionality
- Safety considerations are maintained for destructive operations

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the API documentation for detailed function references
3. Examine the test cases for usage examples
4. Consult the original JBOPS project for additional context
