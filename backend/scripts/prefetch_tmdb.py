"""Warm the local artwork cache for popular CSV titles. Safe to rerun."""
from pathlib import Path
import argparse
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.catalog import load_movies
from app.tmdb import TMDBClient


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=150, help="Number of popular catalog movies to warm (default: 150)")
    args = parser.parse_args()
    movies, source, _ = load_movies()
    client = TMDBClient()
    if not client.key:
        raise SystemExit("TMDB_API_KEY is missing. Set it in backend/.env or the environment.")
    selected = sorted(movies, key=lambda m: m["popularity"] or 0, reverse=True)[:max(1, min(args.limit, 500))]
    enriched = client.enrich_many(selected)
    posters = sum(bool(m.get("poster_path")) for m in enriched)
    backdrops = sum(bool(m.get("backdrop_path")) for m in enriched)
    print(f"TMDB cache: {client.cached_count()} movies; this batch: {posters}/{len(selected)} posters, {backdrops}/{len(selected)} backdrops ({source}).")
    client.close()
