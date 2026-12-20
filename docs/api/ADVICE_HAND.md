# `GET /advice/hand` : conseils pour ma main (proposition de l'Interface, v0, 20/12/2026)

Contrat proposé par l'Interface pour l'outil « Conseils pour ma main » (note de cadrage :
`docs/produit/NOTE_OUTIL_CONSEILS_MAIN_2026-12-20.md` ; textes : `docs/produit/CONSEILS_POSTFLOP_RECOMMANDATIONS_COACHS_2026-12-20.md`).
L'endpoint appartient à la session Équité ; ce fichier dit ce que l'écran lit. Tout champ absent est simplement non affiché.

Le bloc **préflop** ne passe pas par cet endpoint : il vient déjà des fichiers de `static/conseil/` (stratégie, fréquences, EV)
et l'étiquette de fiabilité est calculée par la page (voir plus bas). L'endpoint ne sert que l'**après-flop**.

## Requête

`GET /advice/hand?hand=AKo&table=3-handed&hero=BTN&stacks=12,12,12&path=BTN-raise2`

| Paramètre | Exemple | Sens |
|---|---|---|
| `hand` | `AKo`, `76s`, `TT` | main en notation à 169 cases (celle de la grille de `/conseil`) |
| `cards` | `AhKd` | facultatif : les deux cartes exactes quand le joueur les a tapées (sert aux boards monocolores) |
| `table` | `3-handed`, `heads-up` | format |
| `hero` | `BTN`, `SB`, `BB` | position du joueur |
| `stacks` | `12,12,12` | tapis en BB, dans l'ordre des joueurs de la table (`BTN,SB,BB` ou `SB,BB`) |
| `path` | `BTN-fold_SB-raise2` | ce qui s'est passé avant le joueur, avec les jetons de nœud de `static/conseil/*.json` séparés par `_` ; vide = premier à parler |

Périmètre (20/12) : **aucune limite**, toutes positions (3 joueurs et face à face), tous tapis (la page accepte 1 à 100 BB). Même quand
le préflop refuse de conseiller (tapis trop loin des tapis calculés), la page demande l'après-flop. Hors de la zone fiable, l'endpoint
peut le dire dans `scope_fr`.

L'endpoint suppose que le joueur **continue** (relance payée ou paie) jusqu'au flop ; c'est la page qui n'appelle l'endpoint que si
l'action préflop retenue n'est pas « Fold ».

## Réponse (200)

```json
{
  "hand": "AKo",
  "hand_fr": "As-Roi dépareillés",
  "classes": [{"id": "high_cards", "label_fr": "Deux cartes hautes"}, {"id": "blocks_aces", "label_fr": "Bloque les As"}],
  "initiative": true,
  "situation_fr": "Tu as relancé avant le flop et le BB a payé : tu as l'initiative, tu joues après lui.",
  "versus_fr": "Contre les mains avec lesquelles le BB paie ta relance (environ 45 % des mains).",
  "hit": [
    {"id": "pair_plus", "label_fr": "Une paire ou mieux", "pct": 32.4},
    {"id": "top_pair_plus", "label_fr": "Top paire ou mieux", "pct": 29.0},
    {"id": "two_pair_plus", "label_fr": "Deux paires ou mieux", "pct": 2.0},
    {"id": "draw_plus", "label_fr": "Un tirage", "pct": 7.8},
    {"id": "miss", "label_fr": "Rien", "pct": 59.8}
  ],
  "boards": {
    "likes": [
      {"family": "dry_high", "label_fr": "Sec et haut", "example": ["Ah", "7c", "2d"], "equity_pct": 71.3,
       "tip_fr": "Petite mise fréquente (environ un tiers du pot)."}
    ],
    "dislikes": [
      {"family": "connected", "label_fr": "Connecté", "example": ["9s", "8s", "7d"], "equity_pct": 38.6,
       "tip_fr": "Sans paire ni tirage : check, et abandonne au turn sans amélioration."}
    ]
  },
  "value": ["Top paire : mise de taille moyenne ; à ces tapis, prévois le tapis en deux rues."],
  "bluff": ["Sur un board sec avec As ou Roi : mise de continuation, même sans paire.", "Sur un board qui te rate : abandonne au turn sans tirage."],
  "principles": ["Avec l'initiative, mise souvent au flop.", "Mise pour une raison : être payé par plus faible, ou faire coucher mieux."],
  "divergences": ["Board sec qui rate l'adversaire, avec top paire : deux approches, miser petit pour la value ou check pour le laisser bluffer ; la première est plus simple."],
  "scope_fr": null
}
```

| Champ | Affichage |
|---|---|
| `hand_fr`, `classes[].label_fr` | « Ta main » : nom et étiquettes |
| `situation_fr`, `versus_fr` | une phrase sous le titre ; contre quoi sont calculées les équités |
| `hit[]` | « Au flop, tu touches » : barres, `pct` en % (une décimale) |
| `boards.likes[]`, `boards.dislikes[]` | « Boards qui te plaisent » / « qui te plaisent peu » : jusqu'à 3 chacun ; `example` = 3 cartes (notation `Ah`), `equity_pct` = équité exacte de la main contre `versus_fr` sur cet exemple, `tip_fr` = conseil |
| `value[]`, `bluff[]` | blocs « En value » et « En bluff », une phrase par ligne |
| `principles[]` | repliés sous « Les principes » |
| `divergences[]` | « Deux approches » (pas de fausse unanimité) |
| `scope_fr` | avertissement de périmètre (par exemple tapis hors 8-16 BB) ; affiché en orange s'il est présent |

Règles : aucun nom de coach, aucun « validé par » ; textes écrits une fois (fichier de données), jamais générés à la volée ;
le bandeau « Conseils pédagogiques, pas une stratégie de solveur postflop. » est fixe dans la page (pas envoyé par l'API).

## Erreurs

- `404` (endpoint pas encore livré) : la page affiche « Conseils après le flop : bientôt. » et rien d'autre.
- `422` (main, table, position ou chemin inconnus) : `{"detail": "…"}`, affiché tel quel.

## Étiquette de fiabilité préflop (calculée par la page)

« Fiable » quand la décision se termine à tapis (`exact` dans `static/conseil/*.json`), au tapis effectif de 8 à 16 BB, sur un jeu
de tapis calculé (pas « tapis calculés les plus proches ») et sans `poor` ; sinon « Approximation ».
