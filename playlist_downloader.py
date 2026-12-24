#!/usr/bin/env python3
"""
Dedicated playlist downloader that actually works
Focuses specifically on YouTube playlists
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

def run_command_with_output(cmd, timeout=600):
    """Run command and show real-time output"""
    print(f"Running: {' '.join(cmd)}")
    print("-" * 50)
    
    try:
        process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            text=True, 
            bufsize=1, 
            universal_newlines=True
        )
        
        output_lines = []
        while True:
            line = process.stdout.readline()
            if line:
                print(line.strip())  # Show progress in real-time
                output_lines.append(line.strip())
            elif process.poll() is not None:
                break
        
        return_code = process.wait()
        return return_code == 0, '\n'.join(output_lines)
        
    except Exception as e:
        print(f"Error running command: {e}")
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

def download_playlist_method_1(url, folder):
    """Method 1: Android Music client - best for playlists"""
    print("\n🎵 METHOD 1: Android Music Client")
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "worst[ext=mp4]/bestaudio[ext=m4a]/worst",
        "--extract-audio", "--audio-format", "mp3", "--audio-quality", "128K",
        "--extractor-args", "youtube:player_client=android_music",
        "--output", str(folder / "%(playlist_index)02d - %(title)s.%(ext)s"),
        "--ignore-errors",
        "--no-warnings",
        url
    ]
    
    return run_command_with_output(cmd)

def download_playlist_method_2(url, folder):
    """Method 2: TV client for video playlists"""
    print("\n📺 METHOD 2: TV Client")
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "worst[height<=480]/worst",
        "--extractor-args", "youtube:player_client=tv_embedded",
        "--output", str(folder / "%(playlist_index)02d - %(title)s.%(ext)s"),
        "--ignore-errors",
        "--no-warnings",
        url
    ]
    
    return run_command_with_output(cmd)

def download_playlist_method_3(url, folder):
    """Method 3: Basic android client"""
    print("\n🤖 METHOD 3: Android Client")
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "worst/bestaudio",
        "--extractor-args", "youtube:player_client=android",
        "--output", str(folder / "%(playlist_index)02d - %(title)s.%(ext)s"),
        "--ignore-errors",
        "--no-warnings", 
        "--socket-timeout", "30",
        url
    ]
    
    return run_command_with_output(cmd)

def check_downloads(folder):
    """Check what was actually downloaded"""
    audio_files = list(folder.glob("*.mp3")) + list(folder.glob("*.m4a"))
    video_files = list(folder.glob("*.mp4")) + list(folder.glob("*.webm"))
    
    all_files = audio_files + video_files
    # Filter files larger than 100KB (real content)
    real_files = [f for f in all_files if f.stat().st_size > 100000]
    
    return real_files

def main():
    print("🎵 PLAYLIST DOWNLOADER - Dedicated Edition")
    print("Specifically designed for YouTube playlists")
    print("=" * 60)
    
    # Get playlist URL
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = input("\n📋 Enter YouTube PLAYLIST URL: ").strip()
    
    if not url:
        print("❌ No URL provided!")
        return
    
    # Validate it's a playlist
    if "list=" not in url and "playlist" not in url.lower():
        print("⚠️  This doesn't look like a playlist URL.")
        print("Make sure your URL contains 'list=' parameter")
        proceed = input("Continue anyway? (y/N): ").lower()
        if proceed != 'y':
            return
    
    print(f"\n🎯 Target: {url}")
    
    # Create folder
    folder = create_playlist_folder(url)
    print(f"📁 Download folder: {folder}")
    
    # Try methods in order
    methods = [
        download_playlist_method_1,
        download_playlist_method_2, 
        download_playlist_method_3
    ]
    
    success = False
    
    for i, method in enumerate(methods, 1):
        print(f"\n{'='*60}")
        print(f"ATTEMPTING METHOD {i}/{len(methods)}")
        print(f"{'='*60}")
        
        try:
            success, output = method(url, folder)
            
            # Check what we got
            files = check_downloads(folder)
            
            if files:
                print(f"\n✅ SUCCESS with Method {i}!")
                print(f"Downloaded {len(files)} files:")
                
                total_size = 0
                for f in files:
                    size = f.stat().st_size
                    total_size += size
                    print(f"  📄 {f.name} ({size:,} bytes)")
                
                # Create summary
                summary = f"""Playlist Download Report
========================

Download Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Playlist URL: {url}
Method Used: {i}
Files Downloaded: {len(files)}
Total Size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)

Files:
{chr(10).join(f'{i+1}. {f.name} ({f.stat().st_size:,} bytes)' for i, f in enumerate(files))}

Folder: {folder}
"""
                
                (folder / "PLAYLIST_REPORT.txt").write_text(summary, encoding='utf-8')
                
                print(f"\n🎉 PLAYLIST DOWNLOAD COMPLETE!")
                print(f"📊 {len(files)} files, {total_size/1024/1024:.1f} MB total")
                print(f"📁 Location: {folder}")
                
                return
            else:
                print(f"\n⚠️  Method {i} completed but no usable files found")
                if i < len(methods):
                    print("Trying next method...")
                    time.sleep(3)
                
        except Exception as e:
            print(f"\n❌ Method {i} failed: {e}")
            if i < len(methods):
                print("Trying next method...")
                time.sleep(3)
    
    # All methods failed
    print(f"\n{'='*60}")
    print("❌ ALL METHODS FAILED")
    print(f"{'='*60}")
    print("Possible reasons:")
    print("• Playlist is private or deleted")
    print("• Geographic restrictions")
    print("• All videos in playlist are blocked")
    print("• YouTube changed their API again")
    print("• Network issues")
    
    print("\n💡 Suggestions:")
    print("• Try a different public playlist")
    print("• Check if playlist works in browser")
    print("• Try individual videos from the playlist")
    print("• Use a VPN to change location")
    
    # Clean up empty folder
    try:
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()
            print(f"🧹 Cleaned up empty folder")
    except:
        pass

if __name__ == "__main__":
    main()