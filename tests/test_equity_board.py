"""Questions d'équités avec tableau, sorte « outs » (v2) : vérification par un évaluateur indépendant (pur Python, sans le kernel
evaln), notation, énoncé, API et démo sans mélange."""
import itertools, os, random
import pytest
from fastapi.testclient import TestClient
from spinsacademy import equity_board as B, equity_quiz as E


# ------------------------------------------------------------------ évaluateur indépendant : catégorie de 3 à 7 cartes
def ref_category(cards):
    ranks = [c // 4 for c in cards]; suits = [c % 4 for c in cards]
    cnt = sorted((ranks.count(r) for r in set(ranks)), reverse=True)

    def straight(rs):
        s = set(rs) | ({-1} if 12 in rs else set())
        return any(all(x in s for x in range(lo, lo + 5)) for lo in range(-1, 9))
    flush_suits = [s for s in range(4) if suits.count(s) >= 5]
    if flush_suits and straight([r for r, s in zip(ranks, suits) if s == flush_suits[0]]): return 8
    if cnt[0] == 4: return 7
    if cnt[0] == 3 and len(cnt) > 1 and cnt[1] >= 2: return 6
    if flush_suits: return 5
    if straight(ranks): return 4
    if cnt[0] == 3: return 3
    if cnt[0] == 2 and len(cnt) > 1 and cnt[1] == 2: return 2
    if cnt[0] == 2: return 1
    return 0


def ref_improves(hand, board, extra):
    return ref_category(hand + board + extra) - ref_category(hand + board) > ref_category(board + extra) - ref_category(board)


def ref_outs(hand, board):
    return sorted(c for c in range(52) if c not in hand + board and ref_improves(hand, board, [c]))


def test_reference_evaluator_agrees_on_categories():
    rnd = random.Random(3)
    for _ in range(3000):
        n = rnd.choice((3, 4, 5, 6, 7)); cs = rnd.sample(range(52), n)
        assert B.category(cs) == ref_category(cs), [B.name(c) for c in cs]


def test_outs_exact_against_reference():
    rnd = random.Random(5)
    for _ in range(300):
        cs = rnd.sample(range(52), 5); hand, board = cs[:2], cs[2:]
        assert sorted(c for c, _ in B.outs(hand, board)) == ref_outs(hand, board)


@pytest.mark.parametrize('hand,board,n', [
    ('AsKs', 'Qs7s2d', 15),        # tirage couleur (9) + paires As/Rois (6)
    ('9s8s', 'Ts7d2c', 14),        # tirage quinte ouvert (8) + paires 9/8 (6)
    ('7h7d', 'Ks9c2s', 2),         # paire de poche sous le tableau : seulement le brelan (une carte qui paire le tableau ne compte pas)
    ('AhQd', 'Kc9s4h', 6),         # deux cartes plus hautes : 6
    ('JhTh', 'Qs9d2h', 14),        # quinte ouverte (8) + paires (6)
])
def test_known_counts(hand, board, n):
    h, b = B.cards_of(hand), B.cards_of(board)
    assert len(B.outs(h, b)) == n == len(ref_outs(h, b))


def test_river_count_against_reference():
    rnd = random.Random(9)
    for _ in range(4):
        cs = rnd.sample(range(52), 5); hand, board = cs[:2], cs[2:]
        live = [c for c in range(52) if c not in cs]
        ref = sum(1 for t, r in itertools.combinations(live, 2) if ref_improves(hand, board, [t, r]))
        assert B.river_count(hand, board) == ref


def _series(level, seeds=range(12)):
    for sd in seeds:
        yield from E.draw(level, 4, seed=sd, kind='outs')


def test_questions_valid_bands_and_margin():
    n = 0
    for lv in (1, 2):
        for sid, h in _series(lv):
            q = B.parse(sid); b = E._built(sid, h); hand = B.cards_of(h)
            N = len(ref_outs(hand, q['board']))
            assert B.MIN_OUTS <= N <= B.MAX_OUTS and ref_category(hand + q['board']) <= 1
            assert lv == 2 or q['topic'] in B.TOPICS_L1
            if q['topic'] == 'nombre':
                assert b['numbers'][b['correct']] == N and len(b['options']) == 4
            else:
                v = 100 * N / 47 if q['topic'] == 'turn' else None
                if v is not None: assert abs(b['value'] / 100 - v) < 0.006
                f = b['f']; x = b['value'] / 100; c = b['correct']
                lo = f[c - 1] if c else 0; hi = f[c] if c < len(f) else 100
                assert lo <= x < hi and all(abs(x - y) >= E.MARGIN for y in f)
                assert len(f) + 1 in ((4,) if lv == 1 else (5, 6))
            n += 1
    assert n >= 80


def test_correction_and_grading():
    sid = B.spot_id('nombre', 2, B.cards_of('Qs7s2d'), 2, 4, 1)
    b = E._built(sid, 'AsKs'); assert b['options'] == ['13 cartes', '15 cartes', '17 cartes', '19 cartes']
    v = [E.correct(sid, 'AsKs', f'b{i}')['verdict'] for i in range(4)]
    assert v == ['imprécision', 'correct', 'imprécision', 'erreur']
    r = E.correct(sid, 'AsKs', 'b1')
    assert r['regret_mbb'] == 0 and r['loss_fr'] is None and r['equity']['outs_count'] == 15 and r['equity']['rule_river_pct'] == 60
    assert 'couleur : 9 cartes' in r['explanation_fr'] and 'Règle des 2 et 4' in r['explanation_fr'] and 'passer devant' in r['explanation_fr']
    q = E.question(sid, 'AsKs')
    assert q['board'] == ['Qs', '7s', '2d'] and q['board_display'] == ['Q♠', '7♠', '2♦'] and q['hand_display'] == 'A♠K♠' and q['street'] == 'flop'
    assert q['hero_cards'] == ['As', 'Ks'] and q['villain_cards'] is None and q['ranges'] == []
    assert {o['why_fr'] for o in r['equity']['outs']} == {'fait la couleur', 'fait une paire'} and q['kind'] == 'outs' and q['category_fr'] == 'Équités'
    assert 'outs_count' not in str(q) and '15' not in str(q['prompt_fr'])
    assert not E.valid(sid, 'AsQs')                  # main en double avec le tableau
    assert not E.valid(B.spot_id('river', 1, B.cards_of('Qs7s2d'), 10, 4, 1), 'AsKs')     # niveau 1 : pas de question « river »


def test_default_series_mix_board_kinds():
    """12/11 : l'écran du tableau est livré, les sortes avec tableau entrent dans les séries sans filtre (6 sortes, 5 questions : une sorte manque à chaque série)"""
    kinds = set()
    for sd in range(12):
        ks = [E.parse(sid)['kind'] for sid, _ in E.draw(2, 5, seed=sd)]; kinds |= set(ks)
        assert len(set(ks)) == 5
    assert kinds == set(E.DEFAULT_KINDS) and len(E.DEFAULT_KINDS) == 8
    for lv in (1, 2):
        for sid, h in E.draw(lv, 5, seed=3): assert E.valid(sid, h)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('SPINSACADEMY_DB', str(tmp_path / 'test.sqlite'))
    from spinsacademy.api import app
    return TestClient(app)


def test_api_outs_series(client):
    r = client.post('/sessions', json={'mode': 'equity', 'filters': {'kind': 'outs'}, 'size': 4, 'seed': 2}); assert r.status_code == 201
    sid = r.json()['session_id']
    for i in range(4):
        q = client.get('/quiz/next', params={'session_id': sid}).json()['question']
        assert q['kind'] == 'outs' and len(q['board']) == 3 and len(q['hero_cards']) == 2
        a = client.post('/attempts', json={'session_id': sid, 'question_index': i, 'action_id': q['options'][0]['id']}).json()
        assert a['verdict'] in ('correct', 'imprécision', 'erreur') and a['regret_mbb'] == 0
    s = client.get(f'/sessions/{sid}/summary').json()
    assert s['complete'] and s['bb_per_100'] is None and s['by_theme'][0]['kind'] == 'outs'


# ------------------------------------------------------------------ sorte « board_equity » : équité sur un flop connu
def ref_rank(cards):
    """valeur complète d'une main de 7 cartes (pur Python, indépendant d'evaln) : meilleure combinaison de 5 cartes"""
    best = None
    for five in itertools.combinations(cards, 5):
        rs = sorted((c // 4 for c in five), reverse=True); ss = {c % 4 for c in five}
        cnt = sorted(((rs.count(r), r) for r in set(rs)), reverse=True)
        flush = len(ss) == 1; u = sorted(set(rs), reverse=True)
        st = u[0] if len(u) == 5 and u[0] - u[4] == 4 else 3 if u == [12, 3, 2, 1, 0] else None
        if st is not None and flush: v = (8, st)
        elif cnt[0][0] == 4: v = (7, cnt[0][1], cnt[1][1])
        elif cnt[0][0] == 3 and cnt[1][0] == 2: v = (6, cnt[0][1], cnt[1][1])
        elif flush: v = (5, *rs)
        elif st is not None: v = (4, st)
        elif cnt[0][0] == 3: v = (3, cnt[0][1], *[r for c, r in cnt[1:]])
        elif cnt[0][0] == 2 and cnt[1][0] == 2: v = (2, cnt[0][1], cnt[1][1], cnt[2][1])
        elif cnt[0][0] == 2: v = (1, cnt[0][1], *[r for c, r in cnt[1:]])
        else: v = (0, *rs)
        best = v if best is None or v > best else best
    return best


def ref_equity_vs(hand, villain, board):
    live = [c for c in range(52) if c not in hand + villain + board]
    win = 0.0; n = 0
    for t, r in itertools.combinations(live, 2):
        a, b = ref_rank(hand + board + [t, r]), ref_rank(villain + board + [t, r])
        win += 1.0 if a > b else 0.5 if a == b else 0.0; n += 1
    return win / n


def _combo_index(cs):
    from spinsacademy.postflop.kernels import CC
    a, b = sorted(cs)
    return next(i for i in range(1326) if sorted((int(CC[i, 0]), int(CC[i, 1]))) == [a, b])


@pytest.mark.parametrize('hand,villain,board', [('AsKs', 'QhQd', 'Kd7s2s'), ('9s8s', 'AhKd', 'Ts7d2c'), ('7h7d', '7c6c', 'Ks9c2s')])
def test_hero_equity_against_reference(hand, villain, board):
    import numpy as np
    from spinsacademy.postflop.kernels import CC
    h, v, b = B.cards_of(hand), B.cards_of(villain), B.cards_of(board)
    opp = np.zeros(1326); opp[_combo_index(v)] = 1.0
    win, tot = B.hero_equity(h[0], h[1], np.array(b, np.int64), opp, CC)
    assert abs(win / tot - ref_equity_vs(h, v, b)) < 1e-9


def test_range_equity_is_weighted_mean():
    """contre une range de trois mains pondérées : moyenne pondérée des équités main contre main (chaque main adverse a 990 suites)"""
    import numpy as np
    from spinsacademy.postflop.kernels import CC
    h, b = B.cards_of('JhTh'), B.cards_of('Qs9d2h')
    vill = {('AsAd'): 1.0, ('KcQc'): 0.5, ('8c8d'): 0.25}
    opp = np.zeros(1326)
    for v, w in vill.items(): opp[_combo_index(B.cards_of(v))] = w
    win, tot = B.hero_equity(h[0], h[1], np.array(b, np.int64), opp, CC)
    ref = sum(w * ref_equity_vs(h, B.cards_of(v), b) for v, w in vill.items()) / sum(vill.values())
    assert abs(win / tot - ref) < 1e-9


def test_board_equity_questions():
    n = 0
    for lv in (1, 2):
        for sd in range(4):
            for sid, h in E.draw(lv, 3, seed=sd, kind='board_equity'):
                q = B.eq_parse(sid); b = E._built(sid, h)
                assert lv == 2 or q['topic'] in B.EQ_TOPICS_L1
                f = b['f']; x = b['value'] / 100; c = b['correct']
                lo = f[c - 1] if c else 0; hi = f[c] if c < len(f) else 100
                assert lo <= x < hi and all(abs(x - y) >= E.MARGIN for y in f)
                qq = E.question(sid, h)
                assert len(qq['board']) == 3 and qq['hero_cards'] == [h[:2], h[2:]] and qq['kind'] == 'board_equity'
                assert (qq['ranges'] == []) == (q['topic'] == 'hasard')
                if qq['ranges']: assert qq['ranges'][0]['who'] == 'villain' and 0 < max(qq['ranges'][0]['hands'].values()) <= 1
                r = E.correct(sid, h, qq['options'][c]['id'])
                assert r['verdict'] == 'correct' and r['regret_mbb'] == 0 and [s['street'] for s in r['equity']['by_street']] == ['preflop', 'flop']
                assert 'qui gagnera l\'argent' in r['explanation_fr']
                n += 1
    assert n == 24


# ------------------------------------------------------------------ sorte « flop_help » : ce flop t'aide-t-il plus que la range adverse ?
def test_flop_help_questions():
    import numpy as np
    from spinsacademy import allin
    from spinsacademy.cards import NAMES
    seen = set()
    for lv in (1, 2):
        for sd in range(3):
            for sid, h in E.draw(lv, 3, seed=sd, kind='flop_help'):
                q = B.help_parse(sid); b = E._built(sid, h); hand = B.cards_of(h)
                n, hero, mine, opp = B.scenario(q['topic'])
                assert mine[NAMES.index(B.class_of(hand))] > 0                                  # la main est dans la range du héros
                pre = round(10000 * float(allin.equity_vs_range(np.array(opp))[NAMES.index(B.class_of(hand))]))
                assert b['pre'] == pre
                d = (b['value'] - pre) / 100
                assert (d >= 4.5 and b['correct'] == 0) or (d <= -4.5 and b['correct'] == 2) or (abs(d) <= 1.5 and b['correct'] == 1)
                assert len({c >> 2 for c in q['board']}) > 1
                qq = E.question(sid, h); assert qq['kind'] == 'flop_help' and qq['ranges'][0]['who'] == 'villain' and len(qq['options']) == 3
                r = E.correct(sid, h, f"b{b['correct']}"); assert r['verdict'] == 'correct' and r['equity']['delta_bp'] == b['value'] - pre
                other = f"b{2 - b['correct']}" if b['correct'] != 1 else 'b0'
                assert E.correct(sid, h, other)['verdict'] == ('erreur' if b['correct'] != 1 else 'imprécision')
                seen.add(b['correct'])
    assert seen == {0, 1, 2}


def test_flop_help_value_matches_board_equity_kernel():
    """au flop, la valeur est l'équité exacte de la main contre la range adverse, recalculée ici avec les poids de la banque"""
    import numpy as np
    from spinsacademy.postflop.kernels import CC, CLASS_OF
    sid, h = E.draw(2, 1, seed=4, kind='flop_help')[0]
    q = B.help_parse(sid); hand = B.cards_of(h); opp = np.array(B.scenario(q['topic'])[3])[np.asarray(CLASS_OF)]
    win, tot = B.hero_equity(hand[0], hand[1], np.array(q['board'], np.int64), opp, CC)
    assert E._built(sid, h)['value'] == round(10000 * win / tot)


# ------------------------------------------------------------------ sorte « range_help » : ce flop aide-t-il plus ta range ou la sienne ?
def test_range_flop_against_independent_evaluator():
    """équité range contre range au flop, petites ranges : évaluateur indépendant de Tests (pur Python, tools/web/eval_independant.py)"""
    import os, sys
    import numpy as np
    from spinsacademy.postflop.kernels import CC, CLASS_OF
    from spinsacademy.cards import NAMES
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'web'))
    import eval_independant as EV
    board_s = 'Ts9d2c'; board = B.cards_of(board_s)
    hero = {'AKs': 1.0, '87s': 0.5}; vill = {'QQ': 1.0, 'T9s': 0.4}
    cl = np.asarray(CLASS_OF)
    h = np.array([hero.get(n, 0.0) for n in NAMES])[cl]; o = np.array([vill.get(n, 0.0) for n in NAMES])[cl]
    W, T = B.range_flop(np.array(board, np.int64), o, CC)
    ok = T > 0; got = float((h * W)[ok].sum() / (h * T)[ok].sum())
    num = den = 0.0; bs = [board_s[i:i + 2] for i in (0, 2, 4)]
    for c in range(1326):
        if h[c] <= 0: continue
        hc = [B.name(int(CC[c, 0])), B.name(int(CC[c, 1]))]
        if set(hc) & set(bs): continue
        mass = sum(o[d] for d in range(1326) if o[d] > 0 and not ({B.name(int(CC[d, 0])), B.name(int(CC[d, 1]))} & (set(hc) | set(bs))))
        if mass <= 0: continue
        e = EV.equity(hc, bs, vill) / 1e4                 # arrondi au dix-millième par l'évaluateur
        num += h[c] * mass * e; den += h[c] * mass
    assert abs(got - num / den) < 1.5e-4


def test_preflop_range_equity_symmetry_and_formula():
    import numpy as np
    from spinsacademy import allin
    from spinsacademy.cards import DISJOINT
    n, hero, mine, opp = B.scenario('hu10_limp_bb')
    a = B.preflop_range_equity(mine, opp); b = B.preflop_range_equity(opp, mine)
    assert abs(a + b - 1) < 1e-9                                   # les deux ranges se partagent 100 %
    e = np.asarray(allin.equity_vs_range(np.array(opp)))            # même valeur par la moyenne des équités de classe, pondérée par la masse compatible
    m = np.array(mine) * (DISJOINT * np.array(opp)[None, :]).sum(1)
    assert abs(float(np.nansum(m * e) / m[~np.isnan(e)].sum()) - a) < 1e-9


def test_range_help_questions():
    seen = set()
    for lv in (1, 2):
        for sd in range(3):
            for sid, h in E.draw(lv, 3, seed=sd, kind='range_help'):
                assert h == B.RANGE_HAND
                b = E._built(sid, h); v = b['values']; d = (v['flop'] - v['pre']) / 100
                assert (d >= 3 and b['correct'] == 0) or (d <= -3 and b['correct'] == 2) or (abs(d) <= 1 and b['correct'] == 1)
                q = E.question(sid, h)
                assert q['hero_cards'] is None and q['hand_display'] is None and [r['who'] for r in q['ranges']] == ['hero', 'villain']
                assert q['options'][0]['label_fr'] == ('mes mains possibles' if lv == 1 else 'ma range') and len(q['board']) == 3
                r = E.correct(sid, h, f"b{b['correct']}")
                assert r['verdict'] == 'correct' and r['regret_mbb'] == 0
                assert r['equity']['villain_flop_bp'] == 10000 - v['flop'] and r['equity']['thresholds'] == {'step': 2.0, 'margin': 1.0}
                assert 'non noté' in r['explanation_fr']
                seen.add(b['correct'])
    assert seen == {0, 1, 2}
    assert not E.valid(sid, 'AsKs')                                 # pas de main du héros pour cette sorte


# ------------------------------------------------------------------ sorte « nut_help » : qui a le plus de mains très fortes sur ce flop ?
def _ref_strong_share(weights_class, board_s):
    """part de mains très fortes, recalculée avec l'évaluateur indépendant de Tests (catégorie(main + flop) ≥ catégorie(flop) + 2)"""
    import os, sys
    from itertools import combinations
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'web'))
    import eval_independant as EV
    bs = [board_s[i:i + 2] for i in (0, 2, 4)]; cb = EV.category(bs); s = t = 0.0
    for a, b in combinations([c for c in EV.DECK if c not in bs], 2):
        w = weights_class.get(EV.hand_class(a, b), 0.0)
        if w <= 0: continue
        t += w; s += w * (EV.category([a, b] + bs) >= cb + 2)
    return round(10000 * s / t)


@pytest.mark.parametrize('board_s', ['Td7c3d', 'KhKd5s', '9h8h7c', 'As4s2s'])
def test_strong_share_against_independent_evaluator(board_s):
    from spinsacademy.cards import NAMES
    for sc in ('hu10_limp_bb', 'hu8_limp_sb'):
        _, _, mine, opp = B.scenario(sc)
        h, v = B.nut_values(sc, board_s)
        assert h == _ref_strong_share(dict(zip(NAMES, mine)), board_s) and v == _ref_strong_share(dict(zip(NAMES, opp)), board_s)


def test_strong_rule_on_paired_board():
    assert not B.is_strong(B.cards_of('5s5d'), B.cards_of('KhKd2c'))       # paire du tableau + paire de poche : pas « très forte »
    assert B.is_strong(B.cards_of('Ks5d'), B.cards_of('KhKd2c'))           # brelan avec une carte
    assert B.is_strong(B.cards_of('Ts7s'), B.cards_of('Td7c3d'))           # double paire avec ses deux cartes


def test_nut_help_questions():
    seen = set()
    for lv in (1, 2):
        for sd in range(3):
            for sid, h in E.draw(lv, 4, seed=sd, kind='nut_help'):
                b = E._built(sid, h); d = (b['value'] - b['villain']) / 100
                assert (d >= 3 and b['correct'] == 0) or (d <= -3 and b['correct'] == 2) or (abs(d) <= 1 and b['correct'] == 1)
                q = E.question(sid, h)
                assert q['hero_cards'] is None and [r['who'] for r in q['ranges']] == ['hero', 'villain'] and len(q['options']) == 3
                r = E.correct(sid, h, f"b{b['correct']}")
                assert r['verdict'] == 'correct' and r['equity']['delta_bp'] == b['value'] - b['villain'] and r['equity']['thresholds']['strong_gain'] == 2
                seen.add(b['correct'])
    assert seen == {0, 1, 2}


def test_delta_fr_and_caveat_fields():
    """demande d'Interface (12/11) : l'écart tel qu'écrit dans essential_fr, et la phrase de nuance dans un champ dédié"""
    for kind in ('flop_help', 'range_help', 'nut_help'):
        sid, h = E.draw(2, 1, seed=2, kind=kind)[0]; b = E._built(sid, h)
        r = E.correct(sid, h, f"b{b['correct']}")
        assert r['equity']['delta_fr'] and f"({r['equity']['delta_fr']})" in r['essential_fr']
    for kind, word in (('outs', 'passer devant'), ('board_equity', 'argent'), ('flop_help', 'argent'), ('range_help', 'argent')):
        sid, h = E.draw(2, 1, seed=3, kind=kind)[0]; r = E.correct(sid, h, 'b0')
        assert word in r['equity']['caveat_fr'] and r['equity']['caveat_fr'] in r['details_fr']


def test_level1_texts_have_no_jargon():
    """retest 12 (16/11) : au niveau 1, ni « range », ni « limp », ni « outs », ni « checke », ni « équité » dans les énoncés, réponses,
    grilles, titres, corrections et nuances, pour les huit sortes ; les niveaux 2 et 3 gardent les termes"""
    import re
    bad = re.compile(r"range|limp|\bouts?\b|check|équité", re.I)
    seen = set()
    for kind in E.KINDS:
        for sd in range(4):
            for sid, h in E.draw(1, 2, seed=sd, kind=kind):
                q = E.question(sid, h)
                texts = [q['prompt_fr'], q['kind_fr']] + [o['label_fr'] for o in q['options']] + [x['label_fr'] for x in q['ranges']]
                for o in q['options']:
                    r = E.correct(sid, h, o['id'])
                    texts += [r['explanation_fr'], r['essential_fr'], r['method_fr'], r['best_label'], r['chosen_label'], r['equity'].get('caveat_fr') or '']
                    texts += [s['why_fr'] for s in r['equity'].get('statements', [])]
                for t in texts: assert not bad.search(t), (kind, t)
                seen.add(kind)
    assert seen == set(E.KINDS)
    sid, h = E.draw(2, 1, seed=1, kind='range_help')[0]
    assert 'range' in E.question(sid, h)['prompt_fr'] and E.question(sid, h)['kind_fr'] == 'Range contre range'      # niveau 2 inchangé


# ------------------------------------------------------------------ pots à tapis à 3 joueurs (range_help, nut_help ; 20/12)
def test_allin_scenarios_read_the_bank():
    """mains de chaque joueur lues dans la banque : tapis du BTN (racine) ou du SB (après le BTN couché), call du BB marqué « tapis »"""
    import json
    from spinsacademy import equities, quiz
    from spinsacademy.cards import NAMES
    spots = {}
    for line in open(os.path.join(quiz.ref_path(equities.BANK), 'spots.jsonl')):
        sp = json.loads(line)
        if sp['table'] == '3-handed' and len(set(sp['stacks_bb'])) == 1: spots[(sp['stacks_bb'][0], sp['node_key'])] = sp
    def w(n, node, aid):
        sp = spots[(float(n), node)]; j = [a['id'] for a in sp['actions']].index(aid)
        return tuple(round(sp['hands'][h]['reach'] * sp['hands'][h]['freq'][j], 4) for h in NAMES)
    for sc in B.ALLIN_SCENARIOS:
        n, hero, mine, opp = B.scenario(sc); shover = sc.split('_')[1]
        shove = w(n, 'root' if shover == 'btn' else 'BTN-fold', 'A'); call_node = 'BTN-allin_SB-fold' if shover == 'btn' else 'BTN-fold_SB-allin'
        call = w(n, call_node, 'C')
        assert spots[(float(n), call_node)]['reliability'] == 'tapis'                     # décision certifiée de 8 à 16 BB (G19)
        assert (mine, opp) == ((call, shove) if hero == 'BB' else (shove, call))
        assert sum(mine) > 0 and sum(opp) > 0


def test_allin_range_questions():
    seen = set()
    for kind in ('range_help', 'nut_help'):
        for lv in (1, 2):
            for sc in ('3j8_btn_tapis_bb', '3j12_sb_tapis_sb', '3j16_btn_tapis_btn'):
                rnd = random.Random(f'{kind}{lv}{sc}')
                sid, h = B.HANDLERS[kind]['draw'](lv, rnd, frozenset(), sc)
                b = E._built(sid, h); q = E.question(sid, h); res = E.correct(sid, h, f"b{b['correct']}")
                assert B.is_allin(b['topic']) and res['verdict'] == 'correct' and [x['who'] for x in q['ranges']] == ['hero', 'villain']
                assert 'part à tapis' in q['prompt_fr'] or 'pars à tapis' in q['prompt_fr']
                if kind == 'range_help':
                    d = res['equity']['delta_bp'] / 100
                    assert abs(d) >= 3 or abs(d) <= 1
                    assert res['equity']['caveat_fr'] == B.CAVEAT_ALLIN
                seen.add((kind, b['topic'].split('_')[1]))
    assert seen == {('range_help', 'btn'), ('range_help', 'sb'), ('nut_help', 'btn'), ('nut_help', 'sb')}
    kinds = {B.is_allin(E.parse(s)['topic']) for sd in range(10) for s, _ in E.draw(2, 3, seed=sd, kind='range_help')}
    assert kinds == {True, False}                                                         # pots limpés et pots à tapis dans les séries
