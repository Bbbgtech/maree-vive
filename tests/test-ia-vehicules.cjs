// Sam 21:54 : IA qui traversent les obstacles + changement de véhicule impossible.
// 1) Tactile simulé : menu -> carte jet-ski -> course jet-ski, puis jet car -> course.
// 2) Démos complètes Archipel + Chicago + neige : pénétrations IA = 0.
const fs = require('fs');
const path = require('path');
const { EVIDENCE, demarrer, nouveauRapport, brancherErreurs, verif, capture, bilan } = require('./commun.cjs');
fs.mkdirSync(path.join(EVIDENCE, 'ia-vehicules'), { recursive: true });

async function toucher(page, selecteur) {
  const boite = await page.evaluate(sel => {
    const el = document.querySelector(sel);
    if (!el) return null;
    el.scrollIntoView({ block: 'center' });
    const r = el.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height,
      disabled: !!el.disabled, texte: el.innerText.replace(/\s+/g, ' ').slice(0, 90) };
  }, selecteur);
  if (!boite) return null;
  await page.waitForTimeout(350);
  const b2 = await page.evaluate(sel => {
    const r = document.querySelector(sel).getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }, selecteur);
  await page.touchscreen.tap(b2.x, b2.y);
  return boite;
}

(async () => {
  const rapport = nouveauRapport();
  const { serveur, browser, BASE } = await demarrer();
  try {
    // ---------- 1) Choix tactile du véhicule, sauvegarde fraîche (solde 600) ----------
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    if (!process.env.SKIP_CHOIX) {
    const page = await ctx.newPage();
    brancherErreurs(rapport, page, 'choix-vehicule');
    await page.goto(BASE + '/index.html?rapide=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(3000);
    await page.evaluate(() => localStorage.clear());
    await page.reload({ waitUntil: 'domcontentloaded' });
    await page.waitForTimeout(3500);
    const etatMenu = await page.evaluate(() => ({
      garage: window.__MV.garage,
      cartes: [...document.querySelectorAll('#choix-vehicule .carte-vehicule')].map(b => ({
        texte: b.innerText.replace(/\s+/g, ' '), disabled: b.disabled,
        img: !!b.querySelector('img'), choisi: b.classList.contains('choisi') })),
    }));
    verif(rapport, 'menu : 3 cartes véhicule évidentes, aucune verrouillée',
      etatMenu.cartes.length === 3 && etatMenu.cartes.every(c => !c.disabled && c.img),
      JSON.stringify(etatMenu.cartes));
    verif(rapport, 'solde de départ 600 et 3 catégories possédées',
      etatMenu.garage.solde === 600 && [0, 3, 4].every(i => etatMenu.garage.possedes.includes(i)),
      `solde ${etatMenu.garage.solde}, possédés ${etatMenu.garage.possedes}`);
    await capture(rapport, page, 'ia-vehicules/menu-cartes-390.png');

    let boite = await toucher(page, '#choix-vehicule [data-vehicule="3"]');
    await page.waitForTimeout(900);
    let choix = await page.evaluate(() => ({ g: window.__MV.garage, v: window.__MV.vehiculeJoueur }));
    verif(rapport, 'tap carte jet-ski : sélection immédiate',
      !!boite && choix.g.selection === 3 && choix.v.type === 'jetski', JSON.stringify(choix.v));
    await capture(rapport, page, 'ia-vehicules/menu-jetski-choisi-390.png');

    await toucher(page, '#btn-lancer');
    await page.waitForFunction(() => window.__MV && (window.__MV.etat === 'course' || window.__MV.etat === 'compte'),
      null, { timeout: 30000 });
    await page.waitForTimeout(2500);
    choix = await page.evaluate(() => ({ etat: window.__MV.etat, v: window.__MV.vehiculeJoueur }));
    verif(rapport, 'course lancée sur jet-ski', choix.v.type === 'jetski', JSON.stringify(choix));
    await capture(rapport, page, 'ia-vehicules/course-jetski-390.png');

    // Retour menu, paysage, jet car
    await page.goto(BASE + '/index.html?rapide=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(3000);
    const persiste = await page.evaluate(() => window.__MV.garage.selection);
    verif(rapport, 'choix jet-ski persistant après rechargement', persiste === 3, `selection ${persiste}`);
    await page.setViewportSize({ width: 844, height: 390 });
    await page.waitForTimeout(1200);
    boite = await toucher(page, '#choix-vehicule [data-vehicule="4"]');
    await page.waitForTimeout(900);
    choix = await page.evaluate(() => ({ g: window.__MV.garage, v: window.__MV.vehiculeJoueur }));
    verif(rapport, 'tap carte jet car (paysage) : sélection immédiate',
      !!boite && choix.g.selection === 4 && choix.v.type === 'jetcar', JSON.stringify(choix.v));
    await capture(rapport, page, 'ia-vehicules/menu-jetcar-choisi-844x390.png');
    await toucher(page, '#btn-lancer');
    await page.waitForFunction(() => window.__MV && (window.__MV.etat === 'course' || window.__MV.etat === 'compte'),
      null, { timeout: 30000 });
    await page.waitForTimeout(2500);
    choix = await page.evaluate(() => ({ etat: window.__MV.etat, v: window.__MV.vehiculeJoueur }));
    verif(rapport, 'course lancée sur jet car', choix.v.type === 'jetcar', JSON.stringify(choix));
    await capture(rapport, page, 'ia-vehicules/course-jetcar-844x390.png');

    // Garage : sélecteur catégories
    await page.goto(BASE + '/index.html?rapide=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(3000);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(800);
    await toucher(page, '#btn-garage');
    await page.waitForTimeout(1800);
    boite = await toucher(page, '[data-categorie-garage="3"]');
    await page.waitForTimeout(1000);
    choix = await page.evaluate(() => ({ g: window.__MV.garage, v: window.__MV.vehiculeJoueur,
      txt: document.querySelector('#garage-contenu').innerText.slice(0, 200) }));
    verif(rapport, 'garage : tap catégorie jet-ski sélectionne',
      !!boite && choix.g.selection === 3 && choix.v.type === 'jetski', JSON.stringify(choix.v));
    await capture(rapport, page, 'ia-vehicules/garage-jetski-390.png');
    await page.close();
    }

    // ---------- 2) Démos complètes : pénétrations IA = 0 ----------
    const ctxD = await browser.newContext({ viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true });
    for (const env of (process.env.ENVS ? process.env.ENVS.split(',') : ['archipel', 'chicago', 'neige'])) {
      const pd = await ctxD.newPage();
      brancherErreurs(rapport, pd, 'demo-' + env);
      await pd.goto(`${BASE}/index.html?demo=1&rapide=1&environnement=${env}&vehicule=jetcar`,
        { waitUntil: 'domcontentloaded', timeout: 30000 });
      const debut = Date.now(); let etat = ''; let captureEvitement = false;
      while (Date.now() - debut < 480000) {
        await pd.waitForTimeout(3000);
        const snap = await pd.evaluate(() => window.__MV ? {
          etat: window.__MV.etat, stats: window.__MV.statsCollisions,
          pilotes: window.__MV.pilotes } : null).catch(() => null);
        if (!snap) continue;
        etat = snap.etat;
        if (!captureEvitement && snap.stats.evitementIA > 0 && etat === 'course') {
          captureEvitement = true;
          await capture(rapport, pd, `ia-vehicules/evitement-${env}-844x390.png`);
        }
        if (etat === 'resultats') break;
      }
      const fin = await pd.evaluate(() => ({ j: window.__MV.joueur, p: window.__MV.pilotes,
        stats: window.__MV.statsCollisions, nbObstacles: window.__MV.nbObstacles })).catch(() => null);
      verif(rapport, `démo complète ${env}`, etat === 'resultats' && fin && fin.j.fini,
        fin ? `rang ${fin.j.rang}, temps ${fin.j.tempsFinal && fin.j.tempsFinal.toFixed(1)}s, obstacles ${fin.nbObstacles}` : 'pas de données');
      if (fin) {
        verif(rapport, `IA ${env} : 0 pénétration, évitements actifs`,
          fin.stats.penetrationsIA === 0 && fin.stats.evitementIA > 0,
          JSON.stringify({ penetrationsIA: fin.stats.penetrationsIA,
            penetrationsJoueur: fin.stats.penetrationsJoueur,
            pireResiduelle: fin.stats.pireResiduelle, evitementIA: fin.stats.evitementIA,
            contactsIA: fin.stats.contactsIA, blocagesIA: fin.stats.blocagesIA }));
        rapport['stats_' + env] = fin.stats;
      }
      await capture(rapport, pd, `ia-vehicules/resultats-${env}-844x390.png`);
      await pd.close();
    }

    // ---------- 3) Collisions joueur toujours 100/100 ----------
    if (!process.env.SKIP_COLLISIONS) {
    const pc = await ctxD.newPage();
    brancherErreurs(rapport, pc, 'collisions');
    await pc.goto(BASE + '/index.html?test=collisions&vehicule=jetcar', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await pc.waitForFunction(() => window.__MV && window.__MV.testCollisions, null, { timeout: 90000 });
    const col = await pc.evaluate(() => window.__MV.testCollisions);
    verif(rapport, 'collisions joueur 100 essais', col.essais === 100 && col.traversees === 0 && col.blocages === 0,
      JSON.stringify({ essais: col.essais, traversees: col.traversees, blocages: col.blocages, pire: col.pirePenetration }));
    await pc.close();
    }
  } catch (e) {
    verif(rapport, 'exception test', false, e.message);
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(bilan(rapport, 'IA + VÉHICULES', 'rapport-ia-vehicules.json'));
})();
