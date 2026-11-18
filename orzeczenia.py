import re
import time
import requests
from collections import Counter


URL = "https://www.saos.org.pl/api/search/judgments"

# Sądy z tabeli, bez Sądu Apelacyjnego (orzeka tylko w II instancji).
# Nazwy muszą być identyczne jak w SAOS (wielkość liter ma znaczenie).
SADY = [
    "Sąd Okręgowy w Warszawie",
    "Sąd Okręgowy Warszawa-Praga w Warszawie",
    "Sąd Rejonowy dla Warszawy-Mokotowa w Warszawie",
    "Sąd Rejonowy dla m. st. Warszawy w Warszawie",
    "Sąd Rejonowy dla Warszawy-Śródmieścia w Warszawie",
    "Sąd Rejonowy dla Warszawy-Woli w Warszawie",
    "Sąd Rejonowy dla Warszawy-Żoliborza w Warszawie",
    "Sąd Rejonowy dla Warszawy Pragi-Południe w Warszawie",
    "Sąd Rejonowy dla Warszawy Pragi-Północ w Warszawie",
]

BAZA = {
    "referencedRegulation": '"art. 448"',
#    "lawJournalEntryCode": "1964/93",   # KC; patrz uwaga o tekstach jednolitych
    "judgmentDateFrom": "2008-01-01",
    "judgmentDateTo": "2024-12-31",
    "pageSize": 100,
}

# Repertorium "C" = pierwsza instancja w sprawach cywilnych, np. "I C 123/20".
# Wyklucza m.in. "Ca", "ACa" (apelacje) i "Cz" (zażalenia).
PIERWSZA_INSTANCJA = re.compile(r"^\s*[IVXL]+\s+C\s+\d+/\d+", re.IGNORECASE)


def pierwsza_instancja(item):
    sygnatury = [c.get("caseNumber", "") for c in item.get("courtCases", [])]
    return any(PIERWSZA_INSTANCJA.match(s) for s in sygnatury)


def pobierz(sad):
    wyniki, strona = [], 0
    while True:
        params = {**BAZA, "ccCourtName": sad, "pageNumber": strona}
        r = requests.get(URL, params=params, timeout=30)
        r.raise_for_status()
        partia = r.json().get("items", [])
        if not partia:
            break
        wyniki += partia
        strona += 1
        time.sleep(0.5)  # nie obciążaj serwera
    return wyniki


wszystkie = {}
for sad in SADY:
    items = pobierz(sad)
    pierwsza = [it for it in items if pierwsza_instancja(it)]
    print(f"{sad}: {len(items)} wszystkich, {len(pierwsza)} w I instancji")
    for it in pierwsza:
        wszystkie[it["id"]] = it  # słownik usuwa ewentualne duplikaty

print("Razem w I instancji:", len(wszystkie))


# Punkt 2: typy dokumentów i duplikaty sygnatur

print(Counter(it["judgmentType"] for it in wszystkie.values()))

sprawy = Counter(
    (it["division"]["court"]["name"], c["caseNumber"])
    for it in wszystkie.values()
    for c in it.get("courtCases", [])
)
duplikaty = {k: v for k, v in sprawy.items() if v > 1}
print("Unikalnych spraw:", len(sprawy), "| sygnatur z >1 dokumentem:", len(duplikaty))

# Punkt 3: liczba orzeczeń w każdym roku
lata = Counter(it["judgmentDate"][:4] for it in wszystkie.values())
for rok in sorted(lata):
    print(rok, lata[rok])