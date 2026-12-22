# Starter movie dataset

2,000 well-known movies, built 22 December 2026. `movies.json` is for the app.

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

Standard library only, no API key. Delete `.cache` first to get fresh data. The script also writes `data/movies.csv`, which isn't committed.

## Sources

- [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing), CC0.
- [prust/wikipedia-movie-data](https://github.com/prust/wikipedia-movie-data), MIT, Copyright (c) 2016 Peter Rust. Cast order and extra genres for US movies.

IMDb files were used only to check the result. No IMDb data is included, because its terms don't allow republishing it.
