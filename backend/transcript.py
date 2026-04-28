from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs
import urllib.request
import re

def extract_video_id(url: str) -> str:
    """Pull the video ID out of any standard YouTube URL."""
    parsed = urlparse(url)
    if parsed.hostname in ("youtu.be",):
        return parsed.path[1:]
    if parsed.hostname in ("www.youtube.com", "youtube.com"):
        return parse_qs(parsed.query).get("v", [None])[0]
    raise ValueError("Not a valid YouTube URL")

def get_video_title(url: str) -> str:
    """Fetch the YouTube video title."""
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )
        response = urllib.request.urlopen(req)
        html = response.read().decode("utf-8")
        match = re.search(r'<title>(.*?)</title>', html)
        if match:
            title = match.group(1)
            title = title.replace(" - YouTube", "").strip()
            # Remove characters that are invalid in filenames
            title = re.sub(r'[\\/*?:"<>|]', "", title)
            return title[:80]  # limit length
    except:
        pass
    return "ebook"

def get_transcript(url: str) -> str:
    """Fetch the transcript and return it as a single block of text."""
    video_id = extract_video_id(url)
    ytt = YouTubeTranscriptApi()
    fetched = ytt.fetch(video_id)
    full_text = " ".join([entry.text for entry in fetched])
    return full_text