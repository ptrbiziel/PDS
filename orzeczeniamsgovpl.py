import re, csv, time, math, random, pathlib, sys
import requests
from requests.exceptions import ConnectionError, Timeout
from bs4 import BeautifulSoup

BASE = "https://orzeczenia.ms.gov.pl"
NS = "/".join(["$N"] * 14)
SEARCH_URL = BASE + "/search/advanced/$0022art.$0020448$0022/" + NS + "/score/descending/{page}"          # style A
PAGER_URL  = BASE + "/search.gridpager/{page}?t:ac=advanced/$0022art.$0020448$0022/" + NS + "/score/descending/1"  # style B

RAW = pathlib.Path("raw_pages"); RAW.mkdir(exist_ok=True)
OUT = "signatures_art448.csv"
DELAY = 3.0          # seconds between requests (plus 0-1 s random jitter)
MAX_RETRIES = 5

s = requests.Session()
s.headers.update({
    "User-Agent": "research-scraper (your_email@example.com)",
    "Accept-Language": "pl,en;q=0.8",
})

# ---------- helpers ----------
def get_page(url):
    """GET with retries on network errors and bad statuses. Returns HTML or None."""
    for i in range(MAX_RETRIES):
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 200 and "single_result" in r.text:
                return r.text
            print(f"  HTTP {r.status_code} or no results, retry {i+1}", flush=True)
        except (ConnectionError, Timeout) as e:
            print(f"  {type(e).__name__}, retry {i+1}", flush=True)
        time.sleep(15 * (i + 1))
    return None

def current_page(html):
    soup = BeautifulSoup(html, "html.parser")
    cur = soup.select_one(".t-data-grid-pager span.current")
    return cur.get_text(strip=True) if cur else None

def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for div in soup.select("div.single_result"):
        a = div.select_one("h4 a")
        if not a:
            continue
        ps = [p.get_text(" ", strip=True) for p in div.select("div.title p")]
        joined = " | ".join(ps)
        def g(pat):
            m = re.search(pat, joined)
            return m.group(1) if m else ""
        href = a["href"]
        sig = a.get_text(strip=True)
        rows.append({
            "signature": sig,
            "signature_norm": re.sub(r"\s+", " ", sig).upper(),
            "court": next((p for p in ps if p.startswith("Sąd")), ""),
            "decision_type": ps[0] if ps else "",
            "judgment_date": g(r"Data orzeczenia:\s*(\d{4}-\d{2}-\d{2})"),
            "publication_date": g(r"Data publikacji:\s*(\d{4}-\d{2}-\d{2})"),
            "relevance_pct": g(r"trafność\s*(\d+)%"),
            "doc_id": href.rsplit("/", 1)[-1],
            "url": BASE + href,
        })
    return rows

def total_results(html):
    soup = BeautifulSoup(html, "html.parser")
    t = soup.select_one("span.big_number")
    return int(re.sub(r"\D", "", t.get_text())) if t else None

# ---------- page 1 (also sets session cookies) ----------
f1 = RAW / "page_00001.html"
if f1.exists():
    html1 = f1.read_text(encoding="utf-8")
    s.get(SEARCH_URL.format(page=1), timeout=60)      # re-establish session cookies
else:
    html1 = get_page(SEARCH_URL.format(page=1))
    if not html1:
        sys.exit("Could not load page 1. Check your connection or try again later. "
                 "If it keeps failing, the portal may be blocking scripts: use SAOS instead.")
    f1.write_text(html1, encoding="utf-8")

rows1 = parse(html1)
total = total_results(html1)
per_page = len(rows1)
pages = math.ceil(total / per_page)
print(f"{total} results, {per_page}/page -> {pages} pages", flush=True)

# ---------- work out which URL style actually pages ----------
def style_works(url_fmt):
    html = get_page(url_fmt.format(page=2))
    if html and current_page(html) == "2":
        return html
    return None

print("Testing paging...", flush=True)
html2 = style_works(SEARCH_URL)
if html2:
    URL, style = SEARCH_URL, "A (search URL)"
else:
    time.sleep(DELAY)
    html2 = style_works(PAGER_URL)
    if html2:
        URL, style = PAGER_URL, "B (pager URL)"
    else:
        sys.exit("Neither URL style gives page 2. Open page 2 in your browser, copy its URL "
                 "from the address bar, and adapt URL in this script.")
print("Paging works with style", style, flush=True)
(RAW / "page_00002.html").write_text(html2, encoding="utf-8")

# ---------- download all pages ----------
failed = []
for page in range(3, pages + 1):
    f = RAW / f"page_{page:05d}.html"
    if f.exists():
        continue                                       # resume support
    html = get_page(URL.format(page=page))
    if not html or current_page(html) != str(page):
        print(f"page {page}: failed or wrong page, will list at end", flush=True)
        failed.append(page)
        time.sleep(30)                                 # cool down after a failure
        continue
    f.write_text(html, encoding="utf-8")
    if page % 25 == 0:
        print(f"downloaded up to page {page}/{pages}", flush=True)
    time.sleep(DELAY + random.random())

if failed:
    print("Pages that failed (rerun the script to retry):", failed)

# ---------- parse every saved page into the CSV ----------
all_rows, seen = [], set()
for f in sorted(RAW.glob("page_*.html")):
    for r in parse(f.read_text(encoding="utf-8")):
        if r["doc_id"] not in seen:
            seen.add(r["doc_id"])
            all_rows.append(r)

with open(OUT, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
    w.writeheader()
    w.writerows(all_rows)
print(f"Saved {len(all_rows)} rows to {OUT} (portal reported {total})")