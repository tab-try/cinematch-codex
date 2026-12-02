# ML methodology

## Content based filtering

Each movie is represented by its overview plus weighted genre, keyword, cast, and director terms. Genres are repeated three times and keywords twice in the text representation so these structured fields influence the vector more than a single mention in a description. Missing fields become empty text. The vocabulary is fit across the entire loaded catalog with `TfidfVectorizer` using English stop word removal and unigrams and bigrams.

TF-IDF gives high weight to terms that are frequent in one movie and less common across the catalog. Its output is a sparse matrix, which stores nonzero values without allocating a dense movie by feature table. The implementation does not build a dense all pairs similarity matrix.

For vectors A and B:

`cos(A, B) = (A · B) / (||A|| × ||B||)`

The selected film's vector is compared with the catalog on demand, ranked by descending cosine similarity, and excluded from its own results. A score is a measure of textual content proximity, not a probability that a viewer will like the film. Shared genres and keywords are reported only when they actually overlap.

For watchlist recommendations, saved movie vectors are averaged into one sparse preference profile. The profile is compared with every catalog vector, and saved films are excluded. An empty watchlist returns no recommendations.

## Example

In the **fictional demo catalog**, “The Last Signal” and “Orbit of Silence” both contain science fiction, space, and signal related metadata. They should rank near one another. This illustrates the method; it is not an accuracy claim.

## Evaluation and limitations

The status endpoint exposes actual raw record count, usable record count, genre count, and fitted feature count for the loaded dataset. Recommendation examples and scores should be captured from the live API during a presentation. Inspecting shared genres can reveal obvious mismatches, but genre overlap alone does not establish user preference accuracy. There is no held out preference dataset, so precision, recall, F1, or satisfaction percentages are not claimed. Cold start, missing metadata, similar-item bias, and lack of collaborative signals remain limitations. A future evaluation would require labeled relevant movie pairs or real user interactions.
