"""Outil « Conseils pour ma main » (20/12/2026) : chaque main a un conseil complet, les chiffres affichés sont ceux des fichiers
(postflop_profiles.json, equites.json) ou du calcul exact, et les textes respectent le cadre (bandeau, pas de nom de coach, niveau 1
sans jargon). Pas de test de fiabilité : décision du propriétaire, ce sont des conseils."""
import json, os, re, sys
import numpy as np
import pytest
from fastapi.testclient import TestClient
from spinsacademy import conseils as K, equities, equity_board as B
from spinsacademy.cards import NAMES

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def test_every_hand_has_complete_advice():
    profiles = json.load(open(os.path.join(ROOT, 'spinsacademy', 'data', 'postflop_profiles.json')))['hands']
    for table, positions in K.POSITIONS.items():
        for pos in positions:
            for init in (True, False):
                for h in NAMES:
                    r = K.conseils_main(h, pos, 12, init, table, with_equity=False)
                    assert r['classes'] and r['classes'][0]['id'] in K.data()['classes']
                    for k in ('value_fr', 'bluff_fr', 'tapis_court_fr', 'situation_fr', 'bandeau_fr'): assert r[k], (h, k)
                    assert len(r['boards']) == len(K.data()['familles']) and {b['verdict'] for b in r['boards']} >= {'plait', 'plait_peu'}
                    assert {x['id']: x['value'] for x in r['hit_chances']} == {k: v for k, v in profiles[h].items() if k in K.HIT_FR}   # chiffres du fichier
                    assert [l['id'] for l in r['labels']] == [l['id'] for l in equities.labels(h)]
                    assert len(r['principes_fr']) >= 5


def test_classes_partition_169_hands():
    from collections import Counter
    c = Counter(K.primary_class(h) for h in NAMES)
    assert sum(c.values()) == 169 and set(c) == set(K.data()['classes'])
    assert K.primary_class('AA') == 'paire_haute' and K.primary_class('TT') == 'paire_moyenne_basse' and K.primary_class('AKo') == 'cartes_hautes'
    assert K.primary_class('A5s') == 'as_faible' and K.primary_class('87s') == 'assortie_connectee' and K.primary_class('94o') == 'eloignee_depareillee'
    assert 'bloque_les_as' in K.complements('A5s') and 'dominee' in K.complements('K5o')


def test_texts_frame():
    """bandeau fixe, aucun nom de coach ni « validé par », pas de jargon de niveau 1 dans les conseils, tutoiement"""
    d = K.data()
    assert d['bandeau'] == "Conseils pédagogiques. Ce n'est pas une stratégie de solveur après le flop."
    text = json.dumps({k: v for k, v in d.items() if k not in ('source',)}, ensure_ascii=False)
    for bad in ('Lucho', 'Lucky', 'PA ', 'PAsg', 'validé', 'solveur postflop', 'range', 'limp', 'outs', 'cbet', 'c-bet', 'showdown', 'kicker', 'vous ', 'votre '):
        assert bad not in text, bad
    for fam in d['familles'].values():
        assert len(fam['flops']) == 6 and all(len(B.cards_of(f)) == 3 for f in fam['flops'])
    for c in d['classes'].values():
        assert set(c['boards_plus']) | set(c['boards_moins']) <= set(d['familles'])
        for k in ('value', 'bluff'): assert set(c[k]) == {'initiative', 'sans_initiative'}


def test_scenarios_exist_for_all_stacks():
    """périmètre sans limite (propriétaire, 20/12) : chaque situation a des mains adverses à chaque tapis de la banque, et tout tapis
    demandé est ramené au plus proche disponible pour cette situation"""
    for (table, pos, init) in K.SCENARIOS:
        st = K.available_stacks(table, pos, init)
        assert st[0] <= 8 and st[-1] == 25
        for s in st:
            w, share = K.villain_weights(table, pos, s, init)
            assert len(w) == 169 and 0 <= share <= 1
    assert K.snap_stack(11) == 10 and K.snap_stack(15.4) == 15 and K.snap_stack(80) == 25
    assert K.snap_stack(3, 'heads-up', 'BB', True) == 8                       # relance du BB après un limp : pas sous 8 BB dans la banque
    with pytest.raises(ValueError): K.snap_stack(0)
    with pytest.raises(ValueError): K.snap_stack(1000)


def test_every_stack_tier_has_texts():
    d = K.data()
    assert set(d['tapis']) == {'tres_court', 'court', 'moyen', 'profond'}
    for c in d['classes'].values(): assert set(c['tapis']) == set(d['tapis']) and all(c['tapis'].values())
    assert [K.stack_tier(x) for x in (3, 8, 14.9, 15, 25, 25.5, 100)] == ['tres_court', 'court', 'court', 'moyen', 'moyen', 'profond', 'profond']
    for st in (2, 6, 12, 20, 40, 150):
        r = K.conseils_main('KQo', 'BB', st, True, with_equity=False)
        assert r['tapis_fr'] == d['classes']['cartes_hautes']['tapis'][K.stack_tier(st)] and r['tapis_general_fr'] and r['stack_bb'] == st
        assert (r['stack_note_fr'] is None) == (r['stack_bank_bb'] == st)


def test_equity_figures_are_exact():
    """l'équité d'une famille est la moyenne des équités exactes de ses flops, chacune recalculée ici par le noyau ; un flop est en plus
    recalculé par l'évaluateur indépendant de Tests (tools/web/eval_independant.py) contre une petite liste de mains"""
    r = K.conseils_main('98s', 'BB', 10, False)
    w, _ = K.villain_weights('heads-up', 'BB', 10, False); opp = np.array(w)[np.asarray(B.CLASS_OF)]
    for b in r['boards']:
        vals = []
        for f in b['flops']:
            board = B.cards_of(f); h = K.hero_combo('98s', board)
            win, tot = B.hero_equity(h[0], h[1], np.array(board, np.int64), opp, B.CC); vals.append(round(10000 * win / tot))
        assert b['equity_bp'] == round(sum(vals) / len(vals)) and [x['equity_bp'] for x in b['detail']] == vals
    assert [b['equity_bp'] for b in r['boards']] == sorted((b['equity_bp'] for b in r['boards']), reverse=True)
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'web'))
    import eval_independant as EV
    small = {'KQo': 1.0, '55': 0.5, 'A2s': 0.25}
    o = np.array([small.get(n, 0.0) for n in NAMES])[np.asarray(B.CLASS_OF)]
    board = B.cards_of('Ts9s8d'); h = K.hero_combo('98s', board)
    win, tot = B.hero_equity(h[0], h[1], np.array(board, np.int64), o, B.CC)
    assert abs(round(10000 * win / tot) - EV.equity([B.name(c) for c in h], ['Ts', '9s', '8d'], small)) <= 1


def test_api_advice_hand(tmp_path, monkeypatch):
    monkeypatch.setenv('SPINSACADEMY_DB', str(tmp_path / 'test.sqlite'))
    from spinsacademy.api import app
    c = TestClient(app)
    r = c.get('/advice/hand', params={'hand': 'AKo', 'position': 'BTN', 'stack_bb': 14, 'initiative': True, 'table': '3-handed'})
    assert r.status_code == 200
    j = r.json()
    assert j['bandeau_fr'].startswith('Conseils pédagogiques') and j['classes'][0]['id'] == 'cartes_hautes' and j['stack_bank_bb'] == 14
    assert all('equity_bp' in b and b['verdict'] in ('plait', 'neutre', 'plait_peu') for b in j['boards'])
    assert c.get('/advice/hand', params={'hand': 'AKo', 'position': 'BTN', 'stack_bb': 14}).status_code == 422          # pas de BTN en heads-up
    assert c.get('/advice/hand', params={'hand': 'AKo', 'position': 'SB', 'stack_bb': 60}).json()['stack_tier'] == 'profond'   # aucune limite de tapis
    assert c.get('/advice/hand', params={'hand': 'AKo', 'position': 'SB', 'stack_bb': 0}).status_code == 422
    assert c.get('/advice/hand', params={'hand': 'XYz', 'position': 'SB'}).status_code == 422
