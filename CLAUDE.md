# Movie Recommender

A small website that suggests a movie. The user picks a few options (filters), then a slot machine animation reveals the pick.

## Data

- `data/movies.json` — 2,000 movies with genres, cast, directors, year, critic scores, and IMDb/TMDB/Letterboxd IDs. The website reads its movie list from this file.
- `data/README.md` — the dataset's README. It contains a source credit that **must be kept**; don't remove or rewrite it.
- `scripts/build_movies.py` — rebuilds `movies.json` from Wikidata.

Keep this layout: data files in `data/`, scripts in `scripts/`. The project root `README.md` is the project's own README, separate from `data/README.md`.

## Git workflow

Never push directly to `main`. Make changes on a feature branch, push the branch, and open a pull request.

## Planned (not yet — don't build unless asked)

- Show which streaming services carry each movie (likely via the TMDB API).
- A list of movies the user has already seen, excluded from suggestions.
- Import of watch history from Letterboxd.
