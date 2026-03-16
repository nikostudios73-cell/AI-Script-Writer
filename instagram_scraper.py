"""
Instagram scraper: fetches engagement data and downloads video audio.
Uses instaloader for post metadata and yt-dlp for audio extraction.
"""

import glob
import os
import re
import subprocess


def extract_shortcode(url: str) -> str:
    """Extract Instagram post shortcode from URL."""
    pattern = r'instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)'
    match = re.search(pattern, url)
    if match:
        return match.group(1)
    raise ValueError(f"Could not extract shortcode from URL: {url}")


def get_engagement_data(url: str) -> dict:
    """
    Fetch engagement data for a public Instagram post using instaloader.
    Returns a dict with likes, comments, views, and caption.
    Raises on private posts or scraping blocks.
    """
    import instaloader

    shortcode = extract_shortcode(url)
    loader = instaloader.Instaloader()
    post = instaloader.Post.from_shortcode(loader.context, shortcode)

    return {
        "shortcode": shortcode,
        "likes": post.likes,
        "comments": post.comments,
        "views": post.video_view_count if post.is_video else None,
        "caption": post.caption,
        "is_video": post.is_video,
        "typename": post.typename,
    }


def download_audio(url: str, output_dir: str, video_index: int = 0) -> str:
    """
    Download audio from an Instagram video using yt-dlp and convert to mp3.
    Returns the path to the downloaded audio file.
    """
    output_template = os.path.join(output_dir, f"video_{video_index}.%(ext)s")

    cmd = [
        "yt-dlp",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "0",
        "-o", output_template,
        "--no-playlist",
        "--quiet",
        "--no-warnings",
        url,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        raise RuntimeError(
            f"yt-dlp failed (exit {result.returncode}): "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )

    # Find the downloaded audio file (yt-dlp may use various extensions)
    audio_extensions = {".mp3", ".m4a", ".wav", ".ogg", ".aac", ".opus", ".webm"}
    candidates = glob.glob(os.path.join(output_dir, f"video_{video_index}.*"))
    for candidate in candidates:
        if os.path.splitext(candidate)[1].lower() in audio_extensions:
            return candidate

    raise FileNotFoundError(
        f"yt-dlp finished but no audio file found for index {video_index}. "
        f"Files in dir: {os.listdir(output_dir)}"
    )
