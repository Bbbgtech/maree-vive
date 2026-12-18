# Visuels MARÉE VIVE : état honnête

Date : 2026-12-12 (soir)

## Résultat : aucune image générée, quota Gemini gratuit à zéro

Le visuel principal `menu-keyart.jpg` n'a pas pu être généré. Deux tentatives, deux refus 429 immédiats de l'API Gemini, avant toute génération :

1. Modèle `gemini-nano-banana-3` (Nano Banana 3, demandé par Sam), 16:9, 2K :
   « Rate limit exceeded for model gemini-nano-banana-3 (limit: 0 input tokens per minute on Free Tier). »
2. Modèle `gemini-2.5-flash-image` (Nano Banana première génération), 16:9 :
   « Rate limit exceeded for model gemini-2.5-flash-preview-image (limit: 0 requests per day on Free Tier). »

Ce n'est pas un quota épuisé par l'usage du jour : la limite du palier gratuit pour les modèles image est de 0 sur cette clé, comme déjà constaté le 2026-11-26 (voir le connecteur custom.gemini-api). Réessayer demain ne changera rien. Aucune image de remplacement n'a été inventée, conformément à la mission.

## Prompt prêt à l'emploi (dès qu'un accès image existe)

> Premium stylized-realistic video game key art, wide 16:9 cinematic composition. A sleek futuristic hydrofoil racing boat with a long silver and deep-blue hull, coral orange accents, visible underwater foils lifting the hull above the water, closed cockpit canopy, racing at high speed across vivid turquoise tropical water, leaving a dramatic white foam wake and spray. The boat is positioned in the lower right third of the frame, seen from a low dynamic three-quarter front angle. Behind it, a tropical archipelago: small sandy islands with palm trees, warm grey rocks, a distant wooden pier and coral race buoys, deep blue sea on the horizon. Warm late-afternoon golden sunlight, soft clouds, sparkling reflections on the water. Color palette: turquoise #17B8B5 water, deep blue #0B3A53 shadows, sand #EBD9B4, coral #FF6B4A accents, white foam #F4FBFA. Keep the upper left area of the sky calm and relatively empty for a game title overlay. High-end AAA racing game splash art, crisp details, sense of speed, no text, no letters, no numbers, no logos, no watermark, no people faces.

## Options pour débloquer

- Sam génère l'image lui-même dans l'application Gemini ou Google AI Studio avec le prompt ci-dessus, puis l'envoie : compression et intégration en quelques minutes.
- Passer la clé Gemini en palier payant (décision et carte de Sam uniquement).
- En attendant : le menu du jeu doit utiliser un fond 3D ou procédural soigné (scène Three.js du jeu en arrière-plan), sans dépendre de ce fichier.

## Fichiers

- `menu-keyart.jpg` : absent (blocage quota ci-dessus).
- `resultats-keyart.jpg` : absent (bonus non tenté, même blocage).
