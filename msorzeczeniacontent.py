import re, time, random, pathlib
import pandas as pd
import requests
from requests.exceptions import ConnectionError, Timeout
from bs4 import BeautifulSoup

IN_CSV  = "missing_from_saos.csv"
OUT_CSV = "missing_from_saos_with_content.csv"
RAW_DIR = pathlib.Path("raw_docs"); RAW_DIR.mkdir(exist_ok=True)
DELAY   = 3.0

s = requests.Session()
s.headers.update({"User-Agent": "research-scraper (your_email@example.com)",
                  "Accept-Language": "pl,en;q=0.8"})

def get(url):
    for i in range(5):
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 200 and "single_result" in r.text:
                return r.text
            print(f"  HTTP {r.status_code}, retry {i+1}", flush=True)
        except (ConnectionError, Timeout) as e:
            print(f"  {type(e).__name__}, retry {i+1}", flush=True)
        time.sleep(15 * (i + 1))
    return None

def extract_text(html):
    soup = BeautifulSoup(html, "html.parser")
    block = soup.select_one("#content div.single_wrapper div.single_result")
    if block is None:
        return None
    paras = [re.sub(r"\s+", " ", el.get_text()).strip()
             for el in block.find_all(["h2", "p"])]
    return "\n\n".join(p for p in paras if p)

data = pd.read_csv(IN_CSV, dtype=str)
data["url"] = data["url"].str.replace("/details/", "/content/", regex=False)
data["content"] = None                                   # the new column

for i in data.index:
    url = data.at[i, "url"]
    f = RAW_DIR / (re.sub(r"[^\w.-]", "_", url.rsplit("/", 1)[-1])[:150] + ".html")

    if f.exists():
        html = f.read_text(encoding="utf-8")
    else:
        html = get(url)
        if html is None:
            print(f"[{i}] FAILED {url}", flush=True)
            time.sleep(30)
            continue
        f.write_text(html, encoding="utf-8")
        time.sleep(DELAY + random.random())

    data.at[i, "content"] = extract_text(html)           # scraped text goes into this row

    if i % 50 == 0:
        print(f"{i}/{len(data)} done", flush=True)
        data.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")   # checkpoint

data.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")
print("Saved. Rows with content:", data["content"].notna().sum(), "/", len(data))