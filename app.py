"""Streamlit deployment for the CineMatch content-based recommender."""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from backend.app.recommender import Recommender


CATALOG = Path(__file__).parent / "backend" / "data" / "processed" / "movies.json"


@st.cache_resource(show_spinner="Preparing movie recommendations…")
def get_model() -> Recommender:
    if CATALOG.exists():
        movies = json.loads(CATALOG.read_text(encoding="utf-8"))
        return Recommender(movies, source="TMDB 5000", raw_count=len(movies))
    return Recommender()


def movie_label(movie: dict) -> str:
    year = movie["release_date"][:4] if movie["release_date"] else "Year unknown"
    return f"{movie['title']} ({year})"


def show_movie(movie: dict, *, score: bool = False) -> None:
    with st.container(border=True):
        st.subheader(movie["title"])
        details = [movie["release_date"][:4] if movie["release_date"] else None]
        details += movie["genres"][:2]
        if movie["rating"] is not None:
            details.append(f"★ {movie['rating']:.1f}/10")
        st.caption(" · ".join(part for part in details if part))
        if score:
            st.write(f"**{movie['similarity_score']:.0%} content similarity**")
            shared = movie.get("shared_genres") or movie.get("shared_keywords") or []
            if shared:
                st.caption("Shared: " + ", ".join(shared[:4]))
        st.write(movie["overview"] or "No synopsis available.")
        if movie["director"]:
            st.caption(f"Director: {movie['director']}")
        saved = st.session_state.watchlist
        if st.button("Remove from watchlist" if movie["id"] in saved else "Add to watchlist", key=f"save_{movie['id']}"):
            if movie["id"] in saved:
                saved.remove(movie["id"])
            else:
                saved.add(movie["id"])
            st.rerun()


st.set_page_config(page_title="CineMatch AI", page_icon="🎬", layout="wide")
st.title("CineMatch AI")
st.caption("Find films by story, genre, cast, and director.")

model = get_model()
if "watchlist" not in st.session_state:
    st.session_state.watchlist = set()

if model.source == "Fictional demo":
    st.warning("Showing fictional demo films. The bundled movie catalog is missing.")

explore, recommend, watchlist, about = st.tabs(["Explore", "Find similar", "Watchlist", "About"])

with explore:
    query = st.text_input("Search titles", placeholder="Try Avatar or The Dark Knight")
    genre = st.selectbox("Genre", ["All genres", *model.get_available_genres()])
    minimum_rating = st.selectbox("Minimum rating", ["Any", "6+", "7+", "8+"])
    rows = model.search_movies(query)
    if genre != "All genres":
        rows = [movie for movie in rows if genre in movie["genres"]]
    if minimum_rating != "Any":
        threshold = float(minimum_rating[0])
        rows = [movie for movie in rows if movie["rating"] is not None and movie["rating"] >= threshold]
    rows.sort(key=lambda movie: movie["popularity"] or 0, reverse=True)
    st.caption(f"{len(rows):,} movies found")
    page_size = 12
    pages = max(1, (len(rows) + page_size - 1) // page_size)
    page = st.number_input("Page", min_value=1, max_value=pages, value=1)
    for movie in rows[(page - 1) * page_size:page * page_size]:
        show_movie(movie)

with recommend:
    titles = sorted(model.movies, key=lambda movie: movie["title"].casefold())
    chosen = st.selectbox("Choose a movie", titles, format_func=movie_label, index=None, placeholder="Search for a title")
    if chosen:
        st.write(chosen["overview"] or "No synopsis available.")
        matches = model.recommend_similar(chosen["id"], top_n=10)
        st.subheader("Similar movies")
        st.caption("Scores measure content similarity, not a predicted personal rating.")
        for movie in matches:
            show_movie(movie, score=True)

with watchlist:
    saved_movies = [model.get_movie_details(movie_id) for movie_id in st.session_state.watchlist]
    saved_movies = sorted((movie for movie in saved_movies if movie), key=lambda movie: movie["title"].casefold())
    st.caption("Saved films are kept in this browser session.")
    if saved_movies:
        st.subheader(f"Saved movies ({len(saved_movies)})")
        for movie in saved_movies:
            show_movie(movie)
        st.subheader("Recommended for your watchlist")
        for movie in model.recommend_from_favorites(st.session_state.watchlist, top_n=10):
            show_movie(movie, score=True)
    else:
        st.info("Save a movie in Explore or Find similar to build your watchlist.")

with about:
    st.write(f"**Catalog:** {model.source} · **Movies:** {len(model.movies):,} · **Genres:** {len(model.get_available_genres())}")
    st.write("The model combines plot summaries, genres, keywords, cast, and director into TF-IDF vectors. Cosine similarity ranks films with related content. Watchlist recommendations use the average vector of saved movies.")
    st.caption("Movie metadata: TMDB 5000 Movie Dataset. This product is not endorsed or certified by TMDB.")
