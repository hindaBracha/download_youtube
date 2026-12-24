import os
import sys
import subprocess
import re
from pathlib import Path
from datetime import datetime


def _extract_watch_url(url: str) -> str:
    """
    Fixes URLs like:
      https://www.youtube.com/watch?v=ID&list=RD...&start_radio=1...
    by converting them to the stable single-video form:
      https://www.youtube.com/watch?v=ID
    """
    m = re.search(r"(?:watch\?v=|youtu\.be/|/embed/)([^&?/]+)", url)
    if not m:
        return url.strip()
    vid = m.group(1)
    return f"https://www.youtube.com/watch?v={vid}"


def _is_playlist_url(url: str) -> bool:
    u = url.lower()
    return ("list=" in u) or ("playlist" in u)


def _is_radio_url(url: str) -> bool:
    u = url.lower()
    return ("list=rd" in u) or ("start_radio=1" in u)


def _run(cmd: list[str], timeout_s: int) -> tuple[int, str]:
    env = os.environ.copy()
    # Prevent Windows console encoding crashes.
    env["PYTHONIOENCODING"] = "utf-8"
    env.setdefault("LC_ALL", "C.UTF-8")

    p = subprocess.run(
        cmd,
        cwd=str(Path(__file__).resolve().parent),
        env=env,
        capture_output=True,
        text=False,  # keep bytes; decode safely ourselves
        timeout=timeout_s,
    )

    out = (p.stdout or b"") + (b"\n" if p.stdout else b"") + (p.stderr or b"")
    try:
        out_text = out.decode("utf-8", errors="ignore")
    except Exception:
        out_text = str(out)

    return p.returncode, out_text


def main() -> int:
    url = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
    if not url:
        print("Usage: py download_youtube.py \"YOUTUBE_URL\"")
        return 2

    # Radio mixes often break playlist logic; download the single video fast/reliably.
    if _is_radio_url(url):
        url = _extract_watch_url(url)
        playlist = False
    else:
        playlist = _is_playlist_url(url)

    base = Path(__file__).resolve().parent
    out_root = base / "project_downloads"
    out_root.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = out_root / (f"playlist_{ts}" if playlist else f"video_{ts}")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Fast + reliable defaults:
    # - restrict filenames: no unicode/illegal chars
    # - ignore errors: skip broken/private/unavailable videos and continue
    # - playlist_items: cap to avoid “runs for hours”
    # - android client: best success rate currently
    # - worst mp4 as fallback for video (fast), but prefer bestaudio for “songs”
    playlist_items = os.environ.get("YTDLP_PLAYLIST_ITEMS", "1:200")

    # Default is AUDIO (songs). If you want VIDEO, set YTDLP_MODE=video
    mode = os.environ.get("YTDLP_MODE", "audio").strip().lower()
    if mode not in ("audio", "video"):
        mode = "audio"

    # Audio format: mp3 (Hebrew/original titles) or m4a (ASCII-only safe)
    audio_ext = os.environ.get("YTDLP_AUDIO_FORMAT", "mp3").strip().lower()
    if audio_ext not in ("mp3", "m4a"):
        audio_ext = "mp3"

    if mode == "audio":
        fmt = "bestaudio/best"
        # MP3: need ffmpeg. Original titles (Hebrew etc) – do NOT use --restrict-filenames
        outtmpl = (
            str(out_dir / "%(playlist_index)03d - %(title)s.%(ext)s")
            if playlist
            else str(out_dir / "%(title)s.%(ext)s")
        )
    else:
        fmt = "worst[ext=mp4]/worst"
        outtmpl = (
            str(out_dir / "%(playlist_index)03d - %(title)s.%(ext)s")
            if playlist
            else str(out_dir / "%(title)s.%(ext)s")
        )

    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--no-warnings",
        "--ignore-errors",
        "--retries", "5",
        "--fragment-retries", "5",
        "--concurrent-fragments", "4",
        "--socket-timeout", "20",
        "-f", fmt,
        "-o", outtmpl,
    ]
    # Keep original titles (e.g. Hebrew) – no --restrict-filenames
    if mode == "audio" and audio_ext == "mp3":
        cmd += ["--extract-audio", "--audio-format", "mp3", "--audio-quality", "192"]
    elif mode == "audio":
        cmd += ["-f", "bestaudio[ext=m4a]/bestaudio"]

    if playlist:
        cmd += ["--yes-playlist", "--playlist-items", playlist_items]
    else:
        cmd += ["--no-playlist"]

    cmd += [url]

    print(f"Output folder: {out_dir}")
    print(f"Mode: {mode}")
    if playlist:
        print(f"Playlist items: {playlist_items} (change via env YTDLP_PLAYLIST_ITEMS)")
    print("Downloading...")

    try:
        code, output = _run(cmd, timeout_s=60 * 15 if playlist else 60 * 5)
    except subprocess.TimeoutExpired:
        print("Timed out. Check the output folder for partial downloads.")
        return 1

    # Count real downloads
    exts = (".m4a", ".webm", ".mp3", ".mp4", ".opus")
    files = [p for p in out_dir.glob("*") if p.is_file() and p.suffix.lower() in exts and p.stat().st_size > 50_000]

    (out_dir / "yt_dlp_log.txt").write_text(output, encoding="utf-8", errors="ignore")

    # Important: yt-dlp may return a non-zero exit code even when --ignore-errors
    # successfully downloads some items from a playlist. Treat “any files downloaded”
    # as success for your workflow.
    if files:
        print(f"Done. Downloaded files: {len(files)}")
        if code != 0:
            print("Note: some items were skipped/failed, but downloads succeeded.")
        return 0

    print("No usable files downloaded.")
    print("See log:", out_dir / "yt_dlp_log.txt")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

