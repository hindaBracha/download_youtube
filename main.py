from fastapi import FastAPI, Request, Form, Response, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import yt_dlp
import requests
from bs4 import BeautifulSoup
import os
import uuid
import concurrent.futures
import shutil
import zipfile
import json
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import re
import sys
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

def _safe_text(value) -> str:
    try:
        s = value if isinstance(value, str) else str(value)
    except Exception:
        s = "<unprintable>"
    return "".join(c if ord(c) < 128 else "?" for c in s)

def _safe_print(value) -> None:
    # Avoid Windows console encoding crashes (and the bytes/str issues).
    print(_safe_text(value))

app = FastAPI()
templates = Jinja2Templates(directory="templates")

DOWNLOAD_DIR = os.environ.get("DOWNLOAD_DIR")
if not DOWNLOAD_DIR:
    DOWNLOAD_DIR = str(Path.home() / "Downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Create project downloads folder
PROJECT_DOWNLOADS = os.path.join(os.getcwd(), "project_downloads")
os.makedirs(PROJECT_DOWNLOADS, exist_ok=True)

COOKIES_FILE = "linkedin_cookies.json"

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

def extract_video_id(url):
    """Extract video ID from complex YouTube URLs (like radio playlists)"""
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
    
    return url

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "result": None})

@app.post("/upload_cookies", response_class=HTMLResponse)
async def upload_cookies(request: Request, cookies: UploadFile = File(...)):
    with open(COOKIES_FILE, "wb") as f:
        f.write(await cookies.read())
    return templates.TemplateResponse("index.html", {"request": request, "result": None, "message": "Cookies uploaded successfully."})

@app.post("/download_linkedin_post", response_class=HTMLResponse)
async def download_linkedin_post(request: Request, linkedin_url: str = Form(...)):
    # Check for cookies
    if not os.path.exists(COOKIES_FILE):
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": "Please upload your LinkedIn cookies first."
        })

    # Prepare download folders
    download_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create folders both in temp (for zipping) and project (for viewing)
    post_dir = os.path.join(DOWNLOAD_DIR, download_id)
    project_folder_name = f"LinkedIn_Post_{timestamp}_{download_id[:8]}"
    project_post_dir = os.path.join(PROJECT_DOWNLOADS, project_folder_name)
    
    os.makedirs(post_dir, exist_ok=True)
    os.makedirs(project_post_dir, exist_ok=True)

    # Start Selenium
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    # Load cookies
    driver.get("https://www.linkedin.com")
    with open(COOKIES_FILE, "r") as f:
        cookies = json.load(f)
    for cookie in cookies:
        if "sameSite" in cookie and cookie["sameSite"] == "None":
            cookie["sameSite"] = "Strict"
        try:
            driver.add_cookie(cookie)
        except Exception:
            pass

    # Go to the post
    driver.get(linkedin_url)
    time.sleep(5)  # Wait for page to load

    # Extract images
    images = set()
    for img in driver.find_elements("tag name", "img"):
        src = img.get_attribute("src")
        if src and "media.licdn.com" in src:
            images.add(src)
    
    print(f"Found {len(images)} images")
    for img_url in list(images)[:3]:  # Print first 3 URLs for debugging
        print(f"Image URL: {img_url}")

    # Extract videos
    videos = set()
    for video in driver.find_elements("tag name", "video"):
        src = video.get_attribute("src")
        if src:
            videos.add(src)
    
    print(f"Found {len(videos)} videos")
    for vid_url in list(videos)[:3]:  # Print first 3 URLs for debugging
        print(f"Video URL: {vid_url}")

    # Also check for video sources in LinkedIn's new format
    video_sources = driver.find_elements("css selector", "video source")
    for source in video_sources:
        src = source.get_attribute("src")
        if src:
            videos.add(src)
            print(f"Video source URL: {src}")

    # Download all media to both locations
    downloaded_files = 0
    file_list = []
    
    for idx, url in enumerate(images):
        try:
            print(f"Downloading image {idx+1}: {url}")
            r = requests.get(url)
            if r.status_code == 200 and len(r.content) > 0:
                filename = f"image_{idx}.jpg"
                # Save to temp folder (for zip)
                with open(os.path.join(post_dir, filename), "wb") as f:
                    f.write(r.content)
                # Save to project folder (for viewing)
                with open(os.path.join(project_post_dir, filename), "wb") as f:
                    f.write(r.content)
                downloaded_files += 1
                file_list.append(f"{filename} ({len(r.content)} bytes)")
                print(f"Successfully downloaded image {idx+1}")
            else:
                print(f"Failed to download image {idx+1}: Status {r.status_code}, Size {len(r.content)}")
        except Exception as e:
            print(f"Error downloading image {idx+1}: {e}")
    
    for idx, url in enumerate(videos):
        try:
            print(f"Downloading video {idx+1}: {url}")
            r = requests.get(url)
            if r.status_code == 200 and len(r.content) > 0:
                filename = f"video_{idx}.mp4"
                # Save to temp folder (for zip)
                with open(os.path.join(post_dir, filename), "wb") as f:
                    f.write(r.content)
                # Save to project folder (for viewing)
                with open(os.path.join(project_post_dir, filename), "wb") as f:
                    f.write(r.content)
                downloaded_files += 1
                file_list.append(f"{filename} ({len(r.content)} bytes)")
                print(f"Successfully downloaded video {idx+1}")
            else:
                print(f"Failed to download video {idx+1}: Status {r.status_code}, Size {len(r.content)}")
        except Exception as e:
            print(f"Error downloading video {idx+1}: {e}")
    
    # Create summary file in project folder
    if downloaded_files > 0:
        summary_content = f"""LinkedIn Post Download Summary
========================================
Download Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Post URL: {linkedin_url}
Total Files: {downloaded_files}

Files Downloaded:
{chr(10).join(f'- {file}' for file in file_list)}
"""
        with open(os.path.join(project_post_dir, "download_summary.txt"), "w", encoding="utf-8") as f:
            f.write(summary_content)
    
    print(f"Total files downloaded: {downloaded_files}")
    print(f"Files saved to project folder: {project_post_dir}")

    driver.quit()

    # Check if any files were downloaded
    if downloaded_files == 0:
        shutil.rmtree(post_dir)
        shutil.rmtree(project_post_dir, ignore_errors=True)
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": "No media files found in this LinkedIn post. This could be due to: 1) Invalid/expired cookies, 2) Post has no downloadable media, 3) LinkedIn has changed their structure, or 4) Post is private/restricted."
        })

    # Zip the folder
    zip_path = os.path.join(DOWNLOAD_DIR, f"{download_id}.zip")
    with zipfile.ZipFile(zip_path, "w") as zipf:
        for root, _, files in os.walk(post_dir):
            for file in files:
                zipf.write(os.path.join(root, file), file)
    shutil.rmtree(post_dir)

    filename = f"{download_id}.zip"
    return templates.TemplateResponse("index.html", {
        "request": request,
        "result": f"/download_file/{filename}",
        "type": "zip",
        "message": f"✅ {downloaded_files} files downloaded! Check folder: {project_folder_name}"
    })

@app.post("/download_youtube", response_class=HTMLResponse)
async def download_youtube(request: Request, youtube_url: str = Form(...)):
    # Create download folders
    download_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create folders both in temp (for zipping) and project (for viewing)
    playlist_dir = os.path.join(DOWNLOAD_DIR, download_id)
    
    # Determine folder name based on URL type
    if "playlist" in youtube_url or "list=" in youtube_url:
        project_folder_name = f"YouTube_Playlist_{timestamp}_{download_id[:8]}"
    else:
        project_folder_name = f"YouTube_Video_{timestamp}_{download_id[:8]}"
    
    project_playlist_dir = os.path.join(PROJECT_DOWNLOADS, project_folder_name)
    
    os.makedirs(playlist_dir, exist_ok=True)
    os.makedirs(project_playlist_dir, exist_ok=True)
    
    def run_yt_dlp():
        # Use the same stable behavior as download_youtube.py (fast + skips failures).
        url = youtube_url.strip()
        is_radio = ("list=rd" in url.lower()) or ("start_radio=1" in url.lower())
        if is_radio:
            url = extract_video_id(url)
            _safe_print(f"Radio URL detected. Using single video: {url}")

        is_playlist = ("list=" in url.lower()) or ("playlist" in url.lower())

        # Default: audio (songs). This avoids ffmpeg needs and is fastest.
        fmt = "bestaudio/best"

        outtmpl = (
            os.path.join(playlist_dir, "%(playlist_index)03d - %(title).120s.%(ext)s")
            if is_playlist
            else os.path.join(playlist_dir, "%(title).160s.%(ext)s")
        )

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "ignoreerrors": True,          # skip unavailable/private songs
            "restrictfilenames": True,     # avoid unicode/illegal filename chars
            "retries": 5,
            "fragment_retries": 5,
            "socket_timeout": 20,
            "nocheckcertificate": True,
            "outtmpl": outtmpl,
            "format": fmt,
            # Let yt-dlp auto-select the best working YouTube client.
            # Pinning older client values can trigger API 400 failures.
            "extractor_args": {
                "youtube": {
                    "player_client": ["default", "android", "web", "tv"],
                }
            },
            "geo_bypass": True,
        }

        # Prevent “runs for hours”
        if is_playlist:
            ydl_opts["playlist_items"] = "1:200"
        else:
            ydl_opts["noplaylist"] = True

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

    try:
        print(f"Starting YouTube download for: {youtube_url}")
        print(f"Download directory: {playlist_dir}")
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_yt_dlp)
            future.result(timeout=600)  # 10 minutes for large playlists

        # Check what files were actually downloaded and copy to project folder
        downloaded_files = []
        info_files = []
        successful_count = 0
        unicode_errors = 0
        partial_files = 0
        
        if os.path.exists(playlist_dir):
            for root, dirs, files in os.walk(playlist_dir):
                for file in files:
                    try:
                        file_path = os.path.join(root, file)
                        file_size = os.path.getsize(file_path)
                        
                        # Skip info files and tiny files
                        file_lower = file.lower()

                        if file_lower.endswith('.info.json'):
                            info_files.append(file)
                        elif file_lower.endswith(('.part', '.temp', '.ytdl')):
                            # Incomplete/interrupted downloads should not be marked successful.
                            partial_files += 1
                            continue
                        elif file_size > 50000:  # Only count files larger than 50KB
                            # Safe filename for display
                            safe_filename = ''.join(c if ord(c) < 128 else '?' for c in file)
                            downloaded_files.append(f"{safe_filename} ({file_size:,} bytes)")
                            successful_count += 1
                            print(f"Downloaded: {safe_filename} - {file_size:,} bytes")
                            
                            # Copy to project folder with safe filename
                            try:
                                project_file_path = os.path.join(project_playlist_dir, file)
                                shutil.copy2(file_path, project_file_path)
                            except UnicodeEncodeError:
                                # Create safe filename for problematic files
                                safe_name = sanitize_filename(file)
                                project_file_path = os.path.join(project_playlist_dir, safe_name)
                                shutil.copy2(file_path, project_file_path)
                                unicode_errors += 1
                                
                    except (UnicodeEncodeError, UnicodeDecodeError):
                        unicode_errors += 1
                        print("Skipped file with problematic Unicode characters")
                        continue
                    except Exception as e:
                        print(f"Error processing file: {str(e)[:50]}")
                        continue
        
        # Create detailed summary even if some downloads failed
        total_attempted = len(info_files) if info_files else 1
        failed_count = total_attempted - successful_count
        
        if successful_count == 0:
            # Clean up empty project folder
            shutil.rmtree(project_playlist_dir, ignore_errors=True)
            
            error_details = ""
            if unicode_errors > 0:
                error_details = f" ({unicode_errors} files had Unicode character issues)"
            elif partial_files > 0:
                error_details = f" ({partial_files} download(s) were interrupted and saved as partial files)"
            elif len(info_files) > 0:
                error_details = f" ({len(info_files)} videos were processed but failed to download)"
                
            return templates.TemplateResponse("index.html", {
                "request": request,
                "error": f"No files were downloaded successfully{error_details}. Common reasons: YouTube restrictions, special characters in titles, region blocking, private/deleted videos, or age restrictions."
            })
        
        # If we have some successful downloads, continue with partial success

        # Create detailed summary file in project folder
        is_playlist = 'playlist' in youtube_url or 'list=' in youtube_url
        success_rate = (successful_count / total_attempted * 100) if total_attempted > 0 else 0
        
        summary_content = f"""YouTube Download Summary
========================================
Download Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
URL: {youtube_url}
Type: {'Playlist' if is_playlist else 'Video'}

Statistics:
- Total Attempted: {total_attempted}
- Successfully Downloaded: {successful_count}
- Failed/Blocked: {failed_count}
- Success Rate: {success_rate:.1f}%

Files Downloaded:
{chr(10).join(f'- {file}' for file in downloaded_files)}

{f'Note: {failed_count} videos failed to download due to YouTube restrictions, region blocking, or content unavailability.' if failed_count > 0 else 'All videos downloaded successfully!'}
"""
        with open(os.path.join(project_playlist_dir, "download_summary.txt"), "w", encoding="utf-8") as f:
            f.write(summary_content)

        print(f"Successfully downloaded: {successful_count}/{total_attempted} files")
        print(f"Files saved to project folder: {project_playlist_dir}")

        # Zip the downloaded files
        zip_path = os.path.join(DOWNLOAD_DIR, f"{download_id}.zip")
        shutil.make_archive(zip_path.replace('.zip', ''), 'zip', playlist_dir)

        # Clean up the folder after zipping
        shutil.rmtree(playlist_dir)

        filename = f"{download_id}.zip"
        
        # Create appropriate success message
        unicode_note = f" ({unicode_errors} Unicode issues handled)" if unicode_errors > 0 else ""
        
        if len(info_files) > successful_count:
            failed_count = len(info_files) - successful_count
            message = f"⚠️ Partial success: {successful_count}/{len(info_files)} files downloaded{unicode_note}. {failed_count} failed/blocked. Check folder: {project_folder_name}"
        else:
            message = f"✅ {successful_count} files downloaded successfully{unicode_note}! Check folder: {project_folder_name}"
            
        return templates.TemplateResponse("index.html", {
            "request": request,
            "result": f"/download_file/{filename}",
            "type": "zip",
            "message": message
        })
    except Exception as e:
        print(f"YouTube download error: {e}")
        
        # Clean up empty folders on complete failure
        shutil.rmtree(project_playlist_dir, ignore_errors=True)
        
        # Provide specific error messages based on common issues
        error_msg = str(e).lower()
        if "403" in error_msg or "forbidden" in error_msg:
            user_error = "🚫 YouTube blocked all downloads (403 Forbidden). Try: 1) Different playlist/video, 2) Individual videos instead of playlists, 3) Older content (less restricted)."
        elif "unavailable" in error_msg or "private" in error_msg or "not available" in error_msg:
            user_error = "🔒 Content unavailable or private. Check: 1) URL is correct, 2) Video is public, 3) Not region-blocked in your location."
        elif "format" in error_msg:
            user_error = "📺 No downloadable formats found. This may be: 1) Live stream, 2) Premium content, 3) Shorts (try regular videos)."
        elif "copyright" in error_msg:
            user_error = "©️ Copyright protected content cannot be downloaded."
        elif "blocked" in error_msg or "restricted" in error_msg:
            user_error = "🛡️ Content is blocked or age-restricted. Try different content or check if you can view it normally on YouTube."
        else:
            user_error = f"❌ Download failed: {str(e)[:200]}... Try a different video or playlist."
            
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": user_error
        })

@app.get("/download_file/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(DOWNLOAD_DIR, filename)
    if not os.path.exists(file_path):
        return Response("File not found", status_code=404)
    
    media_type = "application/octet-stream"
    if filename.endswith(".mp4"):
        media_type = "video/mp4"
    elif filename.endswith((".jpg", ".jpeg")):
        media_type = "image/jpeg"
    elif filename.endswith(".zip"):
        media_type = "application/zip"

    return FileResponse(file_path, media_type=media_type, filename=filename)

# Enable CORS for cross-origin frontends like GitHub Pages
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
