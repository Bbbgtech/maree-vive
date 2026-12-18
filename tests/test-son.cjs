// Tests SON MARÉE VIVE (QA, ajout Sam 18:49). L'audio headless peut être muet :
// on juge sur le journal d'événements sonores du jeu et sur l'instrumentation
// WebAudio (oscillateurs/sources démarrés), PAS sur l'écoute. Réalisme à
// l'oreille : à confirmer par Sam sur son iPhone.
// Usage : node test-son.cjs
const C = require('./commun.cjs');
const rapport = C.nouveauRapport();
rapport.journalSons = null; rapport.webAudio = null;

const INSTRUMENT = () => {
  window.__qaAudio = { contextes: 0, oscillateurs: 0, sourcesBuffer: 0, gains: 0,
    demarrages: [], etats: [] };
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  const Orig = AC;
  window.AudioContext = function (...a) {
    const ctx = new Orig(...a);
    window.__qaAudio.contextes++;
    window.__qaAudio.etats.push(ctx.state);
    const co = ctx.createOscillator.bind(ctx);
    ctx.createOscillator = (...x) => { const n = co(...x); window.__qaAudio.oscillateurs++;
      const st = n.start.bind(n); n.start = (...y) => { window.__qaAudio.demarrages.push({ type: 'osc', t: Date.now() }); return st(...y); };
      return n; };
    const cb = ctx.createBufferSource.bind(ctx);
    ctx.createBufferSource = (...x) => { const n = cb(...x); window.__qaAudio.sourcesBuffer++;
      const st = n.start.bind(n); n.start = (...y) => { window.__qaAudio.demarrages.push({ type: 'buffer', t: Date.now() }); return st(...y); };
      return n; };
    const cg = ctx.createGain.bind(ctx);
    ctx.createGain = (...x) => { window.__qaAudio.gains++; return cg(...x); };
    return ctx;
  };
  window.AudioContext.prototype = Orig.prototype;
};

async function lireJournal(page) {
  return page.evaluate(() => {
    const mv = window.__MV || {};
    const cles = Object.keys(mv);
    const candidats = {};
    for (const k of cles) {
      if (/son|audio|musique|journal/i.test(k)) {
        try { candidats[k] = JSON.parse(JSON.stringify(mv[k])); } catch (e) { candidats[k] = String(mv[k]); }
      }
    }
    let ls = {};
    try { ls = { ...localStorage }; } catch (e) {}
    const lsSons = Object.fromEntries(Object.entries(ls).filter(([k, v]) => /son|audio|journal/i.test(k + v.slice(0, 200))));
    return { clesMV: cles, candidats, lsSons: JSON.stringify(lsSons).slice(0, 2000),
      qaAudio: window.__qaAudio || null };
  });
}

(async () => {
  const { serveur, browser, BASE } = await C.demarrer();
  console.log('serveur local :', BASE);
  try {
    // ===== Réglages de volume présents et persistés =====
    console.log('\n--- Volumes dans les réglages (390px) ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true });
      const page = await ctx.newPage();
      await page.addInitScript(INSTRUMENT);
      C.brancherErreurs(rapport, page, 'son-reglages');
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded' });
      await C.attendreMenu(page); await page.waitForTimeout(1000);
      await C.cliquerTexte(page, 'réglages|reglages|options|paramètres');
      await page.waitForTimeout(1200);
      await C.capture(rapport, page, 'qa-son-reglages-390.png');
      const txt = await C.texteVisible(page);
      const volumes = await page.evaluate(() => {
        const lignes = [...document.querySelectorAll('div, label')]
          .filter(el => /volume|musique|bruitage|effets sonores/i.test(el.textContent || '') &&
            el.querySelector('input[type="range"], select, button'));
        return lignes.map(el => el.textContent.trim().replace(/\s+/g, ' ').slice(0, 90)).slice(0, 8);
      });
      rapport.volumes = volumes;
      C.verif(rapport, 'volumes séparés présents dans les réglages (musique / bruitages)',
        volumes.length >= 2, volumes.join(' | ') || 'aucun réglage volume trouvé ; écran : ' + txt.slice(0, 160));
      if (volumes.length) {
        const lsAvant = await page.evaluate(() => JSON.stringify(localStorage));
        await page.evaluate(() => {
          document.querySelectorAll('input[type="range"]').forEach(r => {
            const ligne = r.closest('div');
            if (ligne && /volume|musique|bruitage/i.test(ligne.textContent)) {
              r.value = r.min; r.dispatchEvent(new Event('input', { bubbles: true }));
              r.dispatchEvent(new Event('change', { bubbles: true }));
            }
          });
        });
        await page.waitForTimeout(800);
        await page.reload({ waitUntil: 'domcontentloaded' });
        await C.attendreMenu(page); await page.waitForTimeout(800);
        const lsApres = await page.evaluate(() => JSON.stringify(localStorage));
        C.verif(rapport, 'volumes persistés après rechargement',
          lsApres !== lsAvant && /volume|musique|bruitage/i.test(lsApres), lsApres.slice(0, 220));
      }
      await ctx.close();
    }

    // ===== Journal des sons pendant la démo + pause =====
    console.log('\n--- Journal des sons en démo (390px) ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true });
      const page = await ctx.newPage();
      await page.addInitScript(INSTRUMENT);
      C.brancherErreurs(rapport, page, 'son-demo');
      await page.goto(BASE + '/index.html?demo=1&rapide=1', { waitUntil: 'domcontentloaded' });
      await page.waitForFunction(() => {
        const m = document.querySelector('#ecran-menu'), h = document.querySelector('#hud');
        return (m && getComputedStyle(m).display !== 'none') || (h && getComputedStyle(h).display !== 'none');
      }, null, { timeout: 30000 }).catch(() => {});
      if (await C.visibleSel(page, '#ecran-menu')) await page.click('#btn-lancer').catch(() => {});
      await page.waitForTimeout(45000); // compte à rebours, départ, conduite, portes
      const avant = await lireJournal(page);
      // Pause : les bruitages doivent s'arrêter (plus de nouveaux démarrages).
      await page.keyboard.press('Escape').catch(() => {});
      await page.waitForTimeout(1500);
      if (!(await C.visibleSel(page, '#ecran-pause'))) await C.cliquerTexte(page, 'pause');
      await page.waitForTimeout(1000);
      const demarragesPause0 = await page.evaluate(() => window.__qaAudio ? window.__qaAudio.demarrages.length : -1);
      await page.waitForTimeout(6000);
      const demarragesPause1 = await page.evaluate(() => window.__qaAudio ? window.__qaAudio.demarrages.length : -1);
      await C.capture(rapport, page, 'qa-son-pause-390.png');
      rapport.journalSons = avant;
      rapport.webAudio = avant.qaAudio;
      const journalTxt = JSON.stringify(avant.candidats) + avant.lsSons;
      const aJournal = Object.keys(avant.candidats).length > 0 || /son|musique|moteur/i.test(avant.lsSons);
      C.verif(rapport, 'journal des sons exposé par le jeu (mode dev/test)', aJournal,
        'clés __MV : ' + avant.clesMV.join(', ') + ' ; journal : ' + journalTxt.slice(0, 240));
      for (const [nom, motif] of [['musique', /musique|music/i], ['moteur', /moteur|engine/i],
          ['eau/coque', /eau|coque|vague/i], ['boost', /boost/i], ['porte/checkpoint', /porte|checkpoint|passage/i],
          ['compte à rebours/départ', /compte|départ|depart|go\b/i]]) {
        C.verif(rapport, `journal : son « ${nom} » déclenché en démo`, motif.test(journalTxt));
      }
      C.verif(rapport, 'WebAudio : contexte et sources créés pendant la démo',
        !!(avant.qaAudio && avant.qaAudio.contextes > 0 &&
          (avant.qaAudio.oscillateurs + avant.qaAudio.sourcesBuffer) > 0),
        JSON.stringify(avant.qaAudio && { contextes: avant.qaAudio.contextes,
          oscillateurs: avant.qaAudio.oscillateurs, sourcesBuffer: avant.qaAudio.sourcesBuffer,
          demarrages: avant.qaAudio.demarrages.length }));
      C.verif(rapport, 'pause : plus de nouveaux bruitages démarrés',
        demarragesPause0 >= 0 && demarragesPause1 === demarragesPause0,
        `démarrages pendant 6 s de pause : ${demarragesPause1 - demarragesPause0}`);
      await ctx.close();
    }

    // ===== Sons de collision par matière =====
    console.log('\n--- Sons de collision (?test=collisions) ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
      const page = await ctx.newPage();
      await page.addInitScript(INSTRUMENT);
      C.brancherErreurs(rapport, page, 'son-collisions');
      await page.goto(BASE + '/index.html?test=collisions', { waitUntil: 'domcontentloaded' });
      await page.waitForFunction(() => window.__MV && window.__MV.testCollisions,
        null, { timeout: 120000 }).catch(() => {});
      await page.waitForTimeout(1500);
      const j = await lireJournal(page);
      const txt = JSON.stringify(j.candidats) + j.lsSons;
      rapport.journalCollisions = j;
      for (const [nom, motif] of [['choc/collision', /choc|collision|impact/i],
          ['rocher', /rocher/i], ['bois', /bois/i], ['bouée', /bou[ée]e/i], ['bateau', /bateau/i]]) {
        C.verif(rapport, `journal collisions : type « ${nom} » présent`, motif.test(txt),
          txt.slice(0, 200));
      }
      await ctx.close();
    }

    const erreursAudio = [...rapport.erreursConsole, ...rapport.erreursPage]
      .filter(e => /audio|webaudio|oscillator|sound/i.test(e));
    C.verif(rapport, 'zéro erreur console liée à l\'audio', erreursAudio.length === 0,
      erreursAudio.join(' | '));
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(C.bilan(rapport, 'QA SON', 'qa-rapport-son.json'));
})().catch(e => { console.error('ERREUR HARNAIS :', e); process.exit(3); });
