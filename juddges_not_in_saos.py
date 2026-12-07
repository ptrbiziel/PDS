import re
import pandas as pd

saos    = pd.read_csv("orzeczenia_art448.csv", dtype=str)
juddges = pd.read_csv("art448_kc_metadata.csv", dtype=str)      

def norm_sig(x):
    x = str(x or "")
    x = re.sub(r"\s+", " ", x).strip().upper()
    x = re.sub(r"\s*/\s*", "/", x)
    return x

SAOS_COL    = "sygnatury"
JUDDGES_COL = "signature"       

saos_sigs = set(saos[SAOS_COL].dropna().map(norm_sig))

juddges["sig_norm"] = juddges[JUDDGES_COL].map(norm_sig)
juddges["in_saos"]  = juddges["sig_norm"].isin(saos_sigs)

print(juddges["in_saos"].value_counts())

not_in_saos = juddges[~juddges["in_saos"]].drop(columns="sig_norm")
not_in_saos.to_csv("juddges_not_in_saos.csv", index=False, encoding="utf-8-sig")
print(len(not_in_saos), "rows saved to juddges_not_in_saos.csv")