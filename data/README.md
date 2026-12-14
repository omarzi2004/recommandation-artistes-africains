# Données

## Source
« HetRec 2011 Last.fm 2K », GroupLens, version 1.0 (mai 2011).
Archive : https://files.grouplens.org/datasets/hetrec2011/hetrec2011-lastfm-2k.zip

`src/donnees.py` la télécharge au premier lancement et vérifie son empreinte SHA-256 :
`6738f48195667ff03caaab4d32ca9a3133d8cc026b7c3cdaf6ce1010e913c59c`.

Sans Internet : copier l'archive dans `data/raw/`.

## Licence
Usage **non commercial**. L'archive n'est pas redistribuée dans ce dépôt. Sources à citer : Last.fm (http://www.lastfm.com) et l'atelier HetRec 2011 (Cantador, Brusilovsky et Kuflik).

## Fichiers utilisés
| Fichier | Contenu |
|---|---|
| `user_artists.dat` | utilisateur, artiste, nombre d'écoutes (sans date) |
| `artists.dat` | identifiant et nom de l'artiste (sans pays) |
| `user_taggedartists.dat`, `tags.dat` | étiquettes posées par les utilisateurs |

## Annotations produites par le projet (`data/annotations/`)
| Fichier | Contenu |
|---|---|
| `wikidata_afrique.json` | artistes musicaux liés à un pays africain selon Wikidata (licence CC0) |
| `candidats.csv` | artistes repérés automatiquement, avec l'indice trouvé |
| `decisions.csv` | une décision, un pays et un motif par artiste relu |
| `artist_origin.csv` | origine retenue pour les 17 632 artistes |
