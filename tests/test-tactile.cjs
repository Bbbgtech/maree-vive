// Test tactile simulé : gaz + direction simultanés, multi-touch, HUD mobile.
const { demarrer, nouveauRapport, brancherErreurs, verif, capture, bilan } = require('./commun.cjs');
(async () => {
  const rapport = nouveauRapport();
  const { serveur, browser, BASE } = await demarrer();
  try {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    const page = await ctx.newPage();
    brancherErreurs(rapport, page, 'tactile');
    await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2500);
    await page.click('#btn-lancer');
    // Attendre la fin du compte à rebours (simulation lente en swiftshader)
    await page.waitForFunction(() => window.__MV && window.__MV.etat === 'course', null, { timeout: 90000 });
    const avant = await page.evaluate(() => ({ cap: window.__MV.capJoueur, v: window.__MV.joueur.vitesse }));
    // Deux doigts simultanés : GAZ (id 11) + DROITE (id 12), avec glissement
    await page.evaluate(() => {
      const gaz = document.getElementById('t-gaz');
      const droite = document.getElementById('t-droite');
      const opt = id => ({ pointerId: id, bubbles: true, cancelable: true, pointerType: 'touch', isPrimary: false });
      gaz.dispatchEvent(new PointerEvent('pointerdown', opt(11)));
      droite.dispatchEvent(new PointerEvent('pointerdown', opt(12)));
      gaz.dispatchEvent(new PointerEvent('pointermove', opt(11)));
      gaz.dispatchEvent(new PointerEvent('pointerleave', opt(11)));
      droite.dispatchEvent(new PointerEvent('pointerleave', opt(12)));
    });
    await page.waitForTimeout(600);
    const entrees = await page.evaluate(() => window.__MV.entrees);
    const actifs = await page.evaluate(() => ({
      gaz: document.getElementById('t-gaz').classList.contains('actif'),
      droite: document.getElementById('t-droite').classList.contains('actif'),
    }));
    verif(rapport, 'multi-touch gaz+droite maintenus malgré pointerleave',
      entrees.gaz && entrees.droite && actifs.gaz && actifs.droite, JSON.stringify({ entrees, actifs }));
    await page.waitForTimeout(14000);
    const apres = await page.evaluate(() => ({ cap: window.__MV.capJoueur, v: window.__MV.joueur.vitesse, e: window.__MV.entrees }));
    verif(rapport, 'bateau accélère au gaz tactile', apres.v > 3, `vitesse ${apres.v.toFixed(1)} m/s`);
    verif(rapport, 'direction répond (cap modifié)', Math.abs(apres.cap - avant.cap) > 0.15,
      `cap ${avant.cap.toFixed(2)} -> ${apres.cap.toFixed(2)}`);
    await capture(rapport, page, 'vehicules/course-tactile-390.png');
    // Relâcher un doigt, l'autre reste
    await page.evaluate(() => {
      document.getElementById('t-droite').dispatchEvent(new PointerEvent('pointerup',
        { pointerId: 12, bubbles: true, cancelable: true, pointerType: 'touch' }));
    });
    await page.waitForTimeout(400);
    const relache = await page.evaluate(() => window.__MV.entrees);
    verif(rapport, 'relâcher la direction garde le gaz', relache.gaz && !relache.droite, JSON.stringify(relache));
  } catch (e) {
    verif(rapport, 'exception test tactile', false, e.message);
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(bilan(rapport, 'TACTILE', 'rapport-tactile.json'));
})();
