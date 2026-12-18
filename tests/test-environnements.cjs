// Environnements MARÉE VIVE : choix menu, captures paysage, démos complètes ville et neige.
const { demarrer, nouveauRapport, brancherErreurs, verif, capture, bilan } = require('./commun.cjs');
(async () => {
  const rapport = nouveauRapport();
  const { serveur, browser, BASE } = await demarrer();
  try {
    const ctx = await browser.newContext({ viewport:{width:844,height:390}, hasTouch:true, isMobile:true });
    const page = await ctx.newPage();
    brancherErreurs(rapport, page, 'env');
    await page.goto(BASE+'/index.html', {waitUntil:'domcontentloaded', timeout:30000});
    await page.waitForTimeout(3500);
    const menuTxt = await page.evaluate(()=>document.body.innerText);
    verif(rapport,'choix environnements au menu',
      /Chicago/.test(menuTxt)&&/New York de nuit/.test(menuTxt)&&/Neige et glace/.test(menuTxt)&&/Pluie/.test(menuTxt));
    await capture(rapport, page, 'vehicules/menu-environnements-844x390.png');
    for (const env of ['archipel','chicago','newyork','neige','pluie']) {
      await page.goto(`${BASE}/index.html?demo=1&environnement=${env}&vehicule=jetcar`, {waitUntil:'domcontentloaded', timeout:30000});
      await page.waitForFunction(()=>window.__MV && window.__MV.vehiculeJoueur.blender, null, {timeout:40000});
      await page.waitForTimeout(6000);
      const info = await page.evaluate(()=>({env:window.__MV.environnement, adh:window.__MV.adherence}));
      verif(rapport, `environnement ${env}`, info.env===env, `adhérence ${info.adh}`);
      await capture(rapport, page, `vehicules/course-${env}-844x390.png`);
    }
    await page.close();
    // Démos complètes : Chicago et neige/glace
    for (const env of ['chicago','neige']) {
      const pd = await ctx.newPage();
      brancherErreurs(rapport, pd, 'demo-'+env);
      await pd.goto(`${BASE}/index.html?demo=1&rapide=1&environnement=${env}&vehicule=jetski`, {waitUntil:'domcontentloaded', timeout:30000});
      const debut = Date.now(); let etat='';
      while (Date.now()-debut < 420000) {
        await pd.waitForTimeout(4000);
        etat = await pd.evaluate(()=>window.__MV?window.__MV.etat:'?').catch(()=> '?');
        if (etat==='resultats') break;
      }
      const fin = await pd.evaluate(()=>({j:window.__MV.joueur, env:window.__MV.environnement})).catch(()=>null);
      verif(rapport, `démo complète ${env}`, etat==='resultats' && fin && fin.j.fini,
        fin?`rang ${fin.j.rang}, temps ${fin.j.tempsFinal&&fin.j.tempsFinal.toFixed(1)}s`:'pas de données');
      await capture(rapport, pd, `vehicules/resultats-${env}-844x390.png`);
      await pd.close();
    }
  } catch(e){ verif(rapport,'exception',false,e.message); }
  finally { await browser.close().catch(()=>{}); serveur.close(); }
  process.exit(bilan(rapport,'ENVIRONNEMENTS','rapport-environnements.json'));
})();
