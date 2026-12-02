# Frontend design notes

Kind: software product. CineMatch AI is a local movie discovery application, so the interface leads with its own search, catalog, recommendation results, and saved collection.

The brief calls for a premium dark film interface. The system uses a near-black background, warm amber action color, Manrope headings, DM Sans body text, a single square-corner button family, consistent content edges, and restrained hover and focus motion. The hero enters once on load. Poster paths are not part of the TMDB 5000 CSVs, so the app uses title-driven typographic fallback art rather than broken images or unrelated stock film posters.

Home screen plan: featured film and primary actions; catalog card grid; genre exploration; short ML explanation and route into the recommender. Inner pages use the same navigation, typography, controls, and card treatment. The functional app remains a routed React interface, so section height rules from the single-page Taste Skill starter do not map directly to every data-driven route.

Taste Skill utilities used: hero and palette deals were inspected, its finish gate was armed and run, and its `shoot.mjs` captured rendered screenshots at 1440, 1024, 768, and 390 pixels. Visual review led to a stronger hero boundary, less decorative text behind the headline, and larger mobile card controls. Remaining gate findings are documented in the final project report.
