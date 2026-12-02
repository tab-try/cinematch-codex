# Viva questions and short answers

1. **What is machine learning?** A method that fits patterns from data to support predictions or rankings.
2. **What is a recommender?** A system that ranks items likely to be relevant to a user or a chosen item.
3. **Which type does CineMatch use?** Content based filtering.
4. **What does content based mean?** It compares item attributes rather than other users' behavior.
5. **Why use TF-IDF?** It weights terms by their usefulness within the catalog.
6. **What is term frequency?** The occurrence of a term in a movie's combined text.
7. **What is inverse document frequency?** A weight that reduces the influence of terms common to many movies.
8. **Why remove stop words?** Common words add little meaning to similarity.
9. **Why include bigrams?** Two word phrases can preserve useful context.
10. **How are movies represented?** As sparse numeric TF-IDF vectors.
11. **Why sparse matrices?** Most movies use only a small fraction of all terms, so sparse storage saves memory.
12. **What is cosine similarity?** The normalized dot product between two vectors.
13. **What does a score mean?** Similarity of content representation, not liking probability.
14. **How are results ranked?** By descending cosine score.
15. **Why exclude the selected movie?** It would otherwise match itself perfectly.
16. **How are genres weighted?** Their terms are repeated in the combined text.
17. **How is missing metadata handled?** Missing fields become empty values and are omitted from display.
18. **How are credits merged?** Credits `movie_id` joins movie `id`.
19. **Why use stable IDs?** Titles can be duplicated or changed.
20. **How does title search work?** Case insensitive substring matching with prefix matches first.
21. **How does personalization work?** The mean vector of saved films becomes a preference profile.
22. **What if the watchlist is empty?** No personal results are returned, and the UI invites saving films.
23. **Where is the watchlist stored?** In a local SQLite database.
24. **Does it survive restart?** Yes; SQLite writes a file on disk.
25. **Why FastAPI?** It offers typed endpoints, validation, and interactive API documentation.
26. **Why React?** It makes connected search, filters, routes, and watchlist state manageable.
27. **What does Vite do?** It serves and builds the frontend locally.
28. **Where is ML executed?** In the Python backend, never in the browser.
29. **Is the model retrained per request?** No; it is cached and loaded at startup.
30. **What happens for an invalid ID?** The API returns HTTP 404.
31. **What is cold start?** A new user has no saved movies for a personal profile.
32. **What is a key limitation?** Similar content does not always imply personal interest.
33. **Can genre overlap prove accuracy?** No; it is only a proxy diagnostic.
34. **What evaluation is defensible here?** Counts and qualitative inspection, until labeled relevance data exists.
35. **How can this improve?** Add feedback, user behavior, and a labeled evaluation set.
36. **What is demo mode?** A clearly marked fictional catalog used when the TMDB CSVs are absent.
