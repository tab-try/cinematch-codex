from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.catalog import load_movies, save_cleaned

if __name__ == "__main__":
    movies, source, raw_count = load_movies()
    save_cleaned(movies)
    print(f"Prepared {len(movies)} usable movies from {raw_count} records ({source}).")
    if source == "Fictional demo":
        print("Demo mode: place both TMDB 5000 CSV files in backend/data/raw/ and run this script again.")
