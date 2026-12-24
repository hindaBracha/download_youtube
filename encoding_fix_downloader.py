#!/usr/bin/env python3
"""
YouTube downloader with complete encoding fix
Handles bytes vs string issues and radio playlists
"""

import os
import sys
import subprocess
import locale
from pathlib import Path
from datetime import datetime

# Set up proper encoding
if sys.platform == 'win32':
    # Force UTF-8 encoding on Windows
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    locale.setlocale(locale.LC_ALL, 'C')

def create_download_folder(url):
    """Create download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if "list=" in url or "playlist" in url.lower() or "radio" in url.lower():
        folder_name = f"Playlist_{timestamp}"
    else:
        folder_name = f"Video_{timestamp}"
    
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def download_with_encoding_fix(url, folder):
    """Download with proper encoding handling"""
    
    print(f"Downloading from: {url}")
    print(f"Folder: {folder}")
    
    # Method 1: Minimal config to avoid encoding issues
    cmd1 = [
        sys.executable, "-m", "yt_dlp",
        "--format", "bestaudio[ext=m4a]/worst[height<=360]",
        "--output", str(folder / "%(title).100s.%(ext)s"),  # Limit title length
        "--ignore-errors",
        "--no-warnings", 
        "--restrict-filenames",
        "--no-check-certificate",
        "--extractor-args", "youtube:player_client=android_music",
        "--encoding", "utf-8",
        url
    ]
    
    print("Trying Method 1: Basic audio download...")
    success = try_download_method(cmd1, folder)
    if success:
        return True
    
    # Method 2: Even simpler for radio playlists
    cmd2 = [
        sys.executable, "-m", "yt_dlp",
        "--format", "worst",
        "--output", str(folder / "song_%(playlist_index)02d.%(ext)s"),  # Simple numbering
        "--ignore-errors",
        "--no-warnings",
        "--restrict-filenames",
        "--playlist-items", "1:20",  # Limit to first 20 items
        "--extractor-args", "youtube:player_client=android",
        url
    ]
    
    print("Trying Method 2: Simple playlist download...")
    success = try_download_method(cmd2, folder)
    if success:
        return True
    
    # Method 3: Single video extraction (for radio URLs)
    single_url = url.split('&list=')[0] if '&list=' in url else url
    cmd3 = [
        sys.executable, "-m", "yt_dlp",
        "--format", "bestaudio/worst",
        "--output", str(folder / "audio.%(ext)s"),
        "--ignore-errors",
        "--no-warnings",
        "--restrict-filenames",
        single_url
    ]
    
    print("Trying Method 3: Single video from radio URL...")
    success = try_download_method(cmd3, folder)
    return success

def try_download_method(cmd, folder):
    """Try a download method with proper error handling"""
    
    try:
        # Set environment for UTF-8
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        env['LC_ALL'] = 'C.UTF-8'
        
        print("Running command...")
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=False,  # Handle as bytes first
            timeout=180,  # 3 minute timeout
            env=env
        )
        
        # Safely decode output
        try:
            stdout = result.stdout.decode('utf-8', errors='ignore')
            stderr = result.stderr.decode('utf-8', errors='ignore')
        except:
            stdout = str(result.stdout)
            stderr = str(result.stderr)
        
        print("Command output:", stdout[:200] + "..." if len(stdout) > 200 else stdout)
        
        if stderr and "ERROR" in stderr:
            print("Errors:", stderr[:200] + "..." if len(stderr) > 200 else stderr)
        
        # Check for downloaded files
        audio_files = list(folder.glob("*.m4a")) + list(folder.glob("*.mp3")) + list(folder.glob("*.webm"))
        video_files = list(folder.glob("*.mp4"))
        
        all_files = audio_files + video_files
        real_files = [f for f in all_files if f.stat().st_size > 100000]  # >100KB
        
        return len(real_files) > 0
        
    except subprocess.TimeoutExpired:
        print("Download timed out, but checking for partial downloads...")
        # Check if any files were downloaded
        all_files = list(folder.glob("*.*"))
        real_files = [f for f in all_files if f.stat().st_size > 100000]
        return len(real_files) > 0
        
    except Exception as e:
        print(f"Method failed: {e}")
        return False

def main():
    print("ENCODING-SAFE YOUTUBE DOWNLOADER")
    print("Fixes bytes vs string encoding issues")
    print("=" * 45)
    
    # Get URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("Enter YouTube URL: ").strip()
    
    if not url:
        print("No URL provided")
        return
    
    print(f"Target URL: {url}")
    
    # Create folder
    folder = create_download_folder(url)
    print(f"Download folder: {folder}")
    
    # Download with encoding fixes
    success = download_with_encoding_fix(url, folder)
    
    # Check results
    downloaded_files = []
    for ext in ['.m4a', '.mp3', '.webm', '.mp4']:
        downloaded_files.extend(list(folder.glob(f"*{ext}")))
    
    real_files = [f for f in downloaded_files if f.stat().st_size > 100000]
    
    if real_files:
        print(f"\nSUCCESS! Downloaded {len(real_files)} files:")
        total_size = 0
        
        for file in real_files:
            size = file.stat().st_size
            total_size += size
            # Safe display of filename
            try:
                print(f"  {file.name} ({size:,} bytes)")
            except UnicodeEncodeError:
                print(f"  [File with special characters] ({size:,} bytes)")
        
        # Create summary
        summary = f"""Download Report - Encoding Safe
===============================
Time: {datetime.now()}
URL: {url}
Files: {len(real_files)}
Total Size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

Location: {folder}
"""
        
        try:
            (folder / "report.txt").write_text(summary, encoding='utf-8', errors='ignore')
        except:
            (folder / "report.txt").write_bytes(summary.encode('ascii', errors='ignore'))
        
        print(f"\nDownload Complete!")
        print(f"Files: {len(real_files)}")
        print(f"Size: {total_size/1024/1024:.1f} MB")
        print(f"Location: {folder}")
        
    else:
        print("\nDownload failed - no usable files found")
        print("This could be due to:")
        print("- Radio playlist restrictions")
        print("- Geographic blocking")  
        print("- Copyright protection")
        print("- Network issues")
        
        # Clean up empty folder
        try:
            if not any(folder.iterdir()):
                folder.rmdir()
        except:
            pass

if __name__ == "__main__":
    main()