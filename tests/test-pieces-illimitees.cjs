// Test PIÈCES ILLIMITÉES (demande de Sam, 2026-12-12 22:19).
// Ancienne sauvegarde (sans le champ) -> migration sans perte, activation
// en un tap au garage, achat variante Lagon + amélioration sans déduction,
// rechargement (toujours illimité, achats conservés), désactivation =
// solde d'avant restauré. Captures menu/garage 390px.
const { demarrer, nouveauRapport, brancherErreurs, verif, capture,
  attendreMenu, bilan } = require('./commun.cjs');

(async () => {
  const rapport = nouveauRapport();
  const { serveur, browser, BASE } = await demarrer();
  try {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
      isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    brancherErreurs(rapport, page, 'pieces');
    // Sauvegarde existante de Sam, ancien format sans piecesIllimitees.
    await page.addInitScript(() => {
      if (!localStorage.getItem('mareeViveGarage')) {
        localStorage.setItem('mareeViveGarage', JSON.stringify({
          solde: 600, possedes: [0, 3, 4], selection: 0, modeCourse: 'melange',
          environnement: 'archipel',
          peinture: { principale: '#FF6B4A', secondaire: '#0B3A53', details: '#F4FBFA',
            motif: 'bandes', autocollant: 'vague', numero: 7 },
          ameliorations: { moteur: 0, acceleration: 0, maniabilite: 0, stabilite: 0, boost: 0 },
        }));
      }
    });
    await page.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
    verif(rapport, 'menu affiché', await attendreMenu(page));
    await page.waitForTimeout(1500);
    await capture(rapport, page, 'pieces-menu-390.png');

    await page.click('#btn-garage');
    await page.waitForTimeout(1200);
    const soldeAvant = await page.textContent('#garage-solde');
    verif(rapport, 'solde avant activation = 600 pièces', /600/.test(soldeAvant), soldeAvant);
    verif(rapport, 'bouton pièces illimitées visible',
      await page.evaluate(() => {
        const b = document.querySelector('#btn-pieces-illimitees');
        const r = b.getBoundingClientRect();
        return r.width > 200 && r.height > 30 && /illimitées/.test(b.textContent);
      }));

    await page.tap('#btn-pieces-illimitees');
    await page.waitForTimeout(500);
    const soldeInfini = await page.textContent('#garage-solde');
    verif(rapport, 'solde affiché ∞ pièces après activation', soldeInfini.includes('∞'), soldeInfini);
    await capture(rapport, page, 'pieces-garage-390.png');

    // Acheter la variante Lagon (1 800 pièces, solde 600 : impossible sans illimité)
    await page.click('#g-suiv');
    await page.waitForTimeout(600);
    await page.click('#g-acheter'); // demande confirmation
    await page.waitForTimeout(400);
    const texteConfirm = await page.textContent('#g-acheter');
    verif(rapport, 'confirmation affiche solde ∞', texteConfirm.includes('∞'), texteConfirm.trim());
    await page.click('#g-acheter'); // confirme
    await page.waitForTimeout(600);
    let etat = await page.evaluate(() => JSON.parse(localStorage.getItem('mareeViveGarage')));
    verif(rapport, 'Lagon acheté malgré solde 600', etat.possedes.includes(1), JSON.stringify(etat.possedes));
    verif(rapport, 'solde numérique inchangé après achat bateau', etat.solde === 600, 'solde=' + etat.solde);

    // Acheter une amélioration moteur
    await page.click('[data-onglet="ameliorations"]');
    await page.waitForTimeout(500);
    await page.click('[data-amelio="moteur"]');
    await page.waitForTimeout(400);
    await page.click('[data-amelio="moteur"]');
    await page.waitForTimeout(600);
    etat = await page.evaluate(() => JSON.parse(localStorage.getItem('mareeViveGarage')));
    verif(rapport, 'amélioration moteur achetée', etat.ameliorations.moteur === 1);
    verif(rapport, 'solde numérique toujours 600', etat.solde === 600, 'solde=' + etat.solde);
    verif(rapport, 'mode illimité persisté dans la sauvegarde', etat.piecesIllimitees === true);

    // Rechargement : toujours illimité, achats conservés
    await page.reload({ waitUntil: 'domcontentloaded' });
    verif(rapport, 'menu après rechargement', await attendreMenu(page));
    await page.waitForTimeout(1200);
    const recordMenu = await page.textContent('#record-menu');
    verif(rapport, 'menu affiche solde ∞ après rechargement', recordMenu.includes('∞'), recordMenu.trim());
    await page.click('#btn-garage');
    await page.waitForTimeout(1200);
    const soldeApres = await page.textContent('#garage-solde');
    verif(rapport, 'garage toujours ∞ après rechargement', soldeApres.includes('∞'), soldeApres);
    etat = await page.evaluate(() => JSON.parse(localStorage.getItem('mareeViveGarage')));
    verif(rapport, 'achats conservés après rechargement',
      etat.possedes.includes(1) && etat.ameliorations.moteur === 1);
    await capture(rapport, page, 'pieces-garage-apres-rechargement-390.png');

    // Désactivation : solde d'avant restauré
    await page.tap('#btn-pieces-illimitees');
    await page.waitForTimeout(500);
    const soldeRestaure = await page.textContent('#garage-solde');
    verif(rapport, 'désactivation restaure le solde de 600 pièces', /600/.test(soldeRestaure), soldeRestaure);
    etat = await page.evaluate(() => JSON.parse(localStorage.getItem('mareeViveGarage')));
    verif(rapport, 'achats gardés après désactivation',
      etat.possedes.includes(1) && etat.ameliorations.moteur === 1 && etat.piecesIllimitees === false);

    await ctx.close();
  } finally {
    await browser.close(); serveur.close();
  }
  process.exit(bilan(rapport, 'PIÈCES ILLIMITÉES', 'rapport-pieces-illimitees.json'));
})().catch(e => { console.error(e); process.exit(1); });
