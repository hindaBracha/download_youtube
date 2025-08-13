# YouTube & LinkedIn Downloader

A simple FastAPI web app to download YouTube videos and images from LinkedIn posts.

## Features

- Download YouTube videos by URL
- Download images from LinkedIn post URLs

## Setup

1. Install dependencies:
    ```
    pip install -r requirements.txt
    ```

2. Run the app:
    ```
    uvicorn main:app --reload
    ```

3. Open [http://localhost:8000](http://localhost:8000) in your browser.

## Notes

- For LinkedIn, only public posts with accessible images are supported.
- Downloaded files are stored in the `downloads/` folder. 