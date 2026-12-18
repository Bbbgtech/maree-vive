// Test véhicules MARÉE VIVE : vitrines 4 angles, garage, démos, collisions.
const fs = require('fs');
const path = require('path');
const { EVIDENCE, demarrer, nouveauRapport, brancherErreurs, verif, capture, bilan } = require('./commun.cjs');
fs.mkdirSync(path.join(EVIDENCE, 'vehicules'), { recursive: true });

(async () => {
  const rapport = nouveauRapport();
  const { serveur, browser, BASE } = await demarrer();
  const triangles = {};
  try {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await ctx.newPage();
    brancherErreurs(rapport, page, 'vitrine');
    for (const type of (process.env.SKIP_VITRINE ? [] : ['hydrofoil', 'jetski', 'jetcar'])) {
      for (const angle of ['face', 'profil', 'dos', 'trois-quarts']) {
        await page.goto(`${BASE}/index.html?vitrine=${type}&angle=${angle}`, { waitUntil: 'domcontentloaded', timeout: 30000 });
        await page.waitForFunction(() => window.__MV && window.__MV.etat === 'vitrine' && window.__MV.vehiculeJoueur.blender, null, { timeout: 30000 });
        await page.waitForTimeout(1800);
        const info = await page.evaluate(() => window.__MV.vehiculeJoueur);
        triangles[type] = info.triangles;
        verif(rapport, `vitrine ${type} ${angle} (Blender)`, info.type === type && info.blender, `${info.nom}, ${info.triangles} triangles`);
        await capture(rapport, page, `vehicules/${type}-${angle}-1280.png`);
      }
    }
    rapport.triangles = triangles;

    if (!process.env.SKIP_MENU && !process.env.ONLY_VITRINE) {
    // Menu + garage mobile, achat jet car avec solde semé, persistance
    const ctxM = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    const pm = await ctxM.newPage();
    brancherErreurs(rapport, pm, 'mobile');
    await pm.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await pm.waitForTimeout(2500);
    await pm.evaluate(() => {
      const g = JSON.parse(localStorage.getItem('mareeViveGarage') || '{}');
      g.solde = 9000; localStorage.setItem('mareeViveGarage', JSON.stringify(g));
    });
    await pm.reload({ waitUntil: 'domcontentloaded' });
    await pm.waitForTimeout(2500);
    await capture(rapport, pm, 'vehicules/menu-390.png');
    const menuTxt = await pm.evaluate(() => document.body.innerText);
    verif(rapport, 'menu choix véhicule et mode', /TON VÉHICULE/.test(menuTxt) && /Catégorie unique/.test(menuTxt) && /Mélangé/.test(menuTxt));
    await pm.click('#btn-garage');
    await pm.waitForTimeout(1800);
    for (let i = 0; i < 4; i++) { await pm.click('#g-suiv'); await pm.waitForTimeout(700); }
    let txt = await pm.evaluate(() => document.querySelector('#garage-contenu').innerText);
    verif(rapport, 'garage jet car affiché', /Soleil Royal/.test(txt) && /Jet car/.test(txt) && /Poids/.test(txt), txt.slice(0, 120).replace(/\n/g, ' '));
    await capture(rapport, pm, 'vehicules/garage-jetcar-390.png');
    await pm.click('#g-acheter'); await pm.waitForTimeout(500);
    await pm.click('#g-acheter'); await pm.waitForTimeout(900);
    const apresAchat = await pm.evaluate(() => window.__MV.garage);
    verif(rapport, 'achat jet car + sélection', apresAchat.possedes.includes(4) && apresAchat.selection === 4 && apresAchat.solde === 9000 - 3200,
      `solde ${apresAchat.solde}, possédés ${apresAchat.possedes}`);
    await pm.reload({ waitUntil: 'domcontentloaded' });
    await pm.waitForTimeout(2500);
    const apresRecharge = await pm.evaluate(() => ({ g: window.__MV.garage, v: window.__MV.vehiculeJoueur }));
    verif(rapport, 'persistance après rechargement', apresRecharge.g.selection === 4 && apresRecharge.v.type === 'jetcar',
      JSON.stringify(apresRecharge.v));
    await pm.setViewportSize({ width: 360, height: 740 });
    await pm.waitForTimeout(1200);
    await capture(rapport, pm, 'vehicules/menu-360.png');

    // Vitrines mobile trois-quarts
    for (const type of ['jetski', 'jetcar']) {
      await pm.setViewportSize({ width: 390, height: 844 });
      await pm.goto(`${BASE}/index.html?vitrine=${type}&angle=trois-quarts`, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await pm.waitForFunction(() => window.__MV && window.__MV.etat === 'vitrine', null, { timeout: 30000 });
      await pm.waitForTimeout(2600);
      await capture(rapport, pm, `vehicules/${type}-trois-quarts-390.png`);
    }

    }
    if (!process.env.ONLY_VITRINE) {
    // Collisions
    await page.goto(BASE + '/index.html?test=collisions&vehicule=jetcar', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForFunction(() => window.__MV && window.__MV.testCollisions, null, { timeout: 60000 });
    const col = await page.evaluate(() => window.__MV.testCollisions);
    verif(rapport, 'collisions 100 essais jet car', col.essais === 100 && col.traversees === 0 && col.blocages === 0,
      JSON.stringify({ essais: col.essais, traversees: col.traversees, blocages: col.blocages, pire: col.pirePenetration, bloques: col.detail.filter(e=>e.bloque) }));

    // Démos complètes jet-ski (mélangé) et jet car (unique)
    for (const [type, mode] of (process.env.ONLY_COLLISIONS ? [] : [['jetski', 'melange'], ['jetcar', 'unique']])) {
      const pd = await ctx.newPage();
      brancherErreurs(rapport, pd, 'demo-' + type);
      await pd.goto(`${BASE}/index.html?demo=1&rapide=1&vehicule=${type}&mode=${mode}`, { waitUntil: 'domcontentloaded', timeout: 30000 });
      const debut = Date.now();
      let etat = '';
      while (Date.now() - debut < 420000) {
        await pd.waitForTimeout(4000);
        etat = await pd.evaluate(() => window.__MV ? window.__MV.etat : '?').catch(() => '?');
        if (etat === 'resultats') break;
      }
      const fin = await pd.evaluate(() => ({ j: window.__MV.joueur, p: window.__MV.pilotes, v: window.__MV.vehiculeJoueur })).catch(() => null);
      verif(rapport, `démo complète ${type} (${mode})`, etat === 'resultats' && fin && fin.j.fini,
        fin ? `rang ${fin.j.rang}, temps ${fin.j.tempsFinal && fin.j.tempsFinal.toFixed(1)}s, types ${fin.p.map(x => x.type).join('/')}` : 'pas de données');
      if (fin) {
        const typesRivaux = fin.p.slice(1).map(x => x.type);
        verif(rapport, `mode ${mode} respecté (${type})`,
          mode === 'unique' ? typesRivaux.every(t => t === type) : new Set(typesRivaux).size === 3,
          typesRivaux.join('/'));
      }
      await capture(rapport, pd, `vehicules/resultats-${type}-1280.png`);
      await pd.close();
    }
    }
  } catch (e) {
    verif(rapport, 'exception test', false, e.message);
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }
  process.exit(bilan(rapport, 'VÉHICULES', 'rapport-vehicules.json'));
})();
