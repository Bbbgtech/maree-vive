// Tests GARAGE MARÉE VIVE (agent QA, ajout demandé par Sam le 2026-12-12 18:18).
// Ouvre le garage depuis le menu, captures 390/360/1280, vérifie bateau 3D,
// caractéristiques, prix et solde, change une peinture, achète une amélioration
// (ou vérifie le message de solde insuffisant), recharge la page et vérifie la
// persistance localStorage, puis lance une course et vérifie zéro erreur console.
// Ne modifie jamais le code du jeu. Code de sortie != 0 si erreur JS ou échec.
// Usage : node test-garage.cjs
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const RACINE = path.resolve(__dirname, '..');
const EVIDENCE = path.join(RACINE, 'evidence');
fs.mkdirSync(EVIDENCE, { recursive: true });

let chromium;
try { ({ chromium } = require('playwright-core')); }
catch (e) { ({ chromium } = require(path.join(os.homedir(), 'workspace/tools/pw-check/node_modules/playwright-core'))); }
function trouverChromium() {
  const base = path.join(os.homedir(), '.cache/ms-playwright');
  const c = [];
  if (fs.existsSync(base)) for (const d of fs.readdirSync(base).sort().reverse()) {
    c.push(path.join(base, d, 'chrome-linux64/chrome'));
    c.push(path.join(base, d, 'chrome-headless-shell-linux64/chrome-headless-shell'));
  }
  return c.find(p => fs.existsSync(p));
}

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp',
  '.json': 'application/json', '.svg': 'image/svg+xml' };
const serveur = http.createServer((req, res) => {
  let url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/') url = '/index.html';
  const f = path.join(RACINE, url);
  if (!f.startsWith(RACINE) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) {
    res.writeHead(404); res.end('introuvable'); return;
  }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(f).pipe(res);
});

function proxyPlaywright() {
  const brut = process.env.https_proxy || process.env.HTTPS_PROXY || '';
  if (!brut) return undefined;
  try { const u = new URL(brut);
    return { server: `${u.protocol}//${u.hostname}:${u.port}`,
      username: decodeURIComponent(u.username), password: decodeURIComponent(u.password),
      bypass: '127.0.0.1,localhost' };
  } catch (e) { return undefined; }
}
const rapport = { date: new Date().toISOString(), erreursConsole: [], erreursPage: [],
  requetesEchouees: [], captures: [], verifications: [], garagePresent: false };
function verif(nom, ok, detail) {
  rapport.verifications.push({ nom, ok: !!ok, detail: detail || '' });
  console.log((ok ? '  OK  ' : '  ÉCHEC ') + nom + (detail ? ' — ' + detail : ''));
  return !!ok;
}
async function capture(page, nom) {
  const p = path.join(EVIDENCE, nom);
  await page.screenshot({ path: p });
  rapport.captures.push(p); console.log('  capture :', nom);
}
function brancherErreurs(page, etiq) {
  // Sandbox : le proxy d'egress refuse le tunnel Chromium vers jsdelivr
  // (ERR_TUNNEL_CONNECTION_FAILED / ERR_NO_SUPPORTED_PROXIES), alors que curl
  // passe. On sert donc le fichier Three.js épinglé (0.160.0, téléchargé par
  // curl dans tests/vendor/) à la place du CDN. Le jeu n'est pas modifié ;
  // sur l'iPhone de Sam, le CDN répond normalement.
  page.route('**/three@0.160.0/build/three.module.js', route => route.fulfill({
    path: require('path').join(__dirname, 'vendor/three.module.js'),
    contentType: 'text/javascript; charset=utf-8' })).catch(() => {});

  page.on('pageerror', e => rapport.erreursPage.push(`[${etiq}] ${e.message}`));
  page.on('console', m => { if (m.type() === 'error') rapport.erreursConsole.push(`[${etiq}] ${m.text().slice(0, 300)}`); });
  page.on('requestfailed', r => rapport.requetesEchouees.push(`[${etiq}] ${r.url()} : ${r.failure() && r.failure().errorText}`));
  page.on('response', r => { if (r.status() >= 400) rapport.requetesEchouees.push(`[${etiq}] HTTP ${r.status()} ${r.url()}`); });
}
// Clique le premier élément visible dont le texte contient le motif (insensible casse).
const cliquerTexte = (page, motif) => page.evaluate(m => {
  const rx = new RegExp(m, 'i');
  const els = [...document.querySelectorAll('button, a, [role="button"], .btn, div, span')]
    .filter(el => rx.test(el.textContent || '') && el.children.length <= 3);
  const vis = els.filter(el => { const s = getComputedStyle(el), r = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; });
  vis.sort((a, b) => (a.textContent.length - b.textContent.length));
  if (!vis.length) return null;
  vis[0].click();
  return vis[0].textContent.trim().replace(/\s+/g, ' ').slice(0, 80);
}, motif);
const texteVisible = page => page.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
const attendreMenu = page => page.waitForFunction(() => {
  const m = document.querySelector('#ecran-menu');
  return m && getComputedStyle(m).display !== 'none';
}, null, { timeout: 30000 }).catch(() => false);
const attendreGarage = page => page.waitForFunction(() =>
  /garage/i.test(document.body.innerText) &&
  [...document.querySelectorAll('body *')].some(el => /garage/i.test(el.id || '') &&
    getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().width > 0),
  null, { timeout: 8000 }).then(() => true).catch(() => false);

(async () => {
  await new Promise(r => serveur.listen(0, '127.0.0.1', r));
  const BASE = `http://127.0.0.1:${serveur.address().port}`;
  console.log('serveur local :', BASE);
  const args = ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader',
    '--autoplay-policy=no-user-gesture-required'];
  const browser = await chromium.launch({ executablePath: trouverChromium() || undefined, args, proxy: proxyPlaywright() });

  try {
    // ===== Garage aux trois formats =====
    for (const [nom, w, h] of [['390', 390, 844], ['360', 360, 740], ['1280', 1280, 720]]) {
      console.log(`\n--- Garage ${nom}px ---`);
      const ctx = await browser.newContext({ viewport: { width: w, height: h },
        hasTouch: w < 600, isMobile: w < 600, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      brancherErreurs(page, 'garage-' + nom);
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
      await attendreMenu(page);
      await page.waitForTimeout(1200);
      const clique = await cliquerTexte(page, 'garage');
      if (!clique) {
        verif(`garage ${nom} : bouton Garage dans le menu`, false, 'aucun élément « Garage » cliquable');
        await capture(page, `qa-garage-absent-${nom}.png`);
        await ctx.close();
        continue;
      }
      rapport.garagePresent = true;
      console.log('  cliqué :', clique);
      const ouvert = await attendreGarage(page);
      await page.waitForTimeout(2000); // rendu 3D du bateau
      await capture(page, `qa-garage-${nom}.png`);
      verif(`garage ${nom} : écran garage ouvert`, ouvert);
      const txt = await texteVisible(page);
      verif(`garage ${nom} : caractéristiques affichées`,
        /(vitesse|moteur|maniabilit|boost|acc[ée]l)/i.test(txt), txt.slice(0, 200));
      verif(`garage ${nom} : prix affichés`, /(\d[\d\s]*)\s*(cr[ée]dits?|pi[èe]ces?|€|\$|FCFA)/i.test(txt) || /prix/i.test(txt));
      verif(`garage ${nom} : solde affiché`, /solde|\d+\s*pièces/i.test(txt),
        (txt.match(/solde[^.]{0,40}/i) || [''])[0]);
      const canvas = await page.evaluate(() => [...document.querySelectorAll('canvas')]
        .map(c => { const r = c.getBoundingClientRect(); return { w: r.width, h: r.height }; })
        .filter(c => c.w > 50 && c.h > 50).length);
      verif(`garage ${nom} : canvas 3D présent (bateau)`, canvas > 0, canvas + ' canvas visible(s)');
      const deb = await page.evaluate(() =>
        Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - innerWidth);
      verif(`garage ${nom} : pas de débordement horizontal`, deb <= 1, 'débordement ' + deb + 'px');
      await ctx.close();
    }

    if (!rapport.garagePresent) {
      console.log('\nGarage pas encore présent dans le jeu : suite (peinture/achat/persistance) reportée.');
    } else {
      // ===== Peinture, achat, persistance (390px, même contexte) =====
      console.log('\n--- Garage : peinture, achat, persistance (390px) ---');
      const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      brancherErreurs(page, 'garage-actions');
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
      await attendreMenu(page); await page.waitForTimeout(1000);
      await cliquerTexte(page, 'garage'); await attendreGarage(page); await page.waitForTimeout(1500);

      const lsAvant = await page.evaluate(() => JSON.stringify(localStorage));
      await cliquerTexte(page, '^Peinture$|peinture'); await page.waitForTimeout(1200);
      // Changer une couleur de peinture : pastille/bouton couleur non sélectionné.
      const peinture = await page.evaluate(() => {
        const cands = [...document.querySelectorAll('[class*="couleur"], [class*="peinture"], [data-couleur], [style*="background"]')]
          .filter(el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
            return r.width >= 18 && r.width <= 90 && r.height >= 18 && r.height <= 90 &&
              s.display !== 'none' && !/actif|selected|choisi/i.test(el.className || ''); });
        if (!cands.length) return null;
        cands[cands.length - 1].click();
        return cands.length + ' pastilles, cliquée la dernière';
      });
      await page.waitForTimeout(1200);
      await capture(page, 'qa-garage-peinture-390.png');
      verif('garage : changement de peinture cliquable', !!peinture, peinture || 'aucune pastille trouvée');

      // Acheter une amélioration (ou message de solde insuffisant).
      await cliquerTexte(page, 'améliorations'); await page.waitForTimeout(1200);
      const txtAvant = await texteVisible(page);
      const achat = await cliquerTexte(page, 'améliorer|acheter');
      await page.waitForTimeout(900);
      const confirmeAchat = await cliquerTexte(page, 'confirmer');
      await page.waitForTimeout(1200);
      await capture(page, 'qa-garage-achat-390.png');
      const txtApres = await texteVisible(page);
      const insuffisant = /insuffisant|pas assez|solde/i.test(txtApres) && txtApres !== txtAvant;
      verif('garage : achat amélioration ou message solde insuffisant',
        !!achat && (insuffisant || txtApres !== txtAvant),
        achat ? ('cliqué : ' + achat + ' ; confirmation : ' + confirmeAchat + (insuffisant ? ' ; message solde détecté' : '')) : 'aucun bouton achat');

      const lsApres = await page.evaluate(() => JSON.stringify(localStorage));
      verif('garage : localStorage modifié après peinture/achat', lsApres !== lsAvant,
        lsApres.slice(0, 200));

      // Rechargement : persistance.
      await page.reload({ waitUntil: 'domcontentloaded' });
      await attendreMenu(page); await page.waitForTimeout(1000);
      await cliquerTexte(page, 'garage'); await attendreGarage(page); await page.waitForTimeout(1500);
      await capture(page, 'qa-garage-apres-rechargement-390.png');
      const lsRecharge = await page.evaluate(() => JSON.stringify(localStorage));
      verif('garage : peinture/amélioration/solde conservés après rechargement',
        lsRecharge === lsApres, lsRecharge.slice(0, 200));

      // Retour menu puis course : zéro erreur console.
      const erreursAvant = rapport.erreursConsole.length + rapport.erreursPage.length;
      await cliquerTexte(page, 'retour|menu|fermer');
      await page.waitForTimeout(1000);
      await page.click('#btn-lancer').catch(async () => { await cliquerTexte(page, 'lancer la course'); });
      await page.waitForTimeout(9000);
      await capture(page, 'qa-garage-puis-course-390.png');
      const hud = await page.evaluate(() => { const h = document.querySelector('#hud');
        return !!h && getComputedStyle(h).display !== 'none'; });
      verif('garage puis course : HUD affiché', hud);
      verif('garage puis course : zéro nouvelle erreur JS',
        rapport.erreursConsole.length + rapport.erreursPage.length === erreursAvant,
        (rapport.erreursConsole.length + rapport.erreursPage.length - erreursAvant) + ' nouvelle(s)');
      await ctx.close();
    }
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }

  const echecs = rapport.verifications.filter(v => !v.ok);
  console.log('\n===== BILAN QA GARAGE =====');
  console.log(`garage présent : ${rapport.garagePresent ? 'OUI' : 'NON'}`);
  console.log(`vérifications : ${rapport.verifications.length - echecs.length}/${rapport.verifications.length} OK`);
  console.log(`erreurs page : ${rapport.erreursPage.length}`); rapport.erreursPage.forEach(e => console.log('  PAGEERROR', e));
  console.log(`erreurs console : ${rapport.erreursConsole.length}`); rapport.erreursConsole.forEach(e => console.log('  CONSOLE', e));
  console.log(`requêtes échouées : ${rapport.requetesEchouees.length}`); rapport.requetesEchouees.forEach(e => console.log('  REQ', e));
  const p = path.join(EVIDENCE, 'qa-rapport-garage.json');
  fs.writeFileSync(p, JSON.stringify(rapport, null, 2));
  console.log('rapport JSON :', p);
  process.exit((rapport.erreursPage.length || rapport.erreursConsole.length || echecs.length) ? 1 : 0);
})().catch(e => { console.error('ERREUR HARNAIS :', e); serveur.close(); process.exit(3); });
