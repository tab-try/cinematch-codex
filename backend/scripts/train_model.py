from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender import train_recommender

if __name__ == "__main__":
    model = train_recommender()
    model.save()
    print(f"Trained TF-IDF on {len(model.movies)} movies; {len(model.vectorizer.vocabulary_)} features ({model.source}).")
