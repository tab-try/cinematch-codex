# Architecture

```mermaid
flowchart LR
  React[React + Vite frontend] -->|REST /api| FastAPI[FastAPI backend]
  FastAPI --> ML[Scikit-learn TF-IDF model]
  ML --> Data[TMDB CSVs or fictional demo catalog]
  FastAPI --> SQLite[(SQLite watchlist)]
```

The frontend has six routes and never computes recommendations itself. The Vite development proxy forwards `/api` requests to FastAPI. Startup loads CSV records, preprocesses them, loads or trains a cached model, and initializes SQLite. Search and filters operate on catalog metadata. Similar movie requests compare one sparse TF-IDF vector with the matrix. Watchlist requests persist IDs in SQLite; a personalized request averages the saved vectors and ranks unsaved records. The model is trained once per dataset version, not per HTTP request.

The full CSV files are optional for launching but required for real film metadata. The fictional fallback is plainly labeled in the API and UI.
