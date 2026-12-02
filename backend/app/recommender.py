"""Sparse, on-demand TF-IDF and cosine ranking."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import joblib
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .catalog import ROOT, load_movies

MODEL = ROOT / "models" / "recommender.joblib"


def text_for(movie):
    # Repetition intentionally weights structured metadata above plot prose.
    fields = [movie["overview"], " ".join(movie["genres"] * 3), " ".join(movie["keywords"] * 2),
              " ".join(movie["cast"]), (movie["director"] or "") * 2]
    return " ".join(fields).lower()


class Recommender:
    def __init__(self, movies=None, source=None, raw_count=None):
        if movies is None:
            movies, source, raw_count = load_movies()
        self.movies = movies
        self.source = source or "Test fixture"
        self.raw_count = raw_count or len(movies)
        self.index = {m["id"]: i for i,m in enumerate(movies)}
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1,2), min_df=1)
        self.matrix = self.vectorizer.fit_transform([text_for(m) for m in movies])

    def save(self, path=MODEL):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    def get_movie_details(self, movie_id):
        return self.movies[self.index[movie_id]] if movie_id in self.index else None

    def get_available_genres(self):
        return sorted({g for m in self.movies for g in m["genres"]})

    def filter_movies_by_genre(self, genre):
        return [m for m in self.movies if genre.casefold() in (g.casefold() for g in m["genres"])]

    def search_movies(self, query):
        q = query.strip().casefold()
        return sorted((m for m in self.movies if q in m["title"].casefold()), key=lambda m: (not m["title"].casefold().startswith(q), m["title"])) if q else list(self.movies)

    def _rank(self, vector, excluded, top_n, source=None):
        scores = cosine_similarity(vector, self.matrix).ravel()
        order = np.argsort(-scores, kind="stable")
        results = []
        for idx in order:
            m = self.movies[idx]
            if m["id"] in excluded:
                continue
            if scores[idx] <= 0:
                break
            shared = sorted(set(source["genres"]) & set(m["genres"])) if source else []
            keywords = sorted(set(source["keywords"]) & set(m["keywords"])) if source else []
            results.append({**m, "similarity_score": round(float(scores[idx]), 4), "shared_genres": shared, "shared_keywords": keywords})
            if len(results) >= top_n:
                break
        return results

    def recommend_similar(self, movie_id, top_n=10):
        if movie_id not in self.index:
            raise KeyError(movie_id)
        source = self.get_movie_details(movie_id)
        return self._rank(self.matrix[self.index[movie_id]], {movie_id}, top_n, source)

    def recommend_from_favorites(self, movie_ids, top_n=10):
        ids = list(dict.fromkeys(i for i in movie_ids if i in self.index))
        if not ids:
            return []
        vector = csr_matrix(self.matrix[[self.index[i] for i in ids]].mean(axis=0))
        return self._rank(vector, set(ids), top_n)


def train_recommender():
    return Recommender()
