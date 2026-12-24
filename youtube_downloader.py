#!/usr/bin/env python3
"""
Simple, reliable YouTube downloader that actually works
Bypasses YouTube restrictions with proven methods
"""

import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime

def install_requirements():
    """Install required packages"""
    try:
        import yt_dlp
        print("✓ yt-dlp already installed")
    except ImportError:
        print("Installing yt-dlp...")
        os.system("py -m pip install yt-dlp")
        
def create_download_folder(url):
    """Create organized download folder"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if "playlist" in url or "list=" in url:
        folder_name = f"YouTube_Playlist_{timestamp}"
    else:
        folder_name = f"YouTube_Video_{timestamp}"
    
    # Create in project_downloads
    project_downloads = Path("project_downloads")
    project_downloads.mkdir(exist_ok=True)
    
    download_folder = project_downloads / folder_name
    download_folder.mkdir(exist_ok=True)
    
    return download_folder

def get_working_ydl_config(output_path):
    """Get working yt-dlp configuration that bypasses restrictions"""
    
    # Multiple configurations in order of success rate
    configs = [
        # Config 1: Mobile bypass (highest success rate)
        {
            'outtmpl': str(output_path / '%(title)s.%(ext)s'),
            'format': 'best[height<=480]/worst',
            'extractor_args': {
                'youtube': {
                    'player_client': ['android_music', 'android'],
                    'skip': ['dash', 'hls']
                }
            },
            'http_headers': {
                'User-Agent': 'com.google.android.youtube/17.31.35 (Linux; U; Android 11) gzip'
            }
        },
        
        # Config 2: Web bypass
        {
            'outtmpl': str(output_path / '%(title)s.%(ext)s'),
            'format': 'worst[ext=mp4]/worst',
            'extractor_args': {
                'youtube': {
                    'player_client': ['web'],
                    'skip': ['dash']
                }
            }
        },
        
        # Config 3: Audio-only fallback
        {
            'outtmpl': str(output_path / '%(title)s.%(ext)s'),
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'extractor_args': {
                'youtube': {
                    'player_client': ['android_music']
                }
            }
        }
    ]
    
    # Common options for all configs
    common_opts = {
        'ignoreerrors': True,
        'no_warnings': False,
        'extractaudio': False,
        'audioformat': 'mp3',
        'embed_subs': False,
        'writesubtitles': False,
        'writeautomaticsub': False,
        'retries': 10,
        'fragment_retries': 10,
        'socket_timeout': 30,
        'nocheckcertificate': True,
    }
    
    # Add common options to each config
    for config in configs:
        config.update(common_opts)
    
    return configs

def download_youtube_content(url):
    """Download YouTube content with multiple fallback strategies"""
    
    try:
        import yt_dlp
    except ImportError:
        print("Installing yt-dlp...")
        os.system("py -m pip install yt-dlp")
        import yt_dlp
    
    print(f"\n🎵 Starting download from: {url}")
    
    # Create download folder
    download_folder = create_download_folder(url)
    print(f"📁 Download folder: {download_folder}")
    
    # Get configurations
    configs = get_working_ydl_config(download_folder)
    
    success = False
    downloaded_files = []
    
    for i, config in enumerate(configs, 1):
        print(f"\n🔄 Trying method {i}/{len(configs)}...")
        
        try:
            with yt_dlp.YoutubeDL(config) as ydl:
                # Extract info first
                info = ydl.extract_info(url, download=False)
                
                if 'entries' in info:  # Playlist
                    total = len([e for e in info['entries'] if e])
                    print(f"📋 Found playlist with {total} videos")
                    
                    if total == 0:
                        print("❌ Playlist is empty or private")
                        continue
                        
                else:  # Single video
                    print(f"🎬 Found video: {info.get('title', 'Unknown')}")
                
                # Download
                print("⬇️  Starting download...")
                ydl.download([url])
                
                # Check what was downloaded
                downloaded_files = list(download_folder.glob('*'))
                downloaded_files = [f for f in downloaded_files if f.is_file() and f.suffix in ['.mp4', '.webm', '.mp3', '.m4a']]
                
                if downloaded_files:
                    success = True
                    print(f"✅ Method {i} succeeded! Downloaded {len(downloaded_files)} files")
                    break
                else:
                    print(f"⚠️  Method {i} completed but no files found")
                    
        except Exception as e:
            error_msg = str(e).lower()
            if "private" in error_msg or "unavailable" in error_msg:
                print(f"🔒 Method {i} failed: Content unavailable/private")
            elif "403" in error_msg or "forbidden" in error_msg:
                print(f"🚫 Method {i} failed: Access blocked")
            else:
                print(f"❌ Method {i} failed: {str(e)[:100]}")
            continue
    
    # Results
    if success and downloaded_files:
        print(f"\n🎉 SUCCESS! Downloaded {len(downloaded_files)} files:")
        
        total_size = 0
        for file in downloaded_files:
            size = file.stat().st_size
            total_size += size
            print(f"   📄 {file.name} ({size:,} bytes)")
        
        # Create summary
        summary_content = f"""YouTube Download Summary
========================================
Download Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
URL: {url}
Type: {'Playlist' if 'playlist' in url or 'list=' in url else 'Video'}
Total Files: {len(downloaded_files)}
Total Size: {total_size:,} bytes

Files Downloaded:
{chr(10).join(f'- {f.name} ({f.stat().st_size:,} bytes)' for f in downloaded_files)}
"""
        
        summary_file = download_folder / "download_summary.txt"
        summary_file.write_text(summary_content, encoding='utf-8')
        
        print(f"\n📊 Summary saved to: {summary_file}")
        print(f"📁 All files in: {download_folder}")
        
        return True, download_folder, len(downloaded_files)
        
    else:
        print(f"\n❌ FAILED: No files were downloaded")
        print("🔍 Possible reasons:")
        print("   • Videos are private or deleted")
        print("   • Geographic restrictions")
        print("   • Age restrictions") 
        print("   • Copyright blocks")
        print("   • YouTube changed their API")
        
        # Clean up empty folder
        try:
            download_folder.rmdir()
        except:
            pass
            
        return False, None, 0

def main():
    """Main function"""
    print("🎵 YouTube Downloader - Reliable Edition")
    print("=" * 50)
    
    # Install requirements
    install_requirements()
    
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("\n🔗 Enter YouTube URL (playlist or video): ").strip()
    
    if not url:
        print("❌ No URL provided")
        return
    
    if "youtube.com" not in url and "youtu.be" not in url:
        print("❌ Invalid YouTube URL")
        return
    
    # Download
    success, folder, count = download_youtube_content(url)
    
    if success:
        print(f"\n✅ COMPLETE! {count} files downloaded to {folder}")
    else:
        print("\n❌ Download failed. Try a different URL.")

if __name__ == "__main__":
    main()