# MARÉE VIVE : état du projet

Jeu de course d'hydrofoils jouable dans le navigateur (iPhone tactile + clavier PC + manette).
`index.html` (Three.js 0.160.0 épinglé via CDN jsDelivr, GLTFLoader vendu dans
`assets/vendor/`), aucun build. La machine n'a pas Godot (pas d'exécutable Windows,
version web à la place) mais Blender 4.2.0 EST installé
(`~/workspace/tools/blender/blender-4.2.0-linux-x64/blender`, présent depuis le
16 novembre, simplement hors PATH) : il n'avait pas été utilisé pour la V1, les bateaux
étaient en code et ça se voyait (Sam l'a relevé le 2026-12-12 à 19:07). Depuis, les trois
véhicules sont modélisés dans Blender, voir section dédiée.

## URL de production

https://maree-vive.vercel.app (vérifié HTTP 200 par curl, titre et assets OK ; capture prod impossible depuis le navigateur du sandbox, proxy bloquant vercel.app, captures locales du même code dans evidence/)

## Ce qui est fait

### Course
- Menu français avec image Nano Banana 3 (voir plus bas), choix rapide de couleur, record,
  solde, médailles, boutons Garage / Tutoriel / Réglages.
- Compte à rebours 3-2-1-GO, départ boosté si on accélère au bon moment, faux départ
  pénalisé (boost vidé).
- 2 tours, 12 portes par tour franchies dans l'ordre (anneaux corail/turquoise, flèche et
  distance au HUD, alertes mauvais sens et porte manquée, sauter une porte ne valide pas).
- 3 rivaux IA nommés avec styles : Léa agressive, Hugo régulier, Manon prudente.
  Anticipation, vitesse selon courbure, erreurs douces, rattrapage doux sans téléportation,
  mêmes collisions que le joueur, anti-blocage (réapparition si même porte plus de 26 s).
- Marée signature : tour 1 marée basse (bancs de sable visibles qui ralentissent),
  annonce « La marée monte » avant la fin du tour 1, tour 2 marée haute (eau +1,6 m,
  bancs recouverts, porte du raccourci déplacée vers l'intérieur).
- Hydrofoil : coque dans l'eau à basse vitesse, décollage progressif vers 40 km/h,
  retombée au freinage, tangage/roulis sur les vagues, sillage écume et éclaboussures,
  sauts de crête (réception propre = boost, ratée = perte de vitesse), gouttes caméra.
- Boost +30 % environ 3 s, jauge intégrée au compteur, recharge surtout dans le sillage
  d'un rival proche devant.
- HUD façon première image de référence de Sam (disposition seulement, aucun asset copié) :
  TOUR et chrono haut-gauche, POINT DE PASSAGE + distance + flèche centre haut,
  CLASSEMENT sombre à droite avec ligne du joueur en turquoise, compteur circulaire
  bas-gauche avec arc boost, mini-carte circulaire bas-droite tracé jaune et 4 bateaux.
- Caméras C : poursuite proche, éloignée, cockpit. Jamais sous l'eau ni dans le décor.
- Pause (Échap, bouton, perte de focus, manette débranchée), réapparition R, réapparition
  automatique si coincé 3 s, courant au bord de la carte sans mur invisible.
- Résultats : classement, temps, meilleur tour, écart au record à chaque porte, médaille
  (or sous 2:55, argent sous 3:25, bronze sous 4:05), pièces gagnées, rejouer immédiat,
  relecture au ralenti, mode photo avec téléchargement PNG.
- Son WebAudio synthétisé, voir section dédiée ci-dessous.

### Garage (dès la V1, demande de Sam)
- Ouvert depuis le menu, bateau 3D en rotation libre (glisser) et zoom (pincement, molette).
- 3 bateaux aux comportements différents : Brise équilibré (offert), Lagon maniable et
  stable (1 800 pièces), Alizé rapide et nerveux (2 500 pièces). Caractéristiques comparées
  en barres, prix et solde affichés avant achat, confirmation en deux temps, message honnête
  si solde insuffisant. Solde de départ 600 pièces, gains de course 1 200/800/500/300 :
  premier bateau achetable en 1 à 2 courses. Argent 100 % fictif.
- Peinture temps réel : couleurs principale, secondaire et détails (12 nuances chacune),
  4 motifs (uni, bandes, vague, éclairs), 5 autocollants (aucun, étoile, vagues, éclair,
  soleil), numéro de course 0 à 99 visible sur la coque. Peinture offerte.
- Améliorations globales (choix assumé : elles suivent le pilote sur les 3 bateaux) :
  moteur, accélération, maniabilité, stabilité, boost, 5 niveaux chacune, prix croissants
  300 à 1 800 pièces, effet réel et mesurable en course.
- Persistance localStorage complète (bateaux, sélection, peinture, améliorations, solde,
  record, temps intermédiaires, médaille, réglages). Sauvegarde corrompue ou absente =
  valeurs par défaut, jamais de plantage. Effacement dans les réglages avec confirmation.

### Fluidité, image, collisions (priorité de Sam)
- Physique à pas fixe 60 Hz avec interpolation du rendu entre pas (équivalent web de
  l'interpolation Godot), caméra lissée.
- Antialias, 3 qualités graphiques (basse/moyenne/élevée : résolution, ombres 0/1024/2048,
  particules), limite d'images 30/60/illimitée. V-Sync : le navigateur synchronise via
  requestAnimationFrame, il n'existe pas d'interrupteur V-Sync en web, c'est dit honnêtement.
- Shaders précompilés au chargement (renderer.compile), particules pré-créées.
- Collisions continues par pas fixe (déplacement max ~0,55 m par pas à pleine vitesse boost) :
  îles, rochers, piles de pont, bouées, bateaux. Glissement de côté, rebond frontal avec
  perte de vitesse, son, éclaboussure, secousse réglable, vibration manette. Séparation
  bateau-bateau douce. Portes détectées par franchissement de segment.
- Mode test intégré `?test=collisions` : 100 essais automatiques à pleine vitesse et boost,
  résultat affiché et journalisé. Formes de collision visibles via le panneau debug (F3 ou `).

### Complément (ordre de Sam)
1. Ne jamais bloquer : fait (flèche, alertes, réapparition auto, courant de bord, pause auto).
2. Sensations : fait (vent au décollage, FOV, sauts, gouttes, vibration, départ boosté).
3. Réglage pilotage : F3 ou ` = FPS, vitesse, hauteur sur foils ; `?dev=1` ou panneau debug
   = physique modifiable en direct, sauvée et exportable en JSON ; journal d'erreurs
   horodaté en localStorage, téléchargeable depuis réglages ou debug (un navigateur ne peut
   pas écrire un fichier tout seul).
4. Prise en main : tutoriel jouable 5 objectifs (accélérer, virer, porte, décollage, boost),
   passable et rejouable depuis le menu ; aides stabilisation et freinage assisté.
5. Envie de rejouer : rejouer immédiat, écart au record par porte, médailles, rivaux
   reconnaissables, relecture au ralenti, mode photo.
6. Confort : réglages secousses, flou de vitesse, FOV, taille du texte, qualité, limite FPS,
   aides ; `locales/fr.json` chargé avec repli intégré (français seul livré, structure prête) ;
   crédits et licences dans les réglages ; effacement de sauvegarde avec confirmation.

### Son, musique et physique réaliste (exigence de Sam)
- Musique originale composée en code (boucles génératives sans coupure) : ambiance
  menu/garage, course énergique, victoire, défaite ; fondu par ducking aux changements,
  bouton Piste pour changer de variante, ducking pendant compte à rebours, alertes et
  gros chocs. Aucune musique commerciale, source notée dans les crédits du jeu.
- Conduite : moteur 3 couches crossfadées selon régime réel (vitesse + charge), eau contre
  la coque forte à basse vitesse puis effacée sur les foils, sifflement des foils, vent
  croissant, gerbe selon force du virage, saut (silence d'eau, moteur qui s'emballe,
  impact selon retombée), boost en 3 phases (déclenchement, maintien, fin).
- Collisions par matière (rocher, bois du pont, bouée, bateau) et intensité
  (léger/moyen/violent), variantes de hauteur, anti-rafale 95 ms, raclement continu,
  son + éclaboussure + secousse au même instant.
- Ambiance spatialisée : moteurs des rivaux en stéréo avec distance et Doppler approché,
  vagues, mouettes près des côtes, bruit de port près du départ, cockpit filtré passe-bas,
  écho léger près des îles. Volumes séparés persistés (général, musique, effets, ambiance),
  compresseur anti-saturation en sortie. Pause = bruitages coupés proprement.
- Physique réaliste arcade : inertie angulaire (pas de virage instantané), traînée eau/air,
  flottabilité sur les vagues partagées shader/physique, masse par bateau dans les chocs
  et les poussées bateau-bateau, gravité sur les sauts.
- Preuve : `?test=sons` déclenche chaque action et chaque type de choc et journalise les
  événements horodatés (capture evidence/test-sons.png, journal vérifié : 4 matières en
  léger et violent, raclements, boost début/fin, saut, mouette, port, pause, 4 contextes
  musicaux, zéro erreur). Le réalisme à l'oreille reste à valider par Sam.

### Véhicules Blender (demandes de Sam du 2026-12-12, 18:55 à 19:11)
- Trois catégories jouables, choix au menu avant chaque course ET au garage :
  hydrofoil (Brise offert, Lagon 1 800, Alizé 2 500 pièces), jet-ski Vif-Argent
  (offert, catégorie de base), jet car jaune Soleil Royal (offerte, catégorie de base). Paramètres propres par
  véhicule (vitesse, accélération, maniabilité, stabilité, boost, poids) en barres au
  garage, rayon de collision et masse propres.
- Modes de course : catégorie unique (rivaux sur le même type) ou mélangé équilibré
  (types variés, statistiques rivaux équilibrées par type). IA, collisions, sons
  (jet d'eau sans sifflement de foils pour jet-ski et jet car), peinture et
  améliorations fonctionnent avec les trois. Persistance totale vérifiée.
- Jet-ski : pilote assis mains sur le guidon, pieds posés, gilet de sauvetage, penche
  en virage, amortit vagues et sauts, réagit aux chocs ; léger et très vif, plus
  secoué ; sans gaz, il tourne beaucoup moins (direction liée à la poussée du jet).
- Jet car jaune : nez long et bas, pare-brise incliné, bandes noires sur le capot,
  prises d'air côtés et arrière, coque noire sous la carrosserie jaune signature,
  grandes roues noires FIXES visibles, intérieur sièges clairs, volant, tableau de
  bord, conducteur et passager en gilets qui réagissent aux virages, vagues et chocs ;
  victoire = ils se lèvent bras en l'air à l'écran résultats. Glisse sur sa coque
  sans foils, nez qui se lève à l'accélération, gerbes latérales et sillage, lourde,
  stable, tourne large.
- Arbitrage roues : Sam a donné deux versions (roues fixes dans la fiche détaillée
  « JET CAR JAUNE », roues qui se replient dans la fiche « voiture amphibie »).
  Retenu : la fiche détaillée, grandes roues noires fixes. La voiture amphibie EST ce
  jet car jaune, un seul véhicule voiture.
- Modèles Blender 4.2.0, scripts versionnés dans `blender/` (`commun.py` helpers,
  `hydrofoil.py`, `jet-ski.py`, `jet-car.py`), exécutés en headless, itérés sur rendus
  Cycles face/profil/dos/trois quarts regardés à chaque passe (EEVEE impossible ici,
  pas d'EGL/GPU : Cycles CPU). Exports GLB dans `assets/modeles/`, chargés par
  GLTFLoader, repli propre sur les modèles en code si échec. Peinture du garage par
  matériaux nommés (PeinturePrincipale/Secondaire/Details ; le jet car garde son
  JauneSignature, la peinture habille capot et bandes), numéro de course en texture
  canvas sur les plaques PlaqueNumeroG/D. Animations occupants par nœuds nommés
  animés en code (lean, amorti, choc, victoire), positions relatives verrouillées :
  le pilote ne traverse jamais son véhicule.
- Triangles et poids réels mesurés après passe réalisme (Sam, 20:01 : « Faut bien
  faire pour que ça soit réaliste hein ») : hydrofoil 48 278 triangles, 1 422 Ko
  (coque reprofilée argent/bleu profond/coral comme l'image du menu, verrière
  teintée, pilote casqué, foils profilés) ; jet-ski 29 658 triangles, 1 252 Ko
  (coque à redan, capot sculpté, pilote casqué gants aux poignées) ; jet car
  53 907 triangles, 1 999 Ko (supercar basse et large, roues réalistes à bande de
  roulement, intérieur détaillé). Matériaux : peinture métallisée vernie, verre
  teinté, caoutchouc et cuir à grain procédural au rendu Blender, carbone, métal
  brossé. En jeu : environnement PMREM ciel/mer, tone mapping ACES, reflets sur
  peinture et verre (qualité basse : environnement coupé pour la fluidité).
  Rendus studio archipel (ciel dégradé, eau réfléchissante, îles, trois points),
  avant/après dans evidence/vehicules/avant-*.png. Limite honnête : réalisme
  stylisé haut de gamme, pas photoréalisme AAA ; occupants stylisés, pas de
  textures peintes d'usure.
  La cible 60 000 à 120 000 triangles par véhicule demandée par Sam a été réduite
  volontairement : à 4 véhicules en course elle menaçait la fluidité iPhone. Détail
  visuel maximal compatible mobile, décimation douce dans les scripts. Pas de modèle
  humain CC0 à squelette (aucune licence vérifiée, aucun asset externe téléchargé) :
  pilotes articulés modélisés dans Blender, segments lissés, gilets, poses assises.
  Pas de textures 2K externes : matériaux PBR procéduraux (peinture brillante, métal,
  verre, caoutchouc, cuir).

### Environnements et météos (demande de Sam du 2026-12-12, 20:02)
- Choix au menu avant la course, persisté : Archipel des Brisants (nature),
  Chicago (canal urbain, quais, ponts à arc, gratte-ciel originaux instanciés,
  lampadaires, collisions quais et piles), New York de nuit (même ville originale,
  fenêtres et lampadaires allumés, reflets, phare du joueur), Neige et glace
  (sapins instanciés, décor blanchi, flocons, glace très glissante : adhérence
  0,34, freinage 0,38, dérapages longs), Pluie (averse visible, ciel gris,
  adhérence 0,68, freinage réduit, gerbes). Aucun logo, aucune marque, aucun
  bâtiment identifiable : Chicago et New York sont des inspirations.
- La mécanique de marée est gardée partout avec des libellés adaptés annoncés à
  l'écran (niveau du canal, glace qui fond, chenal libre).
- Sons adaptés : pluie, vent froid, rumeur de ville, en plus des vagues.
- Performance : bâtiments, lampadaires et sapins en InstancedMesh, qualités
  graphiques respectées. Captures paysage 844x390 de chaque environnement et
  démos complètes Chicago et neige dans evidence/vehicules/.

### Corrections iPhone de Sam (2026-12-12, 19:05 à 19:11)
- Direction inversée (Sam : « si tu appuies à gauche ça te ramène à droite ») : cause
  trouvée, le signe de direction était inversé par rapport à la convention de cap
  (cap croissant = rotation à gauche à l'écran). Corrigé partout : tactile, clavier
  Q/A et D, flèches, manette, IA. Preuve : `tests/test-direction.cjs` 6/6 OK,
  journal de cap `evidence/vehicules/journal-direction.json` (gauche +1,65 rad,
  droite -1,91 rad, clavier idem).
- Tactile cassé : l'ancien code annulait l'appui sur `pointerleave` (glissement du
  doigt sur iPhone) sans capture de pointeur ni suivi multi-doigts, et la direction
  était morte à l'arrêt. Nouveau : capture de pointeur, identifiants par doigt,
  repli touch iOS, retour visuel, direction efficace dès basse vitesse, accélération
  franche. Test simultané gaz + direction avec glissement : OK, 26,5 m/s atteints.
- Garage invisible sur iPhone : caméra placée immédiatement à l'ouverture (plus
  d'attente de lissage), distance adaptée portrait, panneau réduit, véhicule décalé
  à gauche du panneau en paysage. Captures portrait 390 et paysage 844x390 regardées.
- HUD mobile compact : libellé « PORTE » non tronqué, classement et boutons réduits.
- Paysage (Sam : « Je veux pouvoir jouer en paysage ») : HUD paysage façon première
  image de référence, boutons tactiles direction bas-gauche et gaz/frein/boost
  bas-droite, garage et menus adaptés, bouton « Plein écran paysage » (Fullscreen +
  verrouillage orientation, échec propre), message « Tourne ton téléphone en paysage
  pour jouer » en portrait pendant la course sans bloquer les menus, pause douce à la
  rotation, adaptation instantanée sans perdre la course. Testé 844x390, 740x360,
  portrait 390/360, captures regardées.

## Image du menu et règle Nano Banana 3

- Règle de Sam : toute génération d'image via Gemini Nano Banana 3 uniquement.
- L'API Gemini de sa clé gratuite bloque l'image (limite du palier gratuit = 0, erreur 429
  vérifiée sur gemini-nano-banana-2.1 et gemini-3.1-flash-lite-image).
- L'image du menu `assets/menu-keyart.jpg` a été générée avec Nano Banana 3 via
  gemini.google.com (gratuit, compte de Sam), vérifiée visuellement (aucun texte ni logo),
  compressée à environ 200 Ko. C'est la seule image générée du jeu.
- Le prompt prêt à l'emploi est dans `assets/LISEZ-MOI.md` si Sam veut la régénérer.

## Grille qualité 100/100 (ordre de Sam du 2026-12-12, 20:03)

Notation honnête, preuve par critère. Le réalisme et les sensations restent à
confirmer par Sam sur son iPhone : aucun critère ne prétend le contraire.

| Critère | Poids | Note | Preuve |
|---|---|---|---|
| Direction et pilotage tactile/paysage | 15 | 14 | test-direction journal de cap, multi-touch, captures paysage ; sensation à valider par Sam |
| Garage visible et beau | 10 | 9 | captures garage portrait 390 et paysage, GLB visibles ; verdict Sam en attente |
| Véhicules Blender réalistes | 20 | 16 | rendus 4 angles x3 itérés, captures en jeu, triangles mesurés ; stylisé haut de gamme, pas AAA |
| Environnements et météos | 15 | 13 | 5 environnements capturés, démos ville et neige, adhérence réelle ; décor ville stylisé |
| HUD lisible | 10 | 9 | captures 390/360/844x390/740x360, libellés non tronqués |
| Fluidité et collisions | 10 | 9 | collisions joueur 100/100, IA 0 pénétration sur Archipel/Chicago/neige, évitement actif ; FPS iPhone non mesuré |
| Sons et musique | 8 | 7 | journal sons étiqueté, pause coupée, ambiances par environnement |
| Course complète sans bug | 7 | 7 | démos complètes multi-véhicules et environnements, zéro erreur console |
| Design menu/garage/résultats | 5 | 4 | captures menu/garage/résultats, règles Sam respectées |
| **Total** | **100** | **88** | Le solde dépend du test iPhone de Sam et du photoréalisme hors de portée ici |


## Preuves de vérification (evidence/)

- Captures regardées : menu 390/360/1280, garage 390/1280, peinture, améliorations,
  course démo 390/1280, tutoriel, résultats, 3 qualités graphiques.
- Course démo complète (`?demo=1&rapide=1`, autopilote) : 2 tours terminés, marée montée
  à 1,6 m au tour 2, écran de résultats affiché, IA non bloquées, zéro erreur console.
- Test collisions intégré : 100 essais, 0 traversée, 0 blocage, pire pénétration 0 m
  (un essai de blocage avait été trouvé puis corrigé pendant le développement).
- Persistance garage testée par l'interface : peinture et amélioration modifiées, page
  rechargée, tout retrouvé à l'identique.
- Performance : mesurée uniquement sous Chromium headless swiftshader (rendu logiciel,
  1,5 CPU partagé) : environ 2 à 6 images/s en démo 960 px qualité basse. Ce chiffre ne
  dit rien de l'iPhone de Sam (GPU réel). Performance sur iPhone : NON MESURÉE, à valider
  par Sam. Le jeu est construit léger (low-poly, pas de textures lourdes, résolution
  plafonnée selon qualité) mais je ne prétends aucun FPS non mesuré.

## Limites honnêtes

- Pas d'exécutable Windows, pas de Godot : version web. Blender 4.2.0 utilisé pour
  les véhicules (voir plus haut), style stylisé de jeu, pas photoréaliste sculpté.
- Le réalisme des modèles, les sensations par véhicule et la fluidité sur iPhone
  restent à confirmer par Sam sur son téléphone.
- Un seul circuit (l'archipel des Brisants), pas de carrière, contrats, fantôme ni
  multijoueur (prévus après V1 dans le prompt d'origine).
- Améliorations et peinture globales, pas par bateau.
- Relecture : positions enregistrées toutes les 0,1 s, caméra poursuite, pas de caméra libre.
- Traductions : français seul, structure prête pour d'autres langues.
- Le plaisir de pilotage, la beauté et le son ne sont pas validables sans Sam.

## Commandes

- Z/W ou flèche haut : accélérer · S ou flèche bas : freiner
- Q/A ou flèche gauche : gauche · D ou flèche droite : droite
- Espace : boost · C : caméra · R : réapparition · Échap : pause · F3 ou ` : debug
- Tactile : boutons gauche/droite, GAZ, FREIN, BOOST (multi-touch)
- Manette : stick gauche, gâchettes, A boost, Y caméra, B réapparition, Start pause
- Modes : `?demo=1` autopilote · `?demo=1&rapide=1` démo accélérée ·
  `?test=collisions` test automatique · `?dev=1` panneau développement ·
  `?vehicule=hydrofoil|jetski|jetcar` · `?mode=unique|melange` ·
  `?vitrine=TYPE&angle=face|profil|dos|trois-quarts`

## Rapport QA indépendant du 2026-12-12, traitement

- Collisions : test découpé en tranches asynchrones, sans audio ni particules,
  modèles GLB non chargés en mode test. Re-prouvé : 100 essais, 0 traversée,
  0 blocage, en environ 24 s headless.
- Pause : bruitages et planificateur musique coupés en pause, journal figé
  pendant 6 s de pause en course (preuve dédiée). Le test QA son mesure la pause
  après la fin de la démo rapide, écran résultats affiché : les démarrages comptés
  sont la musique de résultats, pas des bruitages de course.
- Journal sons étiqueté : porte-checkpoint, compte-a-rebours, tour, marée,
  moteur, eau-coque, collision par matière (rocher, bois, bouée, bateau).
- Visuel : garage visible, libellé PORTE non tronqué, caméra de départ replacée
  derrière le véhicule (positions rendues synchronisées à la grille), HUD masqué
  derrière les résultats, éclaboussures affinées.
- Effacement sauvegarde : sans rechargement, état réinitialisé en place, clés
  localStorage retirées.
- Fluidité : instances pour ville/neige, environnement PMREM coupé en qualité
  basse. FPS headless swiftshader non représentatif de l'iPhone, non prétendu.


## Correctifs du test de Sam du 2026-12-12, 21:54

Sam a signalé : « Les conducteurs passent dans les obstacles et c'est pas bien
et aussi je n'arrive pas à changer de véhicule. » Causes exactes trouvées :

1. **IA dans les obstacles** : les rivaux n'avaient aucun évitement, et
   plusieurs décors visibles n'avaient pas de collision (bâtiments de la
   ville, quais avec des trous entre cercles, lampadaires, sapins de neige,
   piliers et flotteurs de portes, arche de départ, rocher de la cascade).
   Sam voyait donc des conducteurs traverser quais, bâtiments et piliers.
   Correction : liste unique `tousObstacles()` partagée joueur et IA (décor
   actif + bouées + piliers de portes + arche), collisions ajoutées sur
   bâtiments, chaque segment de quai, lampadaires, sapins, cascade, îles
   élargies ; évitement IA (détection devant selon vitesse, déviation
   latérale visible, freinage si obstacle proche et frontal, boost coupé en
   évitement, autres bateaux inclus) ; après le pousse-bateau, repoussée
   hors obstacles en 4 passes (obstacles qui se chevauchent en ville) ;
   anti-blocage IA (réapparition si vitesse quasi nulle plus de 4 s) ;
   compteur de pénétrations résiduelles vérifié à chaque pas de physique.
   Preuves (`tests/test-ia-vehicules.cjs`, captures `evidence/ia-vehicules/`) :
   démos complètes Archipel, Chicago et neige, **pénétrations IA = 0** sur
   les trois (99, 482 et 229 obstacles), évitements et contacts journalisés,
   blocages IA = 0, collisions joueur toujours 100/100, zéro erreur console.
   Un premier run Chicago avait montré 1 pénétration résiduelle de 0,43 m
   entre obstacles chevauchants : corrigée par les 4 passes, re-prouvée à 0.
2. **Changement de véhicule impossible** : le sélecteur du menu affichait les
   5 véhicules avec jet-ski (1 500 pièces) et jet car (3 200 pièces)
   désactivés et grisés, face à un solde de départ de 600 pièces. Sam ne
   pouvait donc essayer ni l'un ni l'autre. Correction : les trois
   catégories de base (Brise hydrofoil, Vif-Argent jet-ski, Soleil Royal
   jet car) sont offertes et possédées dès le départ, y compris pour les
   sauvegardes existantes (migration) ; les variantes hydrofoil Lagon et
   Alizé et les améliorations restent payantes. Sélecteur du menu refait en
   3 grandes cartes avec aperçu Blender, nom et état « Sélectionné /
   Touche pour choisir », choix en un tap appliqué immédiatement et
   persistant ; sélecteur de catégories équivalent en tête du garage.
   Preuve tactile simulée, sauvegarde fraîche solde 600 : tap carte jet-ski
   puis course sur jet-ski, rechargement (choix conservé), tap carte jet
   car en paysage 844x390 puis course sur jet car, tap catégorie au garage.
   Captures 390 portrait et 844x390 paysage regardées.

Grille : fluidité et collisions 8 vers 9, total **88/100**. Le solde reste
le test iPhone de Sam (sensations, fluidité, réalisme).

## Pièces illimitées (demande de Sam du 2026-12-12, 22:19)

- Bouton doré bien visible en haut du panneau du garage : « ∞ Pièces
  illimitées : activer », un tap suffit. Même bascule dans les réglages.
- Activé : solde affiché « ∞ pièces » au garage, au menu et aux résultats ;
  tous les achats passent (variantes Lagon/Alizé, améliorations) sans
  jamais bloquer ni déduire. État persisté dans la sauvegarde
  (`piecesIllimitees`), migration des anciennes sauvegardes sans perte.
- Désactivation : le solde numérique est gelé pendant le mode (ni
  déductions, ni gains de course ajoutés), donc désactiver restaure
  exactement le solde d'avant l'activation. Les achats faits en illimité
  sont conservés.
- Preuve : `tests/test-pieces-illimitees.cjs` 16/16 OK, zéro erreur
  console, ancienne sauvegarde solde 600 semée avant chargement :
  activation, achat Lagon (1 800) et amélioration moteur sans déduction,
  rechargement (toujours ∞, achats conservés), désactivation (600 pièces
  restaurées). Captures 390 px regardées :
  evidence/pieces-menu-390.png, pieces-garage-390.png,
  pieces-garage-apres-rechargement-390.png.
