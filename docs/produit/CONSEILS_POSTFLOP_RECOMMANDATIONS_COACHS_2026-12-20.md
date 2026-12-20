# Conseils postflop par classe de main : recommandations des trois skills coach (20/12/2026)

Cadre décidé par le propriétaire : le postflop de l'outil « Conseils pour ma main » = des **conseils** (pas des réponses notées), donc **pas de tests de fiabilité** type solveur. On s'appuie sur les classes de main déjà construites (`equites.json` : étiquettes assortie, connectée, paire de poche, cartes hautes, dominée, bloque les As… ; `postflop_profiles.json` : probabilités de toucher).
Sources : les trois skills coach (usage privé, doctrine tirée de leurs vidéos). Ce ne sont pas des validations par les personnes réelles : **dans l'application, aucun nom de coach, aucune mention « validé par »**, et la phrase fixe « conseils pédagogiques, pas une stratégie de solveur ». Les chiffres du genre « les recs foldent 38 % » ne sont pas repris dans l'appli (non vérifiés par nous).

## 1. Principes communs aux trois (consensus, à afficher en tête)
1. **Avec l'initiative** (c'est vous qui avez relancé en dernier avant le flop) : miser souvent au flop. Sans initiative : on ne mise pas en premier, on check puis on réagit.
2. **Miser pour une raison** : value (être payé par plus faible) ou bluff (faire coucher mieux). Une main moyenne qui ne fait coucher personne de mieux et n'est payée que par mieux : check.
3. **Value large, bluff mesuré contre les joueurs récréatifs** : ils paient avec des paires faibles et des tirages, ils bluffent peu. Donc miser les paires correctes, ne pas bluffer quelqu'un qui paie tout.
4. **Jamais de petite mise « floue »** : soit assez grosse pour faire payer paires et tirages, soit check. (Un petit pari de contrôle ~1 BB avec une main moyenne reste valable contre un joueur passif : Lucho.)
5. **Une relance d'un joueur passif sur le turn ou la river = main très forte** : on abandonne les paires moyennes.
6. **À 8-16 BB le pot se gonfle vite** : planifier en deux rues (petite mise flop, tapis turn) avec top paire forte ou mieux sur board à tirages.
7. **Multiway (3 joueurs)** : top paire moyenne = check, pas de bluff sans rien.

## 2. Boards : qui est favorisé
| Board | Pour qui | Conseil |
|---|---|---|
| Sec et haut (A72, K83) | celui qui a relancé avant le flop | petite mise fréquente (≈ 25-33 % du pot), même sans rien |
| Sec et bas (822, 643) | partagé ; les paires de poche et les mains connectées touchent | mise moyenne avec paire, check avec hauteur |
| Apparié (K55, 774) | celui qui a relancé | petite mise (≈ 33 %) ; sert de bluff ou de value mince |
| Connecté / mouillé (T98, 876 deux couleurs) | favorise les mains connectées et suited des deux joueurs | grosses mises avec paire forte ou tirage ; check avec une main moyenne sans tirage |
| Monocolore | celui qui a l'as ou le roi de la couleur | sans carte de la couleur : prudence ; avec elle : value ou semi-bluff |
| Board qui rate la range adverse (K53, J62 contre un joueur passif) avec une main forte | | vous pouvez checker pour le laisser bluffer ou toucher (Lucho) ; Lucky préfère miser : divergence, voir §4 |

## 3. Conseils par classe de main (courts, par étiquette)
| Classe (étiquette existante) | Boards qui vous plaisent | En value | En bluff / semi-bluff |
|---|---|---|---|
| **Paire de poche haute (JJ-AA)** | secs, sans As/Roi au-dessus | miser dès le flop, souvent en deux rues ; ne pas piéger sauf adversaire très agressif (Lucky : jamais trapper top paire) | peu de bluff : la main est déjà forte |
| **Paire de poche moyenne/basse (22-99)** | secs et bas ; un brelan arrive 1 fois sur 9 | paire dessus ou brelan : miser ; sinon check pour garder le showdown | rarement : bluffer seulement sur board sec quand l'adversaire a montré de la faiblesse |
| **Deux cartes hautes (AK, AQ, KQ, KJ)** | boards avec As ou Roi | top paire : miser (taille moyenne) ; kicker faible sur board sec : miser si l'adversaire check (il check rarement une top paire) | cbet de bluff sur As/Roi haut secs ; sur board qui rate, **abandonner au turn** sans tirage |
| **As faible suited / non suited (A2-A9)** | boards à As sec ; boards monocolores avec as de la couleur | top paire avec kicker faible : miser petit ou check selon l'adversaire ; **dominée** : attention aux As plus forts | bon bloqueur d'As : relances/bluffs de tapis plus intéressants ; as de la couleur sur board monocolore = bon bluff |
| **Assortie connectée (T9s, 87s, 65s)** | boards connectés et à deux couleurs | paire + tirage : miser fort ; brelan/suite : value | **semi-bluff** : tirage couleur ou quinte ouverte = miser ou relancer (équité + fold equity), tapis possible court |
| **Connectée non assortie (T9o, 76o)** | boards connectés | suite/deux paires : value ; paire seule : contrôler | tirage quinte seul : semi-bluff une fois, pas deux |
| **Cartes éloignées, dépareillée (J4o, T3o, 94o)** | quasi aucun | seulement si touche forte (deux paires+) | bluff peu : pas de tirage, pas de bloqueur ; check/fold sauf adversaire qui abandonne beaucoup |
| **Dominée (Kx faible, Qx faible)** | boards qui touchent sans domination | paire : miser petit pour contrôler le pot | éviter de bluffer quand on a du showdown (paire faible = check) |
| **Bloque les As** | tout board avec As où l'adversaire a peu d'As | n/a | bluffs de rivière : bloquer les mains fortes de l'adversaire rend le bluff plus crédible ; pour **payer** (bluff-catch), choisir des mains qui ne bloquent pas ses bluffs |

## 4. Divergences à signaler dans l'outil (pas de fausse unanimité)
- **Board sec qui rate l'adversaire, avec top paire** : un coach conseille de check pour le laisser bluffer (surtout après limp/iso), un autre de miser systématiquement ; texte de l'appli : « deux approches : miser petit pour la value, ou check pour le laisser bluffer ; la première est plus simple ».
- **Limp-trap avec les mains premium** : préflop, hors du périmètre du conseil postflop ; renvoyer vers le conseil préflop.
- **Overbet à la rivière** : un coach le conseille contre les adversaires qui paient tout ; pour l'appli, rester sur « mise forte » sans chiffre d'overbet.

## 5. Ce que la page affiche pour une main saisie
1. Classe(s) de la main (étiquettes déjà calculées) + chances de toucher (chiffres exacts de `postflop_profiles.json`).
2. « Boards qui vous plaisent / qui vous plaisent peu » : tirés du §2 selon la classe, avec l'équité exacte de la main contre la range (outils `equities.py`).
3. « En value » et « en bluff » : phrases du §3, adaptées à la position (avec ou sans l'initiative) et au tapis (court = deux rues, tapis plus tôt).
4. Bandeau fixe : « Conseils pédagogiques. Ce n'est pas une stratégie de solveur postflop. »
5. Les textes sont écrits une fois (fichier de données), pas générés à la volée.

## 6. Prochaine étape proposée
Équité : ficher les textes du §3 dans un fichier de données par étiquette (`conseils_postflop.json`) ; Interface : écran dans Outils ; Tests : vérifier seulement que chaque main a un conseil et que les chiffres affichés sont ceux des fichiers (pas de test de fiabilité).
