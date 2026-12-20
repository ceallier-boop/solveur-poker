"""Outil « Conseils pour ma main » (20/12/2026) : données et calcul.

Décision du propriétaire : après le flop, ce sont des CONSEILS (principes classiques et calculs exacts), pas une stratégie de solveur
ni des réponses notées. Sources :
  - textes : spinsacademy/data/conseils_postflop.json (écrits une fois, d'après docs/produit/CONSEILS_POSTFLOP_RECOMMANDATIONS_COACHS_2026-12-20.md,
    sans nom de coach ni « validé par », niveau 1 sans jargon) ;
  - chances de toucher au flop : spinsacademy/data/postflop_profiles.json (énumération exacte des 19 600 flops) ;
  - étiquettes de forces et faiblesses : spinsacademy/data/equites.json (spinsacademy.equities) ;
  - équité par famille de flops : calcul exact (spinsacademy.equity_board.hero_equity, 1 081 turns et rivers) de la main contre les mains
    possibles de l'adversaire dans la situation demandée, lues dans la banque préflop du solveur (pondérées par leur fréquence).

Périmètre (propriétaire, 20/12) : AUCUNE limite. Toutes les positions, tous les tapis. Les conseils après le flop existent pour chaque
profondeur (très court, court, moyen, profond : variantes de texte) ; les mains de l'adversaire viennent du tapis de la banque le plus
proche pour cette situation (de 2 à 25 BB selon le nœud), et la réponse le dit quand ce n'est pas le tapis demandé.
Situation : table (heads-up ou 3 joueurs), position du joueur, tapis en BB,
initiative (le joueur a relancé en dernier avant le flop) ; toujours un flop à deux joueurs :
  heads-up  SB avec l'initiative : le SB relance à 2 BB, le BB paie        SB sans : le SB complète, le BB ne relance pas
            BB avec l'initiative : le SB complète, le BB relance à 3 BB, le SB paie        BB sans : le SB complète, le BB ne relance pas
  3 joueurs BTN avec : le BTN relance à 2 BB, le SB se couche, le BB paie        BTN sans : le BTN complète, le SB se couche, le BB ne relance pas
            SB et BB : comme en heads-up, après que le BTN s'est couché.
Si la liste de mains adverses est vide ou presque (moins de 0,5 % des mains), le calcul se fait contre une main au hasard, et le dit.
"""
import json, os
from functools import lru_cache
import numpy as np
from . import equities, equity_board as B
from .cards import NAMES

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'conseils_postflop.json')
MAX_STACK_BB = 500                               # garde-fou de saisie ; au-delà de 25 BB, mains adverses du tapis 25 BB de la banque
TABLES = ('heads-up', '3-handed')
POSITIONS = {'heads-up': ('SB', 'BB'), '3-handed': ('BTN', 'SB', 'BB')}
MIN_SHARE = 0.005                                # sous 0,5 % des mains : pas de liste adverse utilisable, calcul contre une main au hasard
PLUS, MOINS = 2, 2                               # nombre de familles « qui te plaisent » et « qui te plaisent peu »

# (table, position, initiative) -> (nœud de l'adversaire, action, situation en mots simples, qui est l'adversaire)
_HU = {('SB', True): ('SB-raise2', 'C', "Tu relances à 2 BB au SB, le BB paie", 'le BB'),
       ('SB', False): ('SB-call', 'X', "Tu complètes au SB (tu paies la blinde sans relancer), le BB ne relance pas", 'le BB'),
       ('BB', True): ('SB-call_BB-raise3', 'C', "Le SB complète, tu relances à 3 BB au BB, il paie", 'le SB'),
       ('BB', False): ('root', 'C', "Le SB complète (il paie la blinde sans relancer), tu ne relances pas au BB", 'le SB')}
SCENARIOS = {('heads-up', p, i): v for (p, i), v in _HU.items()}
SCENARIOS.update({('3-handed', p, i): ('BTN-fold' if n == 'root' else f'BTN-fold_{n}', a, f"Le BTN se couche. {t}", w) for (p, i), (n, a, t, w) in _HU.items()})
SCENARIOS[('3-handed', 'BTN', True)] = ('BTN-raise2_SB-fold', 'C', "Tu relances à 2 BB au BTN, le SB se couche, le BB paie", 'le BB')
SCENARIOS[('3-handed', 'BTN', False)] = ('BTN-call_SB-fold', 'X', "Tu complètes au BTN, le SB se couche, le BB ne relance pas", 'le BB')

HIT_FR = {'pair_plus': "au moins une paire", 'top_pair_plus': "la top paire ou mieux", 'two_pair_plus': "une double paire ou mieux",
          'set_plus': "un brelan ou mieux", 'overpair': "une paire plus haute que le flop", 'flush_draw_plus': "un tirage couleur ou mieux",
          'oesd_plus': "un tirage quinte ouvert ou mieux", 'gutshot': "un tirage quinte ventral (une seule hauteur complète la suite)",
          'draw_plus': "un tirage ou mieux", 'miss': "rien du tout (ni paire ni tirage)"}


@lru_cache(maxsize=1)
def data():
    with open(PATH, encoding='utf-8') as f: return json.load(f)


def _rank(c): return B.RANKS.index(c)


def primary_class(hand):
    """une des huit classes de conseils (partition des 169 mains, règles structurelles)"""
    a, b = _rank(hand[0]), _rank(hand[1]); suited = hand.endswith('s')
    if a == b: return 'paire_haute' if a >= _rank('J') else 'paire_moyenne_basse'
    if b >= _rank('T'): return 'cartes_hautes'
    if a == _rank('A'): return 'as_faible'
    gap = a - b - 1
    if gap <= 1: return 'assortie_connectee' if suited else 'connectee_depareillee'
    return 'assortie_autre' if suited else 'eloignee_depareillee'


def complements(hand):
    """compléments tirés des étiquettes de la table des équités : « dominée », « tu as un As »"""
    ids = {l['id'] for l in equities.labels(hand)}
    return [k for k in ('dominee', 'bloque_les_as') if k in ids]


def hit_chances(hand):
    """chances exactes de toucher au flop (postflop_profiles.json), en fraction et en texte"""
    from .quiz import postflop_profile
    p = postflop_profile(hand)
    return [dict(id=k, label_fr=HIT_FR[k], value=p[k], value_fr=f"{100 * p[k]:.1f} %".replace('.', ',')) for k in HIT_FR if k in p]


def stack_tier(stack_bb):
    """profondeur du tapis pour les variantes de texte : très court (< 8 BB), court (8 à 15), moyen (15 à 25), profond (> 25)"""
    return 'tres_court' if stack_bb < 8 else 'court' if stack_bb < 15 else 'moyen' if stack_bb <= 25 else 'profond'


def available_stacks(table, position, initiative):
    """tapis (égaux) de la banque où la situation existe"""
    node = SCENARIOS[(table, position, initiative)][0]
    B._bank_spot(table, 25, 'root')                         # charge l'index en flux
    return sorted(int(k[1]) for k in B._BANK_SPOTS if k[0] == table and k[2] == node)


def snap_stack(stack_bb, table='heads-up', position='SB', initiative=False):
    """tapis de la banque le plus proche du tapis demandé, pour cette situation"""
    if not 0 < stack_bb <= MAX_STACK_BB: raise ValueError(f'tapis invalide : entre 0 et {MAX_STACK_BB} BB')
    return min(available_stacks(table, position, initiative), key=lambda s: (abs(s - stack_bb), s))


@lru_cache(maxsize=64)
def villain_weights(table, position, stack, initiative):
    """(poids par classe de l'adversaire, part des mains) dans la situation ; poids nuls si la situation n'existe pas"""
    node, aid, _, _ = SCENARIOS[(table, position, initiative)]
    sp = B._bank_spot(table, stack, node)
    j = [a['id'] for a in sp['actions']].index(aid)
    w = tuple(round(sp['hands'][h]['reach'] * sp['hands'][h]['freq'][j], 4) for h in NAMES)
    share = sum(x * (6 if len(h) == 2 else 4 if h[2] == 's' else 12) for h, x in zip(NAMES, w)) / 1326
    return w, share


SUITS_ORDER = [('s', 'h'), ('h', 'd'), ('d', 'c'), ('c', 's'), ('s', 'd'), ('h', 'c')]


def hero_combo(hand, board):
    """combinaison précise de la classe, la même pour tous les flops (♠♥ pour une main dépareillée ou une paire, ♠♠ assortie), sinon la
    première qui ne partage aucune carte avec le flop"""
    order = [(s, s) for s in 'shdc'] if hand.endswith('s') else SUITS_ORDER
    for s1, s2 in order:
        cs = B.cards_of(hand[0] + s1 + hand[1] + s2)
        if not set(cs) & set(board): return cs
    raise ValueError(hand)


@lru_cache(maxsize=4096)
def family_equity(hand, family, table, position, stack, initiative):
    """équité exacte (dix-millièmes) de la main sur les flops de la famille, moyenne des flops, et le détail par flop"""
    fam = data()['familles'][family]
    w, share = villain_weights(table, position, stack, initiative)
    opp = np.ones(1326) if share < MIN_SHARE else np.array(w)[np.asarray(B.CLASS_OF)]
    per = []
    for f in fam['flops']:
        board = B.cards_of(f); h = hero_combo(hand, board)
        win, tot = B.hero_equity(h[0], h[1], np.array(board, np.int64), opp, B.CC)
        per.append(dict(flop=f, hand=''.join(B.name(c) for c in h), equity_bp=round(10000 * win / tot)))
    return round(sum(x['equity_bp'] for x in per) / len(per)), tuple(tuple(sorted(x.items())) for x in per)


def _pct(bp): return f"{bp / 100:.1f} %".replace('.', ',')


def conseils_main(hand, position, stack_bb, initiative, table='heads-up', with_equity=True):
    """conseils pour une main (classe des 169) : classes, chances de toucher, flops qui plaisent ou non (équité exacte), textes"""
    if hand not in NAMES: raise ValueError(f'main inconnue : {hand}')
    if table not in TABLES: raise ValueError(f'table inconnue : {table}')
    if position not in POSITIONS[table]: raise ValueError(f'position impossible à cette table : {position}')
    initiative = bool(initiative); d = data(); stack = snap_stack(stack_bb, table, position, initiative); tier = stack_tier(stack_bb)
    cls = primary_class(hand); C = d['classes'][cls]; key = 'initiative' if initiative else 'sans_initiative'
    comp = complements(hand)
    node, aid, situation, who = SCENARIOS[(table, position, initiative)]
    w, share = villain_weights(table, position, stack, initiative)
    random_opp = share < MIN_SHARE
    boards = []
    for fid, fam in d['familles'].items():
        b = dict(family=fid, label_fr=fam['label_fr'], flops=fam['flops'], pour_qui_fr=fam['pour_qui'], conseil_fr=fam['conseil'])
        if with_equity:
            eq, per = family_equity(hand, fid, table, position, stack, initiative)
            b.update(equity_bp=eq, equity_fr=_pct(eq), detail=[dict(x) for x in per])
        boards.append(b)
    if with_equity:
        boards.sort(key=lambda b: -b['equity_bp'])
        for k, b in enumerate(boards): b['verdict'] = 'plait' if k < PLUS else 'plait_peu' if k >= len(boards) - MOINS else 'neutre'
    else:                                                        # sans calcul : l'ordre conseillé pour la classe
        order = C['boards_plus'] + [f for f in d['familles'] if f not in C['boards_plus'] + C['boards_moins']] + C['boards_moins']
        boards.sort(key=lambda b: order.index(b['family']))
        for b in boards: b['verdict'] = 'plait' if b['family'] in C['boards_plus'][:PLUS] else 'plait_peu' if b['family'] in C['boards_moins'][:MOINS] else 'neutre'
    return dict(
        hand=hand, table=table, position=position, stack_bb=stack_bb, stack_bank_bb=stack, initiative=initiative,
        stack_tier=tier, stack_tier_fr=d['tapis'][tier]['label_fr'],
        stack_note_fr=None if abs(stack - stack_bb) < 1e-9 else d['equite']['tapis_proche'].format(stack=stack),
        bandeau_fr=d['bandeau'], titres=d['titres'],
        classes=[dict(id=cls, label_fr=C['label_fr'])] + [dict(id=k, label_fr=d['complements'][k]['label_fr']) for k in comp],
        labels=[dict(id=l['id'], groupe=l['groupe'], fr=l['fr']) for l in equities.labels(hand)],
        hit_chances=hit_chances(hand),
        situation_fr=situation, adversaire_fr=who, villain_share_pct=round(100 * share, 1),
        equity_method_fr=d['equite']['hasard'] if random_opp else d['equite']['methode'],
        approximation_fr=None if random_opp else d['equite']['approximation'], villain_random=random_opp,
        boards=boards,
        value_fr=C['value'][key], bluff_fr=C['bluff'][key], tapis_fr=C['tapis'][tier], tapis_general_fr=d['tapis'][tier]['general'],
        tapis_court_fr=C['tapis_court'],
        complements=[dict(id=k, label_fr=d['complements'][k]['label_fr'], value_fr=d['complements'][k]['value'], bluff_fr=d['complements'][k]['bluff']) for k in comp],
        principes_fr=d['principes'], divergences_fr=d['divergences'])
