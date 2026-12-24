#!/usr/bin/env python3
"""
Fast YouTube downloader with encoding fixes
Handles radio playlists by extracting single videos
"""

import os
import sys
import subprocess
import re
from pathlib import Path
from datetime import datetime

def extract_video_id(url):
    """Extract video ID and create single video URL"""
    # Extract video ID from various YouTube URL formats
    patterns = [
        r'watch\?v=([^&]+)',
        r'youtu\.be/([^?&]+)',
        r'embed/([^?&]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            video_id = match.group(1)
            return f"https://www.youtube.com/watch?v={video_id}"
    
    return url  # Return original if no pattern matches

def create_download_folder(url):
    """Create download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"Download_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def fast_download(url, folder):
    """Fast download with minimal config"""
    
    # If it's a radio/playlist URL, extract single video
    if "list=" in url or "radio" in url.lower():
        single_url = extract_video_id(url)
        print(f"Converted radio URL to single video: {single_url}")
        url = single_url
    
    # Ultra-simple command to avoid encoding issues
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "worst",  # Fastest download
        "--output", str(folder / "download.%(ext)s"),  # Simple filename
        "--no-warnings",
        "--ignore-errors",
        url
    ]
    
    print("Starting fast download...")
    print("Command:", " ".join(cmd))
    
    try:
        # Run with minimal environment
        result = subprocess.run(
            cmd,
            timeout=60,  # 1 minute max
            capture_output=True,
            text=True,
            errors='ignore'
        )
        
        print("STDOUT:", result.stdout[:300])
        if result.stderr:
            print("STDERR:", result.stderr[:300])
        
        # Check results
        downloaded_files = list(folder.glob("*.*"))
        real_files = [f for f in downloaded_files if f.suffix in ['.mp4', '.webm', '.m4a', '.mp3'] and f.stat().st_size > 50000]
        
        return len(real_files) > 0, real_files
        
    except subprocess.TimeoutExpired:
        print("Download timed out")
        return False, []
    except Exception as e:
        print(f"Download failed: {e}")
        return False, []

def main():
    print("FAST YOUTUBE DOWNLOADER")
    print("Quick downloads with encoding fixes")
    print("=" * 35)
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("Enter YouTube URL: ").strip()
    
    if not url:
        print("No URL provided")
        return
    
    print(f"Original URL: {url}")
    
    # Create folder
    folder = create_download_folder(url)
    print(f"Download folder: {folder}")
    
    # Fast download
    success, files = fast_download(url, folder)
    
    if success and files:
        print(f"\nSUCCESS! Downloaded {len(files)} file(s):")
        total_size = 0
        
        for file in files:
            size = file.stat().st_size
            total_size += size
            print(f"  {file.name} ({size:,} bytes)")
        
        print(f"\nTotal: {total_size/1024/1024:.1f} MB")
        print(f"Location: {folder}")
        
        # Quick summary
        (folder / "info.txt").write_text(f"Downloaded from: {url}\nFiles: {len(files)}\nTime: {datetime.now()}")
        
    else:
        print("\nDownload failed")
        
        # Try alternative approach - direct video extraction
        print("Trying alternative method...")
        alt_url = extract_video_id(url)
        if alt_url != url:
            print(f"Trying direct video URL: {alt_url}")
            success, files = fast_download(alt_url, folder)
            
            if success and files:
                print("Alternative method worked!")
                return
        
        print("All methods failed. Possible reasons:")
        print("- Geographic restrictions")
        print("- Private/deleted video")
        print("- Network issues")
        print("- YouTube API changes")
        
        # Clean up
        try:
            if folder.exists() and not any(folder.iterdir()):
                folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()