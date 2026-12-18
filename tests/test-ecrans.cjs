// Tests ÉCRANS MARÉE VIVE (QA, complément Sam 18:23) : tutoriel, réglages,
// crédits, garage, pause auto visibilitychange, panneau debug F3, redémarrage
// rapide mesuré, persistance réglages, effacement sauvegarde avec confirmation,
// zéro erreur console, captures 390/360. Sensation et facilité du tutoriel :
// à valider par Sam, non jugées ici.
// Usage : node test-ecrans.cjs
const C = require('./commun.cjs');
const rapport = C.nouveauRapport();
const ECRANS = [
  ['tutoriel', 'tutoriel|apprendre|entraînement'],
  ['reglages', 'réglages|reglages|options|paramètres'],
  ['credits', 'crédits|credits|licences'],
  ['garage', 'garage'],
];

(async () => {
  const { serveur, browser, BASE } = await C.demarrer();
  console.log('serveur local :', BASE);
  try {
    // ===== Présence des écrans + captures 390/360 =====
    for (const [nom, w, h] of [['390', 390, 844], ['360', 360, 740]]) {
      console.log(`\n--- Écrans ${nom}px ---`);
      const ctx = await browser.newContext({ viewport: { width: w, height: h },
        hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'ecrans-' + nom);
      page.on('dialog', d => d.dismiss().catch(() => {}));
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
      await C.attendreMenu(page); await page.waitForTimeout(1200);
      for (const [ecran, motif] of ECRANS) {
        const clique = await C.cliquerTexte(page, motif);
        if (!clique) {
          C.verif(rapport, `${nom} : écran ${ecran} accessible depuis le menu`, false, 'bouton introuvable');
          continue;
        }
        await page.waitForTimeout(1600);
        await C.capture(rapport, page, `qa-ecran-${ecran}-${nom}.png`);
        const txt = await C.texteVisible(page);
        C.verif(rapport, `${nom} : écran ${ecran} ouvert`, new RegExp(motif, 'i').test(txt),
          'cliqué : ' + clique);
        const deb = await page.evaluate(() =>
          Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - innerWidth);
        C.verif(rapport, `${nom} : ${ecran} sans débordement horizontal`, deb <= 1, deb + 'px');
        await C.cliquerTexte(page, 'retour|menu|fermer|quitter');
        await page.waitForTimeout(900);
        if (!(await C.attendreMenu(page))) {
          await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded' });
          await C.attendreMenu(page); await page.waitForTimeout(800);
        }
      }
      await ctx.close();
    }

    // ===== Réglages : persistance + effacement sauvegarde (390) =====
    console.log('\n--- Réglages : persistance et effacement (390px) ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'reglages');
      let dialogueVu = null;
      page.on('dialog', async d => { dialogueVu = d.message(); await d.accept().catch(() => {}); });
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded' });
      await C.attendreMenu(page); await page.waitForTimeout(1000);
      const ouvert = await C.cliquerTexte(page, 'réglages|reglages|options|paramètres');
      if (!ouvert) {
        C.verif(rapport, 'réglages : écran accessible', false, 'bouton introuvable');
      } else {
        await page.waitForTimeout(1200);
        const lsAvant = await page.evaluate(() => JSON.stringify(localStorage));
        // Bouger le premier curseur / basculer le premier interrupteur trouvé.
        const geste = await page.evaluate(() => {
          const range = document.querySelector('input[type="range"]');
          if (range) { range.value = range.min; range.dispatchEvent(new Event('input', { bubbles: true }));
            range.dispatchEvent(new Event('change', { bubbles: true })); return 'curseur bougé'; }
          const box = document.querySelector('input[type="checkbox"]');
          if (box) { box.click(); return 'interrupteur basculé'; }
          return null;
        });
        await page.waitForTimeout(900);
        const lsApres = await page.evaluate(() => JSON.stringify(localStorage));
        C.verif(rapport, 'réglages : un réglage modifiable existe', !!geste, geste || 'aucun curseur/interrupteur');
        await page.reload({ waitUntil: 'domcontentloaded' });
        await C.attendreMenu(page); await page.waitForTimeout(800);
        const lsRecharge = await page.evaluate(() => JSON.stringify(localStorage));
        C.verif(rapport, 'réglages : persistance après rechargement',
          lsApres !== lsAvant && lsRecharge === lsApres, lsRecharge.slice(0, 180));
        // Effacement sauvegarde avec confirmation. On sème une sauvegarde
        // garage factice pour avoir quelque chose à effacer dans ce contexte.
        await page.evaluate(() => localStorage.setItem('mareeViveGarage',
          JSON.stringify({ solde: 9999, possedes: [0, 1], selection: 1 })));
        await C.cliquerTexte(page, 'réglages|reglages|options|paramètres');
        await page.waitForTimeout(1100);
        const efface = await C.cliquerTexte(page, 'effacer|réinitialiser|supprimer.*sauvegarde|tout effacer');
        await page.waitForTimeout(900);
        await C.capture(rapport, page, 'qa-reglages-effacement-390.png');
        let confirme = !!dialogueVu;
        if (efface) {
          const c = await C.cliquerTexte(page, "confirmer l'effacement|confirmer|oui,? effacer|effacer définitivement");
          confirme = confirme || !!c;
          await page.waitForTimeout(900);
          await C.capture(rapport, page, 'qa-reglages-effacement-confirme-390.png');
        }
        const lsFinal = await page.evaluate(() => JSON.stringify(localStorage));
        C.verif(rapport, 'sauvegarde : effacement avec confirmation',
          !!efface && confirme, efface ? ('cliqué : ' + efface + ' ; confirmation : ' + (dialogueVu || confirme)) : 'bouton introuvable');
        C.verif(rapport, 'sauvegarde : localStorage vidé ou réinitialisé après effacement',
          lsFinal !== lsRecharge, lsFinal.slice(0, 180));
      }
      await ctx.close();
    }

    // ===== Course : pause auto, debug F3, redémarrage rapide (390) =====
    console.log('\n--- Course : pause auto, F3, redémarrage (390px) ---');
    {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      C.brancherErreurs(rapport, page, 'course-ecrans');
      await page.goto(BASE + '/index.html?demo=1&rapide=1', { waitUntil: 'domcontentloaded' });
      await page.waitForFunction(() => {
        const m = document.querySelector('#ecran-menu'), h = document.querySelector('#hud');
        return (m && getComputedStyle(m).display !== 'none') || (h && getComputedStyle(h).display !== 'none');
      }, null, { timeout: 30000 }).catch(() => {});
      if (await C.visibleSel(page, '#ecran-menu')) await page.click('#btn-lancer').catch(() => {});
      await page.waitForTimeout(8000);
      C.verif(rapport, 'course : HUD visible avant pause auto', await C.visibleSel(page, '#hud'));

      // Pause auto sur visibilitychange simulé.
      await page.evaluate(() => {
        Object.defineProperty(document, 'hidden', { value: true, configurable: true });
        Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
        document.dispatchEvent(new Event('visibilitychange'));
        window.dispatchEvent(new Event('blur'));
      });
      await page.waitForTimeout(1200);
      await C.capture(rapport, page, 'qa-pause-auto-390.png');
      const pauseVisible = await C.visibleSel(page, '#ecran-pause') ||
        /pause/i.test(await C.texteVisible(page));
      C.verif(rapport, 'pause auto sur visibilitychange/blur simulé', pauseVisible);
      await page.evaluate(() => {
        Object.defineProperty(document, 'hidden', { value: false, configurable: true });
        Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
        document.dispatchEvent(new Event('visibilitychange'));
      });
      await C.cliquerTexte(page, 'reprendre|continuer');
      await page.waitForTimeout(1500);

      // Panneau debug F3.
      await page.keyboard.press('F3').catch(() => {});
      await page.waitForTimeout(1500);
      await C.capture(rapport, page, 'qa-debug-f3-390.png');
      const txtDebug = await C.texteVisible(page);
      C.verif(rapport, 'debug F3 : fps affiché', /fps|images\/s/i.test(txtDebug),
        (txtDebug.match(/.{0,30}fps.{0,30}/i) || [''])[0]);
      C.verif(rapport, 'debug F3 : vitesse et hauteur foils affichées',
        /(foil|hauteur)/i.test(txtDebug), (txtDebug.match(/.{0,30}(foil|hauteur).{0,30}/i) || [''])[0]);
      await page.keyboard.press('F3').catch(() => {});

      // Redémarrage rapide mesuré : pause puis recommencer.
      await page.keyboard.press('Escape').catch(() => {});
      await page.waitForTimeout(1000);
      if (!(await C.visibleSel(page, '#ecran-pause'))) await C.cliquerTexte(page, 'pause');
      await page.waitForTimeout(800);
      const t0 = Date.now();
      const rec = await page.click('#btn-recommencer', { timeout: 3000 }).then(() => true)
        .catch(async () => !!(await C.cliquerTexte(page, 'recommencer|redémarrer')));
      let hudRevenu = false;
      while (Date.now() - t0 < 6000) {
        if (await C.visibleSel(page, '#hud') && !(await C.visibleSel(page, '#ecran-pause'))) { hudRevenu = true; break; }
        await page.waitForTimeout(150);
      }
      const duree = (Date.now() - t0) / 1000;
      rapport.redemarrageS = Math.round(duree * 100) / 100;
      await C.capture(rapport, page, 'qa-redemarrage-390.png');
      C.verif(rapport, 'redémarrage rapide < 3 s (clic vers HUD de course)',
        rec && hudRevenu && duree < 3, duree.toFixed(2) + ' s');
      await ctx.close();
    }
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(C.bilan(rapport, 'QA ÉCRANS', 'qa-rapport-ecrans.json'));
})().catch(e => { console.error('ERREUR HARNAIS :', e); process.exit(3); });
