# Movie Recommender

A small website that suggests a movie. The user picks a few options (filters), then a slot machine animation reveals the pick.

## Site

- `index.html` — the whole site (HTML, CSS, JS in one file). Static: no build step, no installs, no server; it must keep working when opened by double-click (`file://`).
- It loads `data/movies.js` with a `<script>` tag — keep that relative path. Don't switch to `fetch("movies.json")`: browsers block that on `file://`.
- External dependency: Google Fonts, linked from `index.html`.

## Data

The data flows one way:

`scripts/build_movies.py` → `data/movies.json` → `scripts/make_movies_js.py` → `data/movies.js` → `index.html`

- `data/movies.json` — source of truth: 2,000 movies with genres, cast, directors, year, critic scores, and IMDb/TMDB/Letterboxd IDs.
- `data/movies.js` — generated from `movies.json` as `window.MOVIES` (a subset of fields, cast trimmed to 4). **Never edit by hand**; change `movies.json` or the script, then regenerate.
- `data/README.md` — the dataset's README. It contains a source credit that **must be kept**; don't remove or rewrite it. The prust/wikipedia-movie-data MIT credit must also stay in `index.html`'s footer and the header of `movies.js`.
- `scripts/build_movies.py` — rebuilds `movies.json` from Wikidata: `python3 scripts/build_movies.py --out data`.
- `scripts/make_movies_js.py` — regenerates `movies.js`: `python3 scripts/make_movies_js.py data/movies.json`.

Keep this layout: data files in `data/`, scripts in `scripts/`. The project root `README.md` is the project's own README, separate from `data/README.md`. Don't commit download bundles (`*.zip`).

## Git workflow

Never push directly to `main`. Make changes on a feature branch, push the branch, and open a pull request.

## Planned (not yet — don't build unless asked)

- Show which streaming services carry each movie (likely via the TMDB API).
- A list of movies the user has already seen, excluded from suggestions.
- Import of watch history from Letterboxd.
