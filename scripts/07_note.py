"""Genere rapport/note_evaluation.docx, puis sa copie PDF. Chaque chiffre de resultat est lu dans results/."""
import json, os, pathlib, re, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd
from src import donnees
from vers_word import convertir

R = donnees.RACINE
RES = R / "results"
J = lambda f: json.loads((RES / f).read_text(encoding="utf8"))
f = lambda x, d=3: f"{x:.{d}f}".replace(".", ",").replace("-", "−")
pc = lambda x, d=1: f(100 * x, d) + " %"
ent = lambda x: f"{int(round(x)):,}".replace(",", " ")
MEMBRES = "ROUZAQUI OMAR, LY AMADOU MOCTAR, DIOP THIERNO, EBEH OLUWADARA EMMANUEL"
DEPOT = "https://github.com/omarzi2004/recommandation-artistes-africains"

st, ob, bl, rg = J("statistiques.json"), J("origine_bilan.json"), J("bilan.json"), J("reglages.json")
c = pd.read_csv(RES / "comparaison_par_graine.csv").groupby("modele")
cm, cs = c.mean(numeric_only=True), c.std(numeric_only=True)
k = pd.read_csv(RES / "cout_reclassement.csv").set_index(["methode", "parametre"])
rc = pd.read_csv(RES / "reclassement_par_graine.csv").groupby(["definition", "methode", "parametre"]).mean(numeric_only=True)
gr = pd.read_csv(RES / "ndcg_par_groupe.csv").groupby(["modele", "groupe"])["NDCG"].mean()
H, B0 = "Hybride pondéré", k.loc[("Sans correction", 0.0)]
FIN, BON, COURS, TEM = "Places réservées, fin de liste", "Bonus pour tous", "Goût personnel (cours)", "Longue traîne (témoin)"
p1, bo, go, tm = (k.loc[(x, bl["parametres_retenus"][x])] for x in (FIN, BON, COURS, TEM))
r0, r1 = rc.loc[("africain", "Sans correction", 0.0)], rc.loc[("africain", FIN, 1.0)]
d0, d1 = rc.loc[("africain + diaspora", "Sans correction", 0.0)], rc.loc[("africain + diaspora", FIN, 1.0)]
af = ob["africains"]
o_ = pd.read_csv(R / "data/annotations/artist_origin.csv")
n_sen = int(((o_["origine"] == "africain") & o_["pays"].fillna("").str.contains("Sénégal")).sum())


NW = ' class="n"'


def tableau(tetes, lignes, gras=()):
    h = "".join(f"<th>{t}</th>" for t in tetes)
    b = "".join(f"<tr{' class=g' if i in gras else ''}>" + "".join(f"<td{NW if len(str(x)) < 26 else ''}>{x}</td>" for x in l) + "</tr>" for i, l in enumerate(lignes))
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def plage(modele, cle):
    v = sorted({rg[g][modele][cle] for g in rg}, key=str)
    if all(isinstance(x, (int, float)) for x in v):
        v = sorted(v)
    return " ou ".join("tous" if x == 17632 else (f"{x:g}".replace(".", ",") if not isinstance(x, str) else x) for x in v)


ordre = cm["NDCG"].sort_values(ascending=False).index
t_modeles = tableau(["Modèle", "P@10", "R@10", "NDCG@10", "MRR@10", "Couver-<br>ture", "Longue traîne", "Nou-<br>veauté", "Diver-<br>sité", "Exposition afr."],
    [[m, f(x["P"]), f(x["R"]), f"{f(x['NDCG'])} ± {f(cs.loc[m, 'NDCG'])}", f(x["MRR"]), pc(x["couverture"]), pc(x["longue_traine"]), f(x["nouveaute"], 1),
      f(x["diversite"], 2), pc(x["exposition"], 2)] for m in ordre for x in [cm.loc[m]]], gras=(0,))


def ligne_cout(nom, reglage, x):
    if nom == "Sans correction":
        return [nom, "–", f(x["NDCG"]), "–", pc(x["exposition"], 2), pc(x["auditeurs_touches"], 1), f(x["artistes_distincts"], 0)]
    return [nom, reglage, f(x["NDCG"]), f"{pc(x['delta_relatif'])} [{f(100 * x['delta_rel_bas'], 1)} ; {f(100 * x['delta_rel_haut'], 1)}]",
            pc(x["exposition"], 2), pc(x["auditeurs_touches"], 1), f(x["artistes_distincts"], 0)]


g = lambda v: f"{v:g}".replace(".", ",")
t_cout = tableau(["Méthode", "Réglage", "NDCG@10", "Variation [IC 95 %]", "Exposition afr.", "Auditeurs touchés", "Artistes afr. différents"], [
    ligne_cout("Sans correction", "", B0),
    ligne_cout("Goût personnel (cours)", f"λ = {g(bl['parametres_retenus'][COURS])}", go),
    ligne_cout("Longue traîne (témoin)", f"λ = {g(bl['parametres_retenus'][TEM])}", tm),
    ligne_cout("Bonus pour tous", f"λ = {g(bl['parametres_retenus'][BON])}", bo),
    ligne_cout("Places réservées, fin", "1 place", p1),
    ligne_cout("Places réservées, fin", "2 places *", k.loc[(FIN, 2.0)]),
    ligne_cout("Places réservées, milieu", "1 place *", k.loc[("Places réservées, milieu de liste", 1.0)])], gras=(4,))

s = lambda cle: [ob[cle]["reperes"], pc(ob[cle]["precision"], 0), pc(ob[cle]["rappel"], 0)]
t_orig = tableau(["Indice", "Artistes repérés", "Précision", "Rappel"], [
    ["Étiquettes du jeu", *s("etiquettes")], ["Wikidata", *s("wikidata")], ["L'un ou l'autre", *s("union")], ["Les deux à la fois", *s("intersection")]])
t_regl = tableau(["Modèle", "Valeurs essayées", "Valeurs retenues selon la graine"], [
    ["Voisinage article", "50 à tous les voisins ; présence ou log des écoutes", f"k = {plage('Voisinage article', 'k')} ; {plage('Voisinage article', 'mode')}"],
    ["ALS implicite", "32 à 128 facteurs ; λ de 10 à 200 ; α de 1 à 20 ; log ou part des écoutes",
     f"{plage('ALS implicite', 'facteurs')} facteurs ; λ = {plage('ALS implicite', 'lam')} ; α = {plage('ALS implicite', 'alpha')} ; {plage('ALS implicite', 'mode')}"],
    ["Contenu TF-IDF", "étiquettes portées par 2 à 320 artistes au moins", f"seuil {plage('Contenu TF-IDF', 'df_min')} ; {plage('Contenu TF-IDF', 'mode')}"],
    ["Hybride pondéré", "poids de l'ALS de 0,5 à 0,95", f"poids {plage(H, 'a')}"],
    ["Hybride par commutation", "contenu si moins de 1, 2, 3 ou 5 auditeurs", f"seuil {plage('Hybride commutation', 'seuil')}"]])

e1, e2 = bl["ecarts_ndcg"][f"{H} - ALS implicite"], bl["ecarts_ndcg"]["ALS implicite - Voisinage article"]
niche, public = gr[(H, "goûts de niche")], gr[(H, "goûts grand public")]
fig = lambda n, l, t: f'<figure><img src="{(RES / "figures" / (n + ".png")).as_uri()}" style="width:{l}"><figcaption>{t}</figcaption></figure>'

HTML = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Note d'évaluation – Musique en ligne : la place des artistes africains</title></head><body>
<h1>Musique en ligne : mieux exposer les artistes africains, et à quel prix ?</h1>
<p class="meta">Note d'évaluation des recommandations · MIAD-EC133 Systèmes de recommandation · Dr E. NGUEMEYOU<br>{MEMBRES}<br>14 décembre 2026 · Code : {DEPOT}</p>

<div class="resume"><p><b>Résumé.</b> Une radio en ligne dakaroise veut mieux exposer les artistes africains sans perdre ses auditeurs. Sur les écoutes de {ent(st['utilisateurs'])} utilisateurs de Last.fm, nous comparons sept recommandeurs, puis nous corrigeons le meilleur.</p>
<p>Le meilleur modèle, un hybride entre ALS implicite et contenu, atteint un NDCG@10 de {f(cm.loc[H, 'NDCG'])}, contre {f(cm.loc['Popularité', 'NDCG'])} pour la popularité. Mais il n'accorde aux artistes africains que {pc(B0['exposition'], 2)} de l'exposition, alors qu'ils forment {pc(af['part_catalogue'], 2)} du catalogue.</p>
<p><b>Réserver une place sur dix à un artiste africain, en fin de liste, porte cette exposition à {pc(p1['exposition'])} et coûte {pc(-p1['delta_relatif'])} de NDCG@10.</b> Corriger la seule popularité ne suffit pas : l'exposition reste à {pc(tm['exposition'], 2)}.</p></div>

<h2>1. Problème et question</h2>
<p>Un recommandeur apprend sur ce que les auditeurs ont déjà écouté. Un artiste peu écouté est donc peu proposé, et reste peu écouté. Pour une radio de Dakar, ce biais touche directement les artistes qu'elle veut faire connaître. C'est une question d'équité envers les <i>fournisseurs</i> (Ekstrand et al., 2022).</p>
<p><b>Question :</b> de combien peut-on augmenter l'exposition des artistes africains dans une liste de dix, et combien cela coûte-t-il en NDCG@10 ? Nous avons fixé un budget avant les expériences : perdre au plus {pc(bl['budget'], 0)} de NDCG@10.</p>
<p><b>Méthodes reprises.</b> Nos données sont des nombres d'écoutes, sans notes : l'ALS pondéré de Hu et al. (2008) est donc le modèle collaboratif central. Les hybrides suivent la classification de Burke (2002). Le re-classement part de la formule d'Abdollahpouri et al. (2019) vue en séance 5. Enfin, Ferrari Dacrema et al. (2019) montrent que des références simples bien réglées battent souvent des modèles récents : nous réglons donc aussi le voisinage avec soin.</p>

<h2>2. Données</h2>
<h3>2.1 Le jeu HetRec 2011 Last.fm 2K</h3>
<p>Le jeu contient {ent(st['relations'])} relations d'écoute entre {ent(st['utilisateurs'])} utilisateurs et {ent(st['artistes'])} artistes, avec {ent(st['attributions'])} attributions d'étiquettes sur ces artistes. Nous n'avons trouvé ni doublon ni écoute nulle. Quatre traits comptent pour la suite :</p>
<ul><li><b>Matrice très creuse :</b> densité de {pc(st['densite'], 2)}, contre 6,3 % pour MovieLens 100k.</li>
<li><b>Longue traîne extrême :</b> {pc(st['un_auditeur'], 0)} des artistes n'ont qu'un seul auditeur. Les 10 % les plus écoutés reçoivent {pc(st['part_top10pc'], 0)} des relations.</li>
<li><b>Historique tronqué :</b> {pc(st['utilisateurs_50_artistes'], 0)} des utilisateurs ont exactement 50 artistes. On ne voit que leurs préférés.</li>
<li><b>Écoutes très dispersées :</b> médiane de {ent(st['ecoutes_mediane'])}, maximum de {ent(st['ecoutes_max'])}. Il faut les transformer avant l'apprentissage.</li></ul>
<h3>2.2 Qui est « africain » ?</h3>
<p>Le jeu ne donne pas l'origine des artistes. Nous appelons <b>africain</b> un artiste identifié d'abord à un pays d'Afrique, Maghreb et Égypte compris. Les artistes nés en Afrique ou d'ascendance africaine, mais identifiés d'abord à un autre pays, forment une catégorie séparée, la <b>diaspora</b> (Sade ou Akon, par exemple).</p>
<p>Le sujet propose de repérer les artistes par leurs étiquettes. Nous avons ajouté Wikidata, puis examiné {ob['examines']} artistes un par un, avec l'aide d'un assistant d'IA. Le tableau 1 justifie ce choix.</p>
{t_orig}<p class="leg">Tableau 1. Qualité du repérage automatique, mesurée par rapport à la décision finale. Le rappel est optimiste : un artiste manqué par tous les moyens n'est pas compté.</p>
<p>Les étiquettes seules manquent la moitié des artistes africains, car {af['sans_etiquette']} d'entre eux n'en ont aucune. Wikidata en trouve plus, mais confond les homonymes : « Queen », « Exodus » ou « Cassie ». {ob['ajoutes_a_la_relecture']} artistes n'ont été trouvés qu'à la relecture. Dans un échantillon aléatoire de 400 artistes non repérés, un seul était africain, et il figure parmi ces {ob['ajoutes_a_la_relecture']}. Chaque décision est publiée avec son motif dans le dépôt.</p>
<p>Nous retenons <b>{af['artistes']} artistes africains</b> et {ob['comptes']['diaspora']} de la diaspora. Les premiers sont presque invisibles : {af['auditeurs_total']} relations d'écoute au total, soit {pc(af['part_relations'], 2)}. {af['un_seul_auditeur']} n'ont qu'un auditeur. Le groupe de rock sud-africain {af['top'][0][0]} en réunit {af['top'][0][1]} à lui seul (figure 1) ; nous vérifions donc chaque résultat avec et sans lui.</p>
{fig('longue_traine', '72%', "Figure 1. Nombre d'auditeurs par artiste, du plus écouté au moins écouté (échelles logarithmiques).")}

<h2>3. Protocole</h2>
<p><b>Découpage.</b> Les écoutes ne sont pas datées : le découpage temporel du cours est impossible. Pour chaque utilisateur, nous tirons au hasard 70 % des artistes pour l'apprentissage, 10 % pour la validation et 20 % pour le test. Nous répétons le tout avec 5 graines. Ce découpage est plus facile que la réalité, car des goûts récents peuvent aider à deviner des goûts anciens. Les valeurs absolues sont donc optimistes ; les comparaisons entre modèles restent valables dans ce cadre.</p>
<p><b>Absence de fuite.</b> Popularité, IDF et profils sont calculés sur l'apprentissage seul. Nous avons aussi bloqué une fuite propre à ce jeu : si un utilisateur a étiqueté un artiste caché, son étiquette révèle la réponse. Ces attributions sont retirées.</p>
<p><b>Réglage et test.</b> Les réglages sont choisis sur le NDCG@10 de validation, séparément pour chaque graine. Le modèle est ensuite réentraîné sur apprentissage et validation, puis évalué sur le test. Le classement porte sur les {ent(st['artistes'])} artistes, sans négatifs échantillonnés. Un artiste est pertinent s'il fait partie des artistes cachés de l'utilisateur.</p>
<p><b>Mesures.</b> P@10, R@10, NDCG@10 à gains 0/1, MRR@10, couverture, part de longue traîne (hors des 20 % d'artistes les plus écoutés), nouveauté et diversité des étiquettes suivent les définitions de la séance 5. L'<b>exposition</b> est la part de l'attention donnée aux artistes africains, avec la même remise que le NDCG :</p>
<p class="eq">exposition = somme des 1 / log₂(rang + 1) des places africaines ÷ somme sur les dix places</p>
<p>Les intervalles de confiance à 95 % viennent d'un bootstrap apparié : 2 000 tirages d'utilisateurs, sur leur moyenne des 5 graines.</p>

<h2>4. Modèles et réglages</h2>
<ul><li><b>Aléatoire et popularité</b> : plancher et référence.</li>
<li><b>Voisinage article</b> : cosinus entre artistes, comme au TP 2.</li>
<li><b>ALS implicite</b> : préférence 0/1, confiance croissante avec les écoutes. Notre version écrite à la main et la bibliothèque <i>implicit</i> donnent presque le même NDCG@10 sur la graine 0 ({f(bl['als_manuel_vs_bibliotheque'][0], 4)} et {f(bl['als_manuel_vs_bibliotheque'][1], 4)}).</li>
<li><b>Contenu</b> : TF-IDF des étiquettes, profil pondéré par les écoutes, score cosinus.</li>
<li><b>Hybride pondéré</b> : mélange des scores ALS et contenu, ramenés entre 0 et 1.</li>
<li><b>Hybride par commutation</b> : score de contenu si l'artiste a trop peu d'auditeurs, score ALS sinon.</li></ul>
{t_regl}<p class="leg">Tableau 2. Réglages. « Part » = écoutes divisées par la moyenne de l'utilisateur. La grille a été élargie deux fois, sur la validation, car les premiers optimums tombaient à son bord.</p>
<p>Un réglage mérite attention : le contenu préfère ne garder que les étiquettes fréquentes. Ce choix améliore la précision moyenne, mais il efface des mots comme « mbalax » ou « gnawa ». <b>Optimiser la moyenne retire donc l'information qui décrit les artistes rares.</b> Pour choisir les artistes africains à proposer, nous gardons le vocabulaire complet.</p>

<h2>5. Résultats : quel modèle, quel biais ?</h2>
{t_modeles}<p class="leg">Tableau 3. Moyennes sur 5 graines (± écart-type pour le NDCG@10). La diversité de l'aléatoire est gonflée par les artistes sans étiquette.</p>
<p><b>L'hybride pondéré gagne en précision.</b> Il dépasse l'ALS de {f(e1[0], 4)} en NDCG@10 (IC 95 % : {f(e1[1], 4)} à {f(e1[2], 4)}). Ce gain est petit mais régulier. L'ALS dépasse plus nettement le voisinage ({f(e2[0], 3)}).</p>
<p><b>Aucun modèle ne gagne partout.</b> Le contenu est moins précis, mais il couvre {pc(cm.loc['Contenu TF-IDF', 'couverture'], 0)} du catalogue, contre {pc(cm.loc[H, 'couverture'], 0)} pour l'hybride, et propose {pc(cm.loc['Contenu TF-IDF', 'longue_traine'], 0)} de longue traîne contre {pc(cm.loc[H, 'longue_traine'])}. La commutation envoie davantage d'artistes jamais écoutés, au prix d'un NDCG plus faible.</p>
{fig('comparaison_modeles', '88%', "Figure 2. Précision et exposition des artistes africains. Barres fines : écart-type sur 5 graines.")}
<p><b>Les artistes africains disparaissent des listes.</b> L'hybride leur donne {pc(B0['exposition'], 2)} de l'exposition : {f(af['part_catalogue'] / B0['exposition'], 0)} fois moins que leur part du catalogue, et {f(af['part_relations'] / B0['exposition'], 0)} fois moins que leur part des écoutes ({pc(af['part_relations'], 2)}). La popularité n'en propose aucun. Le modèle <b>amplifie</b> donc un déséquilibre déjà présent.</p>
<p><b>La cause est structurelle.</b> Sur les {f(st['africains_caches'], 0)} écoutes africaines cachées en moyenne dans un test, {f(st['africains_invisibles'], 0)} concernent un artiste sans aucun auditeur à l'apprentissage. Un filtrage collaboratif ne peut pas les retrouver, quel que soit son réglage.</p>
<p><b>Les utilisateurs aussi sont servis inégalement.</b> Le NDCG@10 de l'hybride vaut {f(public)} pour le tiers d'utilisateurs aux goûts les plus populaires, et {f(niche)} pour le tiers aux goûts de niche.</p>

<h2>6. Corriger le biais et chiffrer son prix</h2>
<p>Toutes les corrections re-classent les listes de l'hybride. La première est la formule de la séance 5 :</p>
<p class="eq">score = (1 − λ) × score du modèle + λ × goût pour la catégorie × (1 − part déjà dans la liste)</p>
<ul><li><b>Goût personnel (cours)</b> : le goût est la part d'artistes africains déjà écoutés par l'utilisateur.</li>
<li><b>Bonus pour tous</b> : le même goût, 0,5, pour chaque utilisateur.</li>
<li><b>Places réservées</b> : une à trois places garanties, en fin ou en milieu de liste.</li>
<li><b>Longue traîne (témoin)</b> : on favorise les artistes peu connus, sans utiliser l'origine.</li></ul>
<p>Pour le bonus et les places réservées, 20 artistes africains s'ajoutent aux 100 premiers candidats. Ils sont choisis selon la ressemblance de leurs étiquettes avec le profil de l'utilisateur. Pour chaque méthode, le réglage retenu est celui qui expose le plus sans dépasser le budget sur la <b>validation</b>.</p>
{t_cout}<p class="leg">Tableau 4. Effet des corrections sur le test. * : hors budget. « Auditeurs touchés » : utilisateurs recevant au moins un artiste africain.</p>
{fig('exposition_cout', '74%', "Figure 3. Prix de l'exposition. Les points de « Goût personnel » restent près de l'origine.")}
<p><b>Quatre enseignements :</b></p>
<ol><li><b>Une place réservée est le meilleur compromis pour l'objectif de la radio.</b> Tous les auditeurs découvrent un artiste africain, pour {pc(-p1['delta_relatif'])} de NDCG@10 en moins. Le bonus coûte moins cher ({pc(-bo['delta_relatif'])}), mais ne touche que {pc(bo['auditeurs_touches'], 0)} des auditeurs.</li>
<li><b>La formule du cours est gratuite, mais presque sans effet ici.</b> Elle suit le goût déjà observé ; or seuls {bl['auditeurs_africains']} utilisateurs évalués ont au moins un artiste africain dans leur historique d'apprentissage, toutes graines confondues.</li>
<li><b>Corriger la popularité ne corrige pas l'origine.</b> Le témoin coûte {pc(-tm['delta_relatif'])} et laisse l'exposition à {pc(tm['exposition'], 2)}. La place libérée va à d'autres artistes peu connus.</li>
<li><b>La position compte.</b> La même place au troisième rang coûte {pc(-k.loc[('Places réservées, milieu de liste', 1.0), 'delta_relatif'])} au lieu de {pc(-p1['delta_relatif'])}.</li></ol>
<p><b>Les propositions ajoutées sont-elles pertinentes ?</b> Nous ne pouvons pas le démontrer. Les listes retrouvent {f(r1['africains_retrouves'], 1)} des {f(r1['africains_caches'], 0)} écoutes africaines cachées, contre {f(r0['africains_retrouves'], 1)} sans correction. Mais {f(r1['africains_retrouves'] - r1['africains_retrouves_sans_seether'], 1)} d'entre elles concernent {af['top'][0][0]}. Une règle naïve, proposer à chacun l'artiste africain le plus écouté, en retrouve presque autant ({f(bl['africains_retrouves_plus_ecoute_pour_tous'], 1)}). La correction donne donc de la visibilité ; le gain dû à la personnalisation reste à prouver.</p>
<p><b>Qui paie ?</b> La perte est presque nulle pour les auditeurs d'artistes africains ({f(p1['delta_auditeurs_africains'], 4)} en NDCG@10) ; elle est portée par les autres ({f(p1['delta_autres'], 4)}).</p>
<p><b>Le résultat est-il solide ?</b> Avec la diaspora incluse, une place réservée donne {pc(d1['exposition'])} d'exposition, et le NDCG@10 passe de {f(d0['NDCG'])} à {f(d1['NDCG'])} : la conclusion est la même. La concentration est en revanche un vrai défaut. Sans {af['top'][0][0]}, l'exposition tombe de {pc(r1['exposition'])} à {pc(r1['exposition_sans_seether'])}. Seuls {f(p1['artistes_distincts'], 0)} des {af['artistes']} artistes africains sont proposés, et le premier d'entre eux occupe {pc(r1['part_premier_artiste'], 0)} des places.</p>

<h2>7. Recommandation à la radio</h2>
<p>Nous conseillons l'hybride pondéré avec <b>une place réservée en fin de liste</b>, complété par une rotation entre artistes et par un étiquetage soigné du catalogue africain : sans étiquette, un artiste ne peut pas être rapproché d'un auditeur.</p>
<p><b>Test A/B proposé.</b> Avant un déploiement, on partage les auditeurs au hasard : A reçoit l'hybride, B l'hybride avec place réservée, pendant quatre semaines. La mesure principale est la part d'auditeurs actifs qui reviennent la semaine suivante. Les mesures secondaires sont les écoutes complètes d'artistes africains et le taux de titres passés. Exemple de calcul, avec des valeurs posées : pour détecter une baisse de 20 % à 19 % (risque de 5 %, puissance de 80 %), il faut environ 25 000 auditeurs par groupe. Une petite radio devra donc viser un effet plus grand ou un test plus long.</p>

<h2>8. Limites</h2>
<ul><li><b>Population.</b> Les données datent de 2011 et viennent d'utilisateurs de Last.fm, pas d'auditeurs sénégalais. Nous montrons une méthode ; les chiffres seraient différents à Dakar, où les artistes africains auraient beaucoup plus d'écoutes.</li>
<li><b>Évaluation hors ligne.</b> Une découverte appréciée, mais absente des données, compte comme une erreur. Le coût en NDCG n'est donc pas une perte d'auditeurs : seul un test en ligne peut la mesurer.</li>
<li><b>Petits effectifs.</b> Les résultats sur la pertinence des artistes africains reposent sur environ {f(st['africains_caches'], 0)} écoutes cachées par graine.</li>
<li><b>Étiquetage.</b> Les décisions ont été préparées avec un assistant d'IA. Elles n'ont pas été vérifiées par deux annotateurs humains indépendants. Certains cas restent discutables, comme un artiste né à Lagos et installé en Europe.</li>
<li><b>Une catégorie trop large.</b> « Africain » réunit le gnawa, l'afrobeat et le rock sud-africain. Une radio de Dakar pourrait préférer une place pour les artistes sénégalais : notre jeu n'en contient que {n_sen}.</li></ul>
<p><b>Données personnelles (loi n° 2008-12).</b> Le jeu est pseudonymisé et réservé à un usage non commercial. Une vraie radio devrait informer ses auditeurs, limiter la collecte et la durée de conservation, et vérifier ses formalités auprès de la CDP. Les écoutes peuvent aussi révéler des aspects sensibles : notre catalogue contient un récitateur du Coran. L'origine doit donc rester un attribut public de l'artiste, jamais une déduction sur l'auditeur.</p>

<h2>9. Conclusion et perspectives</h2>
<p>Le modèle le plus précis efface presque les artistes africains. Une règle simple, une place sur dix, leur rend une visibilité réelle pour un coût limité et mesuré. Trois suites nous semblent utiles : répartir l'exposition entre davantage d'artistes africains, remplacer les étiquettes par des descriptions audio ou textuelles, et refaire l'étude sur des écoutes sénégalaises datées.</p>

<p>Outil d'IA utilisé : Claude (Anthropic), pour le code, l'étiquetage des artistes et la rédaction.</p>

<h2>Références</h2>
<ul class="ref"><li>Abdollahpouri H., Burke R., Mobasher B. (2019). Managing Popularity Bias in Recommender Systems with Personalized Re-ranking. FLAIRS. arXiv:1901.07555.</li>
<li>Burke R. (2002). Hybrid Recommender Systems: Survey and Experiments. User Modeling and User-Adapted Interaction, 12(4), 331-370.</li>
<li>Cantador I., Brusilovsky P., Kuflik T. (2011). 2nd Workshop on Information Heterogeneity and Fusion in Recommender Systems (HetRec 2011). ACM RecSys. Données : Last.fm, www.lastfm.com.</li>
<li>Ekstrand M. D., Das A., Burke R., Diaz F. (2022). Fairness in Information Access Systems. Foundations and Trends in Information Retrieval, 16(1-2).</li>
<li>Ferrari Dacrema M., Cremonesi P., Jannach D. (2019). Are We Really Making Much Progress? ACM RecSys.</li>
<li>Hu Y., Koren Y., Volinsky C. (2008). Collaborative Filtering for Implicit Feedback Datasets. IEEE ICDM, 263-272.</li>
<li>Järvelin K., Kekäläinen J. (2002). Cumulated Gain-Based Evaluation of IR Techniques. ACM TOIS, 20(4), 422-446.</li>
<li>Kohavi R., Tang D., Xu Y. (2020). Trustworthy Online Controlled Experiments. Cambridge University Press.</li>
<li>Loi n° 2008-12 du 25 janvier 2008 sur la protection des données à caractère personnel (Sénégal).</li>
<li>Wikidata, www.wikidata.org (consulté le 14 décembre 2026, licence CC0). Bibliothèque <i>implicit</i>, github.com/benfred/implicit.</li></ul>
</body></html>"""


def en_pdf(docx):
    """Copie PDF du document Word, avec Word (Windows) ou LibreOffice."""
    pdf = docx.with_suffix(".pdf")
    libre = shutil.which("soffice")
    if libre:
        subprocess.run([libre, "--headless", "--convert-to", "pdf", "--outdir", str(docx.parent), str(docx)], check=True, capture_output=True, timeout=180)
    elif sys.platform == "win32":
        cmd = ("$ErrorActionPreference='Stop'; $w = New-Object -ComObject Word.Application; try { $d = $w.Documents.Open($env:NOTE_DOCX, $false, $true); "
               "$d.ExportAsFixedFormat($env:NOTE_PDF, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1); $d.Close([ref]0) } finally { $w.Quit([ref]0) }")
        subprocess.run(["powershell", "-NoProfile", "-Command", cmd], check=True, capture_output=True, timeout=180,
                       env={**os.environ, "NOTE_DOCX": str(docx), "NOTE_PDF": str(pdf)})
    else:
        print("Word ou LibreOffice est nécessaire pour la copie PDF ; le document Word est prêt.")


def main():
    corps = re.sub(r"(?<=\w)'(?=[\w«<{])", "’", HTML)  # typographie francaise : apostrophes et espaces insecables
    corps = re.sub(r" (?=[%;:?!»÷](?:[\s<.,)\]]|$))", "\u00a0", corps).replace("« ", "«\u00a0")
    docx = R / "rapport" / "note_evaluation.docx"
    convertir(corps, docx, MEMBRES)
    en_pdf(docx)


if __name__ == "__main__":
    main()
