// Preuve du sens de direction : gauche = cap croissant (rotation écran gauche),
// droite = cap décroissant. Tactile simultané puis clavier.
const fs = require('fs');
const path = require('path');
const { EVIDENCE, demarrer, nouveauRapport, brancherErreurs, verif, capture, bilan } = require('./commun.cjs');
const diff = (a, b) => { let d = a - b; while (d > Math.PI) d -= Math.PI * 2; while (d < -Math.PI) d += Math.PI * 2; return d; };
(async () => {
  const rapport = nouveauRapport();
  const journal = [];
  const { serveur, browser, BASE } = await demarrer();
  try {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    const page = await ctx.newPage();
    brancherErreurs(rapport, page, 'direction');
    await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2500);
    await page.click('#btn-lancer');
    await page.waitForFunction(() => window.__MV && window.__MV.etat === 'course', null, { timeout: 90000 });
    const cap = () => page.evaluate(() => window.__MV.capJoueur);
    const suivi = async (ms) => {
      let total = 0, prec = await cap(); const debut = prec;
      const fin = Date.now() + ms;
      while (Date.now() < fin) {
        await page.waitForTimeout(200);
        const c = await cap(); total += diff(c, prec); prec = c;
      }
      return { debut, finCap: prec, delta: total };
    };
    const appui = (id, pid, type) => page.evaluate(([i, p, t]) => {
      document.getElementById(i).dispatchEvent(new PointerEvent(t,
        { pointerId: p, bubbles: true, cancelable: true, pointerType: 'touch', isPrimary: false }));
    }, [id, pid, type]);

    // GAZ + GAUCHE tactiles simultanés
    await appui('t-gaz', 11, 'pointerdown');
    await appui('t-gauche', 12, 'pointerdown');
    let r = await suivi(2600);
    journal.push({ etape: 'tactile GAZ+GAUCHE', capAvant: +r.debut.toFixed(3), capApres: +r.finCap.toFixed(3), delta: +r.delta.toFixed(3) });
    verif(rapport, 'tactile GAUCHE tourne à gauche (cap croissant)', r.delta > 0.12, JSON.stringify(journal[journal.length - 1]));
    await capture(rapport, page, 'vehicules/direction-gauche-390.png');
    await appui('t-gauche', 12, 'pointerup');

    // GAZ maintenu + DROITE tactile
    await appui('t-droite', 13, 'pointerdown');
    r = await suivi(2600);
    journal.push({ etape: 'tactile GAZ+DROITE', capAvant: +r.debut.toFixed(3), capApres: +r.finCap.toFixed(3), delta: +r.delta.toFixed(3) });
    verif(rapport, 'tactile DROITE tourne à droite (cap décroissant)', r.delta < -0.12, JSON.stringify(journal[journal.length - 1]));
    const entrees = await page.evaluate(() => window.__MV.entrees);
    verif(rapport, 'gaz maintenu pendant la direction', entrees.gaz && entrees.droite, JSON.stringify(entrees));
    await capture(rapport, page, 'vehicules/direction-droite-390.png');
    await appui('t-droite', 13, 'pointerup');
    await appui('t-gaz', 11, 'pointerup');

    // Clavier : A (position Q AZERTY) puis D, avec W gaz
    await page.keyboard.down('w');
    await page.keyboard.down('a');
    r = await suivi(2200);
    journal.push({ etape: 'clavier W+A', capAvant: +r.debut.toFixed(3), capApres: +r.finCap.toFixed(3), delta: +r.delta.toFixed(3) });
    verif(rapport, 'clavier A/Q tourne à gauche', r.delta > 0.1, JSON.stringify(journal[journal.length - 1]));
    await page.keyboard.up('a');
    await page.keyboard.down('d');
    r = await suivi(2200);
    journal.push({ etape: 'clavier W+D', capAvant: +r.debut.toFixed(3), capApres: +r.finCap.toFixed(3), delta: +r.delta.toFixed(3) });
    verif(rapport, 'clavier D tourne à droite', r.delta < -0.1, JSON.stringify(journal[journal.length - 1]));
    await page.keyboard.up('d');
    await page.keyboard.up('w');
    const v = await page.evaluate(() => window.__MV.joueur.vitesse);
    verif(rapport, 'bateau en mouvement', v > 3, `vitesse ${v.toFixed(1)} m/s`);
  } catch (e) {
    verif(rapport, 'exception test direction', false, e.message);
  } finally {
    fs.writeFileSync(path.join(EVIDENCE, 'vehicules', 'journal-direction.json'), JSON.stringify(journal, null, 2));
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(bilan(rapport, 'DIRECTION', 'rapport-direction.json'));
})();
