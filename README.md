# CineMatch AI

## Deploy on Streamlit Community Cloud

This repository includes a Streamlit version of CineMatch at the root `app.py`.
It loads the bundled processed catalog of 4,803 movies, so deployment does not
need the raw TMDB CSV files. A TMDB API key is optional and enables posters,
current details, and search beyond the bundled catalog.

1. Fork or connect this repository in Streamlit Community Cloud.
2. Choose the `main` branch and set the main file path to `app.py`.
3. In **Advanced settings → Secrets**, add your TMDB v3 API key as:

   ```toml
   TMDB_API_KEY = "your_tmdb_v3_api_key"
   ```

4. Deploy. Streamlit installs the root `requirements.txt` automatically.

To run it locally, install the root requirements and run
`streamlit run app.py` from the repository root. For local TMDB access, set
`TMDB_API_KEY` in your environment or in `.streamlit/secrets.toml`. Never commit
the key. The Streamlit watchlist lasts for the browser session; the original
React/FastAPI application below uses SQLite for persistence. Content-based
recommendations use the bundled catalog. TMDB-only titles use TMDB's
recommendations; they do not contribute to the local watchlist preference model.

A local movie discovery application with a React interface, FastAPI backend, Scikit-learn content based recommender, and persistent SQLite watchlist. The main goal is to search a movie, inspect its metadata, and find related titles from their descriptions, genres, keywords, cast, and director.

## What works

- Search by partial title, browse genres, filter year and minimum rating, sort, and paginate.
- Search TMDB when a title is absent from the local catalog, then open its details and TMDB recommendations.
- Open movie details and inspect available metadata.
- Fetch movie posters, backdrops, and current details from TMDB when an API key is configured. The key stays in the backend, and responses are cached locally.
- Generate ranked movie recommendations with cosine similarity scores and shared metadata.
- Save and remove movies from a local SQLite watchlist; use saved films to build a preference vector.
- Run with a clearly labeled fictional demo catalog when TMDB files are unavailable.
- Read the pipeline and live catalog statistics on the About page.

## Stack and architecture

React 19, Vite, TypeScript, Tailwind CSS, React Router, and Lucide on the frontend. FastAPI, Pandas, Scikit-learn, SciPy, and SQLite on the backend. The browser calls `/api/*` through a Vite proxy. FastAPI keeps a trained TF-IDF model in memory; the sparse matrix is compared on demand. See [ARCHITECTURE.md](docs/ARCHITECTURE.md), [ML_METHODOLOGY.md](docs/ML_METHODOLOGY.md), and [EVALUATION.md](docs/EVALUATION.md).

## Windows setup

Use Python 3.11 or newer and Node 22 or newer. In PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/prepare_data.py
python scripts/train_model.py
# Optional: copy .env.example to .env, set your TMDB v3 key, then warm artwork:
Copy-Item .env.example .env
python scripts/prefetch_tmdb.py --limit 150
python -m uvicorn app.main:app --reload --port 8000
```

In a second PowerShell terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). API docs are at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Dataset

**Current workspace status:** both TMDB 5000 CSVs are present. Preparation produced 4,803 usable movies; training produced 231,709 TF-IDF features across 20 genres. The app expects `backend/data/raw/tmdb_5000_movies.csv` and `backend/data/raw/tmdb_5000_credits.csv`. Obtain them from the [TMDB 5000 Movie Dataset on Kaggle](https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata), subject to its terms, and place both files there. The app does not download an unverified mirror. Re-run `prepare_data.py` and `train_model.py`, then restart FastAPI whenever these files change. Raw CSV files and generated artifacts are ignored by Git.

Without those files, 12 **fictional** records provide an offline functional demonstration. The UI labels this mode. Demo records have no claimed ratings, release years, cast, or posters. The TMDB CSVs do not supply poster paths; an optional backend TMDB connection fills in movie artwork and details. If the key or network is unavailable, a typographic film art fallback appears. The journey using the real movie “Avatar” requires the TMDB files.

The backend reads `TMDB_API_KEY` from its environment or `backend/.env`. Keep that file private; it is ignored by Git. Movie details are cached in `backend/data/tmdb_cache.db` for seven days; poster images are served and cached by the local API so browsers do not need to reach TMDB's image host directly. A title absent from the CSV can be found through TMDB search and opened in the app. TMDB-only titles use TMDB recommendations; the trained recommender continues to use the local CSV model. The About page includes TMDB's required attribution.

## Tests

```powershell
cd backend
python -m pytest -q
cd ..\frontend
npm test
npm run build
```

## Demonstration sequence

1. Show the dataset label and catalog statistics.
2. Search a title in Explore and open its detail page.
3. Generate similar movies and explain the similarity score.
4. Save two titles; refresh the watchlist to show SQLite persistence.
5. Generate watchlist recommendations and explain the averaged preference vector.
6. Filter by genre; open About to walk through the ML pipeline.

## Evaluation and limits

The About page reports measured record and feature counts from the running model. Similarity is content proximity, not user preference probability or accuracy. Genre overlap is only a proxy diagnostic. The model has no collaborative behavior, feedback loop, streaming availability, or independent poster catalog. Missing metadata can reduce match quality; a new watchlist has no personal profile. Future work could add user feedback and a defensible relevance evaluation set.

## Troubleshooting

If the frontend shows an API error, check that FastAPI is listening on port 8000. If demo mode persists after adding CSVs, rerun the preparation and training scripts and restart the backend. If PowerShell blocks venv activation, run the venv Python executable directly, for example `.\.venv\Scripts\python.exe scripts\train_model.py`.
