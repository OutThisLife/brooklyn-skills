"""Read-only arXiv, OpenAlex and Crossref lookups. No account required."""

import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree


def fetch(url, *, xml=False, **params):
    if params:
        url += "?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "ResearchSkill/1.0 (literature lookup)"})
    try:
        with urlopen(request, timeout=25) as response:
            return ElementTree.parse(response).getroot() if xml else json.load(response)
    except HTTPError as error:
        hint = error.headers.get("Retry-After")
        reason = f"HTTP {error.code}"
        if hint:
            reason += f", retry after {hint}"
        raise ValueError(f"{reason}. Check the identifier or use another index.") from None
    except (URLError, TimeoutError, OSError, ValueError, ElementTree.ParseError):
        raise ValueError("Index unavailable or invalid response. Try another source.") from None


def arxiv(query, page):
    import fcntl

    # Serialize across local agents and leave three seconds between API requests.
    cache = Path.home() / ".cache" / "research-skill"
    cache.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (cache / "arxiv.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        lock.seek(0)
        previous = float(lock.read() or 0)
        time.sleep(max(0, min(3, previous + 3 - time.time())))
        try:
            params = {"max_results": 10, "start": (page - 1) * 10}
            if re.fullmatch(r"(?:[0-9]{4}\.[0-9]{4,5}|[a-zA-Z.-]+/[0-9]{7})(?:v[0-9]+)?", query):
                params["id_list"] = query
            else:
                params["search_query"] = query if ":" in query else "all:" + query
            feed = fetch("https://export.arxiv.org/api/query", xml=True, **params)
        finally:
            lock.seek(0)
            lock.truncate()
            lock.write(str(time.time()))
    works = []
    for entry in feed.findall("{*}entry"):
        title = " ".join(entry.findtext("{*}title", "").split())
        if title == "Error":
            raise ValueError("arXiv rejected this query. Check the search syntax.")
        works.append({"id": entry.findtext("{*}id"), "title": title,
                      "authors": [a.text for a in entry.findall("{*}author/{*}name")][:4],
                      "updated": entry.findtext("{*}updated"), "doi": entry.findtext("{*}doi"),
                      "comment": entry.findtext("{*}comment")})
    return {"query": query, "page": page, "works": works}


def alex(path="", **params):
    if key := os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = key
    return fetch("https://api.openalex.org/works" + path, **params)


def normalize(value):
    value = re.sub(r"^(?:https?://(?:dx\.)?doi.org/|doi:\s*|https?://openalex.org/)",
                   "", value.strip(), flags=re.I)
    if re.fullmatch(r"w\d+", value, re.I):
        return value.upper()
    if re.fullmatch(r"10\.\d{4,9}/\S+", value):
        return value
    raise ValueError("Expected an OpenAlex work ID or DOI.")


def summary(work):
    authors = [a["author"]["display_name"] for a in work.get("authorships", [])]
    return {
        "id": work["id"], "title": work.get("title"), "doi": work.get("doi"),
        "year": work.get("publication_year"), "type": work.get("type"),
        "first_authors": authors[:4], "is_retracted": work.get("is_retracted"),
        "open_copy": (work.get("open_access") or {}).get("oa_url"),
        "cited_by_count": work.get("cited_by_count"),
    }


def lookup(action, value, page=1):
    value = value.strip()
    if not value or page < 1:
        raise ValueError("Provide a nonempty query and positive page number.")
    if action == "arxiv":
        return arxiv(value, page)
    if action == "check":
        doi = normalize(value)
        if not doi.startswith("10."):
            raise ValueError("Crossref requires a DOI.")
        record = fetch("https://api.crossref.org/works/" + quote(doi, safe="/"))["message"]
        fields = ("DOI", "title", "publisher", "published", "URL",
                  "updated-by", "update-to", "relation")
        return {**{k: record.get(k) for k in fields},
                "note": "Missing links do not establish that a paper is current."}

    if action == "search":
        params = {"search": value}
    else:
        key = normalize(value)
        if key.startswith("10."):
            key = "https://doi.org/" + quote(key, safe="/")
        if action == "work" or not key.startswith("W"):
            work = alex("/" + key)
            if action == "work":
                return summary(work)
            key = normalize(work["id"])
        # OpenAlex filters describe the returned works relative to the seed.
        relation = {"citations": "cites", "references": "cited_by"}[action]
        params = {"filter": f"{relation}:{key}"}
    data = alex(**params, page=page, per_page=10)
    return {"action": action, "query": value, "page": page, "count": data["meta"]["count"],
            "works": [summary(work) for work in data["results"]]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["arxiv", "search", "work", "references", "citations", "check"])
    parser.add_argument("query", help="Public search terms, OpenAlex ID or DOI")
    parser.add_argument("--page", type=int, default=1)
    args = parser.parse_args()
    try:
        print(json.dumps(lookup(args.action, args.query, args.page), ensure_ascii=False, indent=2))
    except ValueError as error:
        parser.error(str(error))
