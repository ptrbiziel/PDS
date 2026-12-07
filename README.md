## Przegląd plików

| Plik | Źródło | Co zawiera | Liczba Wierszy | Plik użyty do generacji | Uwagi |
|------|--------|------------------|------|------------|-------|
| `art448_metadata.csv` | JuDDGES/pl-court-raw-enriched | Orzeczenia które odnoszą się do art. 448  | ~4000 | `query_JuDDGES_raw_enriched.py` |  |
| `art448_kc_metadata.csv` | JuDDGES/pl-court-raw-enriched | Orzeczenia które odnoszą się do art. 448 i bezpośrednio odnoszą się do kodeksu cywilnego | ~4000 | `query_JuDDGES_raw_enriched.py` |  |
| `juddges_not_in_saos.csv` | JuDDGES/pl-court-raw-enriched, SAOS | Orzeczenia w `art448_kc_metadata.csv` które nie są w SAOSie | 40| `juddges_not_in_saos.py` |  |
| `missing_from_saos.csv` | orzeczenia.ms.gov.pl | Orzeczenia które występują w portalu Ministerstwa Sprawiedliwości ale nie w Saosie | ~170 | `msnotinsaos.py` | |
| `missing_from_saos_with_content.csv` | orzeczenia.ms.gov.pl | Jak wyżej ale pobrana jest treść orzeczeń | ~170 | `msorzeczeniacontent.py` | |
| `orzeczenia_art448.csv` | SAOS | Orzeczenia w SAOSie odnoszące się do art. 448 |~13000 | `orzeczenia448.py` | Wszystkie orzeczenia z SAOSa odnoszące się do art. 448, bez względu na lokalizację, instancję, mogą pojawiać się duplikaty` |
| `signatures_art448.csv` | orzeczenia.ms.gov.pl  | Sygnatury wszystkich orzeczeń po wyszukaniu 'art. 448' w serwis orzeczenia.ms.pl |~8500 | `orzeczeniamsgovpl.py` ||
