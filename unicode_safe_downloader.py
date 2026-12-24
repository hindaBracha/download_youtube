#!/usr/bin/env python3
"""
Unicode-safe YouTube downloader
Handles special characters and skips problematic songs
"""

import os
import sys
import subprocess
import re
from pathlib import Path
from datetime import datetime

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    try:
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'ignore')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'ignore')
    except:
        pass

def sanitize_filename(filename):
    """Remove problematic Unicode characters from filenames"""
    # Remove or replace problematic characters
    filename = re.sub(r'[^\x00-\x7F]+', '_', filename)  # Replace non-ASCII with underscore
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)   # Replace invalid filename chars
    filename = re.sub(r'_+', '_', filename)             # Replace multiple underscores with single
    filename = filename.strip('_. ')                     # Remove leading/trailing chars
    
    # Ensure filename isn't too long
    if len(filename) > 100:
        filename = filename[:100]
    
    return filename

def create_download_folder(url):
    """Create organized download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if "list=" in url or "playlist" in url.lower():
        folder_name = f"Playlist_{timestamp}"
    else:
        folder_name = f"Video_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def download_with_safe_encoding(url, folder):
    """Download with Unicode-safe settings"""
    
    # Safe output template with sanitized filenames
    safe_template = str(folder / "%(playlist_index)02d_%(title)s.%(ext)s")
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "bestaudio[ext=m4a]/bestaudio/worst[height<=480]/worst",
        "--extractor-args", "youtube:player_client=android_music,android",
        "--output", safe_template,
        "--ignore-errors",          # Skip individual failed videos
        "--no-warnings",
        "--retries", "5",
        "--restrict-filenames",     # Use only ASCII characters in filenames
        "--no-playlist",            # For testing individual videos first
        url
    ]
    
    # If it's a playlist, remove --no-playlist
    if "list=" in url or "playlist" in url.lower():
        cmd.remove("--no-playlist")
        cmd.extend(["--playlist-end", "50"])  # Limit to first 50 to avoid timeouts
    
    print("Starting safe download...")
    print("This version handles Unicode characters safely")
    
    try:
        # Use DEVNULL to avoid encoding issues with output
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            timeout=300,
            encoding='utf-8',
            errors='ignore'  # Ignore encoding errors
        )
        
        print("Download command completed")
        
        # Check what was downloaded
        downloaded_files = []
        for ext in ['.m4a', '.webm', '.mp4', '.mp3']:
            downloaded_files.extend(list(folder.glob(f"*{ext}")))
        
        # Filter real files (>50KB)
        real_files = [f for f in downloaded_files if f.stat().st_size > 50000]
        
        # Show safe output (ASCII only)
        safe_stdout = ''.join(c if ord(c) < 128 else '?' for c in result.stdout)
        safe_stderr = ''.join(c if ord(c) < 128 else '?' for c in result.stderr)
        
        return len(real_files) > 0, real_files, safe_stdout, safe_stderr
        
    except subprocess.TimeoutExpired:
        print("Download timed out - but some files may have been downloaded")
        # Still check for partial downloads
        downloaded_files = []
        for ext in ['.m4a', '.webm', '.mp4', '.mp3']:
            downloaded_files.extend(list(folder.glob(f"*{ext}")))
        real_files = [f for f in downloaded_files if f.stat().st_size > 50000]
        return len(real_files) > 0, real_files, "Timeout", "Timeout"
        
    except Exception as e:
        print(f"Download error: {str(e)}")
        return False, [], "", str(e)

def main():
    print("UNICODE-SAFE YOUTUBE DOWNLOADER")
    print("Handles special characters and skips problematic songs")
    print("=" * 50)
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        try:
            url = input("Enter YouTube URL: ").strip()
        except UnicodeDecodeError:
            url = input("Enter YouTube URL (ASCII only): ").strip()
    
    if not url:
        print("No URL provided")
        return
    
    print(f"Target URL: {url}")
    
    # Create folder
    folder = create_download_folder(url)
    print(f"Download folder: {folder}")
    
    # Download with safe encoding
    success, files, stdout, stderr = download_with_safe_encoding(url, folder)
    
    if success and files:
        print(f"\nSUCCESS! Downloaded {len(files)} files:")
        total_size = 0
        
        for file in files:
            size = file.stat().st_size
            total_size += size
            # Safe filename display
            safe_name = ''.join(c if ord(c) < 128 else '?' for c in file.name)
            print(f"  {safe_name} ({size:,} bytes)")
        
        # Create summary with safe encoding
        summary = f"""Download Report (Unicode-Safe)
===============================
Time: {datetime.now()}
URL: {url}
Files Downloaded: {len(files)}
Total Size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

Files:
{chr(10).join(''.join(c if ord(c) < 128 else '?' for c in f.name) for f in files)}

Location: {folder}

Note: Special characters in titles were replaced with safe characters.
"""
        
        try:
            (folder / "download_report.txt").write_text(summary, encoding='utf-8', errors='ignore')
        except:
            # Fallback to ASCII-only summary
            (folder / "download_report.txt").write_text(summary.encode('ascii', 'ignore').decode('ascii'))
        
        print(f"\nDownload Complete!")
        print(f"Files: {len(files)}")
        print(f"Size: {total_size/1024/1024:.1f} MB")
        print(f"Location: {folder}")
        print("Note: Special characters were replaced with safe characters")
        
    else:
        print("\nDownload failed or no files found")
        
        if "does not exist" in stderr:
            print("The playlist/video doesn't exist or is private")
        elif "blocked" in stderr.lower():
            print("Content is blocked in your region")
        else:
            print("Try a different URL or check your internet connection")
        
        # Clean up empty folder
        try:
            if folder.exists() and not any(folder.iterdir()):
                folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()