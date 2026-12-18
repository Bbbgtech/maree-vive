# Tests automatisés MARÉE VIVE (QA)

Harnais Playwright (Chromium headless, rendu WebGL logiciel swiftshader).
Chaque script sert `~/workspace/maree-vive` en local tout seul, aucun serveur
à lancer à la main. Playwright-core est réutilisé depuis
`~/workspace/tools/pw-check` (persistant), Chromium depuis
`~/.cache/ms-playwright`. Le proxy d'egress de l'environnement est passé à
Chromium automatiquement (sinon le CDN Three.js ne charge pas dans le sandbox).

## Commandes exactes

```bash
cd ~/workspace/maree-vive
node tests/test-maree-vive.cjs                  # menu 390/360/1280 + course démo complète + résultats + rejouer
node tests/test-maree-vive.cjs --timeout-course=180   # timeout course démo en secondes (défaut 240)
node tests/test-garage.cjs                      # garage 390/360/1280 + peinture + achat + persistance + course
```

## Ce que chaque script vérifie

- `test-maree-vive.cjs` : menu aux 3 formats (captures, bouton Lancer, choix de
  couleur, pas de débordement horizontal), course `?demo=1&rapide=1` à 390px
  (HUD : position, tour, chrono, vitesse km/h, classement, mini-carte, distance
  porte, boutons tactiles), attente de l'écran de résultats avec captures
  départ / mi-course / tour 2 marée / résultats / rejouer, aperçu course 1280px.
  Toutes les erreurs console, pageerror et requêtes échouées sont collectées.
- `test-garage.cjs` : ouverture du garage depuis le menu aux 3 formats,
  caractéristiques, prix, solde, canvas 3D du bateau, changement de peinture,
  achat d'amélioration ou message de solde insuffisant, rechargement de page et
  persistance localStorage, puis lancement d'une course sans nouvelle erreur JS.

## Sorties

- Captures et rapports JSON dans `~/workspace/maree-vive/evidence/`
  (`qa-*.png`, `qa-rapport.json`, `qa-rapport-garage.json`).
- Résumé lisible en console. Code de sortie non nul si erreur JS ou
  vérification obligatoire en échec (2 si index.html absent, 3 si le harnais
  lui-même plante).

Limite honnête : le rendu headless swiftshader ne mesure pas la fluidité réelle
sur iPhone ; aucune performance n'est promise par ces tests.

```bash
node tests/test-ecrans.cjs            # tutoriel/réglages/crédits/garage, pause auto, F3, redémarrage mesuré, persistance, effacement sauvegarde
node tests/test-perf-collisions.cjs   # ?test=collisions, 3 qualités graphiques, FPS démo mesuré, debug F3, formes de collision
```

Rapports : `qa-rapport-ecrans.json`, `qa-rapport-perf-collisions.json`.
Le FPS mesuré en headless/swiftshader ne représente ni l'iPhone de Sam ni un
PC 1080p GTX 1660 ; la sensation de fluidité reste à confirmer par Sam.

```bash
node tests/test-son.cjs   # journal des sons en démo + collisions, pause, volumes persistés (jugé sur le journal, audio headless muet)
```
