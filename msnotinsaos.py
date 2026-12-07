import pandas as pd, re

saos = pd.read_csv("orzeczenia_art448.csv", dtype=str)

SIG_COL = "sygnatury"              

def norm_sig(x):
    x = str(x or "")
    x = re.sub(r"\s+", " ", x).strip().upper()
    x = re.sub(r"\s*/\s*", "/", x)
    return x

ms = pd.read_csv("signatures_art448.csv", dtype=str)
ms["sig"] = ms["signature"].map(norm_sig)

# if a cell can hold several signatures (e.g. "I ACa 1/12, II Ca 5/13"), split them into rows
saos["sig"] = saos[SIG_COL].fillna("").str.split(r"[;,]")
saos = saos.explode("sig")
saos["sig"] = saos["sig"].map(norm_sig)
saos = saos[saos["sig"] != ""]

saos_sigs = set(saos["sig"])
ms["in_saos"] = ms["sig"].isin(saos_sigs)

print(ms["in_saos"].value_counts())
print(f"{ms['in_saos'].mean():.1%} of portal results are already in your SAOS file")

ms[~ms["in_saos"]].to_csv("missing_from_saos.csv", index=False, encoding="utf-8-sig")