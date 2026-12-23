# Starter movie dataset

2,000 well-known movies, built 22 December 2026. `movies.json` is the full dataset; `movies.js` is generated from it for the site to load.

| Field | Meaning |
|---|---|
| `wikidata_id`, `imdb_id`, `tmdb_id`, `letterboxd_id` | IDs for joining to other services |
| `title`, `year` | English title and first release year (festival premieres count) |
| `runtime_min` | Minutes; may be a different cut from the theatrical one |
| `genres` | One or more of 22 app-friendly genres |
| `directors`, `cast` | Up to 10 cast members; not always in billing order |
| `countries`, `languages` | Origin countries and original languages |
| `rotten_tomatoes`, `metacritic` | Critic scores out of 100, or null |
| `popularity` | Number of Wikipedia and sister-site pages about the movie |
| `wikipedia_url` | English Wikipedia article |

## How movies are chosen

Movies are ranked by `popularity`. Ones whose best critic score is under 25 are dropped, as are ones without a genre, cast or IMDb ID, and shorts.

## Rebuild

From the project root:

    python3 scripts/build_movies.py --out data --count 2000
    python3 scripts/make_movies_js.py data/movies.json

Standard library only, no API key. Delete `.cache` first to get fresh data. The first script also writes `data/movies.csv`, which isn't committed.

The second script writes `data/movies.js`, the file `index.html` loads. It keeps only the fields the site uses and the first 4 cast members. Always regenerate it after changing `movies.json`; don't edit it by hand.

## Sources

- [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing), CC0.
- [prust/wikipedia-movie-data](https://github.com/prust/wikipedia-movie-data), MIT, Copyright (c) 2016 Peter Rust. Cast order and extra genres for US movies.

IMDb files were used only to check the result. No IMDb data is included, because its terms don't allow republishing it.
