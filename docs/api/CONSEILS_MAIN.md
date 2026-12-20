# Outil « Conseils pour ma main » : données et calcul (20/12/2026)

Le cadre a été décidé par le propriétaire : après le flop, l'outil donne des **conseils**, pas une stratégie de solveur ni des réponses notées. Il ne fait donc pas de test de fiabilité de type solveur. L'outil s'appuie sur des classes de main, des chiffres exacts et des textes écrits une fois, d'après `docs/produit/CONSEILS_POSTFLOP_RECOMMANDATIONS_COACHS_2026-12-20.md`. Les textes ne contiennent aucun nom de coach ni de mention « validé par ».

- Code : `spinsacademy/conseils.py`, fonction `conseils_main(hand, position, stack_bb, initiative, table='heads-up')`.
- Textes : `spinsacademy/data/conseils_postflop.json`. Ils tutoient, sont écrits au niveau 1, sans « range », « limp », « outs » ni « kicker ».
- Tests : `tests/test_conseils.py`.

## Route

```
GET /advice/hand?hand=98s&position=BB&stack_bb=10&initiative=false&table=heads-up
```

- `hand` : une des 169 classes de main (« AKo », « 98s », « 55 »).
- `table` : `heads-up` ou `3-handed`.
- `position` : SB ou BB en heads-up ; BTN, SB ou BB à 3 joueurs.
- `stack_bb` : n'importe quel tapis, de plus de 0 à 500 BB. **Le périmètre n'a aucune limite** (décision du propriétaire du 20/12) : toutes les positions, tous les tapis.
  - Les textes suivent la profondeur demandée (`stack_tier`) : `tres_court` sous 8 BB, `court` de 8 à 15, `moyen` de 15 à 25, `profond` au-delà.
  - Les mains de l'adversaire viennent du tapis de la banque le plus proche pour cette situation (`stack_bank_bb`). Selon le nœud, la banque va de 2 à 25 BB, et ne descend pas sous 6 ou 8 BB pour les relances. Quand ce n'est pas le tapis demandé, `stack_note_fr` le dit.
  - Seul le préflop (outil « Comment jouer ma main ? ») garde l'étiquette fiable / approximation de la banque.
- `initiative` : `true` si le joueur a relancé en dernier avant le flop.

Une erreur 422 est renvoyée si la main est inconnue, si la position n'existe pas à cette table, ou si le tapis n'est pas entre 0 et 500 BB.

## Situations (toujours un flop à deux joueurs)

| Table | Position | Avec l'initiative | Sans l'initiative |
|---|---|---|---|
| heads-up | SB | tu relances à 2 BB, le BB paie | tu complètes, le BB ne relance pas |
| heads-up | BB | le SB complète, tu relances à 3 BB, il paie | le SB complète, tu ne relances pas |
| 3 joueurs | BTN | tu relances à 2 BB, le SB se couche, le BB paie | tu complètes, le SB se couche, le BB ne relance pas |
| 3 joueurs | SB, BB | comme en heads-up, après que le BTN s'est couché | idem |

Les mains possibles de l'adversaire viennent de la banque préflop du solveur (`2026.11.07-s2`), pondérées par leur fréquence (atteinte × action). Elles sont lues en flux, sans charger la banque entière.

Si cette liste représente moins de 0,5 % des mains, le calcul se fait contre une main au hasard, et la réponse le dit (`villain_random: true`). C'est le cas à 2 et 4 BB quand le SB complète : il ne complète presque jamais à ces tapis. De 6 à 25 BB, aucune situation n'y tombe.

La réponse rappelle aussi que ces fréquences ne sont pas certifiées (`approximation_fr`) : ce sont des décisions qui mènent au flop.

## Réponse

| Champ | Contenu |
|---|---|
| `bandeau_fr` | « Conseils pédagogiques. Ce n'est pas une stratégie de solveur après le flop. » (fixe) |
| `titres` | titres des sections de l'écran |
| `classes` | la classe de conseils, puis les compléments éventuels |
| `labels` | les étiquettes de forces et faiblesses de `equites.json` |
| `hit_chances` | `[{id, label_fr, value, value_fr}]` : les chances exactes de toucher au flop, lues dans `postflop_profiles.json` (19 600 flops) |
| `situation_fr`, `adversaire_fr`, `villain_share_pct` | la situation en mots simples, et la part des mains que l'adversaire joue ainsi |
| `boards` | les six familles de flops, triées par équité décroissante (détail ci-dessous) |
| `value_fr`, `bluff_fr` | les conseils de la classe, selon l'initiative |
| `stack_tier`, `stack_tier_fr`, `stack_bank_bb`, `stack_note_fr` | la profondeur du tapis, et le tapis de la banque utilisé |
| `tapis_fr`, `tapis_general_fr` | le conseil de la classe pour cette profondeur, et le conseil général de la profondeur |
| `tapis_court_fr` | gardé pour compatibilité ; c'est le texte « court » de la classe |
| `complements` | `[{id, label_fr, value_fr, bluff_fr}]` |
| `principes_fr` | les sept principes communs |
| `divergences_fr` | les points où les avis divergent, présentés sans fausse unanimité |
| `equity_method_fr`, `approximation_fr` | la méthode de calcul et la mention d'approximation |

**Classes de conseils.** Huit classes partagent les 169 mains selon des règles de structure :
- `paire_haute` (JJ à AA) et `paire_moyenne_basse` (22 à TT) ;
- `cartes_hautes` (les deux cartes à T ou plus) ;
- `as_faible` (A2 à A9) ;
- `assortie_connectee` et `connectee_depareillee` (écart de 0 ou 1) ;
- `assortie_autre` et `eloignee_depareillee` (le reste).

Deux **compléments** viennent des étiquettes de `equites.json` : `dominee` et `bloque_les_as`.

**Familles de flops** (`boards`). Il y en a six : `as_haut`, `tetes_seches`, `sec_bas`, `apparie`, `connecte` et `monocolore`. Chacune est représentée par **six flops précis**, aux hauteurs variées, pour que les cartes de la main ne faussent pas le classement. Chaque entrée de `boards` contient :
- `family` et `label_fr` ;
- `flops` ;
- `pour_qui_fr` et `conseil_fr` ;
- `equity_bp` et `equity_fr` ;
- `detail` : `[{flop, hand, equity_bp}]`, flop par flop ;
- `verdict` : `plait` pour les deux meilleures familles, `plait_peu` pour les deux moins bonnes, `neutre` pour les autres.

**Calcul de l'équité.** Elle est exacte (`equity_board.hero_equity`). La main jouée est une combinaison précise, la même pour tous les flops : ♠♥ pour une main dépareillée ou une paire, ♠♠ pour une main assortie, ou la suivante si une de ces cartes est sur le flop. Elle est jouée contre chaque main possible de l'adversaire, sur les 1 081 turns et rivers. L'équité de la famille est la moyenne de ses six flops.

**Temps de calcul.** Environ 2 s pour une main dans une situation donnée (36 flops), puis immédiat grâce au cache du processus.

## Vérification

`tests/test_conseils.py` vérifie que :
- les 169 mains ont un conseil complet dans les 10 situations, avec ou sans initiative ;
- les chances de toucher sont exactement celles de `postflop_profiles.json`, et les étiquettes celles de `equites.json` ;
- les classes partagent bien les 169 mains ;
- les textes respectent le cadre : bandeau, pas de nom de coach, pas de jargon, tutoiement ;
- les situations existent à tous les tapis, chaque profondeur a ses textes, et un tapis hors banque est ramené au plus proche ;
- chaque équité de famille est bien la moyenne des équités exactes de ses flops, et un flop est recalculé par l'évaluateur indépendant de Tests ;
- la route répond, et refuse les mauvaises entrées.
