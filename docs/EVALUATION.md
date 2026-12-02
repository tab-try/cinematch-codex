# Measured model inspection

These observations were captured from the running **TMDB 5000 catalog** on December 2, 2026. Recalculate them whenever the CSVs or preprocessing change.

| Measure | Observed value |
|---|---:|
| Raw movie records | 4,803 |
| Usable movie records | 4,803 |
| Available genres | 20 |
| Fitted TF-IDF features | 231,709 |

Searching for “Avatar” returned one title (movie ID 19995). Its top content match was “Aliens” with cosine similarity **0.1965**. The source movie was excluded. The next high-ranked titles included “Alien³,” “Planet of the Apes,” “Moonraker,” and “Mission to Mars.” The top results share science fiction and action or adventure genres, a useful qualitative diagnostic. The ranked list also shows the model's broad genre bias: these films are not necessarily what an individual viewer would prefer.

Saving Avatar to SQLite returned it in the watchlist, including after a FastAPI restart. Personalized recommendations returned five unsaved films and excluded Avatar. Removing it cleared the saved entry. These are functional observations, not recommendation quality metrics.

No labeled relevance or user preference test set is available. Precision, recall, F1, satisfaction, and “accuracy” percentages would be unjustified. Genre overlap is a proxy diagnostic, not proof of preference accuracy. Missing metadata, content bias, and the lack of collaborative signals remain limitations.
