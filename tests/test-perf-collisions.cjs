// Tests FLUIDITÉ / IMAGE / COLLISIONS MARÉE VIVE (QA, priorité Sam 18:23).
// - ?test=collisions : 100 essais pleine vitesse, rapport exact traversées /
//   blocages / pire pénétration (lu dans la page, jamais inventé).
// - Même scène démo dans les 3 qualités graphiques, captures 1280 + 390.
// - FPS moyen et pires chutes en démo, mesurés par requestAnimationFrame.
//   HONNÊTE : headless/swiftshader ne représente ni l'iPhone de Sam ni un
//   PC 1080p GTX 1660. Sensation de fluidité : à confirmer par Sam.
// - Panneau debug F3 et formes de collision dev si présents.
// Usage : node test-perf-collisions.cjs
const C = require('./commun.cjs');
const rapport = C.nouveauRapport();
rapport.collisions = null; rapport.fps = null; rapport.qualites = [];

async function lancerDemo(page, BASE, extra) {
  await page.goto(BASE + '/index.html?demo=1' + (extra === 'sans-rapide' ? '' : '&rapide=1'), { waitUntil: 'domcontentloaded', timeout: 30000 });
  await page.waitForFunction(() => {
    const m = document.querySelector('#ecran-menu'), h = document.querySelector('#hud');
    return (m && getComputedStyle(m).display !== 'none') || (h && getComputedStyle(h).display !== 'none');
  }, null, { timeout: 30000 }).catch(() => {});
  if (await C.visibleSel(page, '#ecran-menu')) await page.click('#btn-lancer').catch(() => {});
  await page.waitForTimeout(7000); // compte à rebours + départ
}

(async () => {
  const { serveur, browser, BASE } = await C.demarrer();
  console.log('serveur local :', BASE);
  try {
    // ===== 1. Test collisions intégré au jeu =====
    console.log('\n--- ?test=collisions ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'collisions');
      const lignesConsole = [];
      page.on('console', m => lignesConsole.push(m.text()));
      await page.goto(BASE + '/index.html?test=collisions', { waitUntil: 'domcontentloaded', timeout: 30000 });
      // Attendre un résultat lisible : texte page ou console parlant de traversées/blocages.
      const trouve = await page.waitForFunction(() =>
        window.__MV && window.__MV.testCollisions, null, { timeout: 120000 })
        .then(() => true).catch(() => false);
      const resultatMV = await page.evaluate(() => window.__MV && window.__MV.testCollisions
        ? { essais: window.__MV.testCollisions.essais, traversees: window.__MV.testCollisions.traversees,
            blocages: window.__MV.testCollisions.blocages,
            pirePenetration: window.__MV.testCollisions.pirePenetration } : null);
      await page.waitForTimeout(1000);
      await C.capture(rapport, page, 'qa-test-collisions-1280.png');
      const txt = await C.texteVisible(page);
      const extrait = (txt.match(/.{0,120}travers.{0,200}/i) || [''])[0];
      const consoleColl = lignesConsole.filter(l => /collision|travers|blocage|pénétration|penetration/i.test(l));
      rapport.collisions = { resultatAffiche: trouve, resultatMV, extraitPage: extrait, console: consoleColl.slice(0, 20) };
      const zero = resultatMV ? (resultatMV.traversees === 0 && resultatMV.blocages === 0)
        : (/travers\w*\s*:?\s*0\b/i.test(txt) && /blocage\w*\s*:?\s*0\b/i.test(txt));
      C.verif(rapport, 'collisions : résultat des 100 essais affiché', trouve,
        JSON.stringify(resultatMV) || extrait || 'aucun résultat lisible');
      C.verif(rapport, 'collisions : zéro traversée et zéro blocage', zero,
        JSON.stringify(resultatMV));
      await ctx.close();
    }

    // ===== 2. Trois qualités graphiques, même scène =====
    console.log('\n--- Qualités graphiques ---');
    for (const [qualite, motif] of [['basse', 'basse|faible'], ['moyenne', 'moyenne|normale'], ['elevee', 'élevée|elevee|haute']]) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'qualite-' + qualite);
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded' });
      await C.attendreMenu(page); await page.waitForTimeout(1000);
      // Réglages puis qualité, sinon paramètre d'URL deviné en dernier recours.
      let regle = null;
      if (await C.cliquerTexte(page, 'réglages|reglages|options|paramètres')) {
        await page.waitForTimeout(1100);
        regle = await page.evaluate(q => {
          const sels = [...document.querySelectorAll('select')];
          const sel = sels.find(s => [...s.options].some(o => o.value === q));
          if (!sel) return null;
          sel.value = q;
          sel.dispatchEvent(new Event('change', { bubbles: true }));
          sel.dispatchEvent(new Event('input', { bubbles: true }));
          return 'select qualité = ' + q;
        }, qualite === 'elevee' ? 'elevee' : qualite);
        await page.waitForTimeout(700);
        await C.cliquerTexte(page, 'retour|menu|fermer');
        await page.waitForTimeout(800);
      }
      rapport.qualites.push({ qualite, regleeViaReglages: !!regle });
      await lancerDemo(page, BASE, 'sans-rapide'); // rapide=1 force la qualité basse dans le jeu
      await page.waitForTimeout(6000);
      await C.capture(rapport, page, `qa-qualite-${qualite}-1280.png`);
      C.verif(rapport, `qualité ${qualite} : réglable et course affichée`,
        !!regle && await C.visibleSel(page, '#hud'), regle || 'réglage introuvable');
      await ctx.close();
    }
    { // une capture qualité à 390
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'qualite-390');
      await lancerDemo(page, BASE);
      await page.waitForTimeout(6000);
      await C.capture(rapport, page, 'qa-qualite-390.png');
      await ctx.close();
    }

    // ===== 3. FPS démo mesuré + debug F3 + formes de collision =====
    console.log('\n--- FPS démo + debug F3 (1280) ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'fps');
      await lancerDemo(page, BASE);
      const fps = await page.evaluate(() => new Promise(resolve => {
        const deltas = []; let dernier = performance.now(); const debut = dernier;
        function boucle(t) {
          deltas.push(t - dernier); dernier = t;
          if (t - debut < 20000) requestAnimationFrame(boucle);
          else {
            const utiles = deltas.slice(5).filter(d => d > 0 && d < 1000);
            const moyen = utiles.reduce((a, b) => a + b, 0) / utiles.length;
            const pires = [...utiles].sort((a, b) => b - a).slice(0, 10);
            resolve({ images: utiles.length, fpsMoyen: Math.round(1000 / moyen * 10) / 10,
              pireImageMs: Math.round(pires[0]), fpsPireImage: Math.round(1000 / pires[0] * 10) / 10,
              imagesSous20Fps: utiles.filter(d => d > 50).length,
              imagesSous30Fps: utiles.filter(d => d > 33.3).length });
          }
        }
        requestAnimationFrame(boucle);
      }));
      rapport.fps = { ...fps, contexte: 'Chromium headless swiftshader 1280x720, démo rapide ; ne représente ni iPhone ni GTX 1660 1080p' };
      console.log('  FPS mesuré :', JSON.stringify(fps));
      C.verif(rapport, 'fps : mesure démo effectuée (20 s)', fps.images > 50,
        `moyen ${fps.fpsMoyen} fps, pire image ${fps.pireImageMs} ms (${fps.fpsPireImage} fps), ${fps.imagesSous20Fps} images sous 20 fps`);
      await page.keyboard.press('F3').catch(() => {});
      await page.waitForTimeout(1500);
      await C.capture(rapport, page, 'qa-debug-f3-1280.png');
      const txt = await C.texteVisible(page);
      C.verif(rapport, 'debug F3 : fps + vitesse + hauteur foils',
        /fps|images\/s/i.test(txt) && /(foil|hauteur)/i.test(txt),
        (txt.match(/.{0,40}fps.{0,80}/i) || [''])[0]);
      // Formes de collision dev : touche ou bouton éventuel.
      const formes = await C.cliquerTexte(page, 'collision|formes|hitbox');
      await page.waitForTimeout(1200);
      await C.capture(rapport, page, 'qa-formes-collision-1280.png');
      C.verif(rapport, 'dev : affichage des formes de collision présent', !!formes,
        formes || 'aucun bouton/touche trouvé depuis le panneau debug');
      await ctx.close();
    }
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(C.bilan(rapport, 'QA PERF/COLLISIONS', 'qa-rapport-perf-collisions.json'));
})().catch(e => { console.error('ERREUR HARNAIS :', e); process.exit(3); });
