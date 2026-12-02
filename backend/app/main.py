from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Response
from .catalog import ROOT, RAW
from .recommender import MODEL, Recommender, train_recommender
from .tmdb import TMDBClient

DB = Path(os.getenv("CINEMATCH_DB", ROOT / "data" / "watchlist.db"))


def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS watchlist (movie_id INTEGER PRIMARY KEY, saved_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    return conn


def get_model():
    raw = [RAW / "tmdb_5000_movies.csv", RAW / "tmdb_5000_credits.csv"]
    try:
        import joblib
        if MODEL.exists() and all(not p.exists() or MODEL.stat().st_mtime >= p.stat().st_mtime for p in raw):
            return joblib.load(MODEL)
    except (OSError, ValueError, ImportError, AttributeError):
        pass
    model = train_recommender()
    model.save()
    return model


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = get_model()
    app.state.tmdb = TMDBClient()
    with connect():
        pass
    yield
    app.state.tmdb.close()


app = FastAPI(title="CineMatch AI", version="1.0.0", lifespan=lifespan)


def model():
    return app.state.model


def tmdb():
    return app.state.tmdb


def movie_or_404(movie_id):
    found = model().get_movie_details(movie_id) or tmdb().remote_movie(movie_id)
    if found is None:
        raise HTTPException(404, "Movie not found")
    return found


@app.get("/api/status")
def status():
    m = model()
    return {"source": m.source, "demo_mode": m.source == "Fictional demo", "raw_count": m.raw_count,
            "usable_count": len(m.movies), "genre_count": len(m.get_available_genres()),
            "feature_count": len(m.vectorizer.vocabulary_), "tmdb_enabled": bool(tmdb().key),
            "tmdb_cached_count": tmdb().cached_count()}


@app.get("/api/genres")
def genres():
    return model().get_available_genres()


@app.get("/api/movies")
def movies(query: str = "", genre: str = "", year: int | None = None, min_rating: float | None = Query(None, ge=0, le=10),
           sort: str = "popularity", page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=60)):
    m = model()
    rows = m.search_movies(query)
    remote = bool(query.strip() and not rows)
    remote_page = tmdb().search(query, page) if remote else None
    if remote_page:
        rows = remote_page["items"]
    if genre:
        rows = [r for r in rows if genre.casefold() in [g.casefold() for g in r["genres"]]]
    if year:
        rows = [r for r in rows if r["release_date"].startswith(str(year))]
    if min_rating is not None:
        rows = [r for r in rows if r["rating"] is not None and r["rating"] >= min_rating]
    if sort == "rating":
        rows.sort(key=lambda r: (r["rating"] or -1, r["vote_count"] or 0), reverse=True)
    elif sort == "popularity":
        rows.sort(key=lambda r: r["popularity"] or -1, reverse=True)
    elif sort == "date":
        rows.sort(key=lambda r: r["release_date"], reverse=True)
    elif sort == "title":
        rows.sort(key=lambda r: r["title"].casefold())
    else:
        raise HTTPException(400, "Unknown sort option")
    if remote_page:
        filtered = bool(genre or year or min_rating is not None)
        total = len(rows) if filtered else remote_page["total"]
        return {"items": rows[:limit], "total": total, "page": page,
                "pages": 1 if filtered else remote_page["pages"]}
    return {"items": tmdb().enrich_many(rows[(page-1)*limit:page*limit]), "total": len(rows), "page": page, "pages": (len(rows)+limit-1)//limit}


@app.get("/api/images/{size}/{filename}")
def image(size: str, filename: str):
    content = tmdb().image(size, filename)
    if content is None:
        raise HTTPException(404, "Image unavailable")
    media_type = "image/png" if filename.endswith(".png") else "image/webp" if filename.endswith(".webp") else "image/jpeg"
    return Response(content, media_type=media_type, headers={"Cache-Control": "public, max-age=604800"})


@app.get("/api/movies/{movie_id}")
def movie(movie_id: int):
    return tmdb().enrich(movie_or_404(movie_id))


@app.get("/api/movies/{movie_id}/recommendations")
def similar(movie_id: int, limit: int = Query(10, ge=1, le=30)):
    if model().get_movie_details(movie_id):
        return tmdb().enrich_many(model().recommend_similar(movie_id, limit))
    movie_or_404(movie_id)
    return tmdb().recommendations(movie_id, limit)


@app.get("/api/watchlist")
def watchlist():
    with connect() as conn:
        ids = [r[0] for r in conn.execute("SELECT movie_id FROM watchlist ORDER BY saved_at DESC, movie_id DESC")]
    rows = []
    for movie_id in ids:
        local = model().get_movie_details(movie_id)
        row = tmdb().enrich(local) if local else tmdb().remote_movie(movie_id)
        if row:
            rows.append(row)
    return rows


@app.put("/api/watchlist/{movie_id}")
def save_movie(movie_id: int):
    movie_or_404(movie_id)
    with connect() as conn:
        conn.execute("INSERT OR IGNORE INTO watchlist(movie_id) VALUES (?)", (movie_id,))
    return {"saved": True, "movie_id": movie_id}


@app.delete("/api/watchlist/{movie_id}")
def remove_movie(movie_id: int):
    with connect() as conn:
        conn.execute("DELETE FROM watchlist WHERE movie_id = ?", (movie_id,))
    return {"saved": False, "movie_id": movie_id}


@app.get("/api/watchlist/recommendations/personalized")
def personalized(limit: int = Query(10, ge=1, le=30)):
    with connect() as conn:
        ids = [r[0] for r in conn.execute("SELECT movie_id FROM watchlist")]
    return tmdb().enrich_many(model().recommend_from_favorites(ids, limit))
