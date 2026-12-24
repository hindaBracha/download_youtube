#!/usr/bin/env python3
"""
Simple playlist downloader for Windows - No Unicode issues
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

def run_command_with_output(cmd, timeout=600):
    """Run command and show real-time output"""
    print(f"Running command...")
    print("-" * 50)
    
    try:
        process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            text=True, 
            bufsize=1
        )
        
        output_lines = []
        while True:
            line = process.stdout.readline()
            if line:
                print(line.strip())  # Show progress
                output_lines.append(line.strip())
            elif process.poll() is not None:
                break
        
        return_code = process.wait()
        return return_code == 0, '\n'.join(output_lines)
        
    except Exception as e:
        print(f"Error: {e}")
        return False, str(e)

def create_playlist_folder(url):
    """Create folder for playlist"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"Playlist_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    playlist_folder = project_downloads / folder_name
    playlist_folder.mkdir(exist_ok=True)
    
    return playlist_folder

def try_download_method(method_name, cmd, folder):
    """Try a download method"""
    print(f"\nTrying {method_name}...")
    
    success, output = run_command_with_output(cmd)
    
    # Check results
    audio_files = list(folder.glob("*.mp3")) + list(folder.glob("*.m4a"))
    video_files = list(folder.glob("*.mp4")) + list(folder.glob("*.webm"))
    all_files = audio_files + video_files
    
    # Filter real files (>100KB)
    real_files = [f for f in all_files if f.stat().st_size > 100000]
    
    print(f"Result: {len(real_files)} files downloaded")
    
    return len(real_files) > 0, real_files

def main():
    print("PLAYLIST DOWNLOADER")
    print("Designed for YouTube playlists")
    print("=" * 40)
    
    # Get playlist URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("\nEnter YouTube PLAYLIST URL: ").strip()
    
    if not url:
        print("No URL provided!")
        return
    
    print(f"Target: {url}")
    
    # Create folder
    folder = create_playlist_folder(url)
    print(f"Download folder: {folder}")
    
    # Method 1: Audio extraction (most reliable for playlists)
    cmd1 = [
        sys.executable, "-m", "yt_dlp",
        "--format", "bestaudio",
        "--extract-audio", "--audio-format", "mp3", "--audio-quality", "128K",
        "--extractor-args", "youtube:player_client=android_music",
        "--output", str(folder / "%(playlist_index)02d - %(title)s.%(ext)s"),
        "--ignore-errors",
        "--no-warnings",
        url
    ]
    
    success, files = try_download_method("Audio Only (Most Reliable)", cmd1, folder)
    
    if success:
        print(f"\nSUCCESS! Downloaded {len(files)} audio files")
        total_size = sum(f.stat().st_size for f in files)
        
        for f in files:
            size = f.stat().st_size
            print(f"  {f.name} ({size:,} bytes)")
        
        print(f"\nTotal: {len(files)} files, {total_size/1024/1024:.1f} MB")
        print(f"Location: {folder}")
        
        # Create summary
        summary = f"""Playlist Download Report
========================
Time: {datetime.now()}
URL: {url}
Files: {len(files)}
Size: {total_size:,} bytes

Downloaded Files:
{chr(10).join(f.name for f in files)}
"""
        (folder / "summary.txt").write_text(summary, encoding='utf-8')
        return
    
    # Method 2: Video fallback
    cmd2 = [
        sys.executable, "-m", "yt_dlp", 
        "--format", "worst[height<=360]/worst",
        "--extractor-args", "youtube:player_client=android",
        "--output", str(folder / "%(playlist_index)02d - %(title)s.%(ext)s"),
        "--ignore-errors",
        "--no-warnings",
        url
    ]
    
    success, files = try_download_method("Low Quality Video", cmd2, folder)
    
    if success:
        print(f"\nSUCCESS! Downloaded {len(files)} video files")
        total_size = sum(f.stat().st_size for f in files)
        print(f"Total: {len(files)} files, {total_size/1024/1024:.1f} MB")
        print(f"Location: {folder}")
        return
    
    print("\nFAILED: No files downloaded")
    print("Try a different playlist or individual videos")
    
    # Clean up
    try:
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()
    except:
        pass

if __name__ == "__main__":
    main()