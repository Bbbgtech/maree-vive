// Socle commun des tests QA MARÉE VIVE : serveur statique, Chromium, captures, erreurs.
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

// Le proxy d'egress a des identifiants : Chromium refuse --proxy-server avec
// identifiants dans l'URL (ERR_NO_SUPPORTED_PROXIES), Playwright les prend à part.
function proxyPlaywright() {
  const brut = process.env.https_proxy || process.env.HTTPS_PROXY || '';
  if (!brut) return undefined;
  try {
    const u = new URL(brut);
    return { server: `${u.protocol}//${u.hostname}:${u.port}`,
      username: decodeURIComponent(u.username), password: decodeURIComponent(u.password),
      bypass: '127.0.0.1,localhost' };
  } catch (e) { return undefined; }
}
async function demarrer() {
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
  await new Promise(r => serveur.listen(0, '127.0.0.1', r));
  const BASE = `http://127.0.0.1:${serveur.address().port}`;
  const args = ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader',
    '--autoplay-policy=no-user-gesture-required'];
  const browser = await chromium.launch({ executablePath: trouverChromium() || undefined, args, proxy: proxyPlaywright() });
  return { serveur, browser, BASE };
}

function nouveauRapport() {
  return { date: new Date().toISOString(), erreursConsole: [], erreursPage: [],
    requetesEchouees: [], captures: [], verifications: [] };
}
function brancherErreurs(rapport, page, etiq) {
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
function verif(rapport, nom, ok, detail) {
  rapport.verifications.push({ nom, ok: !!ok, detail: detail || '' });
  console.log((ok ? '  OK  ' : '  ÉCHEC ') + nom + (detail ? ' — ' + detail : ''));
  return !!ok;
}
async function capture(rapport, page, nom) {
  const p = path.join(EVIDENCE, nom);
  await page.screenshot({ path: p, timeout: 90000 });
  rapport.captures.push(p); console.log('  capture :', nom);
  return p;
}
const cliquerTexte = (page, motif) => page.evaluate(m => {
  const rx = new RegExp(m, 'i');
  const els = [...document.querySelectorAll('button, a, [role="button"], .btn, div, span, label')]
    .filter(el => rx.test(el.textContent || '') && el.children.length <= 3);
  const vis = els.filter(el => { const s = getComputedStyle(el), r = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; });
  vis.sort((a, b) => a.textContent.length - b.textContent.length);
  if (!vis.length) return null;
  vis[0].click();
  return vis[0].textContent.trim().replace(/\s+/g, ' ').slice(0, 80);
}, motif);
const texteVisible = page => page.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
const attendreMenu = page => page.waitForFunction(() => {
  const m = document.querySelector('#ecran-menu');
  return m && getComputedStyle(m).display !== 'none';
}, null, { timeout: 30000 }).then(() => true).catch(() => false);
const visibleSel = (page, sel) => page.evaluate(s => {
  const el = document.querySelector(s);
  if (!el) return false;
  const st = getComputedStyle(el), r = el.getBoundingClientRect();
  return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 0 && r.height > 0;
}, sel);
function bilan(rapport, titre, fichier) {
  const echecs = rapport.verifications.filter(v => !v.ok);
  console.log(`\n===== BILAN ${titre} =====`);
  console.log(`vérifications : ${rapport.verifications.length - echecs.length}/${rapport.verifications.length} OK`);
  console.log(`erreurs page : ${rapport.erreursPage.length}`); rapport.erreursPage.forEach(e => console.log('  PAGEERROR', e));
  console.log(`erreurs console : ${rapport.erreursConsole.length}`); rapport.erreursConsole.forEach(e => console.log('  CONSOLE', e));
  console.log(`requêtes échouées : ${rapport.requetesEchouees.length}`); rapport.requetesEchouees.forEach(e => console.log('  REQ', e));
  const p = path.join(EVIDENCE, fichier);
  fs.writeFileSync(p, JSON.stringify(rapport, null, 2));
  console.log('rapport JSON :', p);
  return (rapport.erreursPage.length || rapport.erreursConsole.length || echecs.length) ? 1 : 0;
}
module.exports = { RACINE, EVIDENCE, demarrer, nouveauRapport, brancherErreurs, verif,
  capture, cliquerTexte, texteVisible, attendreMenu, visibleSel, bilan };
