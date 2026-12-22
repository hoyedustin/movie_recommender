#!/usr/bin/env python3
"""Build movies.json: a starter list of well-known movies for the movie picker.

Sources
  Wikidata (CC0)                    titles, dates, runtime, genres, people, IDs, scores
  prust/wikipedia-movie-data (MIT)  billing-order cast for US releases

Usage: python3 build_movies.py [--count 2000] [--out DIR] [--cache DIR]
Standard library only. Responses are cached, so an interrupted run resumes.
"""
import argparse, csv, hashlib, json, re, time
import urllib.error, urllib.parse, urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from statistics import median_low

SPARQL = "https://query.wikidata.org/sparql"
WIKI_MOVIES = ("https://raw.githubusercontent.com/prust/wikipedia-movie-data/"
               "master/movies.json")
AGENT = "movie-picker-dataset/1.0 (python-urllib)"
MAX_CAST = 10
# Wikidata stores names that are the same in every language under "mul" only.
LANGS = '"en", "mul"'
# Films whose Wikidata record has a wrong earliest date.
YEAR_FIXES = {"tt0097937": 1989}  # My Left Foot
WORKERS = 3  # Wikidata allows five parallel queries per client

# Wikidata has hundreds of fine-grained genres. Each keyword maps to a genre
# that makes sense as a button in the app; a movie can match several.
GENRE_KEYWORDS = {
    "Action": ["action", "martial arts", "superhero", "swashbuckler"],
    "Adventure": ["adventure", "swashbuckler", "road movie"],
    "Animation": ["animated", "animation", "anime"],
    "Biography": ["biographical", "biopic"],
    "Comedy": ["comedy", "parody", "satire", "comedic"],
    "Crime": ["crime", "gangster", "heist", "mafia", "police", "detective"],
    "Documentary": ["documentary"],
    "Drama": ["drama", "melodrama", "tragedy"],
    "Family": ["family", "children"],
    "Fantasy": ["fantasy", "fairy tale"],
    "History": ["historical"],
    "Horror": ["horror", "slasher", "zombie", "vampire", "monster"],
    "Musical": ["musical"],
    "Mystery": ["mystery", "detective", "whodunit"],
    "Noir": ["film noir"],
    "Romance": ["romance", "romantic"],
    "Science Fiction": ["science fiction", "sci-fi", "cyberpunk", "dystopian"],
    "Sports": ["sport", "boxing"],
    "Superhero": ["superhero"],
    "Thriller": ["thriller", "spy film"],
    "War": ["war film", "war drama", "anti-war"],
    "Western": ["western"],
}
WIKI_GENRES = {"Animated": "Animation", "Historical": "History",
               "Sport": "Sports", "Suspense": "Thriller", "Slasher": "Horror",
               "Spy": "Thriller", "Satire": "Comedy", "Martial Arts": "Action"}


def fetch(url, cache, data=None):
    key = hashlib.sha256((url + (data or "")).encode()).hexdigest()[:24]
    path = cache / key
    if path.exists():
        return path.read_text(encoding="utf-8")
    headers = {"User-Agent": AGENT, "Accept": "application/sparql-results+json"}
    for attempt in range(6):
        try:
            req = urllib.request.Request(
                url, data=data.encode() if data else None, headers=headers)
            with urllib.request.urlopen(req, timeout=90) as r:
                text = r.read().decode("utf-8")
            json.loads(text)  # a timed-out query can return a truncated body
            path.write_text(text, encoding="utf-8")
            return text
        except (urllib.error.URLError, TimeoutError, ValueError, ConnectionError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code in (400, 403):
                raise
            if attempt == 5:
                raise
            wait = 5 * 2 ** attempt
            if isinstance(e, urllib.error.HTTPError):
                retry = e.headers.get("Retry-After") or ""
                wait = max(wait, int(retry) if retry.isdigit() else 0)
            print(f"  retrying in {wait}s: {e}")
            time.sleep(wait)


def sparql(query, cache):
    body = urllib.parse.urlencode({"query": query, "format": "json"})
    rows = json.loads(fetch(SPARQL, cache, body))["results"]["bindings"]
    return [{k: v["value"] for k, v in r.items()} for r in rows]


def qid(uri):
    return uri.rsplit("/", 1)[-1]


def candidates(cache, min_links):
    """Films with at least min_links Wikipedia language editions, by year."""
    found = {}
    spans = [(1900, 1930), (1930, 1940), (1940, 1950), (1950, 1960)]
    spans += [(y, y + 2) for y in range(1960, date.today().year + 1, 2)]
    for start, end in spans:
        rows = sparql(f"""SELECT DISTINCT ?f ?n WHERE {{
          ?f wdt:P577 ?d . hint:Prior hint:rangeSafe true .
          FILTER(?d >= "{start}-01-01T00:00:00Z"^^xsd:dateTime &&
                 ?d < "{end}-01-01T00:00:00Z"^^xsd:dateTime)
          ?f wikibase:sitelinks ?n . FILTER(?n >= {min_links})
          ?f wdt:P31/wdt:P279* wd:Q11424 .
        }}""", cache)
        for r in rows:
            found[qid(r["f"])] = int(r["n"])
        print(f"  {start}-{end - 1}: {len(rows)}")
    return found


def batches(items, size):
    for i in range(0, len(items), size):
        yield " ".join("wd:" + q for q in items[i:i + size])


def details(ids, cache):
    films = {q: defaultdict(set) for q in ids}
    single = {"P577": "date", "P345": "imdb_id", "P4947": "tmdb_id",
              "P6127": "letterboxd_id", "P2047": "runtime"}
    linked = {"P136": "genre", "P57": "director", "P495": "country",
              "P364": "language", "P31": "kind"}

    def facts(values):
        for r in sparql(f"""SELECT ?f ?label ?lang ?article WHERE {{
              VALUES ?f {{ {values} }}
              OPTIONAL {{ ?f rdfs:label ?label . FILTER(LANG(?label) IN ({LANGS})) BIND(LANG(?label) AS ?lang) }}
              OPTIONAL {{ ?article schema:about ?f ;
                          schema:isPartOf <https://en.wikipedia.org/> . }}
            }}""", cache):
            if "label" in r:
                films[qid(r["f"])]["label"].add((r["lang"], r["label"]))
            if "article" in r:
                films[qid(r["f"])]["article"].add(r["article"])
        props = " ".join("wdt:" + p for p in single)
        for r in sparql(f"""SELECT ?f ?p ?v WHERE {{
              VALUES ?f {{ {values} }} VALUES ?p {{ {props} }} ?f ?p ?v .
            }}""", cache):
            films[qid(r["f"])][single[qid(r["p"])]].add(r["v"])
        props = " ".join("wdt:" + p for p in linked)
        for r in sparql(f"""SELECT ?f ?p ?v ?label (LANG(?label) AS ?lang) WHERE {{
              VALUES ?f {{ {values} }} VALUES ?p {{ {props} }} ?f ?p ?v .
              ?v rdfs:label ?label . FILTER(LANG(?label) IN ({LANGS}))
            }}""", cache):
            films[qid(r["f"])][linked[qid(r["p"])]].add(
                (qid(r["v"]), r["lang"], r["label"]))
        # Review scores: Rotten Tomatoes (Q105584) and Metacritic (Q150248).
        for r in sparql(f"""SELECT ?f ?by ?score ?method WHERE {{
              VALUES ?f {{ {values} }} VALUES ?by {{ wd:Q105584 wd:Q150248 }}
              ?f p:P444 ?s . ?s ps:P444 ?score ; pq:P447 ?by .
              OPTIONAL {{ ?s pq:P459 ?m . ?m rdfs:label ?method .
                          FILTER(LANG(?method) = "en") }}
            }}""", cache):
            films[qid(r["f"])]["score"].add(
                (qid(r["by"]), r["score"], r.get("method", "")))

    def cast(values):
        for r in sparql(f"""SELECT ?f ?a ?label (LANG(?label) AS ?lang) ?n ?order WHERE {{
              VALUES ?f {{ {values} }}
              {{ ?f p:P161 ?s . ?s ps:P161 ?a }} UNION
              {{ ?f p:P725 ?s . ?s ps:P725 ?a }}  # voice actors
              ?a wikibase:sitelinks ?n ; rdfs:label ?label .
              FILTER(LANG(?label) IN ({LANGS}))
              OPTIONAL {{ ?s pq:P1545 ?order }}
            }}""", cache):
            films[qid(r["f"])]["cast"].add(
                (qid(r["a"]), r["lang"], r["label"], int(r["n"]), r.get("order", "")))

    # Each batch holds different films, so the workers never share a record.
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(facts, batches(ids, 100)))
        list(pool.map(cast, batches(ids, 50)))
    return films


def names(entries):
    """One name per linked item, preferring the English label ("en" < "mul")."""
    best = {}
    for item, _, label in sorted(entries):
        best.setdefault(item, label)
    return set(best.values())


def app_genres(labels, extra, animated):
    out = set()
    for label in labels:
        low = label.lower()
        for genre, words in GENRE_KEYWORDS.items():
            if any(re.search(r"\b" + re.escape(w), low) for w in words):
                out.add(genre)
    for g in extra:
        g = WIKI_GENRES.get(g, g)
        if g in GENRE_KEYWORDS:
            out.add(g)
    # Visual-effects films such as Avatar carry a computer-animation genre too.
    if not animated and "Animated" not in extra:
        out.discard("Animation")
    return sorted(out)


def percent(scores, reviewer):
    """Critic score on a 0-100 scale; the lowest value if several disagree."""
    vals = []
    for by, score, method in scores:
        if by != reviewer or "average" in method.lower() or "audience" in method.lower():
            continue
        m = re.fullmatch(r"(\d{1,3})(?:\s*%|/100)", score.strip())
        if m and int(m[1]) <= 100:
            vals.append(int(m[1]))
    return min(vals) if vals else None


def cast_list(people, billed):
    """Billing order where known, otherwise the best-known actors first."""
    billed = [n for n in billed or [] if not n.lower().startswith("voice")]
    if len(billed) >= 3:
        return billed[:MAX_CAST]
    best = {}
    for item, _, label, links, order in sorted(people):
        best.setdefault(item, (int(order) if order.isdigit() else 999, -links, label))
    return list(dict.fromkeys(billed + [p[2] for p in sorted(best.values())]))[:MAX_CAST]


def build(films, links, wiki):
    movies = []
    today = date.today().isoformat()
    for q, f in films.items():
        kinds = names(f["kind"])
        if not f["label"] or not f["date"] or min(f["date"])[:10] > today:
            continue
        if any(re.search(r"series|miniseries|short film", k) for k in kinds):
            continue
        all_runtimes = [float(r) for r in f["runtime"]]
        if all_runtimes and max(all_runtimes) < 40:
            continue
        article = min(f["article"], default="")
        slug = urllib.parse.unquote(article.rsplit("/wiki/", 1)[-1])
        w = wiki.get(slug, {})
        runtimes = [r for r in all_runtimes if 40 <= r <= 600]
        rt, mc = percent(f["score"], "Q105584"), percent(f["score"], "Q150248")
        imdb = min((i for i in f["imdb_id"] if i.startswith("tt")), default=None)
        movies.append({
            "wikidata_id": q,
            "imdb_id": imdb,
            "tmdb_id": min((int(i) for i in f["tmdb_id"] if i.isdigit()), default=None),
            "letterboxd_id": min(f["letterboxd_id"], default=None),
            "title": min(f["label"])[1],
            "year": YEAR_FIXES.get(imdb, int(min(f["date"])[:4])),
            "runtime_min": round(median_low(runtimes)) if runtimes else None,
            "genres": app_genres(names(f["genre"]) | kinds, w.get("genres", []),
                                 any(re.search(r"animat|anime", k) for k in kinds)),
            "directors": sorted(names(f["director"])),
            "cast": cast_list(f["cast"], w.get("cast")),
            "countries": sorted(names(f["country"])),
            "languages": sorted(names(f["language"])),
            "rotten_tomatoes": rt,
            "metacritic": mc,
            "popularity": links[q],
            "wikipedia_url": article or None,
        })
    return movies


def pick(movies, count):
    """Best-known first, dropping movies that critics panned."""
    keep = []
    for m in movies:
        scores = [s for s in (m["rotten_tomatoes"], m["metacritic"]) if s is not None]
        if scores and max(scores) < 25:
            continue
        if not m["genres"] or not m["cast"] or not m["imdb_id"]:
            continue
        keep.append(m)
    keep.sort(key=lambda m: (-m["popularity"], -(m["rotten_tomatoes"] or 0), m["title"]))
    return keep[:count]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--count", type=int, default=2000)
    ap.add_argument("--min-links", type=int, default=20)
    ap.add_argument("--out", type=Path, default=Path("."))
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    a = ap.parse_args()
    a.cache.mkdir(parents=True, exist_ok=True)
    a.out.mkdir(parents=True, exist_ok=True)

    print("Finding candidate films")
    links = candidates(a.cache, a.min_links)
    # Extra candidates cover the ones that pick() drops.
    ids = sorted(links, key=lambda q: (-links[q], q))[:int(a.count * 1.6)]
    print(f"{len(links)} candidates; fetching details for {len(ids)}")
    films = details(ids, a.cache)
    wiki = {m["href"].replace("_", " "): m
            for m in json.loads(fetch(WIKI_MOVIES, a.cache)) if m.get("href")}
    wiki = {k.replace(" ", "_"): v for k, v in wiki.items()}
    movies = pick(build(films, links, wiki), a.count)

    (a.out / "movies.json").write_text(
        json.dumps(movies, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(a.out / "movies.csv", "w", newline="", encoding="utf-8") as fh:
        out = csv.DictWriter(fh, fieldnames=list(movies[0]))
        out.writeheader()
        for m in movies:
            out.writerow({k: "|".join(v) if isinstance(v, list) else v
                          for k, v in m.items()})
    print(f"Wrote {len(movies)} movies")
    print(Counter(g for m in movies for g in m["genres"]).most_common())


if __name__ == "__main__":
    main()
