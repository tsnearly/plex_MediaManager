#!/usr/bin/env python3
"""
Test Media Configuration

Provides configuration and utilities for working with generated test media files.
Includes metadata generation and Plex library setup helpers.
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

class TestMediaConfig:
    """Configuration and metadata for test media files."""
    
    def __init__(self, base_path):
        self.base_path = Path(base_path)
        self.config_file = self.base_path / "test_media_config.json"
    
    def generate_metadata(self, media_files):
        """Generate realistic metadata for test media files."""
        metadata = []
        
        for i, file_info in enumerate(media_files):
            # Generate realistic timestamps
            added_date = datetime.now() - timedelta(days=random.randint(1, 365))
            last_played = None
            
            # Some files have been played
            if random.random() < 0.6:  # 60% have been played
                last_played = added_date + timedelta(days=random.randint(1, 30))
            
            # Generate ratings
            rating = None
            if random.random() < 0.4:  # 40% have ratings
                rating = round(random.uniform(1.0, 10.0), 1)
            
            # Generate watch status for different users
            users = ['testuser1', 'testuser2', 'testuser3', 'admin']
            watch_history = []
            
            for user in users:
                if random.random() < 0.3:  # 30% chance each user watched it
                    watched_status = 1 if random.random() < 0.8 else 0  # 80% fully watched
                    watch_history.append({
                        'user': user,
                        'watched_status': watched_status,
                        'date': (last_played or added_date).isoformat()
                    })
            
            file_metadata = {
                'rating_key': str(1000 + i),
                'title': self.extract_title(file_info),
                'full_title': self.extract_full_title(file_info),
                'media_type': file_info['type'],
                'file_path': file_info['path'],
                'file_size': file_info['size'],
                'added_at': int(added_date.timestamp()),
                'last_played': int(last_played.timestamp()) if last_played else None,
                'audience_rating': rating,
                'watch_history': watch_history,
                'transcode_count': random.randint(0, 5)
            }
            
            # Add show-specific metadata
            if file_info['type'] == 'episode':
                file_metadata.update({
                    'show_name': file_info['show'],
                    'season_number': file_info['season'],
                    'episode_number': file_info['episode']
                })
            
            metadata.append(file_metadata)
        
        return metadata
    
    def extract_title(self, file_info):
        """Extract title from file info."""
        if file_info['type'] == 'movie':
            return file_info['title']
        elif file_info['type'] == 'episode':
            return f"S{file_info['season']:02d}E{file_info['episode']:02d}"
        else:
            return Path(file_info['path']).stem
    
    def extract_full_title(self, file_info):
        """Extract full title from file info."""
        if file_info['type'] == 'movie':
            return f"{file_info['title']} ({file_info['year']})"
        elif file_info['type'] == 'episode':
            return f"{file_info['show']} - S{file_info['season']:02d}E{file_info['episode']:02d}"
        else:
            return Path(file_info['path']).name
    
    def save_config(self, media_data):
        """Save test media configuration to file."""
        # Generate metadata for all files
        all_files = media_data['movies'] + media_data['tv_shows'] + media_data['test_files']
        metadata = self.generate_metadata(all_files)
        
        config = {
            'generated_at': datetime.now().isoformat(),
            'base_path': media_data['base_path'],
            'summary': {
                'total_files': media_data['total_files'],
                'total_size': media_data['total_size'],
                'movies': len(media_data['movies']),
                'tv_episodes': len(media_data['tv_shows']),
                'test_files': len(media_data['test_files'])
            },
            'files': all_files,
            'metadata': metadata,
            'test_scenarios': self.generate_test_scenarios(metadata)
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"Test media configuration saved to: {self.config_file}")
        return config
    
    def generate_test_scenarios(self, metadata):
        """Generate test scenarios for different filtering conditions."""
        scenarios = {
            'size_filtering': {
                'small_files': [m for m in metadata if m['file_size'] < 1_000_000_000],  # < 1GB
                'large_files': [m for m in metadata if m['file_size'] > 5_000_000_000],  # > 5GB
                'medium_files': [m for m in metadata if 1_000_000_000 <= m['file_size'] <= 5_000_000_000]
            },
            'rating_filtering': {
                'highly_rated': [m for m in metadata if m['audience_rating'] and m['audience_rating'] >= 8.0],
                'poorly_rated': [m for m in metadata if m['audience_rating'] and m['audience_rating'] <= 4.0],
                'unrated': [m for m in metadata if not m['audience_rating']]
            },
            'watch_status': {
                'fully_watched': [m for m in metadata if any(h['watched_status'] == 1 for h in m['watch_history'])],
                'partially_watched': [m for m in metadata if any(h['watched_status'] == 0 for h in m['watch_history'])],
                'unwatched': [m for m in metadata if not m['watch_history']]
            },
            'date_filtering': {
                'recent': [m for m in metadata if m['added_at'] > (datetime.now() - timedelta(days=30)).timestamp()],
                'old': [m for m in metadata if m['added_at'] < (datetime.now() - timedelta(days=180)).timestamp()]
            },
            'transcode_filtering': {
                'heavily_transcoded': [m for m in metadata if m['transcode_count'] > 3],
                'never_transcoded': [m for m in metadata if m['transcode_count'] == 0]
            }
        }
        
        # Add counts for easy reference
        for category, subcategories in scenarios.items():
            for subcat, items in subcategories.items():
                scenarios[category][f"{subcat}_count"] = len(items)
        
        return scenarios
    
    def load_config(self):
        """Load existing test media configuration."""
        if not self.config_file.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_file}")
        
        with open(self.config_file, 'r') as f:
            return json.load(f)
    
    def get_test_library_config(self, plex_url, plex_token):
        """Generate Plex library configuration for test server."""
        return {
            "plex": {
                "url": plex_url,
                "token": plex_token
            },
            "test_libraries": {
                "movies": str(self.base_path / "Movies"),
                "tv_shows": str(self.base_path / "TV Shows"),
                "test_files": str(self.base_path / "Test Files")
            },
            "safety_checks": {
                "require_test_prefix": True,
                "allowed_paths": [str(self.base_path)],
                "forbidden_operations": ["delete_from_production"]
            }
        }


def main():
    """Configure test media setup."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Configure test media files")
    parser.add_argument('path', help='Path to generated test media')
    parser.add_argument('--plex-url', help='Test Plex server URL')
    parser.add_argument('--plex-token', help='Test Plex server token')
    
    args = parser.parse_args()
    
    config_manager = TestMediaConfig(args.path)
    
    # Load the generated media data
    from generate_test_media import TestMediaGenerator
    generator = TestMediaGenerator(args.path)
    
    # This would typically load from the generator's output
    print("To use this, first run generate_test_media.py to create files,")
    print("then use this script to generate metadata and test scenarios.")


if __name__ == '__main__':
    main()