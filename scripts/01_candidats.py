"""Repere les artistes africains possibles : etiquettes d'un cote, Wikidata de l'autre.

Sortie : data/annotations/candidats.csv (aucune decision a ce stade).
"""
import json, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd
from src import donnees

ANN = donnees.RACINE / "data" / "annotations"
# Etiquettes qui evoquent l'Afrique : pays, peuples, langues et styles
MOTIF = re.compile(
    r"\bafric|\bafrique|\bafro|mbalax|senegal|sénégal|\bmali\b|malian|\bniger|ghana|highlife|\brai\b|\braï\b|alger|maroc|morocc|"
    r"tunis|egypt|congo|soukous|ethio|kenya|tanzan|zimbab|mbira|angola|kuduro|cape verd|cabo verd|morna\b|kizomba|"
    r"cameroon|cameroun|makossa|ivoir|coupé.?décalé|guine|gambia|griot|\bkora\b|touareg|tuareg|sahara|kwaito|uganda|"
    r"rwanda|somal|sudan|madagas|malagasy|mozamb|benin|togo|burkina|liberia|sierra leone|gnawa|maghr|berber|kabyl|"
    r"juju|wolof|swahili|\bzulu|xhosa|desert blues|libya|namib|botswana|zambia|malawi|gabon|eritrea|chaabi", re.I)


def cle(s):
    s = unicodedata.normalize("NFKD", s.lower().replace("&", " and "))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", s).strip()


def main():
    ec, ar, tg = donnees.charger()
    audit = ec.groupby("i").size()
    t = tg[tg["tag"].str.contains(MOTIF)]
    par_tag = t.groupby("i")["tag"].agg(lambda s: ", ".join(sorted(set(s))))
    w = json.loads((ANN / "wikidata_afrique.json").read_text(encoding="utf8"))
    index = {}
    for q, d in w["artistes"].items():
        for n in d["noms"]:
            if len(cle(n)) >= 2:
                index.setdefault(cle(n), set()).add(q)
    lignes = []
    for i, (aid, nom) in enumerate(zip(ar["artistID"], ar["name"])):
        qs = sorted(index.get(cle(str(nom)), ()))
        if not qs and i not in par_tag.index:
            continue
        liens = sorted({f"{l}:{p}" for q in qs for l, p in w["artistes"][q]["liens"]})
        lignes.append({"artistID": aid, "nom": nom, "auditeurs": int(audit.get(i, 0)),
                       "etiquettes": par_tag.get(i, ""), "wikidata": " ".join(qs), "liens": "; ".join(liens)})
    c = pd.DataFrame(lignes).sort_values(["auditeurs", "artistID"], ascending=[False, True])
    c.to_csv(ANN / "candidats.csv", index=False, encoding="utf-8-sig")
    print(len(c), "candidats ;", (c["etiquettes"] != "").sum(), "par etiquette ;", (c["wikidata"] != "").sum(), "par Wikidata ;",
          ((c["etiquettes"] != "") & (c["wikidata"] != "")).sum(), "par les deux")


if __name__ == "__main__":
    main()
