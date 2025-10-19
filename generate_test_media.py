#!/usr/bin/env python3
"""
Test Media File Generator

Creates realistic fake media files for Plex Media Manager testing.
Uses real-world naming conventions and file sizes for comprehensive testing.
"""

import os
import random
import tempfile
from pathlib import Path

class TestMediaGenerator:
    """Generate fake media files with realistic names and sizes."""
    
    def __init__(self, base_path=None):
        self.base_path = Path(base_path) if base_path else Path(tempfile.mkdtemp(prefix="plex_test_"))
        self.movies_path = self.base_path / "Movies"
        self.tv_path = self.base_path / "TV Shows"
        
        # Create directory structure
        self.movies_path.mkdir(parents=True, exist_ok=True)
        self.tv_path.mkdir(parents=True, exist_ok=True)
        
        # Realistic file sizes (in bytes)
        self.size_ranges = {
            'small': (500_000_000, 1_500_000_000),      # 500MB - 1.5GB
            'medium': (1_500_000_000, 4_000_000_000),   # 1.5GB - 4GB  
            'large': (4_000_000_000, 8_000_000_000),    # 4GB - 8GB
            'huge': (8_000_000_000, 15_000_000_000),    # 8GB - 15GB
        }
    
    def create_fake_file(self, filepath, size_bytes):
        """Create a fake file with specified size."""
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        # Create sparse file for efficiency
        with open(filepath, 'wb') as f:
            f.seek(size_bytes - 1)
            f.write(b'\0')
        
        return filepath
    
    def generate_movies(self, count=20):
        """Generate fake movie files with realistic naming."""
        movies = [
            ("The Matrix", 1999, "Action"),
            ("Inception", 2010, "Sci-Fi"),
            ("The Godfather", 1972, "Crime"),
            ("Pulp Fiction", 1994, "Crime"),
            ("The Dark Knight", 2008, "Action"),
            ("Forrest Gump", 1994, "Drama"),
            ("The Shawshank Redemption", 1994, "Drama"),
            ("Goodfellas", 1990, "Crime"),
            ("The Lord of the Rings The Fellowship of the Ring", 2001, "Fantasy"),
            ("Star Wars Episode IV A New Hope", 1977, "Sci-Fi"),
            ("Casablanca", 1942, "Romance"),
            ("Citizen Kane", 1941, "Drama"),
            ("Vertigo", 1958, "Thriller"),
            ("Psycho", 1960, "Horror"),
            ("Singin in the Rain", 1952, "Musical"),
            ("Gone with the Wind", 1939, "Romance"),
            ("Lawrence of Arabia", 1962, "Adventure"),
            ("Schindlers List", 1993, "Drama"),
            ("On the Waterfront", 1954, "Drama"),
            ("Sunset Boulevard", 1950, "Drama"),
        ]
        
        created_files = []
        
        for i, (title, year, genre) in enumerate(movies[:count]):
            # Various naming conventions
            naming_styles = [
                f"{title} ({year})",
                f"{title}.{year}",
                f"{title} {year}",
                f"{title} ({year}) [1080p]",
                f"{title} ({year}) - {genre}",
            ]
            
            folder_name = random.choice(naming_styles)
            movie_folder = self.movies_path / folder_name
            
            # File extensions and quality indicators
            extensions = ['.mkv', '.mp4', '.avi', '.m4v']
            qualities = ['', ' - 1080p', ' - 720p', ' - 4K', ' - BluRay', ' - WEB-DL']
            
            filename = f"{title} ({year}){random.choice(qualities)}{random.choice(extensions)}"
            filepath = movie_folder / filename
            
            # Assign realistic file sizes based on quality
            if '4K' in filename:
                size_category = 'huge'
            elif '1080p' in filename or 'BluRay' in filename:
                size_category = 'large'
            elif '720p' in filename:
                size_category = 'medium'
            else:
                size_category = random.choice(['small', 'medium', 'large'])
            
            size_range = self.size_ranges[size_category]
            file_size = random.randint(*size_range)
            
            created_file = self.create_fake_file(filepath, file_size)
            created_files.append({
                'path': str(created_file),
                'title': title,
                'year': year,
                'genre': genre,
                'size': file_size,
                'type': 'movie'
            })
        
        return created_files
    
    def generate_tv_shows(self, show_count=5, episodes_per_season=10, seasons_per_show=3):
        """Generate fake TV show files with realistic naming."""
        shows = [
            ("Breaking Bad", 2008, "Crime"),
            ("The Office", 2005, "Comedy"), 
            ("Game of Thrones", 2011, "Fantasy"),
            ("Friends", 1994, "Comedy"),
            ("The Sopranos", 1999, "Crime"),
            ("Lost", 2004, "Mystery"),
            ("The Wire", 2002, "Crime"),
            ("Mad Men", 2007, "Drama"),
            ("Stranger Things", 2016, "Sci-Fi"),
            ("The Crown", 2016, "Drama"),
        ]
        
        created_files = []
        
        for show_title, start_year, genre in shows[:show_count]:
            show_folder = self.tv_path / show_title
            
            for season in range(1, seasons_per_show + 1):
                season_folder = show_folder / f"Season {season:02d}"
                
                for episode in range(1, episodes_per_season + 1):
                    # Various TV naming conventions
                    naming_styles = [
                        f"{show_title} - S{season:02d}E{episode:02d}",
                        f"{show_title} S{season:02d}E{episode:02d}",
                        f"{show_title}.S{season:02d}E{episode:02d}",
                        f"{show_title} - {season}x{episode:02d}",
                    ]
                    
                    base_name = random.choice(naming_styles)
                    
                    # Add episode titles sometimes
                    if random.random() < 0.7:  # 70% chance of episode title
                        episode_titles = [
                            "Pilot", "The One Where", "Chapter One", "Episode Title",
                            "The Beginning", "New Beginnings", "The End", "Finale",
                            "Part One", "The Return", "Revelations", "Secrets"
                        ]
                        episode_title = random.choice(episode_titles)
                        if random.random() < 0.5:
                            episode_title += f" {random.randint(1, 20)}"
                        base_name += f" - {episode_title}"
                    
                    # Quality and format variations
                    qualities = ['', ' - 1080p', ' - 720p', ' - HDTV', ' - WEB-DL']
                    extensions = ['.mkv', '.mp4', '.avi']
                    
                    filename = f"{base_name}{random.choice(qualities)}{random.choice(extensions)}"
                    filepath = season_folder / filename
                    
                    # TV episodes are generally smaller than movies
                    size_category = random.choice(['small', 'medium'])
                    if '1080p' in filename:
                        size_category = 'medium'
                    
                    size_range = self.size_ranges[size_category]
                    file_size = random.randint(*size_range)
                    
                    created_file = self.create_fake_file(filepath, file_size)
                    created_files.append({
                        'path': str(created_file),
                        'show': show_title,
                        'season': season,
                        'episode': episode,
                        'genre': genre,
                        'size': file_size,
                        'type': 'episode'
                    })
        
        return created_files
    
    def generate_mixed_quality_files(self):
        """Generate files with specific sizes for testing size filtering."""
        test_files = []
        
        # Specific sizes for boundary testing
        test_sizes = [
            (1023, "tiny.mp4"),                    # Just under 1KB
            (1024, "exactly_1kb.mp4"),             # Exactly 1KB  
            (1048575, "just_under_1mb.mp4"),       # Just under 1MB
            (1048576, "exactly_1mb.mp4"),          # Exactly 1MB
            (1073741823, "just_under_1gb.mp4"),    # Just under 1GB
            (1073741824, "exactly_1gb.mp4"),       # Exactly 1GB
            (5000000000, "5gb_file.mkv"),          # 5GB
            (10000000000, "10gb_file.mkv"),        # 10GB
        ]
        
        test_folder = self.base_path / "Test Files"
        
        for size, filename in test_sizes:
            filepath = test_folder / filename
            created_file = self.create_fake_file(filepath, size)
            test_files.append({
                'path': str(created_file),
                'size': size,
                'type': 'test_file'
            })
        
        return test_files
    
    def generate_all(self, movie_count=20, show_count=5):
        """Generate complete test media library."""
        print(f"Creating test media library at: {self.base_path}")
        
        movies = self.generate_movies(movie_count)
        tv_shows = self.generate_tv_shows(show_count)
        test_files = self.generate_mixed_quality_files()
        
        all_files = movies + tv_shows + test_files
        
        print(f"Created {len(movies)} movies")
        print(f"Created {len(tv_shows)} TV episodes") 
        print(f"Created {len(test_files)} test files")
        print(f"Total: {len(all_files)} files")
        
        # Calculate total size
        total_size = sum(f['size'] for f in all_files)
        print(f"Total size: {self.format_size(total_size)}")
        
        return {
            'base_path': str(self.base_path),
            'movies': movies,
            'tv_shows': tv_shows,
            'test_files': test_files,
            'total_files': len(all_files),
            'total_size': total_size
        }
    
    def format_size(self, size_bytes):
        """Format file size for display."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"
    
    def cleanup(self):
        """Remove all generated test files."""
        import shutil
        if self.base_path.exists():
            shutil.rmtree(self.base_path)
            print(f"Cleaned up test files at: {self.base_path}")


def main():
    """Generate test media files."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate fake media files for testing")
    parser.add_argument('--path', help='Base path for test files (default: temp directory)')
    parser.add_argument('--movies', type=int, default=20, help='Number of movies to generate')
    parser.add_argument('--shows', type=int, default=5, help='Number of TV shows to generate')
    parser.add_argument('--cleanup', action='store_true', help='Clean up existing test files')
    
    args = parser.parse_args()
    
    generator = TestMediaGenerator(args.path)
    
    if args.cleanup:
        generator.cleanup()
        return
    
    result = generator.generate_all(args.movies, args.shows)
    
    print(f"\nTest media library created successfully!")
    print(f"Path: {result['base_path']}")
    print(f"Import this path into your test Plex server.")


if __name__ == '__main__':
    main()