# MARÉE VIVE

Course nautique dans l'archipel des Brisants, jouable dans le navigateur.
Trois véhicules modélisés dans Blender : hydrofoil, jet-ski avec pilote,
jet car jaune cabriolet avec conducteur et passager.
La marée change le parcours : marée basse et bancs de sable au premier tour,
raccourci ouvert à marée haute au second.

## Jouer

Ouvrir `index.html` via un serveur web (ou l'URL de production Vercel).
Aucune installation, aucun build. Three.js est chargé depuis le CDN jsDelivr
(version épinglée 0.160.0), donc une connexion internet est requise au premier
chargement.

## Commandes

- Z/W : accélérer · S : freiner · Q/A : gauche · D : droite (flèches acceptées)
- Espace : boost · C : caméra · R : réapparition · Échap : pause
- Téléphone : boutons tactiles, gaz et direction en même temps
- Manette : stick gauche, gâchettes, A boost, Y caméra, Start pause

## Contenu

- Course 2 tours contre 3 rivaux IA, portes dans l'ordre, marée signature
- Véhicules : hydrofoil, jet-ski, jet car jaune ; choix au menu et au garage,
  modes catégorie unique ou mélangé équilibré
- Garage : 5 véhicules, peinture complète, améliorations, persistance locale
- Paysage d'abord sur téléphone, bouton plein écran paysage, portrait accepté
- Environnements au choix : Archipel, Chicago, New York de nuit, Neige et glace
  (conduite glissante), Pluie (adhérence réduite)
- Tutoriel, réglages de confort et de qualité, relecture au ralenti, mode photo
- Modèles : scripts Blender dans `blender/`, GLB dans `assets/modeles/`
- Modes de test : `?demo=1`, `?test=collisions`, `?dev=1`,
  `?vehicule=jetski|jetcar`, `?mode=unique|melange`, `?vitrine=...`

Voir `STATUS.md` pour l'état détaillé, les preuves et les limites honnêtes.
