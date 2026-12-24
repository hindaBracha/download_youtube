#!/usr/bin/env python3
"""
Simple YouTube downloader that works
"""

import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

def install_yt_dlp():
    """Install yt-dlp if not available"""
    try:
        import yt_dlp
        return True
    except ImportError:
        print("Installing yt-dlp...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", "yt-dlp"], 
                              capture_output=True, text=True)
        return result.returncode == 0

def create_folder(url):
    """Create download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if "playlist" in url or "list=" in url:
        folder_name = f"YouTube_Playlist_{timestamp}"
    else:
        folder_name = f"YouTube_Video_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def download_with_yt_dlp(url, output_folder):
    """Download using yt-dlp with working config"""
    
    # Working configuration that bypasses most restrictions
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--no-warnings",
        "--ignore-errors",
        "--format", "worst[ext=mp4]/worst",
        "--output", str(output_folder / "%(title)s.%(ext)s"),
        "--extractor-args", "youtube:player_client=android",
        "--user-agent", "com.google.android.youtube/17.31.35",
        "--retries", "10",
        url
    ]
    
    print("Starting download...")
    print("Command:", " ".join(cmd))
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    print("STDOUT:")
    print(result.stdout)
    
    if result.stderr:
        print("STDERR:")
        print(result.stderr)
    
    return result.returncode == 0

def main():
    print("YouTube Downloader")
    print("=" * 30)
    
    # Install yt-dlp
    if not install_yt_dlp():
        print("Failed to install yt-dlp")
        return
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("Enter YouTube URL: ").strip()
    
    if not url:
        print("No URL provided")
        return
    
    # Create folder
    folder = create_folder(url)
    print(f"Download folder: {folder}")
    
    # Download
    success = download_with_yt_dlp(url, folder)
    
    # Check results
    downloaded_files = list(folder.glob("*.mp4")) + list(folder.glob("*.webm"))
    
    if downloaded_files:
        print(f"SUCCESS! Downloaded {len(downloaded_files)} files:")
        for file in downloaded_files:
            size = file.stat().st_size
            print(f"  - {file.name} ({size:,} bytes)")
        
        # Create summary
        summary = f"""Download Summary
Time: {datetime.now()}
URL: {url}
Files: {len(downloaded_files)}

Downloaded Files:
{chr(10).join(f'- {f.name}' for f in downloaded_files)}
"""
        (folder / "summary.txt").write_text(summary)
        print(f"Files saved to: {folder}")
        
    else:
        print("No files downloaded - check errors above")
        try:
            folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()