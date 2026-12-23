# Movie Picker

Can't decide what to watch? Pick a genre, an era, a length and a critics' score, then pull the lever. A slot machine spins and lands on three movies, each with its director, stars, critic scores and links to Wikipedia and Letterboxd.

The list has 2,000 well-known movies.

## Open the site

Double-click `index.html`. That's it: no build step, no installs, no server.

The page needs the `data` folder next to it, because it loads the movie list from `data/movies.js`. It also loads its fonts from Google Fonts, so it looks best online; offline it falls back to system fonts.

Your last choices are remembered in the browser for next time.

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole site: HTML, CSS and JavaScript in one file |
| `data/movies.js` | The movie list the page loads. Generated, don't edit by hand |
| `data/movies.json` | The full movie list, with more fields, that `movies.js` is made from |
| `data/README.md` | What each field means, how movies are chosen, and data sources |
| `scripts/build_movies.py` | Rebuilds `movies.json` from Wikidata |
| `scripts/make_movies_js.py` | Turns `movies.json` into `movies.js` |

## Rebuild the movie list

Only needed to refresh or change the data. From the project root, using Python 3 with no extra packages:

```bash
python3 scripts/build_movies.py --out data --count 2000
python3 scripts/make_movies_js.py data/movies.json
```

The first step downloads from Wikidata and takes a while; the second takes a second. See [data/README.md](data/README.md) for details.

## Data credits

- [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing), CC0.
- [prust/wikipedia-movie-data](https://github.com/prust/wikipedia-movie-data), MIT, Copyright (c) 2016 Peter Rust.
