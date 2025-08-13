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
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
templates = Jinja2Templates(directory="templates")

DOWNLOAD_DIR = os.environ.get("DOWNLOAD_DIR")
if not DOWNLOAD_DIR:
    DOWNLOAD_DIR = str(Path.home() / "Downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

COOKIES_FILE = "linkedin_cookies.json"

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

    # Prepare download folder
    download_id = str(uuid.uuid4())
    post_dir = os.path.join(DOWNLOAD_DIR, download_id)
    os.makedirs(post_dir, exist_ok=True)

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

    # Extract videos
    videos = set()
    for video in driver.find_elements("tag name", "video"):
        src = video.get_attribute("src")
        if src:
            videos.add(src)

    # Download all media
    for idx, url in enumerate(images):
        try:
            r = requests.get(url)
            with open(os.path.join(post_dir, f"image_{idx}.jpg"), "wb") as f:
                f.write(r.content)
        except Exception:
            pass
    for idx, url in enumerate(videos):
        try:
            r = requests.get(url)
            with open(os.path.join(post_dir, f"video_{idx}.mp4"), "wb") as f:
                f.write(r.content)
        except Exception:
            pass

    driver.quit()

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
        "type": "zip"
    })

@app.post("/download_youtube", response_class=HTMLResponse)
async def download_youtube(request: Request, youtube_url: str = Form(...)):
    # Create a unique subfolder for this download
    download_id = str(uuid.uuid4())
    playlist_dir = os.path.join(DOWNLOAD_DIR, download_id)
    os.makedirs(playlist_dir, exist_ok=True)
    ydl_opts = {
        'outtmpl': os.path.join(playlist_dir, '%(title)s.%(ext)s'),
        'format': 'bestvideo+bestaudio/best',
        'merge_output_format': 'mp4',
        'quiet': True,
        'nocheckcertificate': True,
        'ignoreerrors': True,
    }

    def run_yt_dlp():
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([youtube_url])

    try:
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_yt_dlp)
            future.result(timeout=600)  # 10 minutes for large playlists

        # Zip the downloaded files
        zip_path = os.path.join(DOWNLOAD_DIR, f"{download_id}.zip")
        shutil.make_archive(zip_path.replace('.zip', ''), 'zip', playlist_dir)

        # Clean up the folder after zipping
        shutil.rmtree(playlist_dir)

        filename = f"{download_id}.zip"
        return templates.TemplateResponse("index.html", {
            "request": request,
            "result": f"/download_file/{filename}",
            "type": "zip"
        })
    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "error": f"Failed to download YouTube playlist: {e}"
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
