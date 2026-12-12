import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MOVIES_DIR = ROOT / "movies"
DATA_DIR = ROOT / "data"
JSON_OUT = DATA_DIR / "movies.json"
JS_OUT = DATA_DIR / "movies.js"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=7) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def parse_markdown(text: str):
    text = text.lstrip("\ufeff")
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)", text, re.DOTALL)
    if not match:
        return {}, text.strip()

    raw_yaml, body = match.group(1), match.group(2).strip()
    meta = {}
    for line in raw_yaml.splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        if v.lower() == "true":
            meta[k] = True
        elif v.lower() == "false":
            meta[k] = False
        elif v == "":
            meta[k] = None
        else:
            try:
                meta[k] = int(v) if "." not in v else float(v)
            except ValueError:
                meta[k] = v
    return meta, body


def lookup_metadata(title: str, year: int | None) -> dict:
    info = {"poster": "", "director": "", "genre": "", "imdb_url": "", "resolved_year": year}

    # 1. IMDb Suggest API (отдает оригинальные HD-постеры с CDN Amazon)
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:48]
    if slug:
        try:
            url = f"https://v3.sg.media-imdb.com/suggestion/{slug[0]}/{urllib.parse.quote(slug)}.json"
            items = [
                x for x in (fetch_json(url).get("d") or [])
                if str(x.get("id", "")).startswith("tt")
                and x.get("qid") in (None, "movie", "tvSeries", "tvMiniSeries", "tvMovie", "short")
            ]
            chosen = None
            if year:
                chosen = next((x for x in items if x.get("y") == year), None)
                if not chosen:
                    chosen = next((x for x in items if x.get("y") and abs(int(x["y"]) - year) <= 1), None)
            if not chosen and items:
                chosen = items[0]

            if chosen:
                info["poster"] = (chosen.get("i") or {}).get("imageUrl", "")
                info["imdb_url"] = f"https://www.imdb.com/title/{chosen['id']}/"
                info["resolved_year"] = year or chosen.get("y")
        except Exception as e:
            print(f"[WARN] IMDb lookup skipped for '{title}': {e}")

    # 2. iTunes Movie API (добирает режиссера, жанр и понимает названия на русском)
    try:
        is_cyrillic = bool(re.search(r"[а-яА-ЯёЁіІїЇєЄ]", title))
        country = "ru" if is_cyrillic else "us"
        q = urllib.parse.quote(f"{title} {year}" if year else title)
        itunes_url = f"https://itunes.apple.com/search?term={q}&media=movie&entity=movie&limit=5&country={country}"
        results = fetch_json(itunes_url).get("results") or []
        match = None
        if year:
            match = next((r for r in results if str(r.get("releaseDate", "")).startswith(str(year))), None)
        if not match and results:
            match = results[0]

        if match:
            info["director"] = match.get("artistName", "")
            info["genre"] = match.get("primaryGenreName", "")
            if not info["poster"] and match.get("artworkUrl100"):
                info["poster"] = match["artworkUrl100"].replace("100x100bb", "600x600bb")
            if not info["resolved_year"] and match.get("releaseDate"):
                info["resolved_year"] = int(match["releaseDate"][:4])
    except Exception as e:
        print(f"[WARN] iTunes lookup skipped for '{title}': {e}")

    return info


def main():
    DATA_DIR.mkdir(exist_ok=True)
    MOVIES_DIR.mkdir(exist_ok=True)

    cache = {}
    if JSON_OUT.exists():
        try:
            for item in json.loads(JSON_OUT.read_text(encoding="utf-8")):
                cache[item["id"]] = item
        except Exception:
            pass

    movies = []
    for md_file in sorted(MOVIES_DIR.glob("*.md")):
        meta, review = parse_markdown(md_file.read_text(encoding="utf-8"))
        movie_id = re.sub(r"\s+", "-", md_file.stem.strip().lower())
        title = str(meta.get("title") or md_file.stem).strip()
        year = int(meta["year"]) if isinstance(meta.get("year"), (int, float)) else None
        rating = float(meta["rating"]) if isinstance(meta.get("rating"), (int, float)) else 0.0

        cached = cache.get(movie_id, {})
        needs_lookup = (
            not cached.get("poster")
            or cached.get("_lookup_title") != title
            or cached.get("_lookup_year") != year
        )

        if meta.get("poster"):
            api_data = {
                "poster": str(meta["poster"]),
                "director": cached.get("director", ""),
                "genre": cached.get("genre", ""),
                "imdb_url": cached.get("imdb_url", ""),
                "resolved_year": year,
            }
        elif needs_lookup:
            print(f"[FETCH] Ищу постер и данные: {title} ({year or '?'})...")
            api_data = lookup_metadata(title, year)
        else:
            api_data = cached

        movies.append({
            "id": movie_id,
            "title": title,
            "year": api_data.get("resolved_year") or year or "—",
            "rating": int(rating) if rating.is_integer() else round(rating, 1),
            "tier": str(meta.get("tier") or "B").strip().upper(),
            "recommend": bool(meta.get("recommend", False)),
            "vibe": str(meta.get("vibe") or "").strip(),
            "watched": str(meta.get("watched") or "").strip(),
            "review": review,
            "poster": api_data.get("poster", ""),
            "director": str(meta.get("director") or api_data.get("director") or ""),
            "genre": str(meta.get("genre") or api_data.get("genre") or ""),
            "imdb_url": api_data.get("imdb_url", ""),
            "_lookup_title": title,
            "_lookup_year": year,
        })

    movies.sort(key=lambda m: (m["watched"], m["rating"]), reverse=True)

    json_str = json.dumps(movies, ensure_ascii=False, indent=2)
    JSON_OUT.write_text(json_str, encoding="utf-8")
    JS_OUT.write_text(f"window.MOVIES_DATA = {json_str};\n", encoding="utf-8")
    print(f"[OK] Собрано фильмов: {len(movies)} -> data/movies.json")


if __name__ == "__main__":
    main()