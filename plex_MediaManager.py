#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Description: Manage Plex media.
             A merged and enhanced tool to show, delete, archive, optimize, or move media
             based on a wide range of filters and criteria.

             Originally inspired by Blacktwin's media_manager.py.
             Now using an object-oriented, integrated action design.

Author: Gemini
Version: 1.3.0
Python Version: 3.11.9
Required packages: requests, plexapi, tautulli, humanfriendly, friendlydateparser
Interacts with: Tautulli, Plex

Installation:
    pip install -r requirements.txt
"""

import argparse
import datetime
import json
import logging
import os
import re
import shutil
import sys
import time
import zipfile
from friendlydateparser import parse_date as _fdp_parse_date

def parse_date(date_string: str) -> float:
    """Parse a date string into a UNIX timestamp using friendlydateparser.

    This function is fail-fast: `friendlydateparser` is required for the
    script to run. If the parser cannot parse the input, a ValueError is
    raised.
    """
    dt = _fdp_parse_date(date_string)
    if dt is None:
        raise ValueError(f"Unable to parse date: {date_string}")

    # Import locally to avoid shadowing the module-level datetime import.
    import datetime as _dt

    if isinstance(dt, _dt.datetime):
        return dt.timestamp()
    if isinstance(dt, _dt.date):
        return _dt.datetime.combine(dt, _dt.time()).timestamp()

    try:
        return float(dt)
    except Exception:
        raise ValueError(f"Unable to parse date: {date_string}")
from abc import ABC, abstractmethod
from collections import Counter
from typing import Any, Callable, Dict, List, Type, cast

from humanfriendly import format_size, parse_size

# Third-party library imports - only check when running as main script
try:
    from plexapi.exceptions import NotFound
    from plexapi.server import PlexServer
    PLEXAPI_AVAILABLE = True
except ImportError:
    PLEXAPI_AVAILABLE = False
    if __name__ == '__main__':
        print("Error: The 'plexapi' library is required. Please install it with 'pip install plexapi'")
        sys.exit(1)

try:
    # Strict import: require the tautulli package and its expected classes/functions.
    from tautulli import RawAPI as tautulli_client  # type: ignore
    from tautulli.exceptions import TautulliException  # type: ignore
    TAUTULLI_AVAILABLE = True
except ImportError:
    TAUTULLI_AVAILABLE = False
    if __name__ == '__main__':
        print("Error: The 'tautulli' library is required. Install with 'pip install tautulli'")
    # Fail fast later in main()


# --- Global Configuration ---
# These will be populated by the config file and command-line arguments.
CONFIG: Dict[str, Any] = {}
PLEX_URL = ''
PLEX_TOKEN = ''
TAUTULLI_URL = ''
TAUTULLI_APIKEY = ''
VERIFY_SSL = False
MOVE_PATH = ''
ARCHIVE_PATH = ''
OPTIMIZE_DEFAULT = {
    'targetTagID': 'Mobile',
    'deviceProfile': None,
    'title': "Optimized for Mobile",
    'videoQuality': 4,  # Corresponds to 2 Mbps 720p in Plex
}

# --- Script Constants ---
SELECTOR = ['watched', 'unwatched', 'transcoded', 'rating', 'size', 'lastPlayed']
ACTIONS = ['list', 'delete', 'move', 'archive', 'optimize']
OPERATORS: Dict[str, Callable[[Any, Any], bool]] = {
    '>': lambda v, q: v > q,
    '>=': lambda v, q: v >= q,
    '<': lambda v, q: v < q,
    '<=': lambda v, q: v <= q,
    '=': lambda v, q: v == q
}
UNITS = {"B": 1, "KB": 2**10, "MB": 2**20, "GB": 2**30, "TB": 2**40}

# --- Global Plex and Tautulli Instances ---
# Annotate as Any so static analysis doesn't complain about runtime-provided attributes
plex_server: Any = None
tautulli_api: Any = None


# --- Data Classes ---

class Library:
    """
    Represents a Plex library section with basic metadata.
    
    This class encapsulates information about a Plex library section including
    its name, unique identifier, and content type.
    
    Attributes:
        title (str): The display name of the library section
        key (int): The unique identifier for this library section
        type (str): The type of content in this section (e.g., 'show', 'movie', 'music')
    
    Example:
        >>> lib_data = {'section_name': 'TV Shows', 'section_id': 123, 'section_type': 'show'}
        >>> library = Library(lib_data)
        >>> print(library.title)  # 'TV Shows'
    """
    def __init__(self, data: Dict[str, Any]):
        if data is None:
            data = {}
        self.title = data.get('section_name') or 'Unknown Library'
        self.key = data.get('section_id')
        self.type = data.get('section_type') or 'unknown'

class Metadata:
    """
    Represents a media item with comprehensive metadata from Plex/Tautulli.
    
    This class encapsulates all relevant metadata for a media item including
    identification, file information, ratings, and usage statistics.
    
    Attributes:
        rating_key (str): Unique identifier for the media item in Plex
        title (str): The main title of the media item
        full_title (str): Complete title including series/season information
        media_type (str): Type of media (episode, movie, etc.)
        added_at (str): Unix timestamp when item was added to library
        file_size (int): File size in bytes
        filesize (str): Human-readable file size using humanfriendly formatting
        file (str): Full file path to the media file
        audience_rating (float): User rating score
        last_played (str): Unix timestamp of last playback
        transcode_count (int): Number of times item has been transcoded
    
    Example:
        >>> item_data = {'rating_key': '12345', 'title': 'Episode 1', 'file_size': 1000000}
        >>> metadata = Metadata(item_data)
        >>> print(metadata.title)  # 'Episode 1'
        >>> print(metadata.filesize)  # '1 MB'
    """

    @property
    def filesize(self):
        """
        Return formatted file size using humanfriendly formatting.
        
        This property provides a human-readable representation of the file_size
        attribute (e.g., "1.5 GB", "500 MB").
        
        Returns:
            str: Human-readable file size string
        """
        # Custom formatting with tiered precision
        if self.file_size == 0:
            return "0B"
        
        units = ["B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB"]
        factor = 1024  # Use binary factor for proper unit boundaries
        size = float(self.file_size)
        unit_index = 0
        
        # Find appropriate unit
        while size >= factor and unit_index < len(units) - 1:
            size /= factor
            unit_index += 1
        
        # Apply formatting based on unit
        if unit_index == 0:  # Bytes - no decimals
            return f"{int(size)}B"
        else:  # All other units - use 2 decimal places, remove trailing zeros
            formatted = f"{size:.2f}{units[unit_index]}"
            # Remove trailing zeros and decimal point if not needed
            if '.' in formatted:
                # Split number and unit, clean number, rejoin
                unit = units[unit_index]
                number_part = formatted[:-len(unit)]
                number_part = number_part.rstrip('0').rstrip('.')
                formatted = number_part + unit
            return formatted

    @filesize.setter
    def filesize(self, newValue):
        """
        Set file size from human-readable string.
        
        This setter allows setting the file_size attribute using human-readable
        strings like "10 GB", "500 MB", etc. The string is parsed and converted
        to bytes, which updates the file_size integer attribute.
        
        Args:
            newValue (str): Human-readable size string (e.g., "1.5 GB")
            
        Raises:
            ValueError: If the size string format is invalid
        """
        try:
            print(f"Passed formatted length: [newValue]")
            print(f"----: converted to [self.file_size]")
            self.file_size = parse_size(newValue, binary=True)
            print(f"The size of '{newValue}' in bytes is {self.file_size}")
        except (ValueError, Exception) as e:
            print(f"Error parsing size: {e}")
            raise ValueError(f"Invalid size format: {newValue}") from e

    @property
    def date_added(self):
        return self.added_date

    @date_added.setter
    def date_added(self, newValue):
        try:
            self.added_date = parse_date(newValue)
        except ValueError as e:
            print(f"Error parsing date_added: {e}")

    @property
    def date_lastplayed(self):
        return self.last_played

    @date_lastplayed.setter
    def date_lastplayed(self, newValue):
        try:
            self.last_played = parse_date(newValue)
        except ValueError as e:
            print(f"Error parsing lastplated: {e}")

    def __init__(self, data: Dict[str, Any]):
        self.rating_key = str(data.get('rating_key'))
        self.title = data.get('title', '')
        self.media_type = data.get('media_type')
        self.added_at = data.get('added_at')
        # Handle both numeric file_size and formatted filesize
        if 'filesize' in data:
            self.filesize = data['filesize']  # Use setter to parse formatted string
        else:
            self.file_size = int(data.get('file_size') or 0)
        self.file = (data.get('file_path') or
                     (data.get('media_info', [{}])[0].get('parts', [{}])[0].get('file')))
        self.audience_rating = data.get('audience_rating')
        self.last_played = data.get('last_played')
        self.transcode_count = 0
        
        # Handle episode title fallback logic
        if self.media_type == 'episode' and not self.title:
            self.title = data.get('full_title', '').partition('-')[-1].lstrip()
        
        # Apply default title for non-episodes with empty titles
        if not self.title and self.media_type != 'episode':
            self.title = 'Unknown Title'
            
        # Set full_title after title is properly determined
        self.full_title = data.get('full_title', self.title)


# --- Action Classes (Integrated Logic) ---

class Action(ABC):
    """
    Abstract base class for all media management actions.
    
    This class defines the interface for all actions that can be performed
    on media items. Each action implements the execute method to perform
    its specific operation.
    
    Attributes:
        opts (argparse.Namespace): Command-line options and configuration
        reporter_log (List[str]): Log of actions performed for reporting
    
    Methods:
        execute: Perform the action on a list of items
        get_report: Retrieve the action log for reporting
    """
    def __init__(self, opts: argparse.Namespace):
        self.opts = opts
        self.reporter_log: List[str] = []


    def execute(self, items: List[Metadata]):
        """
        Execute the action on the given media items.
        
        Args:
            items (List[Metadata]): List of media items to process
        """
        pass

    def get_report(self) -> List[str]:
        """
        Retrieve the action log for reporting.
        
        Returns:
            List[str]: List of log messages from executed actions
        """
        return self.reporter_log


# --- Helper Functions ---
def get_metadata_from_file(file_path: str) -> Metadata:
    """Load metadata from a JSON file and return a Metadata instance.

    The file is expected to contain a JSON object compatible with the
    Metadata constructor (keys such as 'rating_key', 'title', 'file_size', etc.).

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the JSON cannot be decoded or does not contain a mapping.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Metadata file not found: {file_path}")
    with open(file_path, 'r', encoding='utf-8') as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("Metadata file does not contain a JSON object/dictionary")
    return Metadata(data)


class ListAction(Action):
    """
    List media items with detailed information.
    
    This action displays a formatted list of media items with comprehensive
    metadata including size, rating, and other details.
    """
    
    def execute(self, items: List[Metadata]):
        """
        Display a detailed list of media items.
        
        Args:
            items (List[Metadata]): List of media items to display
        """
        print(f"\n--- Found {len(items)} items matching criteria (Action: list) ---")
        if not items:
            return
    
        total_size = 0
        summary_lines = []
        for item in items:
            total_size += item.file_size
            size_str = item.filesize
            added_date = "N/A"
            if item.added_at:
                added_date = datetime.datetime.fromtimestamp(float(item.added_at)).strftime('%Y-%m-%d')
            line = f"  - {item.full_title} (Added: {added_date}, Size: {size_str}"
            if item.audience_rating:
                line += f", Rating: {item.audience_rating}"
            if item.transcode_count > 0:
                line += f", Transcodes: {item.transcode_count}"
            line += ")"
            print(line)
            summary_lines.append(line.strip())

        print(f"----------------------------------------------------------")
        print(f"Total Size of Found Items: {format_size(total_size)}")
        self.reporter_log.extend(summary_lines)
        self.reporter_log.insert(0, f"Found {len(items)} items to list with a total size of {format_size(total_size)}.")

class DeleteAction(Action):
    """
    Delete media items from Plex library.
    
    This action permanently removes media items from the Plex library.
    It includes safety checks for deletion permissions and provides detailed
    logging of deleted items.
    """
    def execute(self, items: List[Metadata]):
        """
        Delete media items from Plex.
        
        Args:
            items (List[Metadata]): List of media items to delete
        """
        print(f"\n--- Preparing to delete {len(items)} items (Action: delete) ---")
        if not items:
            return

        # Check Plex media deletion setting; if deletion is disabled and not
        # overridden, log and return (do not abort the entire process).
        setting = plex_server.settings.get('allowMediaDeletion')
        if setting and not getattr(setting, 'value', False) and not self.opts.toggleDeletion:
            logging.error("Plex media deletion is not enabled. Run with --toggleDeletion to override.")
            # Return early so library importers/tests don't exit the interpreter
            return

        deleted_count = 0
        deleted_size = 0
        for item in items:
            try:
                plex_item = plex_server.fetchItem(int(item.rating_key))
                print(f"  - Deleting: {plex_item.title} ({item.filesize})")
                plex_item.delete()
                deleted_count += 1
                deleted_size += item.file_size
                self.reporter_log.append(f"Deleted: {item.full_title}")
            except NotFound:
                logging.warning(f"Item with rating key {item.rating_key} not found in Plex. Might be already deleted.")
            except Exception as e:
                # Log network/API errors and continue with remaining items
                logging.error(f"Failed to delete {item.full_title} ({item.rating_key}): {e}")
                continue

        print(f"--- Successfully deleted {deleted_count} item(s). Total space freed: {format_size(deleted_size)} ---")
        if deleted_count > 0:
            self.reporter_log.insert(0, f"Deleted {deleted_count} items, freeing {format_size(deleted_size)} of space.")

class MoveAction(Action):
    """
    Move media files to a new directory.
    
    This action physically moves media files from their current location
    to a specified directory while maintaining the original filename.
    """
    def execute(self, items: List[Metadata]):
        """
        Move media files to a new directory.
        
        Args:
            items (List[Metadata]): List of media items to move
        """
        move_path = self.opts.actionOption.get('path', MOVE_PATH)
        if not move_path or not os.path.isdir(move_path):
            logging.error(f"Move path '{move_path}' is invalid or not specified. Use --actionOption path=/your/path")
            return

        print(f"\n--- Preparing to move {len(items)} files to '{move_path}' (Action: move) ---")
        if not items:
            return

        moved_count = 0
        moved_size = 0
        for item in items:
            if not item.file or not os.path.exists(item.file):
                logging.warning(f"File path for '{item.full_title}' not found or invalid. Skipping.")
                continue
            try:
                destination = os.path.join(move_path, os.path.basename(item.file))
                print(f"  - Moving: '{item.file}' to '{destination}'")
                shutil.move(item.file, destination)
                moved_count += 1
                moved_size += item.file_size
                self.reporter_log.append(f"Moved: {item.full_title} to {destination}")
            except Exception as e:
                logging.error(f"Failed to move {item.file}: {e}")

        print(f"--- Successfully moved {moved_count} file(s). Total size: {format_size(moved_size)} ---")
        if moved_count > 0:
            self.reporter_log.insert(0, f"Moved {moved_count} items ({format_size(moved_size)}) to {move_path}.")

class ArchiveAction(Action):
    """
    Archive media files into ZIP format and move archives.
    
    This action compresses media files into ZIP archives and moves them
    to a specified archive directory, freeing up space in the original location.
    """
    def execute(self, items: List[Metadata]):
        """
        Archive media files into ZIP format.
        
        Args:
            items (List[Metadata]): List of media items to archive
        """
        archive_path = self.opts.actionOption.get('path', ARCHIVE_PATH)
        if not archive_path or not os.path.isdir(archive_path):
            logging.error(f"Archive path '{archive_path}' is invalid or not specified. Use --actionOption path=/your/path")
            return

        print(f"\n--- Preparing to archive {len(items)} files to '{archive_path}' (Action: archive) ---")
        if not items:
            return

        archived_count = 0
        archived_size = 0
        for item in items:
            if not item.file or not os.path.exists(item.file):
                logging.warning(f"File path for '{item.full_title}' not found or invalid. Skipping.")
                continue
            try:
                base_name = os.path.splitext(os.path.basename(item.file))[0]
                zip_path = os.path.join(archive_path, f"{base_name}.zip")
                print(f"  - Archiving: '{item.file}' to '{zip_path}'")
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    zf.write(item.file, os.path.basename(item.file))
                os.remove(item.file)
                archived_count += 1
                archived_size += item.file_size
                self.reporter_log.append(f"Archived: {item.full_title} to {zip_path}")
            except Exception as e:
                logging.error(f"Failed to archive {item.file}: {e}")

        print(f"--- Successfully archived {archived_count} file(s). Original size: {format_size(archived_size)} ---")
        if archived_count > 0:
            self.reporter_log.insert(0, f"Archived {archived_count} items ({format_size(archived_size)}) to {archive_path}.")

class OptimizeAction(Action):
    """
    Optimize media items for mobile viewing.
    
    This action requests Plex to create optimized versions of media items,
    creating mobile-friendly versions with reduced file sizes.
    """
    
    def execute(self, items: List[Metadata]):
        """
        Request optimization for media items.
        
        Args:
            items (List[Metadata]): List of media items to optimize
        """
        print(f"\n--- Preparing to optimize {len(items)} items (Action: optimize) ---")
        if not items:
            return

        optimized_count = 0
        for item in items:
            try:
                plex_item = plex_server.fetchItem(int(item.rating_key))
                if any('Optimized for' in v.title for v in plex_item.versions):
                    print(f"  - Skipping: '{plex_item.title}' already has an optimized version.")
                    continue

                print(f"  - Optimizing: {plex_item.title}")
                optimize_options = OPTIMIZE_DEFAULT.copy()
                optimize_options.update(self.opts.actionOption)

                plex_item.optimize(**optimize_options)
                optimized_count += 1
                self.reporter_log.append(f"Optimization started for: {item.full_title}")
            except NotFound:
                logging.warning(f"Item with rating key {item.rating_key} not found in Plex. Skipping optimization.")
            except Exception as e:
                logging.error(f"Failed to optimize {item.full_title} ({item.rating_key}): {e}")

        print(f"--- Successfully requested optimization for {optimized_count} item(s) ---")
        if optimized_count > 0:
            self.reporter_log.insert(0, f"Requested optimization for {optimized_count} items.")


def get_items_from_library(library_id: int) -> List[Metadata]:
    """
    Fetch all media items from a specified library via Tautulli.
    
    Retrieves comprehensive metadata for all items in a given Plex library
    section using the Tautulli API. Handles API errors gracefully by returning
    an empty list if communication with Tautulli fails.
    
    Args:
        library_id (int): The Tautulli library/section ID
    
    Returns:
        List[Metadata]: List of Metadata objects representing all items in the library.
                       Returns empty list if API call fails.
    
    Example:
        >>> items = get_items_from_library(12345)
        >>> print(f"Found {len(items)} items in library")
    """
    logging.info(f"Fetching all media info for library ID: {library_id}")
    # Strict usage: call tautulli_api.get_library_media_info and expect a dict-like return
    if not tautulli_api:
        logging.error("Tautulli API client is not initialized.")
        return []
    try:
        # Pass integer section_id to match test expectations and tautulli client usage
        result = tautulli_api.get_library_media_info(section_id=int(library_id), length=5000)
        if isinstance(result, dict):
            raw_items = result.get('data', [])
        elif isinstance(result, list):
            raw_items = result
        else:
            raw_items = getattr(result, 'data', []) if hasattr(result, 'data') else []
        return [Metadata(item) for item in raw_items if item.get('rating_key')]
    except TautulliException as e:
        logging.error(f"Failed to get library media info from Tautulli: {e}")
        return []

def filter_by_date(items: List[Metadata], date_epoch: float) -> List[Metadata]:
    """
    Filter items to those added before a specific date.
    
    Filters a list of media items to include only those that were added to the
    library before the specified date.
    
    Args:
        items (List[Metadata]): List of media items to filter
        date_epoch (float): Unix timestamp cutoff date
    
    Returns:
        List[Metadata]: Filtered list of items added before the specified date
    
    Example:
        >>> cutoff = time.time() - (30 * 24 * 60 * 60)  # 30 days ago
        >>> old_items = filter_by_date(items, cutoff)
    """
    if not date_epoch:
        return items
    return [item for item in items if item.added_at and float(item.added_at) < date_epoch]

# --- Selector Functions ---

def get_watched_unwatched(items: List[Metadata], users: List[str], watched: bool) -> List[Metadata]:
    """
    Filter items based on watched/unwatched status for specific users.
    
    Filters media items based on whether specified Plex users have watched them.
    For 'watched=True', all specified users must have watched the item.
    For 'watched=False', none of the specified users can have watched it.
    
    Args:
        items (List[Metadata]): List of media items to filter
        users (List[str]): List of Plex usernames to check
        watched (bool): True for watched items, False for unwatched
    
    Returns:
        List[Metadata]: Filtered list of items matching the criteria
    
    Example:
        >>> watched_items = get_watched_unwatched(items, ['user1', 'user2'], True)
        >>> unwatched_items = get_watched_unwatched(items, ['user1'], False)
    """
    if not users:
        logging.warning("Watched/unwatched selector requires at least one user (--users).")
        return []

    logging.info(f"Filtering {len(items)} items by {'watched' if watched else 'unwatched'} status for users: {', '.join(users)}")
    # Collect user ids as strings for robust comparison with Tautulli history user_id
    user_ids = {str(u.id) for u in plex_server.myPlexAccount().users() if u.title in users}
    owner_id = plex_server.myPlexAccount().id
    if plex_server.myPlexAccount().title in users:
        user_ids.add(owner_id)

    matching_items = []
    for item in items:
        try:
            # Use string rating_key when calling Tautulli mocks/clients
            try:
                rk_str = str(item.rating_key)
            except Exception:
                logging.warning(f"Invalid rating_key for history lookup: {item.rating_key}")
                continue
            history = tautulli_api.get_history(rating_key=rk_str, length=5000).get('data', [])
            watched_by_user_ids = {str(h['user_id']) for h in history if h.get('watched_status') == 1}

            if watched:  # All specified users must have watched it
                if user_ids.issubset(watched_by_user_ids):
                    matching_items.append(item)
            else:  # Unwatched: no specified user can have watched it
                if not user_ids.intersection(watched_by_user_ids):
                    matching_items.append(item)
        except TautulliException as e:
            logging.error(f"Could not get history for item {item.rating_key}: {e}")
            continue

    return matching_items

def get_by_size(items: List[Metadata], op: Callable, size_bytes: int) -> List[Metadata]:
    """
    Filter items based on their file size using a comparison operator.
    
    Filters media items by comparing their file size against a threshold using
    the provided comparison operator.
    
    Args:
        items (List[Metadata]): List of media items to filter
        op (Callable): Comparison operator function (e.g., lambda x, y: x > y)
        size_bytes (int): Size threshold in bytes
    
    Returns:
        List[Metadata]: Filtered list of items matching the size criteria
    
    Example:
        >>> large_items = get_by_size(items, lambda x, y: x > y, parse_size("10GB"))
    """
    result = []
    for item in items:
        try:
            if item.file_size and op(item.file_size, size_bytes):
                result.append(item)
        except Exception:
            # Skip items that cause operator errors
            continue
    return result

def get_by_rating(items: List[Metadata], op: Callable, rating: float) -> List[Metadata]:
    """
    Filter items based on their audience rating.
    
    Filters media items by comparing their audience rating against a threshold
    using the provided comparison operator.
    
    Args:
        items (List[Metadata]): List of media items to filter
        op (Callable): Comparison operator function
        rating (float): Rating threshold
    
    Returns:
        List[Metadata]: Filtered list of items matching the rating criteria
    
    Example:
        >>> highly_rated = get_by_rating(items, lambda x, y: x >= y, 8.0)
    """
    return [item for item in items if item.audience_rating and op(float(item.audience_rating), rating)]

def get_by_last_played(items: List[Metadata], date_epoch: float) -> List[Metadata]:
    """
    Filter items to those last played before a specific date.
    
    Filters media items to include only those that were last played before
    the specified date.
    
    Args:
        items (List[Metadata]): List of media items to filter
        date_epoch (float): Unix timestamp cutoff date
    
    Returns:
        List[Metadata]: Filtered list of items last played before the date
    
    Example:
        >>> cutoff = time.time() - (90 * 24 * 60 * 60)  # 90 days ago
        >>> old_items = get_by_last_played(items, cutoff)
    """
    return [item for item in items if item.last_played and float(item.last_played) < date_epoch]

def get_by_transcodes(items: List[Metadata], op: Callable, transcode_count: int) -> List[Metadata]:
    """
    Filter items based on transcode frequency.
    
    Filters media items by comparing how many times they've been transcoded
    against a threshold using the provided comparison operator.
    
    Args:
        items (List[Metadata]): List of media items to filter
        op (Callable): Comparison operator function
        transcode_count (int): Transcode count threshold
    
    Returns:
        List[Metadata]: Filtered list of items matching the transcode criteria
    
    Example:
        >>> heavily_transcoded = get_by_transcodes(items, lambda x, y: x > y, 10)
    """
    matching_items = []
    if not tautulli_api:
        logging.error("Tautulli API not available for transcode filtering")
        return matching_items
        
    for item in items:
        try:
            try:
                rk_str = str(item.rating_key)
            except Exception:
                logging.warning(f"Invalid rating_key for transcode history lookup: {item.rating_key}")
                continue
            history = tautulli_api.get_history(rating_key=rk_str, transcode_decision='transcode').get('data', [])
            count = len(history)
            if op(count, transcode_count):
                item.transcode_count = count
                matching_items.append(item)
        except TautulliException as e:
            logging.error(f"Could not get history for item {item.rating_key}: {e}")
            continue
    return matching_items


# --- Main Execution ---

def main():
    """Main function to parse arguments and execute the script."""
    global plex_server, tautulli_api
    global PLEX_URL, PLEX_TOKEN, TAUTULLI_URL, TAUTULLI_APIKEY, VERIFY_SSL, MOVE_PATH, ARCHIVE_PATH

    action_map: Dict[str, Type[Action]] = {
        'list': ListAction,
        'delete': DeleteAction,
        'move': MoveAction,
        'archive': ArchiveAction,
        'optimize': OptimizeAction,
    }

    parser = argparse.ArgumentParser(
        description="A tool to manage your Plex media library using Tautulli data.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    # --- Core Arguments ---
    parser.add_argument('-c', '--config', default='config.json', help='Path to the configuration file (default: config.json).')
    parser.add_argument('--action', required=True, choices=action_map.keys(), help='Action to perform.')
    parser.add_argument('--select', required=True, choices=SELECTOR, help='Criteria for selecting media.')
    # --- Filtering Arguments ---
    parser.add_argument('--libraries', nargs='+', help='Names of the Plex libraries to scan (optional, defaults to all).')
    parser.add_argument('--users', nargs='+', help='Plex usernames to filter by for watched/unwatched status.')
    parser.add_argument('--date', help='Filter items added before YYYY-MM-DD or a number of days ago.')
    parser.add_argument('--selectValue', help='Operator and Value for size, rating, or transcode filtering (e.g., ">=_10GB", "<_6", ">_5").')
    parser.add_argument('--showName', help='Filter by a specific TV show name. Requires a TV library to be specified in --libraries if you have multiple.')
    parser.add_argument('--showID', help='Filter by a specific Tautulli rating key (media ID).')
    # --- Action-Specific Arguments ---
    parser.add_argument('--actionOption', type=lambda kv: (kv.split("=")[0], kv.split("=")[1]), action='append',
                        help='''Options for actions. Examples:
--action optimize --actionOption title="Optimized for TV"
--action move --actionOption path="/path/to/new/location"''')
    parser.add_argument('--notify', type=int, help='Tautulli Notification Agent ID to send a summary report.')
    parser.add_argument('--toggleDeletion', action='store_true', help='Forcefully enable Plex media deletion for this run.')
    # --- Logging ---
    parser.add_argument('--log', default='plex_media_manager.log', help='Path to the log file.')

    opts = parser.parse_args()
    opts.actionOption = dict(opts.actionOption) if opts.actionOption else {}

    # --- Setup Logging ---
    logging.basicConfig(filename=opts.log, level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s', filemode='w')
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    formatter = logging.Formatter('%(message)s')
    console.setFormatter(formatter)
    logging.getLogger('').addHandler(console)

    logging.info("Plex Media Manager - Initializing...")
    logging.debug(f"Command-line arguments: {opts}")

    # --- Load Configuration ---
    if not os.path.exists(opts.config):
        logging.error(f"Configuration file not found at '{opts.config}'")
        sys.exit(1)
    with open(opts.config) as f:
        config = json.load(f)

    PLEX_URL = config.get('plex', {}).get('url')
    PLEX_TOKEN = config.get('plex', {}).get('token')
    TAUTULLI_URL = config.get('tautulli', {}).get('url')
    TAUTULLI_APIKEY = config.get('tautulli', {}).get('apikey')
    VERIFY_SSL = config.get('general', {}).get('verify_ssl', False)
    MOVE_PATH = config.get('paths', {}).get('move')
    ARCHIVE_PATH = config.get('paths', {}).get('archive')

    if not all([PLEX_URL, PLEX_TOKEN, TAUTULLI_URL, TAUTULLI_APIKEY]):
        logging.error("Plex and Tautulli URLs and API keys must be set in the config file.")
        sys.exit(1)

    # Require tautulli to be installed for the script to operate correctly.
    if not TAUTULLI_AVAILABLE:
        logging.error("The 'tautulli' library is required but not available. Install it with 'pip install tautulli' and try again.")
        sys.exit(1)

    # --- Initialize API Connections ---
    try:
        # Create a requests Session and set SSL verification according to config
        import requests as _requests
        session = _requests.Session()
        session.verify = VERIFY_SSL
        # Ensure plexapi is available
        if not PLEXAPI_AVAILABLE:
            raise RuntimeError("plexapi is not available")
        plex_server = PlexServer(PLEX_URL, PLEX_TOKEN, session=session)

        # Instantiate tautulli RawAPI client strictly. This will fail fast if the
        # tautulli package isn't installed or if the constructor signature differs.
        if TAUTULLI_AVAILABLE:
            try:
                # Expect RawAPI to accept named args base_url and api_key
                tautulli_api = tautulli_client(base_url=TAUTULLI_URL, api_key=TAUTULLI_APIKEY)
            except Exception as ex:
                logging.error(f"Failed to instantiate tautulli RawAPI client: {ex}")
                sys.exit(1)
        else:
            logging.error("The 'tautulli' package is required but not available.")
            sys.exit(1)
        logging.info("Successfully initialized service clients (Plex & Tautulli).")

    # --- Preflight capability checks (fail-fast) ---
        missing = []
        # Plex required attributes
        for attr in ('settings', 'fetchItem', 'library', 'myPlexAccount'):
            if not hasattr(plex_server, attr):
                missing.append(f"Plex missing attribute: {attr}")
        # Tautulli required methods
        for attr in ('get_libraries', 'get_library_media_info', 'get_history', 'get_metadata', 'notify'):
            if not hasattr(tautulli_api, attr):
                missing.append(f"Tautulli missing attribute: {attr}")
        if missing:
            logging.error("Client capability check failed:\n" + "\n".join(missing))
            sys.exit(1)

        # Help the static analyzer: treat runtime clients as Any now that we've checked capabilities
        plex_server = cast(Any, plex_server)
        tautulli_api = cast(Any, tautulli_api)
    except Exception as e:
        logging.error(f"Failed to initialize service clients: {e}")
        sys.exit(1)

    # --- Prepare Filters ---
    date_epoch = None
    if opts.date:
        try:
            if opts.date.isdigit():
                delta = datetime.timedelta(days=int(opts.date))
                target_date = datetime.date.today() - delta
                date_epoch = time.mktime(target_date.timetuple())
            else:
                date_epoch = time.mktime(time.strptime(opts.date, "%Y-%m-%d"))
        except ValueError:
            logging.error("Invalid date format. Use YYYY-MM-DD or a number of days.")
            sys.exit(1)

    op, value = None, None
    if opts.selectValue:
        match = re.match(r'([><=]+)_(.+)', opts.selectValue)
        if match:
            op_str, value_str = match.groups()
            op = OPERATORS.get(op_str)
            value = value_str
        if not op:
            logging.error(f"Invalid operator in --selectValue. Use one of {list(OPERATORS.keys())}")
            sys.exit(1)

    # Ensure selectors that require an operator/value have them
    if opts.select in ['size', 'rating', 'transcoded'] and (op is None or value is None):
        logging.error(f"--select {opts.select} requires --selectValue with an operator and value (e.g. '>=_10GB').")
        sys.exit(1)

    # --- Gather Initial Item List ---
    all_items: List[Metadata] = []
    target_libraries: List[Library] = []
    try:
        # Expect tautulli_api.get_libraries() to return a list of library dicts
        all_tautulli_libs = {lib['section_name']: Library(lib) for lib in tautulli_api.get_libraries()}
    except TautulliException as e:
        logging.error(f"Could not fetch Tautulli libraries: {e}")
        sys.exit(1)

    # If --libraries is specified, use them. Otherwise, default to all.
    if opts.libraries:
        for lib_name in opts.libraries:
            if lib_name in all_tautulli_libs:
                target_libraries.append(all_tautulli_libs[lib_name])
            else:
                logging.warning(f"Library '{lib_name}' not found.")
    else:
        logging.info("No --libraries specified, defaulting to all libraries.")
        target_libraries = list(all_tautulli_libs.values())

    # Highest priority filters that define the initial list
    if opts.showID:
        try:
            meta = tautulli_api.get_metadata(opts.showID)
            if meta:
                all_items.append(Metadata(meta))
        except TautulliException as e:
            logging.error(f"Could not get metadata for show ID {opts.showID}: {e}")
    elif opts.showName:
        tv_library = next((lib for lib in target_libraries if lib.type == 'show'), None)
        if not tv_library:
            logging.error("--showName requires a TV library to be targeted. Specify one or ensure one exists.")
            sys.exit(1)

        logging.info(f"Searching for show '{opts.showName}' in library '{tv_library.title}'")
        try:
            plex_show = plex_server.library.section(tv_library.title).get(opts.showName)
            # Ensure section_id is passed as integer to match client/tests
            show_episodes = tautulli_api.get_library_media_info(section_id=int(tv_library.key), grandparent_rating_key=plex_show.ratingKey).get('data', [])
            all_items = [Metadata(ep) for ep in show_episodes]
        except NotFound:
            logging.error(f"Show '{opts.showName}' not found in Plex library '{tv_library.title}'.")
            sys.exit(1)
        except TautulliException as e:
            logging.error(f"Could not get show episodes from Tautulli: {e}")
            sys.exit(1)
    # If no specific show is targeted, gather from all targeted libraries
    else:
        if not target_libraries:
            logging.error("No libraries found or specified to scan.")
            sys.exit(1)
        for lib in target_libraries:
            if lib.key is None:
                logging.warning(f"Skipping library with no key: {lib.title}")
                continue
            all_items.extend(get_items_from_library(int(lib.key)))

    logging.info(f"Initial item count from all targeted libraries: {len(all_items)}")

    # --- Apply Selectors to filter the list ---
    final_list: List[Metadata] = []
    if opts.select == 'watched':
        final_list = get_watched_unwatched(all_items, opts.users, watched=True)
    elif opts.select == 'unwatched':
        final_list = get_watched_unwatched(all_items, opts.users, watched=False)
    elif opts.select == 'size':
        assert op is not None and value is not None
        final_list = get_by_size(all_items, op, parse_size(value))
    elif opts.select == 'rating':
        assert op is not None and value is not None
        final_list = get_by_rating(all_items, op, float(value))
    elif opts.select == 'transcoded':
        assert op is not None and value is not None
        final_list = get_by_transcodes(all_items, op, int(value))
    elif opts.select == 'lastPlayed':
        if not date_epoch:
            logging.error("--select lastPlayed requires the --date filter.")
            sys.exit(1)
        final_list = get_by_last_played(all_items, date_epoch)
    
    if opts.date and opts.select not in ['lastPlayed'] and date_epoch is not None:
        final_list = filter_by_date(final_list, date_epoch)

    # --- Execute Action ---
    ActionClass = action_map[opts.action]
    action_instance = ActionClass(opts)
    action_instance.execute(final_list)

    # --- Final Notification ---
    reporter_log = action_instance.get_report()
    if opts.notify and reporter_log:
        subject = f"Plex Media Manager Report: {opts.action.capitalize()}d {len(final_list)} Items"
        body = "\n".join(reporter_log)
        try:
            tautulli_api.notify(notifier_id=opts.notify, subject=subject, body=body)
            logging.info("Tautulli notification sent.")
        except TautulliException as e:
            logging.error(f"Failed to send Tautulli notification: {e}")
    elif opts.notify:
        logging.info("No actions were performed that required a notification.")

    logging.info("Plex Media Manager - Run Complete.")

if __name__ == '__main__':
    main()