import httpx
from app.tmdb import TMDBClient


def test_tmdb_enrichment_is_cached_and_keeps_model_metadata(tmp_path):
    calls = []
    def respond(request):
        calls.append(request.url.path)
        assert request.url.path == "/movie/19995"
        return httpx.Response(200, json={"id":19995, "title":"Avatar", "overview":"Current overview", "poster_path":"/poster.jpg", "backdrop_path":"/backdrop.jpg", "release_date":"2009-12-18", "runtime":162, "vote_average":7.9})
    client = TMDBClient(key="test-key", cache_path=tmp_path / "cache.db", base_url="https://example.test")
    client.http.close()
    client.http = httpx.Client(transport=httpx.MockTransport(respond))
    movie = {"id":19995,"title":"Avatar","overview":"CSV overview","genres":["Science Fiction"],"keywords":["alien"],"poster_path":None,"backdrop_path":None}
    first = client.enrich(movie)
    second = client.enrich(movie)
    assert len(calls) == 1
    assert first["poster_path"] == "/poster.jpg" and first["backdrop_path"] == "/backdrop.jpg"
    assert first["overview"] == "Current overview" and first["genres"] == ["Science Fiction"]
    assert second == first
    client.close()


def test_tmdb_failure_keeps_local_movie(tmp_path):
    client = TMDBClient(key="test-key", cache_path=tmp_path / "cache.db", base_url="https://example.test")
    client.http.close()
    client.http = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(429)))
    movie = {"id":1,"title":"Offline","poster_path":None}
    assert client.enrich(movie) == movie
    client.close()
