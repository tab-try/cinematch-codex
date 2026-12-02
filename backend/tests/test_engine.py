import json
import pandas as pd
import pytest
from app.catalog import demo_movies, items, preprocess_movies
from app.recommender import Recommender


def test_safe_parsing_and_missing_values():
    assert items("not valid") == []
    movies = pd.DataFrame([{"id": 1, "title": "Test", "overview": None, "genres": json.dumps([{"name":"Drama"}]), "keywords": None}])
    credits = pd.DataFrame([{"movie_id":1,"cast":None,"crew":"[]"}])
    row = preprocess_movies(movies, credits)[0]
    assert row["overview"] == "" and row["genres"] == ["Drama"] and row["cast"] == []


def test_credit_extraction_and_duplicate_ids():
    movies = pd.DataFrame([{"id": 7, "title": "Sample", "overview": "A long journey", "genres": '[{"name":"Adventure"}]', "keywords": '[{"name":"journey"}]'},
                           {"id": 7, "title": "Duplicate", "overview": "", "genres": "[]", "keywords": "[]"}])
    credits = pd.DataFrame([{"movie_id":7,"cast":'[{"name":"Actor One"}]',"crew":'[{"job":"Director","name":"Director One"}]'}])
    rows = preprocess_movies(movies, credits)
    assert len(rows) == 1
    assert rows[0]["cast"] == ["Actor One"] and rows[0]["director"] == "Director One"


def test_search_genre_and_similarity():
    engine = Recommender(demo_movies())
    assert engine.search_movies("last signal")[0]["id"] == 900001
    assert engine.filter_movies_by_genre("mystery")
    results = engine.recommend_similar(900001, 5)
    assert len(results) == 5 and all(m["id"] != 900001 for m in results)
    assert results[0]["similarity_score"] >= results[-1]["similarity_score"]
    assert results[0]["id"] == 900002
    with pytest.raises(KeyError):
        engine.recommend_similar(-1)


def test_personalization_excludes_saved():
    engine = Recommender(demo_movies())
    results = engine.recommend_from_favorites([900001,900002], 5)
    assert results and all(m["id"] not in (900001,900002) for m in results)
    assert engine.recommend_from_favorites([]) == []
