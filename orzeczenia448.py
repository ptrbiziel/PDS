import csv
import time
import requests

URL = "https://www.saos.org.pl/api/search/judgments"

BAZA = {
    "referencedRegulation": '"art. 448"',
    # "lawJournalEntryCode": "1964/93",   # KC; odkomentuj, aby ograniczyć do art. 448 Kodeksu cywilnego
    "judgmentDateFrom": "2008-01-01",
    "judgmentDateTo": "2026-12-31",
    "pageSize": 100,
}

PLIK_CSV = "orzeczenia_art448.csv"

KOLUMNY = [
    "id",
    "sygnatury",
    "data_orzeczenia",
    "typ_orzeczenia",
    "sad",
    "wydzial",
    "tresc",
    "link",
]


def na_wiersz(item):
    """Spłaszcza jeden rekord z API do wiersza CSV."""
    division = item.get("division") or {}
    court = division.get("court") or {}
    sygnatury = "; ".join(c.get("caseNumber", "") for c in item.get("courtCases", []))
    return {
        "id": item.get("id"),
        "sygnatury": sygnatury,
        "data_orzeczenia": item.get("judgmentDate", ""),
        "typ_orzeczenia": item.get("judgmentType", ""),
        "sad": court.get("name", ""),
        "wydzial": division.get("name", ""),
        "tresc": item.get("textContent", ""),
        "link": f"https://www.saos.org.pl/judgments/{item.get('id')}",
    }


def main():
    strona = 0
    lacznie = 0
    laczna_liczba_api = None

    # utf-8-sig, żeby Excel poprawnie wyświetlał polskie znaki
    with open(PLIK_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=KOLUMNY)
        writer.writeheader()

        while True:
            params = {**BAZA, "pageNumber": strona}
            r = requests.get(URL, params=params, timeout=30)
            r.raise_for_status()
            dane = r.json()

            if laczna_liczba_api is None:
                laczna_liczba_api = dane.get("info", {}).get("totalResults")
                print("Liczba wyników według API:", laczna_liczba_api)

            items = dane.get("items", [])
            if not items:
                break

            # Brak deduplikacji: każdy rekord zwrócony przez API trafia do CSV.
            for it in items:
                writer.writerow(na_wiersz(it))
            lacznie += len(items)

            print(f"Strona {strona}: +{len(items)} (razem {lacznie})")
            strona += 1
            time.sleep(0.5)  # nie obciążaj serwera

    print(f"Zapisano {lacznie} wierszy do {PLIK_CSV}")
    if laczna_liczba_api is not None and laczna_liczba_api != lacznie:
        print(f"UWAGA: API zapowiadało {laczna_liczba_api}, pobrano {lacznie}.")


if __name__ == "__main__":
    main()