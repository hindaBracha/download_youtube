#!/usr/bin/env python3
"""
Ultimate YouTube Downloader with latest bypass methods
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

def create_folder(url):
    """Create organized download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if "playlist" in url.lower() or "list=" in url:
        folder_name = f"Playlist_{timestamp}"
    else:
        folder_name = f"Video_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def run_download_command(cmd, timeout=300):
    """Run download command with timeout"""
    try:
        print(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)

def check_downloaded_files(folder):
    """Check for successfully downloaded files"""
    video_extensions = ['.mp4', '.webm', '.mkv', '.avi', '.flv']
    audio_extensions = ['.mp3', '.m4a', '.aac', '.opus', '.ogg']
    
    all_files = []
    for ext in video_extensions + audio_extensions:
        all_files.extend(list(folder.glob(f"*{ext}")))
    
    # Filter out files smaller than 50KB (likely incomplete)
    valid_files = [f for f in all_files if f.stat().st_size > 50000]
    return valid_files

def try_download_method(method_name, cmd_args, folder, url):
    """Try a specific download method"""
    print(f"\n--- {method_name} ---")
    
    base_cmd = [sys.executable, "-m", "yt_dlp"]
    full_cmd = base_cmd + cmd_args + [url]
    
    code, stdout, stderr = run_download_command(full_cmd)
    
    print("STDOUT:", stdout[:300] + "..." if len(stdout) > 300 else stdout)
    if stderr and "WARNING" not in stderr:
        print("STDERR:", stderr[:300] + "..." if len(stderr) > 300 else stderr)
    
    files = check_downloaded_files(folder)
    success = len(files) > 0
    
    print(f"Result: {'SUCCESS' if success else 'FAILED'} - {len(files)} files")
    
    return success, files

def download_youtube_ultimate(url):
    """Ultimate YouTube download with multiple methods"""
    
    folder = create_folder(url)
    print(f"Download folder: {folder}")
    
    # Method configurations (in order of preference)
    methods = [
        ("Latest Android Mobile", [
            "--format", "best[height<=720]/best[height<=480]/worst[ext=mp4]/worst",
            "--extractor-args", "youtube:player_client=android_music,android_creator,android_vr,android_producer,android_testsuite,android",
            "--user-agent", "com.google.android.youtube/19.09.37 (Linux; U; Android 11) gzip",
            "--output", str(folder / "%(title)s.%(ext)s"),
            "--no-warnings", "--ignore-errors"
        ]),
        
        ("TV Client Bypass", [
            "--format", "best[height<=480]/worst",
            "--extractor-args", "youtube:player_client=tv_embedded",
            "--output", str(folder / "%(title)s.%(ext)s"),
            "--no-warnings", "--ignore-errors"
        ]),
        
        ("Audio Only (Safest)", [
            "--format", "bestaudio/best",
            "--extract-audio", "--audio-format", "mp3", "--audio-quality", "192K",
            "--extractor-args", "youtube:player_client=android_music",
            "--output", str(folder / "%(title)s.%(ext)s"),
            "--no-warnings", "--ignore-errors"
        ]),
        
        ("Web Embed Bypass", [
            "--format", "worst[ext=mp4]/worst",
            "--extractor-args", "youtube:player_client=web_embedded",
            "--output", str(folder / "%(title)s.%(ext)s"),
            "--no-warnings", "--ignore-errors"
        ]),
        
        ("Basic Fallback", [
            "--format", "(worst[ext=mp4]/worst)[filesize<100M]",
            "--output", str(folder / "%(title)s.%(ext)s"),
            "--no-warnings", "--ignore-errors", "--no-check-certificate"
        ])
    ]
    
    # Try each method
    for method_name, cmd_args in methods:
        success, files = try_download_method(method_name, cmd_args, folder, url)
        
        if success:
            return True, files, folder
        
        # Small delay between attempts
        time.sleep(2)
    
    return False, [], folder

def main():
    print("Ultimate YouTube Downloader")
    print("Using latest bypass methods")
    print("=" * 40)
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("\nEnter YouTube URL: ").strip()
    
    if not url:
        print("No URL provided!")
        return
    
    if "youtube.com" not in url and "youtu.be" not in url:
        print("Please provide a valid YouTube URL!")
        return
    
    print(f"Target URL: {url}")
    
    # Attempt download
    success, files, folder = download_youtube_ultimate(url)
    
    if success and files:
        print(f"\n{'='*50}")
        print(f"SUCCESS! Downloaded {len(files)} files:")
        print(f"{'='*50}")
        
        total_size = 0
        for file in files:
            size = file.stat().st_size
            total_size += size
            duration = "Unknown"
            print(f"  {file.name}")
            print(f"    Size: {size:,} bytes ({size/1024/1024:.1f} MB)")
            print()
        
        # Create detailed summary
        summary = f"""YouTube Download Report
========================

Download Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Source URL: {url}
Content Type: {'Playlist' if 'playlist' in url or 'list=' in url else 'Single Video'}
Files Downloaded: {len(files)}
Total Size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

Files:
{'='*50}
{chr(10).join(f'{i+1}. {f.name} ({f.stat().st_size:,} bytes)' for i, f in enumerate(files))}

Location: {folder}
"""
        
        summary_file = folder / "DOWNLOAD_REPORT.txt"
        summary_file.write_text(summary, encoding='utf-8')
        
        print(f"Download complete!")
        print(f"Location: {folder}")
        print(f"Total size: {total_size/1024/1024:.1f} MB")
        print(f"Report saved: {summary_file}")
        
    else:
        print(f"\n{'='*50}")
        print("DOWNLOAD FAILED")
        print(f"{'='*50}")
        print("All methods failed. Possible reasons:")
        print("• Geographic restrictions in your region")
        print("• Video is private, deleted, or age-restricted")
        print("• Copyright protection blocking downloads")
        print("• YouTube has updated their anti-bot measures")
        print("• Network connectivity issues")
        print("\nSuggestions:")
        print("• Try a different video or playlist")
        print("• Use a VPN to change location")
        print("• Try individual videos instead of playlists")
        print("• Check if the video plays normally in a browser")
        
        # Clean up empty folder
        try:
            if folder.exists() and not any(folder.iterdir()):
                folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()