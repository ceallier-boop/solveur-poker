# Outil « Conseils pour ma main » : note de cadrage (20/12/2026)

Demande du propriétaire : on saisit une main (cartes, position, tapis) ; l'outil donne des conseils préflop, puis postflop :
quels boards sont intéressants pour cette main, comment la jouer en value, comment la jouer en bluff.

## Ce qui existe déjà
- Outils > « Comment jouer ma main ? » (`/conseil`) : pour chaque table et tapis, les 169 mains avec stratégie de référence et EV de la banque GTO. Fiabilité : tapis 8–16 BB pour les décisions finissant all-in ; le reste est étiqueté « approximation ».
- `postflop_profiles.json` : pour chaque main, probabilités exactes (19 600 flops) de toucher paire, top paire, double paire, brelan+, tirage couleur, quinte ouverte, ventrale, rater.
- `equities.py` / `equity_board.py` : équité exacte d'une main contre une range sur un board donné.

## Contrainte de fond
Le solveur postflop a une erreur d'abstraction de 66 à 400 mBB : on ne peut pas afficher de « stratégie postflop du solveur ». Le conseil postflop doit donc reposer sur des calculs exacts (équité, probabilités de toucher, tirages, blockers) et sur des principes classiques, affichés comme tels, jamais comme une sortie solveur. Cahier des charges §1.3 et §7 : aucune explication improvisée, textes relus par un expert, aucune promesse de gain.

## Contenu proposé de l'écran
1. **Saisie** : main (2 cartes), position (SB/BB/BTN, ou BB/SB en face à face), tapis en BB, action avant soi.
2. **Préflop** : action recommandée avec fréquences et EV de la banque, + étiquette de fiabilité (fiable / approximation) + 2 phrases d'explication par catégorie de main et de position (modèles de texte validés une fois, pas écrits à la volée).
3. **Boards favorables** : classement de familles de boards (sec haut, connecté, monocolore, apparié, bas) par équité de la main contre la range adverse plausible, avec le chiffre exact ; « 3 boards qui vous plaisent / 3 qui vous plaisent peu ».
4. **En value** : à partir de quelle force (top paire bon kicker, double paire+) miser, sur quels boards miser petit ou grand (principe : board sec = petite mise, board humide = grosse mise), contre quels types d'adversaires.
5. **En bluff / semi-bluff** : tirages à couleur et à quinte (équité chiffrée), cartes bloquantes (as de couleur, cartes de brelan/quinte adverses), boards où la range adverse est faible ; avertissement sur la fréquence (ne pas bluffer tout le temps).
6. Mention fixe : « Principes pédagogiques, pas une stratégie de solveur postflop. »

## Découpage
- Équité : bibliothèque de calcul (boards favorables, équité par famille) + vérificateur indépendant.
- Moteur GTO : étiquettes de fiabilité préflop, scénarios couverts.
- Interface : écran dans Outils + parité de la démo hors-ligne.
- Tests : recettes d'exactitude et jeu d'essai.
- Moi : fusion, e2e, démo.

## Décisions demandées au propriétaire
1. Étendre « Comment jouer ma main ? » ou créer un 5ᵉ outil séparé ?
2. Périmètre : 3-max et face à face, tapis 2–25 BB ? (recommandé : commencer à 8–16 BB, seule zone fiable)
3. Conseils postflop à base de principes + calculs exacts, étiquetés comme tels : d'accord ?
4. Qui relit les textes de conseil ? (accord écrit des coachs non obtenu pour l'extérieur)
5. Priorité par rapport aux points en attente (D10, hébergement, avis juridique).
