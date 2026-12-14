# Guide d'annotation de l'origine des artistes

## Catégories
| Valeur | Règle |
|---|---|
| `africain` | Artiste ou groupe identifié d'abord à un pays d'Afrique, Maghreb, Égypte et îles compris |
| `diaspora` | Né en Afrique ou d'ascendance africaine, mais identifié d'abord à un pays non africain |
| `non africain` | Candidat écarté : homonyme, étiquette trompeuse, style africain joué par un groupe non africain |
| `inconnu` | Origine non établie ou plusieurs homonymes possibles |
| `non repéré` | Aucun indice africain trouvé ; traité comme non africain |

Pour une collaboration, on retient l'artiste principal.

## Méthode
1. **Étiquettes** : recherche de pays, peuples, langues et styles (mbalax, gnawa, highlife…). Motif complet dans `scripts/01_candidats.py`.
2. **Wikidata** : artistes ayant un identifiant MusicBrainz et un lien avec un pays africain (nationalité, origine, lieu de formation ou de naissance). La comparaison des noms se fait localement.
3. **Relecture** : chaque candidat est accepté ou écarté. Les étiquettes du jeu de données aident à reconnaître les homonymes.
4. **Recherche d'oublis** : voisins dans le catalogue des artistes trouvés, noms connus, noms en écriture arabe.
5. **Contrôle** : lecture de 400 artistes non repérés tirés au hasard (graine 0).

## Pièges rencontrés
- **Homonymes** : « Queen », « Exodus » ou « Cassie » existent aussi comme artistes africains dans Wikidata.
- **Nationalité tardive** : Ciara (Bénin) et Ludacris (Gabon) ressortent par la nationalité. Ils sont écartés.
- **Style sans origine** : Antibalas et The Daktaris jouent de l'afrobeat, mais viennent de New York.
- **Doublons** : Monomono et Mono Mono ont deux identifiants. On les garde tels quels.

## Limites
Les décisions s'appuient sur les étiquettes, sur Wikidata et sur des connaissances générales. Il n'y a pas eu de double annotation humaine indépendante. Chaque décision est publiée avec son motif pour pouvoir être contestée. Pour en corriger une : modifier `decisions.csv`, puis relancer `scripts/01_origine.py` et les étapes suivantes.
