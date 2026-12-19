"""Song search by name: Deezer first, iTunes as fallback. Both are free, keyless public APIs
that return a 30-second preview clip, cover art and a link to the full track."""
from __future__ import annotations

import logging

import aiohttp

log = logging.getLogger(__name__)
TIMEOUT = aiohttp.ClientTimeout(total=12)


def _deezer(t: dict) -> dict | None:
    if not t or not t.get("id") or not t.get("title"):
        return None
    album = t.get("album") or {}
    return {
        "id": f"dz{t['id']}", "title": t.get("title") or "", "artist": (t.get("artist") or {}).get("name") or "",
        "duration": int(t.get("duration") or 0), "preview": t.get("preview") or "",
        "cover": album.get("cover_big") or album.get("cover_medium") or "", "album": album.get("title") or "",
        "link": t.get("link") or "", "source": "deezer",
    }


def _itunes(t: dict) -> dict | None:
    if not t or not t.get("trackId") or not t.get("trackName"):
        return None
    art = (t.get("artworkUrl100") or "").replace("100x100", "600x600")
    return {
        "id": f"it{t['trackId']}", "title": t.get("trackName") or "", "artist": t.get("artistName") or "",
        "duration": int((t.get("trackTimeMillis") or 0) / 1000), "preview": t.get("previewUrl") or "",
        "cover": art, "album": t.get("collectionName") or "", "link": t.get("trackViewUrl") or "",
        "source": "itunes",
    }


class Music:
    def __init__(self):
        self._session: aiohttp.ClientSession | None = None

    async def session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=TIMEOUT)
        return self._session

    async def _get_json(self, url: str, params: dict | None = None) -> dict:
        s = await self.session()
        async with s.get(url, params=params) as r:
            r.raise_for_status()
            return await r.json(content_type=None)

    async def search(self, query: str, limit: int = 8) -> list[dict]:
        query = query.strip()[:100]
        results: list[dict] = []
        try:
            data = await self._get_json("https://api.deezer.com/search", {"q": query, "limit": limit})
            results = [x for x in (_deezer(t) for t in data.get("data") or []) if x and x["preview"]]
        except Exception as e:  # noqa: BLE001
            log.warning("Deezer search failed: %s", e)
        if not results:
            try:
                data = await self._get_json("https://itunes.apple.com/search",
                                            {"term": query, "entity": "song", "limit": limit})
                results = [x for x in (_itunes(t) for t in data.get("results") or []) if x and x["preview"]]
            except Exception as e:  # noqa: BLE001
                log.warning("iTunes search failed: %s", e)
        # drop exact duplicates (same artist + title)
        seen, out = set(), []
        for r in results:
            k = (r["artist"].lower(), r["title"].lower())
            if k not in seen:
                seen.add(k)
                out.append(r)
        return out[:limit]

    async def track(self, track_id: str) -> dict | None:
        try:
            if track_id.startswith("dz"):
                return _deezer(await self._get_json(f"https://api.deezer.com/track/{int(track_id[2:])}"))
            if track_id.startswith("it"):
                data = await self._get_json("https://itunes.apple.com/lookup", {"id": int(track_id[2:])})
                return _itunes((data.get("results") or [None])[0])
        except Exception as e:  # noqa: BLE001
            log.warning("Track lookup %s failed: %s", track_id, e)
        return None

    async def download(self, url: str, limit: int = 10 * 1024 * 1024) -> bytes | None:
        if not url:
            return None
        try:
            s = await self.session()
            async with s.get(url) as r:
                r.raise_for_status()
                data = await r.content.read(limit + 1)
                return data if 0 < len(data) <= limit else None
        except Exception as e:  # noqa: BLE001
            log.warning("Download %s failed: %s", url, e)
            return None

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
