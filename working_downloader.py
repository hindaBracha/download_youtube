#!/usr/bin/env python3
"""
Working YouTube downloader with multiple bypass methods
"""

import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

def run_command(cmd):
    """Run command and return success, stdout, stderr"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def create_folder(url):
    """Create download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if "playlist" in url or "list=" in url:
        folder_name = f"Playlist_{timestamp}"
    else:
        folder_name = f"Video_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def try_download_method(method_name, cmd, folder):
    """Try a download method"""
    print(f"\nTrying {method_name}...")
    print(f"Command: {cmd}")
    
    success, stdout, stderr = run_command(cmd)
    
    print("Output:", stdout[:500])
    if stderr:
        print("Errors:", stderr[:500])
    
    # Check for actual video files
    video_files = []
    for ext in ['.mp4', '.webm', '.mkv', '.avi', '.m4a', '.mp3']:
        video_files.extend(list(folder.glob(f"*{ext}")))
    
    # Filter out tiny files (likely not real videos)
    real_files = [f for f in video_files if f.stat().st_size > 100000]  # > 100KB
    
    return len(real_files) > 0, real_files

def download_youtube(url):
    """Download YouTube content with multiple methods"""
    
    folder = create_folder(url)
    print(f"Download folder: {folder}")
    
    # Method 1: Android client bypass
    cmd1 = f'py -m yt_dlp --format "best[height<=720]/best[height<=480]/worst" --extractor-args "youtube:player_client=android" --output "{folder}/%(title)s.%(ext)s" "{url}"'
    
    success, files = try_download_method("Android Client", cmd1, folder)
    if success:
        return True, files, folder
    
    # Method 2: iOS client
    cmd2 = f'py -m yt_dlp --format "best[height<=480]/worst" --extractor-args "youtube:player_client=ios" --output "{folder}/%(title)s.%(ext)s" "{url}"'
    
    success, files = try_download_method("iOS Client", cmd2, folder)
    if success:
        return True, files, folder
    
    # Method 3: Audio only
    cmd3 = f'py -m yt_dlp --extract-audio --audio-format mp3 --audio-quality 192K --output "{folder}/%(title)s.%(ext)s" "{url}"'
    
    success, files = try_download_method("Audio Only", cmd3, folder)
    if success:
        return True, files, folder
    
    # Method 4: Basic download
    cmd4 = f'py -m yt_dlp --format "worst/best" --output "{folder}/%(title)s.%(ext)s" "{url}"'
    
    success, files = try_download_method("Basic Download", cmd4, folder)
    if success:
        return True, files, folder
    
    # Method 5: YouTube-dl as fallback
    cmd5 = f'youtube-dl --format "worst" --output "{folder}/%(title)s.%(ext)s" "{url}"'
    
    success, files = try_download_method("YouTube-dl Fallback", cmd5, folder)
    if success:
        return True, files, folder
    
    return False, [], folder

def main():
    print("YouTube Downloader - Multi-Method Edition")
    print("=" * 50)
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("Enter YouTube URL: ").strip()
    
    if not url:
        print("No URL provided")
        return
    
    if "youtube.com" not in url and "youtu.be" not in url:
        print("Please provide a valid YouTube URL")
        return
    
    # Try to download
    success, files, folder = download_youtube(url)
    
    if success and files:
        print(f"\nSUCCESS! Downloaded {len(files)} files:")
        total_size = 0
        
        for file in files:
            size = file.stat().st_size
            total_size += size
            print(f"  - {file.name} ({size:,} bytes)")
        
        # Create summary
        summary = f"""Download Summary
================
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
URL: {url}
Files Downloaded: {len(files)}
Total Size: {total_size:,} bytes

Files:
{chr(10).join(f'- {f.name} ({f.stat().st_size:,} bytes)' for f in files)}
"""
        
        summary_file = folder / "download_summary.txt"
        summary_file.write_text(summary, encoding='utf-8')
        
        print(f"\nFiles saved to: {folder}")
        print(f"Summary: {summary_file}")
        print(f"Total size: {total_size:,} bytes")
        
    else:
        print(f"\nFAILED: No files were downloaded")
        print("This could be due to:")
        print("- Geographic restrictions")
        print("- Private/deleted videos")
        print("- Age restrictions")
        print("- Copyright blocks")
        print("- YouTube API changes")
        
        # Clean up empty folder
        try:
            if folder.exists():
                folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()