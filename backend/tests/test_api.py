import os
import tempfile
import httpx
from fastapi.testclient import TestClient
from app import main
from app.catalog import demo_movies
from app.recommender import Recommender
from app.tmdb import TMDBClient


def test_api_workflows(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "watchlist.db")
    monkeypatch.setattr(main, "get_model", lambda: Recommender(demo_movies(), "Fictional demo"))
    monkeypatch.setattr(main, "TMDBClient", lambda: TMDBClient(key="", cache_path=tmp_path / "tmdb_cache.db"))
    with TestClient(main.app) as client:
        assert client.get("/api/status").json()["demo_mode"] is True
        assert client.get("/api/movies", params={"query":"SIGNAL"}).json()["total"] == 1
        assert client.get("/api/movies", params={"genre":"Mystery"}).json()["total"] > 0
        assert client.get("/api/movies/900001").status_code == 200
        assert client.get("/api/movies/-1").status_code == 404
        assert client.get("/api/movies/900001/recommendations").json()[0]["id"] != 900001
        assert client.get("/api/watchlist/recommendations/personalized").json() == []
        assert client.put("/api/watchlist/900001").status_code == 200
        assert [m["id"] for m in client.get("/api/watchlist").json()] == [900001]
        assert all(m["id"] != 900001 for m in client.get("/api/watchlist/recommendations/personalized").json())
        assert client.delete("/api/watchlist/900001").status_code == 200
        assert client.get("/api/watchlist").json() == []


def test_remote_search_detail_recommendations_and_image(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "watchlist.db")
    monkeypatch.setattr(main, "get_model", lambda: Recommender(demo_movies(), "Fictional demo"))
    calls = []

    def respond(request):
        calls.append(request.url.path)
        path = request.url.path
        if path == "/search/movie":
            return httpx.Response(200, json={"results": [{"id": 999123, "title": "New Horizon", "overview": "A new film", "genre_ids": [878], "poster_path": "/poster.jpg", "backdrop_path": "/backdrop.jpg", "release_date": "2025-01-01", "vote_average": 8.1}], "total_results": 1, "total_pages": 1})
        if path == "/movie/999123":
            return httpx.Response(200, json={"id": 999123, "title": "New Horizon", "overview": "A new film", "genres": [{"name": "Science Fiction"}], "poster_path": "/poster.jpg", "backdrop_path": "/backdrop.jpg", "release_date": "2025-01-01", "vote_average": 8.1, "credits": {"cast": [{"name": "An Actor"}], "crew": [{"job": "Director", "name": "A Director"}]}})
        if path == "/movie/999123/recommendations":
            return httpx.Response(200, json={"results": [{"id": 999124, "title": "Next Horizon", "genre_ids": [878], "poster_path": "/next.jpg"}]})
        if path == "/t/p/w500/poster.jpg":
            return httpx.Response(200, content=b"image-bytes", headers={"content-type": "image/jpeg"})
        return httpx.Response(404)

    def make_tmdb():
        tmdb = TMDBClient(key="test-key", cache_path=tmp_path / "tmdb_cache.db", base_url="https://api.test")
        tmdb.http.close()
        tmdb.http = httpx.Client(transport=httpx.MockTransport(respond))
        return tmdb

    monkeypatch.setattr(main, "TMDBClient", make_tmdb)
    with TestClient(main.app) as client:
        result = client.get("/api/movies", params={"query": "New Horizon"}).json()
        assert result["total"] == 1
        assert result["items"][0]["poster_path"] == "/poster.jpg"
        assert result["items"][0]["external_source"] == "TMDB"
        detail = client.get("/api/movies/999123").json()
        assert detail["director"] == "A Director" and detail["cast"] == ["An Actor"]
        assert client.get("/api/movies/999123/recommendations").json()[0]["title"] == "Next Horizon"
        assert client.put("/api/watchlist/999123").status_code == 200
        assert client.get("/api/watchlist").json()[0]["id"] == 999123
        image = client.get("/api/images/w500/poster.jpg")
        assert image.status_code == 200 and image.content == b"image-bytes"
        assert client.get("/api/images/w500/poster.jpg").status_code == 200
        assert calls.count("/t/p/w500/poster.jpg") == 1
