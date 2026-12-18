// Tests automatisés MARÉE VIVE (agent QA).
// Sert ~/workspace/maree-vive en local, ouvre le jeu dans Chromium headless,
// capture menu + course + résultats à 390 / 360 / 1280 px, collecte toutes
// les erreurs console et pageerror, vérifie le HUD, laisse la démo
// (?demo=1&rapide=1) tourner jusqu'à l'écran de résultats.
// Sortie : rapport JSON + résumé lisible. Code de sortie != 0 si erreur JS
// ou si une vérification obligatoire échoue.
// Usage : node test-maree-vive.cjs [--timeout-course=240]
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const RACINE = path.resolve(__dirname, '..');
const EVIDENCE = path.join(RACINE, 'evidence');
fs.mkdirSync(EVIDENCE, { recursive: true });

const argTimeout = process.argv.find(a => a.startsWith('--timeout-course='));
const TIMEOUT_COURSE_S = argTimeout ? parseInt(argTimeout.split('=')[1], 10) : 240;

// playwright-core : déjà installé dans ~/workspace/tools/pw-check (persistant).
let chromium;
try { ({ chromium } = require('playwright-core')); }
catch (e) {
  ({ chromium } = require(path.join(os.homedir(), 'workspace/tools/pw-check/node_modules/playwright-core')));
}
function trouverChromium() {
  const base = path.join(os.homedir(), '.cache/ms-playwright');
  const candidats = [];
  if (fs.existsSync(base)) {
    for (const d of fs.readdirSync(base).sort().reverse()) {
      candidats.push(path.join(base, d, 'chrome-linux64/chrome'));
      candidats.push(path.join(base, d, 'chrome-headless-shell-linux64/chrome-headless-shell'));
    }
  }
  return candidats.find(p => fs.existsSync(p));
}

// ---------- Serveur statique intégré ----------
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp',
  '.json': 'application/json', '.svg': 'image/svg+xml' };
const serveur = http.createServer((req, res) => {
  let url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/') url = '/index.html';
  const fichier = path.join(RACINE, url);
  if (!fichier.startsWith(RACINE) || !fs.existsSync(fichier) || fs.statSync(fichier).isDirectory()) {
    res.writeHead(404); res.end('introuvable'); return;
  }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(fichier)] || 'application/octet-stream',
    'Cache-Control': 'no-store' });
  fs.createReadStream(fichier).pipe(res);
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
const rapport = {
  date: new Date().toISOString(),
  indexHtml: null,
  erreursConsole: [], erreursPage: [], requetesEchouees: [],
  captures: [], verifications: [], courseDemo: { terminee: false, dureeS: null, detail: '' },
};
function verif(nom, ok, detail) {
  rapport.verifications.push({ nom, ok: !!ok, detail: detail || '' });
  console.log((ok ? '  OK  ' : '  ÉCHEC ') + nom + (detail ? ' — ' + detail : ''));
  return !!ok;
}
async function capture(page, nom) {
  const p = path.join(EVIDENCE, nom);
  await page.screenshot({ path: p });
  rapport.captures.push(p);
  console.log('  capture :', nom);
  return p;
}
function brancherErreurs(page, etiquette) {
  // Sandbox : le proxy d'egress refuse le tunnel Chromium vers jsdelivr
  // (ERR_TUNNEL_CONNECTION_FAILED / ERR_NO_SUPPORTED_PROXIES), alors que curl
  // passe. On sert donc le fichier Three.js épinglé (0.160.0, téléchargé par
  // curl dans tests/vendor/) à la place du CDN. Le jeu n'est pas modifié ;
  // sur l'iPhone de Sam, le CDN répond normalement.
  page.route('**/three@0.160.0/build/three.module.js', route => route.fulfill({
    path: require('path').join(__dirname, 'vendor/three.module.js'),
    contentType: 'text/javascript; charset=utf-8' })).catch(() => {});

  page.on('pageerror', e => rapport.erreursPage.push(`[${etiquette}] ${e.message}`));
  page.on('console', m => {
    if (m.type() === 'error') rapport.erreursConsole.push(`[${etiquette}] ${m.text().slice(0, 300)}`);
  });
  page.on('requestfailed', r => rapport.requetesEchouees.push(`[${etiquette}] ${r.url()} : ${r.failure() && r.failure().errorText}`));
  page.on('response', r => {
    if (r.status() >= 400) rapport.requetesEchouees.push(`[${etiquette}] HTTP ${r.status()} ${r.url()}`);
  });
}
const visible = (page, sel) => page.evaluate(s => {
  const el = document.querySelector(s);
  if (!el) return false;
  const st = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
}, sel);
const texte = (page, sel) => page.evaluate(s => {
  const el = document.querySelector(s);
  return el ? el.textContent.trim().replace(/\s+/g, ' ') : null;
}, sel);

(async () => {
  const indexPath = path.join(RACINE, 'index.html');
  if (!fs.existsSync(indexPath)) {
    console.error('index.html absent : le jeu n\'est pas encore là.');
    process.exit(2);
  }
  const st = fs.statSync(indexPath);
  rapport.indexHtml = { taille: st.size, modifie: st.mtime.toISOString() };
  console.log(`index.html : ${st.size} octets, modifié ${st.mtime.toISOString()}`);

  await new Promise(r => serveur.listen(0, '127.0.0.1', r));
  const port = serveur.address().port;
  const BASE = `http://127.0.0.1:${port}`;
  console.log('serveur local :', BASE);

  const exe = trouverChromium();
  console.log('chromium :', exe || '(playwright par défaut)');
  const args = ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader',
    '--autoplay-policy=no-user-gesture-required'];
  const browser = await chromium.launch({ executablePath: exe || undefined, args, proxy: proxyPlaywright() });

  try {
    // ===== 1. Menu aux trois formats =====
    for (const [nom, w, h] of [['390', 390, 844], ['360', 360, 740], ['1280', 1280, 720]]) {
      console.log(`\n--- Menu ${nom}px (${w}x${h}) ---`);
      const ctx = await browser.newContext({ viewport: { width: w, height: h },
        hasTouch: w < 600, isMobile: w < 600, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      brancherErreurs(page, 'menu-' + nom);
      await page.goto(BASE + '/index.html', { waitUntil: 'domcontentloaded', timeout: 30000 });
      await page.waitForFunction(() => { const el=document.querySelector('#ecran-menu'); return el && getComputedStyle(el).display!=='none'; }, null, {timeout:30000}).catch(()=>console.log('  menu non apparu après 30s')); await page.waitForTimeout(1500);
      await capture(page, `qa-menu-${nom}.png`);
      verif(`menu ${nom} : écran menu visible`, await visible(page, '#ecran-menu'));
      verif(`menu ${nom} : bouton Lancer visible`, await visible(page, '#btn-lancer'),
        await texte(page, '#btn-lancer'));
      verif(`menu ${nom} : titre MARÉE VIVE présent`,
        ((await texte(page, 'body')) || '').includes('MARÉE VIVE'));
      verif(`menu ${nom} : choix de couleur présent`, await visible(page, '#choix-couleur'));
      const debordement = await page.evaluate(() =>
        Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - innerWidth);
      verif(`menu ${nom} : pas de débordement horizontal`, debordement <= 1,
        'débordement ' + debordement + 'px');
      await ctx.close();
    }

    // ===== 2. Course démo complète à 390px =====
    console.log('\n--- Course démo 390px (?demo=1&rapide=1) ---');
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 },
      hasTouch: true, isMobile: true, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    brancherErreurs(page, 'course-390');
    const t0 = Date.now();
    await page.goto(BASE + '/index.html?demo=1&rapide=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForFunction(() => { const m=document.querySelector('#ecran-menu'), h=document.querySelector('#hud'); return (m&&getComputedStyle(m).display!=='none')||(h&&getComputedStyle(h).display!=='none'); }, null, {timeout:30000}).catch(()=>console.log('  ni menu ni HUD après 30s'));
    await page.waitForTimeout(1000);
    // Si la démo ne démarre pas toute seule, cliquer Lancer.
    if (await visible(page, '#ecran-menu')) {
      console.log('  menu encore affiché : clic sur Lancer la course');
      await page.click('#btn-lancer').catch(e => console.log('  clic impossible :', e.message));
    }
    await page.waitForTimeout(6000); // compte à rebours + départ
    await capture(page, 'qa-course-depart-390.png');
    verif('course : HUD visible', await visible(page, '#hud'));
    verif('course : position affichée', /[1-4]/.test(await texte(page, '#position') || ''),
      await texte(page, '#position'));
    verif('course : tour affiché', /TOUR|tour|1\s*\/\s*2/.test(await texte(page, '#tour') || ''),
      await texte(page, '#tour'));
    verif('course : chrono affiché', /\d/.test(await texte(page, '#chrono') || ''),
      await texte(page, '#chrono'));
    verif('course : vitesse affichée (km/h)',
      /\d/.test(await texte(page, '#vitesse-valeur') || await texte(page, '#bloc-vitesse') || ''),
      await texte(page, '#bloc-vitesse'));
    verif('course : classement affiché', await visible(page, '#classement'),
      (await texte(page, '#classement-lignes') || '').slice(0, 120));
    verif('course : mini-carte présente', await visible(page, '#mini-carte'));
    verif('course : distance porte affichée',
      /\d/.test(await texte(page, '#distance-porte') || ''), await texte(page, '#distance-porte'));
    verif('course : boutons tactiles présents dans le DOM (masqués en démo par le jeu)', await page.evaluate(() => !!document.querySelector('#tactile')));

    // Boucle d'attente des résultats, captures intermédiaires.
    let terminee = false, dernierTour = '', captureMiCourse = false, captureTour2 = false;
    while ((Date.now() - t0) / 1000 < TIMEOUT_COURSE_S) {
      if (await visible(page, '#ecran-resultats')) { terminee = true; break; }
      const tour = await texte(page, '#tour') || '';
      if (tour !== dernierTour) {
        console.log(`  [${Math.round((Date.now() - t0) / 1000)}s] tour : ${tour} | position : ${await texte(page, '#position')} | chrono : ${await texte(page, '#chrono')}`);
        dernierTour = tour;
        if (/2\s*\/\s*2|TOUR 2/i.test(tour) && !captureTour2) {
          captureTour2 = true;
          await page.waitForTimeout(2500);
          await capture(page, 'qa-course-tour2-maree-390.png');
        }
      }
      if (!captureMiCourse && (Date.now() - t0) / 1000 > 35) {
        captureMiCourse = true;
        await capture(page, 'qa-course-mi-course-390.png');
        const v = await texte(page, '#bloc-vitesse');
        console.log('  vitesse mi-course :', v);
      }
      await page.waitForTimeout(2000);
    }
    rapport.courseDemo.terminee = terminee;
    rapport.courseDemo.dureeS = Math.round((Date.now() - t0) / 1000);
    if (terminee) {
      await page.waitForTimeout(1200);
      await capture(page, 'qa-resultats-390.png');
      rapport.courseDemo.detail = (await texte(page, '#ecran-resultats') || '').slice(0, 400);
      verif('résultats : écran affiché après la course démo', true,
        rapport.courseDemo.detail.slice(0, 160));
      verif('résultats : bouton Rejouer visible', await visible(page, '#btn-rejouer'));
      // Rejouer puis retour menu : la boucle doit tenir sans erreur.
      await page.click('#btn-rejouer').catch(() => {});
      await page.waitForTimeout(5000);
      await capture(page, 'qa-rejouer-390.png');
      verif('rejouer : HUD de nouveau visible', await visible(page, '#hud'));
    } else {
      await capture(page, 'qa-course-timeout-390.png');
      rapport.courseDemo.detail = `résultats non atteints après ${TIMEOUT_COURSE_S}s ; dernier tour lu : ${dernierTour}`;
      verif('résultats : écran affiché après la course démo', false, rapport.courseDemo.detail);
    }
    await ctx.close();

    // ===== 3. Course 1280px (aperçu bureau) =====
    console.log('\n--- Course démo 1280px (aperçu) ---');
    const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 720 } });
    const page2 = await ctx2.newPage();
    brancherErreurs(page2, 'course-1280');
    await page2.goto(BASE + '/index.html?demo=1&rapide=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page2.waitForFunction(() => { const m=document.querySelector('#ecran-menu'); return m&&getComputedStyle(m).display!=='none'; }, null, {timeout:30000}).catch(()=>{});
    await page2.waitForTimeout(1000);
    if (await visible(page2, '#ecran-menu')) await page2.click('#btn-lancer').catch(() => {});
    await page2.waitForTimeout(9000);
    await capture(page2, 'qa-course-1280.png');
    verif('course 1280 : HUD visible', await visible(page2, '#hud'));
    await ctx2.close();
  } finally {
    await browser.close().catch(() => {});
    serveur.close();
  }

  // ===== Bilan =====
  const echecs = rapport.verifications.filter(v => !v.ok);
  console.log('\n===== BILAN QA MARÉE VIVE =====');
  console.log(`vérifications : ${rapport.verifications.length - echecs.length}/${rapport.verifications.length} OK`);
  console.log(`erreurs page (pageerror) : ${rapport.erreursPage.length}`);
  rapport.erreursPage.forEach(e => console.log('  PAGEERROR', e));
  console.log(`erreurs console : ${rapport.erreursConsole.length}`);
  rapport.erreursConsole.forEach(e => console.log('  CONSOLE', e));
  console.log(`requêtes échouées / HTTP>=400 : ${rapport.requetesEchouees.length}`);
  rapport.requetesEchouees.forEach(e => console.log('  REQ', e));
  console.log(`course démo terminée : ${rapport.courseDemo.terminee ? 'OUI' : 'NON'} en ${rapport.courseDemo.dureeS}s`);
  console.log('captures :'); rapport.captures.forEach(c => console.log('  ' + c));

  const rapportPath = path.join(EVIDENCE, 'qa-rapport.json');
  fs.writeFileSync(rapportPath, JSON.stringify(rapport, null, 2));
  console.log('rapport JSON :', rapportPath);

  const code = (rapport.erreursPage.length || rapport.erreursConsole.length || echecs.length) ? 1 : 0;
  process.exit(code);
})().catch(e => { console.error('ERREUR HARNAIS :', e); serveur.close(); process.exit(3); });
