// Outil « Conseils pour ma main » (20/12, maquette en attendant GET /advice/hand de la session Équité ; contrat docs/api/ADVICE_HAND.md),
// avec assertions : titre de l'outil ; préflop avec étiquette « Fiable » (décision à tapis, 8-16 BB) ou « Approximation » ;
// sans endpoint (404) : « Conseils après le flop : bientôt » ; avec la réponse du jeu d'essai (tools/web/fixtures/advice_hand_AKo.json,
// servie par interception) : bandeau fixe « pas une stratégie de solveur », ta main et ses étiquettes, chances de toucher, 3 boards qui
// plaisent / 3 qui plaisent peu (cartes, équité, conseil), En value, En bluff, deux approches, principes repliés ; aucun nom de coach ;
// requête avec main, table, position, tapis, chemin, et les cartes exactes si tapées ; une main que la référence couche : pas de flop ;
// 422 : le message du serveur. Usage : BASE_URL=http://localhost:8000/ node tools/web/e2e_advice.cjs [dossier]   (application seulement)
const { chromium } = require('playwright');
const path = require('path');
const BASE = process.env.BASE_URL || 'http://localhost:8000/'; const OUT = process.argv[2] || '.';
const checks = []; const ok = (name, cond, info) => checks.push({ name, ok: !!cond, info });
const FIX = require(path.join(__dirname, 'fixtures', 'advice_hand_AKo.json'));
const COACHS = /Lucho|Lucky|PAsg8|\bPA\b|valid[ée] par/i;
(async () => {
  const b = await chromium.launch(); const errs = [];
  const p = await (await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })).newPage();
  p.on('pageerror', (e) => errs.push(String(e)));
  const typeHand = async (h) => { await p.fill('#hand', ''); await p.type('#hand', h); await p.waitForTimeout(300); };
  // l'outil dans Outils
  await p.goto(BASE);
  ok('Outils : lien « Conseils pour ma main »', (await p.textContent('.conseil-link')).trim() === 'Conseils pour ma main');
  await p.goto(BASE + 'conseil'); await p.waitForSelector('#pos button', { timeout: 20000 });
  ok('page : titre « Conseils pour ma main »', (await p.textContent('h1')).trim() === 'Conseils pour ma main' && (await p.title()) === 'Conseils pour ma main');
  // tapis 12 BB en 3 joueurs, BTN premier à parler
  await p.click('#table-box summary');
  const preset = await p.$('#presets button:has-text("12")');
  if (preset) await p.click('#presets button:has-text("12")');
  await p.click('#pos button[data-v="BTN"]');
  // sans endpoint (404) : « bientôt »
  await typeHand('AKo');
  await p.waitForFunction(() => /bientôt|Chargement|indisponibles/.test(document.getElementById('adv-status').textContent) || !document.getElementById('adv-body').hidden, null, { timeout: 10000 });
  await p.waitForFunction(() => !/Chargement/.test(document.getElementById('adv-status').textContent), null, { timeout: 10000 });
  const s404 = await p.evaluate(() => ({ box: !document.getElementById('advice').hidden, status: document.getElementById('adv-status').textContent, banner: document.getElementById('adv-banner').textContent }));
  ok('sans endpoint : bloc visible, « Conseils après le flop : bientôt », bandeau fixe', s404.box && s404.status === 'Conseils après le flop : bientôt.'
    && s404.banner === 'Conseils pédagogiques, pas une stratégie de solveur postflop.', s404);
  const rel = await p.textContent('#verdict .rel');
  ok('préflop : étiquette de fiabilité', /^(Fiable|Approximation)$/.test(rel), rel);
  // avec la réponse du jeu d'essai
  const asked = [];
  await p.route('**/advice/hand?*', (route) => { const u = new URL(route.request().url()); asked.push(Object.fromEntries(u.searchParams));
    const h = u.searchParams.get('hand');
    if (h === '72o') return route.fulfill({ status: 422, json: { detail: 'Main non couverte par les conseils.' } });
    return route.fulfill({ json: { ...FIX, hand: h } }); });
  await typeHand('Ah Kd');
  await p.waitForSelector('#adv-body:not([hidden])', { timeout: 10000 });
  const a = await p.evaluate(() => ({ text: document.getElementById('advice').innerText, tags: document.querySelectorAll('#advice .adv-tags span').length,
    hit: document.querySelectorAll('#advice .adv-hit .track').length, likes: [...document.querySelectorAll('#advice .adv-boards.likes li')].map((l) => l.innerText.replace(/\s+/g, ' ')),
    dislikes: document.querySelectorAll('#advice .adv-boards.dislikes li').length, cards: document.querySelectorAll('#advice .adv-boards.likes li:first-child .pc span').length,
    red: document.querySelectorAll('#advice .pc span.r').length, h3: [...document.querySelectorAll('#advice h3')].map((h) => h.textContent),
    principlesOpen: (document.querySelector('#advice details') || {}).open, wide: document.documentElement.scrollWidth }));
  ok('requête : main, table, position, tapis, chemin et cartes exactes', asked.length && asked.at(-1).hand === 'AKo' && asked.at(-1).table === '3-handed' && asked.at(-1).hero === 'BTN'
    && /^\d+(\.\d+)?,\d+(\.\d+)?,\d+(\.\d+)?$/.test(asked.at(-1).stacks) && 'path' in asked.at(-1) && asked.at(-1).cards === 'AhKd', asked.at(-1));
  ok('ta main : nom, situation, étiquettes', /As-Roi dépareillés/.test(a.text) && /tu as l'initiative/.test(a.text) && a.tags === 2, a.text.slice(0, 200));
  ok('au flop, tu touches : une barre par ligne, en %', a.hit === 5 && /Top paire ou mieux\s+29 %/.test(a.text), a.hit);
  ok('boards : 3 qui plaisent (3 cartes, équité, conseil), 3 qui plaisent peu', a.likes.length === 3 && a.dislikes === 3 && a.cards === 3 && /^A♥ 7♣ 2♦ Sec et haut 71,3 % Petite mise/.test(a.likes[0]) && a.red > 0, a.likes);
  ok('blocs dans l\'ordre : touches, boards, En value, En bluff, Deux approches', JSON.stringify(a.h3) === JSON.stringify(['Au flop, tu touches', 'Boards qui te plaisent', 'Boards qui te plaisent peu', 'En value', 'En bluff', 'Deux approches']), a.h3);
  ok('principes repliés ; l\'équité dit contre quoi', a.principlesOpen === false && /Contre les mains avec lesquelles le BB paie/.test(a.text));
  ok('aucun nom de coach ni « validé par »', !COACHS.test(await p.innerText('body')));
  ok('téléphone : rien ne déborde', a.wide <= 390, a.wide);
  await p.screenshot({ path: `${OUT}/advice_AKo.png`, fullPage: true });
  // tous tapis (20/12) : très loin des tapis calculés, le préflop refuse mais l'après-flop reste
  for (const i of [0, 1, 2]) { await p.fill(`#st-${i}`, '90'); await p.dispatchEvent(`#st-${i}`, 'input'); await p.dispatchEvent(`#st-${i}`, 'change'); }
  await p.waitForTimeout(800);
  const far = await p.evaluate(() => ({ v: document.getElementById('verdict').textContent, box: !document.getElementById('advice').hidden, body: !document.getElementById('adv-body').hidden }));
  ok('tapis très loin des calculs : préflop refusé, conseils après le flop affichés', /trompeur/.test(far.v) && far.box && far.body && asked.at(-1).stacks === '90,90,90', { far, last: asked.at(-1) });
  for (const i of [0, 1, 2]) { await p.fill(`#st-${i}`, '12'); await p.dispatchEvent(`#st-${i}`, 'input'); await p.dispatchEvent(`#st-${i}`, 'change'); }
  await p.waitForTimeout(800);
  // une main que la référence couche : pas de flop
  await typeHand('72o');
  await p.waitForTimeout(400);
  const verdict = await p.textContent('#verdict .big');
  if (/^FOLD$/.test(verdict)) {
    ok('main couchée par la référence : « pas de flop à jouer », pas d\'appel', /pas de flop à jouer/.test(await p.textContent('#adv-status')) && await p.isHidden('#adv-body') && !asked.some((x) => x.hand === '72o'));
  } else {                                                           // la référence joue 72o ici : le 422 du jeu d'essai
    await p.waitForFunction(() => !/Chargement/.test(document.getElementById('adv-status').textContent));
    ok('422 : le message du serveur', (await p.textContent('#adv-status')) === 'Main non couverte par les conseils.', await p.textContent('#adv-status'));
  }
  // sans main : pas de bloc
  await p.fill('#hand', ''); await p.type('#hand', 'x'); await p.fill('#hand', ''); await p.dispatchEvent('#hand', 'input'); await p.waitForTimeout(200);
  ok('sans main : pas de bloc après le flop', await p.isHidden('#advice'));
  ok('aucune erreur JavaScript', !errs.length, errs);
  console.log(JSON.stringify({ base: BASE, passed: checks.filter((c) => c.ok).length, failed: checks.filter((c) => !c.ok) }, null, 1));
  await b.close(); process.exit(checks.every((c) => c.ok) ? 0 : 1);
})();
