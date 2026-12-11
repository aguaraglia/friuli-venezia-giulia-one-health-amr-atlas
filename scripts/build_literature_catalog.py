#!/usr/bin/env python3
"""Build public/data/literature-catalog.json for the Friuli Venezia Giulia edition.

Input: raw/curation/rows.json (curated decisions) and
raw/esummary_included.json (PubMed esummary for author initials and journal).
Only rows with decision == "include" enter the catalog.

A row may set geographic_caveat, appended to geographic_link, and
place_not_in_fulltext when the regional link is not in the paper text.
PMID 43106727 is checked against raw/curation/pmid43106727_biosamples_citati.csv:
the public record stays an isolate count, never a regional resistance rate.
"""
import csv
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def assert_pmid_43106727_counts():
    path = ROOT / "raw/curation/pmid43106727_biosamples_citati.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        samples = list(csv.DictReader(handle))
    fvg = [row for row in samples if row["geo_loc_name"].strip() == "Italy: Friuli-Venezia Giulia"]
    years = [int(row["collection_date"][:4]) for row in fvg]
    st123 = sum(row["Sequence type"] == "ST123" for row in fvg)
    unknown = sum(row["geo_loc_name"].strip() == "Italy: unknown" for row in samples)
    italy = sum(row["geo_loc_name"].strip().startswith("Italy:") for row in samples)
    if (len(samples), len(fvg), min(years), max(years), st123, unknown, italy) != (164, 9, 2019, 2021, 6, 14, 83):
        raise SystemExit(
            "Conteggi BioSample PMID 43106727 inattesi: "
            f"n={len(samples)} fvg={len(fvg)} anni={min(years)}-{max(years)} "
            f"ST123={st123} senza_regione={unknown} italia={italy}"
        )

assert_pmid_43106727_counts()
SCOPE = {"healthcare_amr": "healthcare_amr", "uso_antibiotici_umano": "human_antimicrobial_use",
         "stewardship": "antimicrobial_stewardship", "veterinaria_amr": "veterinary_amr",
         "animali_compagnia": "companion_animal_amr", "ambientale_amr": "environmental_amr", "fauna_selvatica": "wildlife_amr", "alimentare": "foodborne_amr"}
SCALE = {"struttura": "struttura nominata", "comune": "comune", "provincia": "provincia",
         "regione": "regione", "area_nominata": "area nominata"}
rows = json.load(open(ROOT / "raw/curation/rows.json"))
es = json.load(open(ROOT / "raw/esummary_included.json"))["result"]
records = []
for r in rows:
    if r["decision"] != "include":
        continue
    s = es[r["pmid"]]
    link = f"{r['place']}. Scala: {SCALE[r['scale']]}."
    if r.get("fulltext_check") and not r.get("place_not_in_fulltext"):
        link += " Luogo verificato sul testo integrale."
    caveat = (r.get("geographic_caveat") or "").strip()
    if caveat:
        link += " " + caveat
    records.append({
        "id": f"pubmed_{r['pmid']}", "year": int(r["year"]), "title": r["title"],
        "authors": f"{s['sortfirstauthor']} et al." if len(s.get("authors", [])) > 1 else s["sortfirstauthor"],
        "journal": s["source"], "scope": SCOPE[r["sector"]], "geographic_link": link,
        "pmid": r["pmid"], "doi": r["doi"] or None,
        "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{r['pmid']}/"})
records.sort(key=lambda x: (-x["year"], x["id"]))
out = {"schema_version": "1.0", "edition": "fvg_amr_atlas",
       "selection_note": ("Selezione curata il 2026-11-20 e aggiornata l'11 dicembre 2026: studi regionali o locali con collegamento "
                          "territoriale esplicito al Friuli Venezia Giulia (titolo/abstract, testo integrale open access per i casi "
                          "dubbi, oppure conteggio di isolati separato nei metadati NCBI BioSample citati dallo studio). "
                          "L'afferenza degli autori da sola non basta. I tassi di resistenza riportati solo a scala nazionale "
                          "non sono riformulati come prevalenze regionali. Esclusi per ora gli studi di sola "
                          "resistenza antifungina e ai biocidi (decisione di ambito aperta). Non equivale a una "
                          "revisione sistematica e gli studi locali non sono trasformati in stime regionali."),
       "records": records}
(ROOT / "public/data/literature-catalog.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(len(records))
