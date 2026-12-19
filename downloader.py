"""Link detection, downloading with yt-dlp, audio extraction and song recognition (Shazam)."""
from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

log = logging.getLogger(__name__)

TG_LIMIT = 49 * 1024 * 1024          # bots can upload up to 50 MB
MAX_VIDEO_SECONDS = 20 * 60
MAX_AUDIO_SECONDS = 60 * 60

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.I)
PATTERNS = {
    "instagram": re.compile(r"(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:reels?|p|tv|stories)/[\w\-./]+", re.I),
    "youtube": re.compile(r"(?:(?:www\.|m\.|music\.)?youtube\.com/(?:watch|shorts/|live/|embed/)|youtu\.be/)", re.I),
    "tiktok": re.compile(r"(?:(?:www\.|vm\.|vt\.|m\.)?tiktok\.com/)", re.I),
}


class DownloadError(Exception):
    """Message key for the user is in .code"""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(detail or code)
        self.code = code


@dataclass
class Link:
    url: str
    platform: str
    key: str


def find_link(text: str | None) -> Link | None:
    for m in URL_RE.finditer(text or ""):
        url = m.group(0).rstrip(").,!?")
        for platform, pat in PATTERNS.items():
            if pat.search(url):
                return Link(url=url, platform=platform, key=link_key(url, platform))
    return None


def link_key(url: str, platform: str) -> str:
    """Stable cache key: same video → same key, regardless of tracking params."""
    p = urlsplit(url)
    host = p.netloc.lower().removeprefix("www.").removeprefix("m.")
    path = p.path.rstrip("/")
    if platform == "youtube":
        vid = None
        if "youtu.be" in host:
            vid = path.strip("/").split("/")[0]
        elif path.startswith(("/shorts/", "/live/", "/embed/")):
            vid = path.split("/")[2] if len(path.split("/")) > 2 else None
        else:
            vid = (parse_qs(p.query).get("v") or [None])[0]
        if vid:
            return f"yt:{vid}"
    if platform == "instagram":
        m = re.search(r"/(?:reels?|p|tv)/([\w\-]+)", path)
        if m:
            return f"ig:{m.group(1)}"
        return f"ig:{path}"
    return f"{platform}:{host}{path}"


@dataclass
class VideoFile:
    path: str
    title: str
    duration: int
    width: int
    height: int
    thumb: str | None


class Downloader:
    def __init__(self, max_parallel: int = 2, instagram_cookies: str = "", youtube_cookies: str = ""):
        self.sem = asyncio.Semaphore(max_parallel)
        self.root = tempfile.mkdtemp(prefix="dl_")
        self.cookies: dict[str, str] = {}
        for platform, content in (("instagram", instagram_cookies), ("youtube", youtube_cookies)):
            if content.strip():
                path = os.path.join(self.root, f"{platform}_cookies.txt")
                with open(path, "w") as f:
                    f.write(content.replace("\\n", "\n"))
                self.cookies[platform] = path

    def _opts(self, workdir: str, platform: str) -> dict:
        opts = {
            "outtmpl": os.path.join(workdir, "%(id).60s.%(ext)s"),
            "noplaylist": True, "quiet": True, "no_warnings": True, "noprogress": True,
            "socket_timeout": 20, "retries": 2, "fragment_retries": 2,
            "max_filesize": TG_LIMIT, "concurrent_fragment_downloads": 4,
            "http_headers": {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                           "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"},
        }
        if platform in self.cookies:
            opts["cookiefile"] = self.cookies[platform]
        return opts

    @staticmethod
    def _classify(e: Exception) -> DownloadError:
        msg = str(e).lower()
        if ("confirm you" in msg and "not a bot" in msg) or "empty media response" in msg \
                or "rate-limit" in msg or "login required" in msg or "requested content is not available" in msg:
            return DownloadError("platform_blocked", str(e))
        if "private" in msg or "login" in msg or "sign in" in msg or "cookies" in msg or "rate-limit" in msg:
            return DownloadError("blocked", str(e))
        if "file is larger" in msg or "max_filesize" in msg or "too large" in msg:
            return DownloadError("too_big", str(e))
        if "no video" in msg or "there is no video" in msg or "unsupported url" in msg:
            return DownloadError("no_video", str(e))
        if "unavailable" in msg or "removed" in msg or "not available" in msg or "404" in msg:
            return DownloadError("unavailable", str(e))
        return DownloadError("failed", str(e))

    async def _run(self, url: str, opts: dict) -> dict:
        import yt_dlp

        limit = opts.pop("_max_seconds", None)

        def work():
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False, process=False)
                if info.get("_type") in ("playlist", "multi_video"):  # instagram carousel → first video
                    entries = [e for e in (info.get("entries") or []) if e]
                    if not entries:
                        raise DownloadError("no_video")
                    info = entries[0]
                if info.get("is_live") or info.get("live_status") == "is_live":
                    raise DownloadError("live")
                if limit and (info.get("duration") or 0) > limit:
                    raise DownloadError("too_long")
                return ydl.process_ie_result(info, download=True)

        async with self.sem:
            try:
                return await asyncio.wait_for(asyncio.to_thread(work), timeout=240)
            except DownloadError:
                raise
            except asyncio.TimeoutError:
                raise DownloadError("timeout")
            except Exception as e:  # noqa: BLE001
                log.warning("yt-dlp failed for %s: %s", url, e)
                raise self._classify(e)

    @staticmethod
    def _find(workdir: str, exts: tuple[str, ...]) -> str | None:
        files = [os.path.join(workdir, f) for f in os.listdir(workdir)
                 if f.lower().endswith(exts) and not f.endswith(".part")]
        return max(files, key=os.path.getsize) if files else None

    async def video(self, link: Link) -> VideoFile:
        workdir = tempfile.mkdtemp(dir=self.root)
        opts = self._opts(workdir, link.platform)
        opts.update({
            # ≤720p mp4 that fits Telegram; fall back to anything that fits
            "format": ("bv*[height<=720][ext=mp4][vcodec^=avc]+ba[ext=m4a]/"
                       "b[height<=720][ext=mp4]/bv*[height<=720]+ba/b[height<=720]/b"),
            "format_sort": ["res:720", "ext:mp4:m4a"],
            "merge_output_format": "mp4",
            "writethumbnail": True,
            "postprocessors": [{"key": "FFmpegThumbnailsConvertor", "format": "jpg"}],
            "_max_seconds": MAX_VIDEO_SECONDS,
        })
        info = await self._run(link.url, opts)
        path = self._find(workdir, (".mp4", ".mkv", ".webm", ".mov"))
        if not path:
            raise DownloadError("no_video")
        if os.path.getsize(path) > TG_LIMIT:
            raise DownloadError("too_big")
        if not path.endswith(".mp4"):  # Telegram plays mp4 inline
            mp4 = os.path.splitext(path)[0] + ".mp4"
            await ffmpeg("-i", path, "-c", "copy", "-movflags", "+faststart", mp4)
            if os.path.exists(mp4):
                path = mp4
        thumb = self._find(workdir, (".jpg",))
        title = (info.get("title") or info.get("description") or "").strip()
        return VideoFile(path=path, title=title[:200], duration=int(info.get("duration") or 0),
                         width=int(info.get("width") or 0), height=int(info.get("height") or 0), thumb=thumb)

    async def audio(self, link: Link) -> tuple[str, str, int]:
        """Best audio as MP3 → (path, title, duration)."""
        workdir = tempfile.mkdtemp(dir=self.root)
        opts = self._opts(workdir, link.platform)
        opts.update({
            "format": "ba/b",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "128"}],
            "_max_seconds": MAX_AUDIO_SECONDS,
        })
        info = await self._run(link.url, opts)
        path = self._find(workdir, (".mp3",))
        if not path:
            raise DownloadError("failed")
        if os.path.getsize(path) > TG_LIMIT:
            raise DownloadError("too_big")
        return path, (info.get("title") or "audio")[:200], int(info.get("duration") or 0)

    def workdir(self) -> str:
        return tempfile.mkdtemp(dir=self.root)


def cleanup(path: str | None) -> None:
    if path:
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)


async def ffmpeg(*args: str, timeout: int = 120) -> bool:
    proc = await asyncio.create_subprocess_exec("ffmpeg", "-y", "-loglevel", "error", *args,
                                                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    try:
        _, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        return False
    if proc.returncode != 0:
        log.warning("ffmpeg failed: %s", err.decode(errors="ignore")[:300])
    return proc.returncode == 0


async def to_mp3(src: str, dst: str, title: str = "", artist: str = "") -> bool:
    args = ["-i", src, "-vn", "-ac", "2", "-ar", "44100", "-b:a", "128k"]
    if title:
        args += ["-metadata", f"title={title}"]
    if artist:
        args += ["-metadata", f"artist={artist}"]
    return await ffmpeg(*args, dst)


async def clip(src: str, dst: str, start: float, length: float = 15) -> bool:
    return await ffmpeg("-ss", f"{start:.1f}", "-i", src, "-t", f"{length:.1f}", "-vn", "-ac", "1",
                        "-ar", "16000", "-b:a", "64k", dst, timeout=60)


async def duration_of(path: str) -> float:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    out, _ = await proc.communicate()
    try:
        return float(out.decode().strip())
    except ValueError:
        return 0.0


class Recognizer:
    """Finds the song in a media file using Shazam (tries a few 15-second pieces)."""

    def __init__(self):
        from shazamio import Shazam
        self.shazam = Shazam()

    async def recognize(self, media_path: str) -> dict | None:
        dur = await duration_of(media_path)
        if dur <= 0:
            dur = 30
        # middle first (intros are often speech), then the start, then near the end
        starts = sorted({max(0.0, min(dur - 15, s)) for s in (dur * 0.35, 0.0, dur * 0.7)},
                        key=lambda s: abs(s - dur * 0.35))
        workdir = tempfile.mkdtemp()
        try:
            for i, start in enumerate(starts):
                piece = os.path.join(workdir, f"p{i}.mp3")
                if not await clip(media_path, piece, start, min(15, max(dur, 5))):
                    continue
                try:
                    res = await asyncio.wait_for(self.shazam.recognize(piece), timeout=30)
                except Exception as e:  # noqa: BLE001
                    log.warning("Shazam error: %s", e)
                    continue
                track = res.get("track") if isinstance(res, dict) else None
                if track:
                    return parse_track(track)
            return None
        finally:
            shutil.rmtree(workdir, ignore_errors=True)


def parse_track(track: dict) -> dict:
    meta = {}
    for section in track.get("sections") or []:
        for m in section.get("metadata") or []:
            if m.get("title") and m.get("text"):
                meta[m["title"].lower()] = m["text"]
    apple = None
    for opt in (track.get("hub") or {}).get("options") or []:
        for a in opt.get("actions") or []:
            if (a.get("uri") or "").startswith("https://music.apple.com"):
                apple = a["uri"]
    return {
        "title": track.get("title") or "",
        "artist": track.get("subtitle") or "",
        "cover": (track.get("images") or {}).get("coverarthq") or (track.get("images") or {}).get("coverart"),
        "album": meta.get("album", ""),
        "year": meta.get("released", ""),
        "genre": ((track.get("genres") or {}).get("primary") or ""),
        "shazam": (track.get("share") or {}).get("href") or track.get("url") or "",
        "apple": apple,
    }
