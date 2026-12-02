"""Optional, cached TMDB movie details and artwork for CSV catalog entries.

The API key stays on the Python side. Recommendations continue to use the
reproducible local CSV model if TMDB is unavailable.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import httpx

from .catalog import ROOT

CACHE = ROOT / "data" / "tmdb_cache.db"
TTL_SECONDS = 7 * 24 * 60 * 60
BASE_URL = "https://api.themoviedb.org/3"
GENRES = {28:"Action",12:"Adventure",16:"Animation",35:"Comedy",80:"Crime",99:"Documentary",18:"Drama",10751:"Family",14:"Fantasy",36:"History",27:"Horror",10402:"Music",9648:"Mystery",10749:"Romance",878:"Science Fiction",10770:"TV Movie",53:"Thriller",10752:"War",37:"Western"}


def read_key() -> str:
    key = os.getenv("TMDB_API_KEY", "").strip()
    if key:
        return key
    file = ROOT / ".env"
    if file.exists():
        for line in file.read_text(encoding="utf-8").splitlines():
            if line.startswith("TMDB_API_KEY="):
                return line.partition("=")[2].strip().strip('"\'')
    return ""


class TMDBClient:
    def __init__(self, key: str | None = None, cache_path: Path = CACHE, base_url: str = BASE_URL):
        self.key = read_key() if key is None else key
        self.cache_path = Path(cache_path)
        self.base_url = base_url
        self.http = httpx.Client(timeout=5.0, limits=httpx.Limits(max_connections=8)) if self.key else None
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS movie_cache (movie_id INTEGER PRIMARY KEY, fetched_at INTEGER NOT NULL, payload TEXT NOT NULL)")

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.cache_path, timeout=10)
        db.execute("PRAGMA busy_timeout=10000")
        try:
            with db:
                yield db
        finally:
            db.close()

    def _cached(self, movie_id: int):
        with self._connect() as db:
            row = db.execute("SELECT fetched_at, payload FROM movie_cache WHERE movie_id=?", (movie_id,)).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def details(self, movie_id: int):
        if not self.http:
            return None
        cached = self._cached(movie_id)
        if cached and time.time() - cached[0] < TTL_SECONDS:
            return cached[1]
        try:
            response = self.http.get(f"{self.base_url}/movie/{movie_id}", params={"api_key": self.key, "language": "en-US", "append_to_response": "credits"})
            if response.status_code == 429:
                return cached[1] if cached else None
            response.raise_for_status()
            raw = response.json()
            payload = {k: raw.get(k) for k in ("id", "title", "overview", "poster_path", "backdrop_path", "release_date", "runtime", "vote_average", "vote_count", "popularity", "original_language", "genres", "credits")}
            with self._connect() as db:
                db.execute("INSERT OR REPLACE INTO movie_cache(movie_id, fetched_at, payload) VALUES(?,?,?)", (movie_id, int(time.time()), json.dumps(payload)))
            return payload
        except (httpx.HTTPError, ValueError, sqlite3.Error):
            return cached[1] if cached else None

    @staticmethod
    def _movie(raw: dict):
        genres = raw.get("genres") or []
        if genres and isinstance(genres[0], dict):
            genre_names = [g["name"] for g in genres if g.get("name")]
        else:
            genre_names = [GENRES[g] for g in raw.get("genre_ids", []) if g in GENRES]
        credits = raw.get("credits") or {}
        crew = credits.get("crew") or []
        return {"id": raw["id"], "title": raw.get("title") or "Untitled film",
                "overview": raw.get("overview") or "", "genres": genre_names, "keywords": [],
                "cast": [c["name"] for c in (credits.get("cast") or [])[:5] if c.get("name")],
                "director": next((c["name"] for c in crew if c.get("job") == "Director" and c.get("name")), None),
                "release_date": raw.get("release_date") or "", "rating": raw.get("vote_average") or None,
                "vote_count": raw.get("vote_count") or None, "popularity": raw.get("popularity") or None,
                "runtime": raw.get("runtime") or None, "language": raw.get("original_language") or None,
                "poster_path": raw.get("poster_path"), "backdrop_path": raw.get("backdrop_path"),
                "external_source": "TMDB"}

    def remote_movie(self, movie_id: int):
        raw = self.details(movie_id)
        return self._movie(raw) if raw and raw.get("id") == movie_id else None

    def search(self, query: str, page: int = 1):
        if not self.http or not query.strip():
            return {"items": [], "total": 0, "page": page, "pages": 0}
        try:
            response = self.http.get(f"{self.base_url}/search/movie", params={"api_key": self.key, "query": query.strip(), "page": page, "include_adult": "false", "language": "en-US"})
            response.raise_for_status()
            data = response.json()
            return {"items": [self._movie(r) for r in data.get("results", []) if r.get("id")],
                    "total": data.get("total_results", 0), "page": page, "pages": data.get("total_pages", 0)}
        except (httpx.HTTPError, ValueError, KeyError):
            return {"items": [], "total": 0, "page": page, "pages": 0}

    def recommendations(self, movie_id: int, limit: int):
        if not self.http:
            return []
        try:
            response = self.http.get(f"{self.base_url}/movie/{movie_id}/recommendations", params={"api_key": self.key, "language": "en-US"})
            response.raise_for_status()
            return [self._movie(r) for r in response.json().get("results", [])[:limit] if r.get("id")]
        except (httpx.HTTPError, ValueError, KeyError):
            return []

    def image(self, size: str, filename: str):
        if size not in {"w500", "w1280"} or not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)", filename):
            return None
        image_path = self.cache_path.parent / "images" / size / filename
        if image_path.exists():
            return image_path.read_bytes()
        if not self.http:
            return None
        try:
            response = self.http.get(f"https://image.tmdb.org/t/p/{size}/{filename}", timeout=10.0)
            response.raise_for_status()
            if len(response.content) > 10_000_000 or not response.headers.get("content-type", "").startswith("image/"):
                return None
            image_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = image_path.with_name(f"{filename}.{threading.get_ident()}.tmp")
            temporary.write_bytes(response.content)
            os.replace(temporary, image_path)
            return response.content
        except (httpx.HTTPError, OSError):
            return None

    def enrich(self, movie: dict):
        data = self.details(movie["id"])
        if not data or data.get("id") != movie["id"]:
            return movie
        # Keep the CSV's genres, keywords, cast, and director aligned with the ML model.
        updated = dict(movie)
        for target, source in (("poster_path", "poster_path"), ("backdrop_path", "backdrop_path"),
                               ("overview", "overview"), ("release_date", "release_date"),
                               ("runtime", "runtime"), ("rating", "vote_average"),
                               ("vote_count", "vote_count"), ("popularity", "popularity"),
                               ("language", "original_language")):
            if data.get(source):
                updated[target] = data[source]
        updated["artwork_source"] = "TMDB" if updated.get("poster_path") or updated.get("backdrop_path") else None
        return updated

    def enrich_many(self, movies: list[dict]):
        if not self.http or not movies:
            return movies
        with ThreadPoolExecutor(max_workers=min(6, len(movies))) as pool:
            return list(pool.map(self.enrich, movies))

    def cached_count(self):
        with self._connect() as db:
            return db.execute("SELECT COUNT(*) FROM movie_cache").fetchone()[0]

    def close(self):
        if self.http:
            self.http.close()
