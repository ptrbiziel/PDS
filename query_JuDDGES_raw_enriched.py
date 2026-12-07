import os, shutil, duckdb
from huggingface_hub import HfApi, hf_hub_download

repo = "JuDDGES/pl-court-raw-enriched"
files = sorted(f for f in HfApi().list_repo_files(repo, repo_type="dataset")
               if f.endswith(".parquet"))
print(len(files), "files")

KC = "WDU19640160093"                       # Kodeks cywilny
ART_RE  = r"(^|;)\s*art\.?\s*448([^0-9]|$)"
META_RE = r"art\.?\s*448([^0-9]|$)"

FLAGS = rf"""
  coalesce(len(list_filter(text_legal_bases,
      lambda x: x.isap_id = '{KC}' AND regexp_matches(x.art, '{ART_RE}'))) > 0, false) AS hit_text_kc,
  coalesce(len(list_filter(text_legal_bases,
      lambda x: regexp_matches(x.art, '{ART_RE}'))) > 0, false)                         AS hit_text_any,
  coalesce(len(list_filter(legal_bases,
      lambda x: regexp_matches(x, '{META_RE}'))) > 0, false)                            AS hit_meta
"""

os.makedirs("matches_common", exist_ok=True)
TMP = "tmp_dl"
con = duckdb.connect()

# ---------- 1. download, filter, delete ----------
for f in files:
    out = f"matches_common/{os.path.basename(f)}"
    if os.path.exists(out):
        continue
    print("processing", f, flush=True)
    local = hf_hub_download(repo, f, repo_type="dataset", local_dir=TMP).replace("\\", "/")
    con.execute(f"""
        COPY (
          SELECT * FROM (SELECT *, {FLAGS} FROM read_parquet('{local}'))
          WHERE hit_text_kc OR hit_text_any OR hit_meta
        ) TO '{out}' (FORMAT parquet)
    """)
    os.remove(local)
shutil.rmtree(TMP, ignore_errors=True)

SRC = "matches_common/*.parquet"

# ---------- 2. counts ----------
print(con.execute(f"""
    SELECT count(*)                                         AS judgments_total,
           count(*) FILTER (WHERE hit_text_kc)              AS civil_code_text,
           count(*) FILTER (WHERE hit_text_any)             AS any_act_text,
           count(*) FILTER (WHERE hit_meta)                 AS in_court_metadata,
           count(*) FILTER (WHERE hit_meta AND NOT hit_text_any) AS metadata_only,
           count(*) FILTER (WHERE hit_text_any AND NOT hit_meta) AS text_only
    FROM '{SRC}'
""").df().T)

print(con.execute(f"""
    SELECT count(*) AS art448_entries
    FROM '{SRC}', UNNEST(text_legal_bases) AS t(x)
    WHERE regexp_matches(x.art, '{ART_RE}')
""").fetchone())

# ---------- 3. CSV export (no full text, nested columns as JSON) ----------
cols = con.execute(f"DESCRIBE SELECT * FROM '{SRC}'").df()
print(cols[["column_name", "column_type"]].to_string())

HEAVY = {"text", "full_text", "content", "reasons", "reasons_for_judgment"}  # adjust after seeing the list
parts = []
for name, typ in zip(cols["column_name"], cols["column_type"]):
    if name.lower() in HEAVY:
        continue
    if "[" in typ or "STRUCT" in typ or "MAP" in typ:
        parts.append(f'to_json("{name}") AS "{name}"')
    else:
        parts.append(f'"{name}"')
sel = ", ".join(parts)

con.execute(f"COPY (SELECT {sel} FROM '{SRC}' ORDER BY hit_text_kc DESC) "
            f"TO 'art448_metadata.csv' (HEADER, DELIMITER ',')")
con.execute(f"COPY (SELECT {sel} FROM '{SRC}' WHERE hit_text_kc) "
            f"TO 'art448_kc_metadata.csv' (HEADER, DELIMITER ',')")
print("saved art448_metadata.csv and art448_kc_metadata.csv")