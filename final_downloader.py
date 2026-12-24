#!/usr/bin/env python3
"""
Final working YouTube downloader
Handles both single videos and playlists
"""

import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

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

def download_content(url, folder):
    """Download with proven working method"""
    
    # Working configuration
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "bestaudio/worst[height<=480]/worst",
        "--extractor-args", "youtube:player_client=android_music,android",
        "--output", str(folder / "%(title)s.%(ext)s"),
        "--ignore-errors",
        "--no-warnings",
        "--retries", "5",
        url
    ]
    
    print("Starting download...")
    print("Command:", " ".join(cmd))
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        # Check results
        downloaded_files = []
        for ext in ['.webm', '.mp4', '.m4a', '.mp3']:
            downloaded_files.extend(list(folder.glob(f"*{ext}")))
        
        # Filter real files
        real_files = [f for f in downloaded_files if f.stat().st_size > 50000]
        
        return len(real_files) > 0, real_files, result.stdout, result.stderr
        
    except subprocess.TimeoutExpired:
        return False, [], "", "Download timed out"
    except Exception as e:
        return False, [], "", str(e)

def main():
    print("FINAL YOUTUBE DOWNLOADER")
    print("=" * 30)
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("Enter YouTube URL: ").strip()
    
    if not url:
        print("No URL provided")
        return
    
    # Create folder
    folder = create_download_folder(url)
    print(f"Download folder: {folder}")
    
    # Download
    success, files, stdout, stderr = download_content(url, folder)
    
    if success and files:
        print(f"\nSUCCESS! Downloaded {len(files)} files:")
        total_size = 0
        
        for file in files:
            size = file.stat().st_size
            total_size += size
            print(f"  {file.name} ({size:,} bytes)")
        
        # Create summary
        summary = f"""Download Report
==============
Time: {datetime.now()}
URL: {url}
Files: {len(files)}
Total Size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

Files:
{chr(10).join(f.name for f in files)}

Folder: {folder}
"""
        
        (folder / "summary.txt").write_text(summary, encoding='utf-8')
        
        print(f"\nTotal: {len(files)} files, {total_size/1024/1024:.1f} MB")
        print(f"Location: {folder}")
        
    else:
        print("\nDownload failed")
        if stderr:
            print("Error:", stderr[:200])
        
        # Clean up
        try:
            if folder.exists() and not any(folder.iterdir()):
                folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()