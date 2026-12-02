"""CSV validation, safe metadata parsing, and a clearly fictional fallback catalog."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed" / "movies.json"


def items(value):
    if isinstance(value, list):
        data = value
    elif not isinstance(value, str) or not value.strip():
        return []
    else:
        try:
            data = json.loads(value)
        except (ValueError, TypeError):
            try:
                data = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                return []
    return data if isinstance(data, list) else []


def names(value, limit=None):
    result = [str(x.get("name", "")).strip() for x in items(value) if isinstance(x, dict) and x.get("name")]
    return result[:limit] if limit else result


def director(value):
    return next((str(x.get("name")) for x in items(value) if isinstance(x, dict) and x.get("job") == "Director"), None)


def number(value):
    try:
        v = float(value)
        return v if pd.notna(v) and v > 0 else None
    except (TypeError, ValueError):
        return None


def clean_text(value):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(value or ""))).strip()


def preprocess_movies(movies: pd.DataFrame, credits: pd.DataFrame) -> list[dict]:
    required = {"id", "title", "overview", "genres", "keywords"}
    missing = required - set(movies.columns)
    if missing:
        raise ValueError(f"Movies CSV is missing columns: {', '.join(sorted(missing))}")
    if "movie_id" not in credits or not {"cast", "crew"}.issubset(credits.columns):
        raise ValueError("Credits CSV requires movie_id, cast, and crew columns")
    merged = movies.merge(credits[["movie_id", "cast", "crew"]].drop_duplicates("movie_id"), left_on="id", right_on="movie_id", how="left")
    records = []
    for _, row in merged.drop_duplicates("id").iterrows():
        if pd.isna(row["id"]) or pd.isna(row["title"]) or not str(row["title"]).strip():
            continue
        def field(key):
            value = row.get(key)
            return None if value is None or (not isinstance(value, (list, dict)) and pd.isna(value)) else value
        record = {
            "id": int(row["id"]), "title": str(row["title"]).strip(),
            "overview": clean_text(field("overview")), "genres": names(field("genres")),
            "keywords": names(field("keywords")), "cast": names(field("cast"), 5),
            "director": director(field("crew")), "release_date": str(field("release_date") or "")[:10],
            "rating": number(field("vote_average")), "vote_count": number(field("vote_count")),
            "popularity": number(field("popularity")), "runtime": number(field("runtime")),
            "language": field("original_language"), "poster_path": None, "backdrop_path": None,
        }
        records.append(record)
    return records


def demo_movies():
    """Fictional records solely for an offline functional demonstration."""
    rows = [
        (900001,"The Last Signal","A radio engineer receives a signal from a silent research station on a distant moon and searches for its missing crew.",["Science Fiction","Mystery"],["space","signal","moon","rescue"]),
        (900002,"Orbit of Silence","A scientist aboard an orbital observatory decodes an impossible message while Earth falls out of contact.",["Science Fiction","Thriller"],["space","signal","observatory","isolation"]),
        (900003,"The Glass Shore","Two estranged siblings return to their coastal hometown and uncover a family secret in the tide records.",["Drama","Mystery"],["family","coast","secret","homecoming"]),
        (900004,"Current Below","An oceanographer follows a strange underwater transmission and finds a lost research vessel.",["Adventure","Mystery"],["ocean","signal","research","rescue"]),
        (900005,"After the Rain","A small town musician rebuilds her orchestra after a storm and forms an unexpected friendship.",["Drama","Music"],["music","friendship","storm","community"]),
        (900006,"Night Archive","An archivist discovers that recordings from an old city library predict crimes before they happen.",["Thriller","Mystery"],["archive","city","recording","crime"]),
        (900007,"Northbound","A mountain guide and a reluctant traveler cross a winter pass to deliver a lifesaving medicine.",["Adventure","Drama"],["mountain","journey","winter","rescue"]),
        (900008,"Little Engines","A young inventor enters a neighborhood racing contest with a handmade electric car.",["Family","Comedy"],["inventor","racing","community","car"]),
        (900009,"Paper Moons","A stage designer builds an elaborate illusion for her daughter's first theater performance.",["Family","Drama"],["theater","family","performance","creativity"]),
        (900010,"The Ninth Window","A detective finds a pattern in nine photographs taken across the city on the same night.",["Crime","Thriller"],["detective","photographs","city","mystery"]),
        (900011,"Blue Meridian","A cartographer joins an expedition to map a newly revealed island and protect its wildlife.",["Adventure","Science Fiction"],["island","expedition","discovery","nature"]),
        (900012,"Echo Chamber","A sound artist hears a hidden memory in a damaged recording and traces it to an abandoned theater.",["Mystery","Drama"],["recording","memory","theater","artist"]),
    ]
    return [{"id": i, "title": t, "overview": o, "genres": g, "keywords": k, "cast": [], "director": None, "release_date": "", "rating": None, "vote_count": None, "popularity": None, "runtime": None, "language": None, "poster_path": None, "backdrop_path": None} for i,t,o,g,k in rows]


def load_movies(raw_dir: Path = RAW):
    a, b = raw_dir / "tmdb_5000_movies.csv", raw_dir / "tmdb_5000_credits.csv"
    if a.exists() and b.exists():
        movies = preprocess_movies(pd.read_csv(a, low_memory=False), pd.read_csv(b, low_memory=False))
        if not movies:
            raise ValueError("The TMDB CSV files contain no usable movies")
        return movies, "TMDB 5000", len(pd.read_csv(a, usecols=["id"]))
    return demo_movies(), "Fictional demo", len(demo_movies())


def save_cleaned(records, path: Path = PROCESSED):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
