"""Telecharge depuis Wikidata les artistes musicaux lies a un pays africain.

Aucun nom du jeu de donnees n'est envoye : on recupere la liste africaine,
puis la correspondance des noms se fait localement (01_origine.py).
"""
import json, pathlib, time, urllib.parse, urllib.request

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "annotations"
URL = "https://query.wikidata.org/sparql"
AGENT = "recsys-course-project/1.0 (academic, python-urllib)"


def sparql(q, essais=4):
    data = urllib.parse.urlencode({"query": q, "format": "json"}).encode()
    for e in range(essais):
        try:
            req = urllib.request.Request(URL, data=data, headers={"User-Agent": AGENT, "Accept": "application/sparql-results+json"})
            return json.load(urllib.request.urlopen(req, timeout=90))["results"]["bindings"]
        except Exception as err:
            print("  nouvel essai :", err); time.sleep(8 * (e + 1))
    raise RuntimeError("Wikidata injoignable")


def main():
    pays = {b["c"]["value"].rsplit("/", 1)[1]: b["l"]["value"] for b in sparql(
        'SELECT DISTINCT ?c ?l WHERE { ?c wdt:P31 wd:Q3624078; wdt:P30 wd:Q15; rdfs:label ?l. FILTER(lang(?l)="fr") }')}
    print(len(pays), "pays")
    liens = {"citoyennete": "?x wdt:P27 wd:%s.", "origine": "?x wdt:P495 wd:%s.",
             "formation": "?x wdt:P740/wdt:P17 wd:%s.", "naissance": "?x wdt:P19/wdt:P17 wd:%s."}
    ent = {}
    for q, nom in sorted(pays.items(), key=lambda t: t[1]):
        for lien, motif in liens.items():
            # P434 = identifiant d'artiste MusicBrainz : garantit qu'il s'agit d'un artiste musical
            res = sparql("SELECT ?x (GROUP_CONCAT(DISTINCT ?n;separator='|') AS ?noms) WHERE { ?x wdt:P434 []. "
                         + motif % q + " ?x rdfs:label|skos:altLabel ?n. } GROUP BY ?x")
            for b in res:
                x = b["x"]["value"].rsplit("/", 1)[1]
                d = ent.setdefault(x, {"noms": [], "liens": []})
                d["noms"] = sorted(set(d["noms"]) | set(b["noms"]["value"].split("|")))
                d["liens"].append([lien, nom])
            time.sleep(0.3)
        print(nom, len(ent), flush=True)
    (OUT / "wikidata_afrique.json").write_text(json.dumps({"date": time.strftime("%Y-%m-%d"), "pays": pays, "artistes": ent},
                                                         ensure_ascii=False, indent=0), encoding="utf8")


if __name__ == "__main__":
    main()
