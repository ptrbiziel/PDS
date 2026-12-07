import os, duckdb
from huggingface_hub import HfApi, hf_hub_download

repo = "JuDDGES/pl-nsa"
files = sorted(f for f in HfApi().list_repo_files(repo, repo_type="dataset")
               if f.endswith(".parquet"))

os.makedirs("matches", exist_ok=True)
con = duckdb.connect()

for f in files:
    out = f"matches/{os.path.basename(f)}"
    if os.path.exists(out):          
        continue
    print("downloading", f, flush=True)
    local = hf_hub_download(repo, f, repo_type="dataset")
    con.execute(f"""
        COPY (
          SELECT * FROM read_parquet('{local.replace(chr(92), '/')}')
          WHERE len(list_filter(
                  extracted_legal_bases,
                  lambda x: regexp_matches(x.article, '(^|[^0-9])448([^0-9]|$)')
                )) > 0
        ) TO '{out}' (FORMAT parquet)
    """)
    os.remove(local)                 
    print("  done", f, flush=True)

print(con.execute("SELECT count(*) FROM 'matches/*.parquet'").fetchone())