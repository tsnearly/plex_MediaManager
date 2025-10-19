# Plex Media Manager API Documentation

## Overview
This document provides comprehensive documentation for the public functions, classes, and methods available in the Plex Media Manager tool. The tool is designed to manage Plex media libraries using Tautulli data with various filtering and action capabilities.

## Core Classes

### Action Classes (Action Pattern)

#### `Action` (Abstract Base Class)
**Purpose**: Abstract base class for all media management actions.

**Methods**:
- `__init__(opts: argparse.Namespace)` - Initialize action with command-line options
- `execute(items: List[Metadata])` - Execute the action on given media items
- `get_report() -> List[str]` - Returns log of actions taken for reporting

#### `ListAction`
**Purpose**: Lists found media items with detailed information.

**Usage**:
```python
action = ListAction(opts)
action.execute(items)
```

**Output**: Prints formatted list of items with metadata including:
- Title and full title
- Added date
- File size
- Audience rating (if available)
- Transcode count (if applicable)

#### `DeleteAction`
**Purpose**: Deletes media items from Plex library.

**Key Features**:
- Verifies Plex deletion settings
- Supports `--toggleDeletion` flag to override deletion restrictions
- Provides detailed deletion logs

**Usage**:
```python
action = DeleteAction(opts)
action.execute(items)
```

#### `MoveAction`
**Purpose**: Moves media files to a specified directory.

**Configuration**:
- Requires `--actionOption path=/target/directory`
- Uses `MOVE_PATH` from config as fallback

**Usage**:
```python
opts.actionOption = {'path': '/new/location'}
action = MoveAction(opts)
action.execute(items)
```

#### `ArchiveAction`
**Purpose**: Archives media files into ZIP format and moves archives.

**Configuration**:
- Requires `--actionOption path=/archive/directory`
- Uses `ARCHIVE_PATH` from config as fallback
- Creates compressed ZIP files with original filenames

#### `OptimizeAction`
**Purpose**: Requests Plex to optimize media for mobile devices.

**Configuration**:
- Uses default optimization settings from `OPTIMIZE_DEFAULT`
- Supports custom optimization via `--actionOption`
- Skips items already optimized

## Data Classes

### `Library`
**Purpose**: Represents a Plex library section.

**Constructor**:
```python
library = Library(data: Dict[str, Any])
```

**Attributes**:
- `title` - Library name
- `key` - Library ID
- `type` - Library type (show, movie, etc.)

### `Metadata`
**Purpose**: Represents a media item with comprehensive metadata.

**Constructor**:
```python
metadata = Metadata(data: Dict[str, Any])
```

**Key Attributes**:
- `rating_key` - Unique identifier
- `title` - Media title
- `full_title` - Complete title with series/season info
- `media_type` - Type of media (episode, movie, etc.)
- `file_size` - File size in bytes
- `file` - Full file path
- `added_at` - Unix timestamp of addition
- `audience_rating` - User rating
- `last_played` - Unix timestamp of last playback
- `transcode_count` - Number of transcodes

## Helper Functions

### `sizeof_fmt(num: float, suffix='B') -> str`
**Purpose**: Formats bytes into human-readable string.

**Parameters**:
- `num` - Number of bytes
- `suffix` - Unit suffix (default: 'B')

**Returns**: Formatted string (e.g., "1.5GB", "500MB")

**Example**:
```python
size = sizeof_fmt(1500000000)  # Returns "1.4GB"
```

### `parse_size(size_str: str) -> int`
**Purpose**: Parses human-readable size string into bytes.

**Parameters**:
- `size_str` - Size string (e.g., "10GB", "500MB", "1.5TB")

**Returns**: Size in bytes as integer

**Example**:
```python
bytes = parse_size("10GB")  # Returns 10737418240
```

### `get_items_from_library(library_id: int) -> List[Metadata]`
**Purpose**: Fetches all media items from a specified library.

**Parameters**:
- `library_id` - Tautulli library ID

**Returns**: List of `Metadata` objects

**Example**:
```python
items = get_items_from_library(12345)
```

### `filter_by_date(items: List[Metadata], date_epoch: float) -> List[Metadata]`
**Purpose**: Filters items added before specified date.

**Parameters**:
- `items` - List of `Metadata` objects
- `date_epoch` - Unix timestamp cutoff

**Returns**: Filtered list of items

## Selector Functions

### `get_watched_unwatched(items: List[Metadata], users: List[str], watched: bool) -> List[Metadata]`
**Purpose**: Filters items based on watched/unwatched status for specific users.

**Parameters**:
- `items` - List of media items
- `users` - List of Plex usernames
- `watched` - True for watched, False for unwatched

**Returns**: Filtered list of items

### `get_by_size(items: List[Metadata], op: Callable, size_bytes: int) -> List[Metadata]`
**Purpose**: Filters items by file size using specified operator.

**Parameters**:
- `items` - List of media items
- `op` - Comparison operator function
- `size_bytes` - Size threshold in bytes

**Returns**: Filtered list of items

### `get_by_rating(items: List[Metadata], op: Callable, rating: float) -> List[Metadata]`
**Purpose**: Filters items by audience rating.

**Parameters**:
- `items` - List of media items
- `op` - Comparison operator function
- `rating` - Rating threshold

**Returns**: Filtered list of items

### `get_by_last_played(items: List[Metadata], date_epoch: float) -> List[Metadata]`
**Purpose**: Filters items by last played date.

**Parameters**:
- `items` - List of media items
- `date_epoch` - Unix timestamp cutoff

**Returns**: Filtered list of items

### `get_by_transcodes(items: List[Metadata], op: Callable, transcode_count: int) -> List[Metadata]`
**Purpose**: Filters items by transcode count.

**Parameters**:
- `items` - List of media items
- `op` - Comparison operator function
- `transcode_count` - Transcode threshold

**Returns**: Filtered list of items

## Main Entry Point

### `main()`
**Purpose**: Main execution function that orchestrates the entire process.

**Process Flow**:
1. ParseI've read the contents of the `plex_MediaManager.py` file. It contains several public functions and classes that manage Plex media, including actions like listing, deleting, moving, archiving, and optimizing media items.

Next, I will create a comprehensive plan for generating documentation for the public functions in this file.

### Plan for Generating Documentation

1. **Identify Public Functions and Classes**:
   - Review the file to identify all public functions and classes that require documentation.

2. **Document Each Function**:
   - For each identified function, provide:
     - A brief description of its purpose.
     - Parameters and their types.
     - Return types and descriptions.
     - Any exceptions that may be raised.

3. **Format the Documentation**:
   - Use a consistent format for the documentation, such as reStructuredText or Markdown, depending on the project's documentation style.

4. **Add Documentation to the File**:
   - Insert the generated documentation directly above each function definition in the `plex_MediaManager.py` file.

5. **Review and Finalize**:
   - Ensure that the documentation is clear, concise, and accurately reflects the functionality of each function.

### Dependent Files to be Edited
- `plex_MediaManager.py` (the only file to be edited)

### Follow-up Steps
- After updating the documentation, run any tests to ensure that the changes do not affect the functionality of the code.

<ask_followup_question>
<question>Please confirm if I can proceed with this plan to generate documentation for the public functions in `plex_MediaManager.py`?</question>
</ask_followup_question>
