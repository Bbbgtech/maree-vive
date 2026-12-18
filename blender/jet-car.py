"""MARÉE VIVE - jet car jaune, passe réalisme (design 100 % original).

Supercar cabriolet jaune vif style jet cars de Dubaï, aucun logo/marque :
nez long et bas, ailes musclées, bandes noires sur le capot, prises d'air
latérales et arrière, coque noire dessous, grandes roues noires FIXES à
rayons avec freins visibles, intérieur cuir clair détaillé, conducteur +
passager en gilets de sauvetage (bras _BrasG/_BrasD pour la victoire).
Conventions : nez vers -Y, haut +Z, origine centre, z=0 flottaison, ~6,6 m.
Garage : PeinturePrincipale (panneau capot + lames latérales),
PeintureSecondaire (accents), Details (filets, étriers, plaque numéro).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import (vider_scene, materiaux_base, materiau, boite, cylindre,
                    sphere, tore, segment, personne, exporter_glb, rendre_vues)

vider_scene()
M = materiaux_base()
# Jaune vif verni métallisé (valeurs linéaires : rendu jaune, pas moutarde)
JAUNE = materiau('JauneSignature', (1.0, 0.76, 0.02), metallic=0.35,
                 roughness=0.28, vernis=1.0)
# Défauts de rendu graphite : en jeu le garage repeint ces matériaux.
PRINC = materiau('PeinturePrincipale', (0.018, 0.022, 0.032), metallic=0.12,
                 roughness=0.34, vernis=0.7)
# Cuir clair moins éblouissant que le défaut partagé (sièges pas en dalles)
materiau('CuirClair', (0.60, 0.50, 0.36), 0.0, 0.58, bruit=0.35, echelle_bruit=140.0)
SECOND = materiau('PeintureSecondaire', (0.30, 0.015, 0.012), metallic=0.35,
                  roughness=0.28, vernis=1.0)
DET = M['details']
CARB = M['carbone']
NOIR = M['noir']
JANTE = materiau('JanteMetal', (0.13, 0.14, 0.16), metallic=0.9, roughness=0.30)
DISQUE = materiau('DisqueFrein', (0.42, 0.44, 0.47), metallic=0.95, roughness=0.38)


# ---------------------------------------------------------- helpers locaux
def _mesh_obj(nom, verts, faces, mat):
    mesh = bpy.data.meshes.new(nom)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nom, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _biseauter(obj, largeur, segments=3):
    if largeur <= 0:
        return obj
    mod = obj.modifiers.new('bevel', 'BEVEL')
    mod.width = largeur
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def prisme_yz(nom, points, x0, x1, mat, bevel=0.03):
    """Profil latéral (y,z) extrudé en X : portières, aileron, sièges."""
    n = len(points)
    verts = [(x0, y, z) for y, z in points] + [(x1, y, z) for y, z in points]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return _biseauter(_mesh_obj(nom, verts, faces, mat), bevel)


def loft_auto(nom, sections, mat):
    """Carrosserie par sections : flancs tendus, épaule marquée, dessus
    presque plat avec léger bombé. sections=(y, demi_largeur, z_bas,
    z_haut, facteur_largeur_dessus)."""
    gabarit = [(0.0, 0.0), (0.52, 0.01), (0.84, 0.07), (0.97, 0.24),
               (1.0, 0.46), (0.995, 0.68), (0.95, 0.86)]
    anneaux = []
    for (y, demi_l, z_bas, z_haut, f_dessus) in sections:
        demi = gabarit + [(f_dessus + 0.16, 0.965), (f_dessus, 1.0), (0.0, 1.018)]
        anneau = [(fx * demi_l, y, z_bas + fz * (z_haut - z_bas)) for fx, fz in demi]
        anneau += [(-fx * demi_l, y, z_bas + fz * (z_haut - z_bas))
                   for fx, fz in reversed(demi[1:-1])]
        anneaux.append(anneau)
    n = len(anneaux[0])
    verts = [v for anneau in anneaux for v in anneau]
    faces = []
    for s in range(len(anneaux) - 1):
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            c, d = (s + 1) * n + (i + 1) % n, (s + 1) * n + i
            faces.append((a, d, c, b))
    for s, inverse in ((0, True), (len(anneaux) - 1, False)):
        y, demi_l, z_bas, z_haut, _ = sections[s]
        centre = len(verts)
        verts.append((0, y, (z_bas + z_haut) / 2))
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            faces.append((centre, b, a) if inverse else (centre, a, b))
    return _mesh_obj(nom, verts, faces, mat)


def revolve_x(nom, centre, profil, mat, segments=40):
    """Révolution autour de l'axe X (pneu, jante). profil=[(rayon, dx)]."""
    cx, cy, cz = centre
    verts, faces = [], []
    for i in range(segments):
        a = i / segments * math.tau
        for rayon, dx in profil:
            verts.append((cx + dx, cy + rayon * math.cos(a), cz + rayon * math.sin(a)))
    m = len(profil)
    for i in range(segments):
        for j in range(m - 1):
            a = i * m + j
            b = ((i + 1) % segments) * m + j
            faces.append((a, b, b + 1, a + 1))
    return _mesh_obj(nom, verts, faces, mat)


def _fusionner(nom, geometries, mat):
    """Plusieurs géométries simples en UN objet (pavés, rayons, lamelles) :
    moins d'objets = build et GLB plus légers."""
    from mathutils import Euler, Matrix, Vector
    verts, faces = [], []
    for pts, fcs, loc, rot in geometries:
        m = Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        base = len(verts)
        verts += [tuple(m @ Vector(p)) for p in pts]
        faces += [tuple(base + i for i in f) for f in fcs]
    return _mesh_obj(nom, verts, faces, mat)


def _geo_boite(dims):
    x, y, z = (d / 2 for d in dims)
    pts = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
           (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    fcs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
           (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return pts, fcs


def boites_fusionnees(nom, items, mat):
    """items = [(loc, dims, rot), ...]"""
    return _fusionner(nom, [(*_geo_boite(dims), loc, rot)
                            for loc, dims, rot in items], mat)


def cylindres_fusionnes(nom, items, mat, segments=10):
    """items = [(loc, rayon, hauteur, rot), ...], axe local Z."""
    geos = []
    for loc, rayon, hauteur, rot in items:
        pts = []
        for zz in (-hauteur / 2, hauteur / 2):
            for i in range(segments):
                a = i / segments * math.tau
                pts.append((rayon * math.cos(a), rayon * math.sin(a), zz))
        fcs = [tuple(range(segments - 1, -1, -1)),
               tuple(range(segments, 2 * segments))]
        for i in range(segments):
            j = (i + 1) % segments
            fcs.append((i, j, segments + j, segments + i))
        geos.append((pts, fcs, loc, rot))
    return _fusionner(nom, geos, mat)


def arc_aile(nom, x, cy, cz, rayon, tube, mat):
    """Lèvre d'arche de roue : tube suivant l'arc supérieur seulement."""
    pas, cotes = 22, 8
    verts, faces = [], []
    for i in range(pas + 1):
        a = math.radians(-12 + i / pas * 204)  # de l'avant bas à l'arrière bas
        py, pz = cy + rayon * math.cos(a), cz + rayon * math.sin(a)
        for j in range(cotes):
            t = j / cotes * math.tau
            verts.append((x + tube * math.cos(t),
                          py + tube * math.sin(t) * math.cos(a),
                          pz + tube * math.sin(t) * math.sin(a)))
    for i in range(pas):
        for j in range(cotes):
            a = i * cotes + j
            b = i * cotes + (j + 1) % cotes
            faces.append((a, b, b + cotes, a + cotes))
    return _mesh_obj(nom, verts, faces, mat)


# ---------------------------------------------------------------- coque noire
loft_auto('Coque', [
    (-3.30, 0.30, -0.04, 0.42, 0.55), (-3.00, 0.82, -0.22, 0.46, 0.70),
    (-2.40, 1.02, -0.34, 0.48, 0.78), (-1.20, 1.10, -0.40, 0.50, 0.80),
    (0.40, 1.12, -0.40, 0.50, 0.80), (1.90, 1.11, -0.38, 0.50, 0.80),
    (2.90, 1.04, -0.30, 0.52, 0.78), (3.30, 0.96, -0.14, 0.55, 0.74),
], NOIR)
for s, cote in ((-1, 'G'), (1, 'D')):
    boite('Liston' + cote, (s * 1.115, -0.05, 0.335), (0.035, 1.85, 0.055),
          DET, bevel=0.012)

# ------------------------------------------------------- clip avant (jaune)
loft_auto('Capot', [
    (-3.30, 0.34, 0.30, 0.60, 0.52), (-3.18, 0.78, 0.28, 0.66, 0.62),
    (-2.95, 0.98, 0.28, 0.72, 0.68), (-2.60, 1.08, 0.30, 0.79, 0.72),
    (-2.20, 1.13, 0.32, 0.855, 0.74), (-1.80, 1.12, 0.34, 0.90, 0.75),
    (-1.40, 1.09, 0.36, 0.94, 0.76), (-1.05, 1.06, 0.38, 0.97, 0.78),
    (-0.82, 1.03, 0.40, 0.98, 0.80),
], JAUNE)
# Panneau central PeinturePrincipale + bandes noires, en segments qui
# suivent la courbure du capot ; filet Details entre les deux.
_profil_capot = [(-3.02, 0.700), (-2.60, 0.798), (-2.20, 0.865),
                 (-1.80, 0.910), (-1.40, 0.950), (-1.02, 0.980)]
prisme_yz('PanneauCapot',
          _profil_capot + [(y, z - 0.028) for y, z in reversed(_profil_capot)],
          -0.37, 0.37, PRINC, bevel=0.012)
for s in (-1, 1):
    _profil_bande = [(y, z + 0.013) for y, z in _profil_capot]
    prisme_yz('BandeCapotNoire',
              _profil_bande + [(y, z - 0.016) for y, z in reversed(_profil_bande)],
              min(s * 0.105, s * 0.235), max(s * 0.105, s * 0.235), NOIR, bevel=0.006)
    prisme_yz('FiletCapot',
              _profil_bande + [(y, z - 0.016) for y, z in reversed(_profil_bande)],
              min(s * 0.255, s * 0.275), max(s * 0.255, s * 0.275), DET, bevel=0.004)
# Lignes de capot (joints) + extracteurs d'air à lamelles
for s, cote in ((-1, 'G'), (1, 'D')):
    segment('JointCapot' + cote, (s * 0.58, -2.98, 0.705), (s * 0.66, -0.95, 0.972),
            0.009, NOIR)
    boite('ExtracteurCapot' + cote, (s * 0.74, -1.28, 0.938), (0.26, 0.44, 0.03),
          NOIR, rot=(math.radians(5), 0, s * math.radians(5)), bevel=0.012)
    for i in range(4):
        boite('LamelleExtracteur' + cote, (s * 0.74, -1.42 + i * 0.10, 0.952),
              (0.22, 0.045, 0.014), NOIR,
              rot=(math.radians(-24), 0, s * math.radians(5)), bevel=0)

# ------------------------------------------------------ clip arrière (jaune)
loft_auto('PontArriere', [
    (0.90, 1.04, 0.38, 0.99, 0.78), (1.30, 1.13, 0.36, 1.02, 0.76),
    (1.75, 1.16, 0.36, 1.04, 0.74), (2.20, 1.15, 0.36, 1.03, 0.74),
    (2.65, 1.10, 0.38, 1.00, 0.76), (3.00, 1.03, 0.40, 0.97, 0.78),
    (3.28, 0.96, 0.42, 0.94, 0.80),
], JAUNE)
# Capot moteur carbone en retrait + persiennes + vitre moteur latérale
boite('CapotMoteur', (0, 2.02, 1.025), (1.16, 1.62, 0.07), CARB,
      rot=(math.radians(-2), 0, 0), bevel=0.03)
boites_fusionnees('PersiennesMoteur',
                  [((0, 1.48 + i * 0.21, 1.065), (0.94, 0.11, 0.02),
                    (math.radians(-26), 0, 0)) for i in range(6)], CARB)
boite('BandeMoteur', (0, 2.02, 1.072), (0.14, 1.52, 0.018), SECOND,
      rot=(math.radians(-2), 0, 0), bevel=0)
for s, cote in ((-1, 'G'), (1, 'D')):
    boite('VitreMoteur' + cote, (s * 0.52, 2.02, 1.058), (0.16, 1.30, 0.015),
          M['verre'], rot=(math.radians(-2), 0, 0), bevel=0)
# Aileron arrière : profil d'aile extrudé, pylônes col de cygne, dérives
prisme_yz('Aileron', [(2.86, 1.24), (3.02, 1.285), (3.24, 1.275), (3.30, 1.23),
                      (3.16, 1.205), (2.94, 1.21)], -0.96, 0.96, CARB, bevel=0.015)
boite('LameAileron', (0, 3.285, 1.255), (1.92, 0.03, 0.04), CARB,
      rot=(math.radians(8), 0, 0), bevel=0)
for s, cote in ((-1, 'G'), (1, 'D')):
    prisme_yz('DeriveAileron' + cote,
              [(2.80, 1.15), (3.34, 1.15), (3.34, 1.35), (2.92, 1.33)],
              s * 0.96 - 0.02, s * 0.96 + 0.02, CARB, bevel=0.012)
    boite('FiletDerive' + cote, (s * 0.985, 3.07, 1.19), (0.012, 0.46, 0.035),
          SECOND, bevel=0)
    segment('PyloneAileron' + cote, (s * 0.44, 2.86, 1.02), (s * 0.44, 3.04, 1.22),
            0.035, CARB)

# ------------------------------------------------- portières sculptées / ailes
for s, cote in ((-1, 'G'), (1, 'D')):
    x_in, x_out = sorted((s * 0.76, s * 1.10))
    prisme_yz('Portiere' + cote,
              [(-0.98, 0.36), (-0.99, 0.86), (-0.82, 0.955), (-0.20, 0.925),
               (0.45, 0.935), (0.92, 0.995), (1.08, 0.93), (1.08, 0.38),
               (0.55, 0.26), (-0.55, 0.26)],
              x_in, x_out, JAUNE, bevel=0.045)
    # Rail de ceinture carbone + joints de portière (avant/arrière/bas)
    segment('RailPortiere' + cote, (s * 1.085, -0.90, 0.945), (s * 1.085, 0.98, 0.985),
            0.028, CARB)
    for yj in (-0.93, 1.03):
        boite('JointPortiere' + cote, (s * 1.105, yj, 0.66), (0.014, 0.022, 0.56),
              NOIR, bevel=0)
    boite('JointPortiereBas' + cote, (s * 1.105, 0.05, 0.375), (0.014, 1.92, 0.02),
          NOIR, bevel=0)
    # Ligne de caractère + lame latérale PeinturePrincipale + filet Details
    segment('CreaseLaterale' + cote, (s * 1.108, -1.55, 0.80), (s * 1.108, 1.30, 0.88),
            0.011, CARB)
    prisme_yz('LameLaterale' + cote,
              [(-0.88, 0.36), (0.98, 0.40), (1.02, 0.52), (-0.70, 0.49)],
              min(s * 1.09, s * 1.125), max(s * 1.09, s * 1.125), PRINC, bevel=0.012)
    segment('FiletLateral' + cote, (s * 1.128, -0.82, 0.515), (s * 1.128, 1.00, 0.545),
            0.009, DET)
    # Plaque numéro du garage (texture posée en jeu) + poignée affleurante
    boite('PlaqueNumero' + cote, (s * 1.112, 0.02, 0.72), (0.025, 0.40, 0.22),
          PRINC, bevel=0.02)
    boite('CadrePlaque' + cote, (s * 1.102, 0.02, 0.72), (0.014, 0.44, 0.26),
          DET, bevel=0.02)
    boite('Poignee' + cote, (s * 1.112, 0.78, 0.875), (0.02, 0.24, 0.035),
          CARB, bevel=0.01)
    # Prise d'air latérale arrière : bouche sombre, lèvre jaune, grille
    boite('PriseAirLaterale' + cote, (s * 1.10, 1.24, 0.74), (0.10, 0.52, 0.36),
          NOIR, rot=(0, 0, 0), bevel=0.04)
    segment('LevrePriseAir' + cote, (s * 1.15, 1.00, 0.905), (s * 1.15, 1.48, 0.905), 0.026, JAUNE)
    for i in range(4):
        boite('GrillePriseAir' + cote, (s * 1.152, 1.24, 0.625 + i * 0.075),
              (0.016, 0.42, 0.022), JANTE, bevel=0)
    boite('AilettePriseAir' + cote, (s * 1.15, 1.24, 0.74), (0.02, 0.50, 0.035),
          DET, bevel=0)
    # Bas de caisse carbone + ailette
    boite('BasDeCaisse' + cote, (s * 1.04, 0.05, 0.245), (0.24, 2.25, 0.11),
          CARB, bevel=0.04)
    boite('AiletteBasCaisse' + cote, (s * 1.13, -0.95, 0.26), (0.03, 0.30, 0.16),
          CARB, rot=(0, s * math.radians(14), 0), bevel=0.01)

# --------------------------------------------------------------------- roues
def roue(nom, x, y, z, rayon):
    """Roue fixe détaillée : pneu à bande de roulement, jante à rayons fins,
    disque de frein percé + étrier Details, moyeu et écrous."""
    s = 1 if x > 0 else -1
    # Passage de roue sombre (ombre de l'arche) + lèvre d'aile
    cylindre(nom + 'Passage', (s * (abs(x) + 0.115), y, z), rayon + 0.085, 0.05,
             NOIR, rot=(0, math.pi / 2, 0), sommets=36)
    arc_aile(nom + 'Arche', s * (abs(x) + 0.15), y, z, rayon + 0.075, 0.033, CARB)
    # Pneu : profil révolutionné (flanc bombé, épaule, bande plate)
    r = rayon
    profil = [(r * 0.60, -0.150), (r * 0.78, -0.175), (r * 0.93, -0.180),
              (r * 0.995, -0.140), (r, -0.070), (r, 0.070),
              (r * 0.995, 0.140), (r * 0.93, 0.180), (r * 0.78, 0.175),
              (r * 0.60, 0.150)]
    if s < 0:
        profil = [(rr, -dx) for rr, dx in profil]
    revolve_x(nom + 'Pneu', (x, y, z), profil, M['caoutchouc'], segments=44)
    # Bande de roulement : pavés en chevron + rainures circonférentielles
    paves = []
    for i in range(30):
        a = i / 30 * math.tau
        py, pz = y + (r - 0.006) * math.cos(a), z + (r - 0.006) * math.sin(a)
        for h in (-1, 1):
            paves.append(((x + h * 0.082, py, pz), (0.145, 0.085, 0.030),
                          (a - math.pi / 2, h * 0.38, 0)))
    boites_fusionnees(nom + 'Paves', paves, M['caoutchouc'])
    for dx in (-0.085, 0.0, 0.085):
        tore(nom + 'Rainure', (x + dx, y, z), r - 0.004, 0.007, NOIR,
             rot=(0, math.pi / 2, 0))
    # Anneaux de flanc + liseré Details
    tore(nom + 'AnneauFlanc', (x + s * 0.178, y, z), r * 0.80, 0.010,
         M['caoutchouc'], rot=(0, math.pi / 2, 0))
    tore(nom + 'LiserePneu', (x + s * 0.182, y, z), r * 0.68, 0.006, DET,
         rot=(0, math.pi / 2, 0))
    # Disque de frein percé + étrier
    cylindre(nom + 'Disque', (x + s * 0.02, y, z), r * 0.52, 0.045, DISQUE,
             rot=(0, math.pi / 2, 0), sommets=36)
    cylindres_fusionnes(nom + 'Percages',
                        [((x + s * 0.046, y + r * 0.42 * math.cos(i / 14 * math.tau),
                           z + r * 0.42 * math.sin(i / 14 * math.tau)),
                          0.013, 0.012, (0, math.pi / 2, 0)) for i in range(14)],
                        NOIR, segments=8)
    boite(nom + 'Etrier', (x + s * 0.07, y + r * 0.36, z + r * 0.30),
          (0.09, 0.14, 0.24), DET, rot=(math.radians(-40), 0, 0), bevel=0.03)
    # Jante : fût en retrait, lèvre polie, 5 doubles rayons fins
    revolve_x(nom + 'FutJante', (x, y, z),
              [(r * 0.615, s * 0.10), (r * 0.615, s * 0.165), (r * 0.585, s * 0.175)],
              JANTE, segments=36)
    tore(nom + 'LevreJante', (x + s * 0.175, y, z), r * 0.60, 0.016, M['chrome'],
         rot=(0, math.pi / 2, 0))
    rayons = []
    for i in range(5):
        for ecart in (-0.13, 0.13):
            a = i / 5 * math.tau + ecart
            rayons.append(((x + s * 0.145, y + r * 0.36 * math.cos(a),
                            z + r * 0.36 * math.sin(a)),
                           (0.055, r * 0.62, 0.052), (a, 0, 0)))
    boites_fusionnees(nom + 'Rayons', rayons, JANTE)
    cylindre(nom + 'Moyeu', (x + s * 0.15, y, z), 0.082, 0.07, JANTE,
             rot=(0, math.pi / 2, 0), sommets=24)
    cylindre(nom + 'CentreJante', (x + s * 0.19, y, z), 0.042, 0.025, SECOND,
             rot=(0, math.pi / 2, 0), sommets=20)
    cylindres_fusionnes(nom + 'Ecrous',
                        [((x + s * 0.19, y + 0.058 * math.cos(i / 5 * math.tau + 0.31),
                           z + 0.058 * math.sin(i / 5 * math.tau + 0.31)),
                          0.014, 0.03, (0, math.pi / 2, 0)) for i in range(5)],
                        M['chrome'], segments=6)

roue('RoueAvantG', -0.99, -2.05, 0.435, 0.46)
roue('RoueAvantD', 0.99, -2.05, 0.435, 0.46)
roue('RoueArriereG', -0.99, 1.98, 0.475, 0.50)
roue('RoueArriereD', 0.99, 1.98, 0.475, 0.50)

# ---------------------------------------------------------------- face avant
# Lame avant carbone + ailettes + tirants
boite('LameAvant', (0, -3.20, 0.155), (1.96, 0.44, 0.05), CARB, bevel=0.02)
for s, cote in ((-1, 'G'), (1, 'D')):
    boite('AiletteLame' + cote, (s * 0.99, -3.18, 0.24), (0.035, 0.52, 0.20),
          CARB, bevel=0.012)
    segment('TirantLame' + cote, (s * 0.55, -3.42, 0.19), (s * 0.55, -3.24, 0.36),
            0.011, M['chrome'])
# Grille basse large : cadre, fond sombre, lamelles verticales
boite('CadreGrille', (0, -3.27, 0.40), (1.56, 0.10, 0.27), CARB,
      rot=(math.radians(12), 0, 0), bevel=0.04)
boite('GrilleAvant', (0, -3.305, 0.40), (1.44, 0.06, 0.20), NOIR,
      rot=(math.radians(12), 0, 0), bevel=0.03)
boites_fusionnees('LamellesGrille',
                  [((-0.60 + i * 0.12, -3.345, 0.40), (0.028, 0.025, 0.18),
                    (math.radians(12), 0, 0)) for i in range(11)], JANTE)
boite('BarreGrille', (0, -3.35, 0.40), (1.38, 0.03, 0.03), DET,
      rot=(math.radians(12), 0, 0), bevel=0)
for s, cote in ((-1, 'G'), (1, 'D')):
    # Phare effilé à lentilles multiples + signature LED
    boite('BoitierPhare' + cote, (s * 0.71, -2.99, 0.655), (0.60, 0.34, 0.115),
          CARB, rot=(math.radians(-7), 0, s * math.radians(-16)), bevel=0.05)
    for k, dx in enumerate((-0.17, 0.0, 0.17)):
        lx = s * 0.71 + dx * math.cos(math.radians(16))
        ly = -3.145 + abs(dx) * 0.28 + (0.045 if s * dx > 0 else 0.0)
        cylindre('ReflecteurPhare' + cote, (lx, ly + 0.035, 0.665), 0.060, 0.07,
                 M['chrome'], rot=(math.pi / 2, 0, 0), sommets=20)
        sphere('LentillePhare' + cote, (lx, ly, 0.665), (0.055, 0.038, 0.055),
               M['phare'])
    boite('SignaturePhare' + cote, (s * 0.71, -3.14, 0.595), (0.52, 0.03, 0.032),
          M['blanc'], rot=(0, 0, s * math.radians(-16)), bevel=0)
    boite('Clignotant' + cote, (s * 0.985, -2.86, 0.66), (0.05, 0.20, 0.045),
          DET, rot=(0, 0, s * math.radians(-16)), bevel=0.01)
    # Prise d'air de pare-chocs + ailette Details
    boite('PriseAirAvant' + cote, (s * 0.86, -3.16, 0.38), (0.40, 0.16, 0.28),
          NOIR, rot=(math.radians(10), 0, s * math.radians(-12)), bevel=0.05)
    boite('AilettePriseAvant' + cote, (s * 0.86, -3.25, 0.40), (0.36, 0.03, 0.035),
          DET, rot=(0, 0, s * math.radians(-12)), bevel=0)

# ---------------------------------------------------------------- face arrière
boite('PanneauArriere', (0, 3.285, 0.70), (1.86, 0.09, 0.44), CARB, bevel=0.04)
# Barre de feux segmentée + filet chrome
for k, (fx, fl) in enumerate(((-0.62, 0.56), (0.0, 0.62), (0.62, 0.56))):
    boite('FeuArriere', (fx, 3.34, 0.855), (fl, 0.035, 0.085), M['feuRouge'],
          bevel=0.02)
boite('FiletFeux', (0, 3.345, 0.795), (1.78, 0.03, 0.028), M['chrome'], bevel=0)
for s, cote in ((-1, 'G'), (1, 'D')):
    boite('PriseAirArriere' + cote, (s * 0.72, 3.33, 0.66), (0.44, 0.04, 0.15),
          NOIR, bevel=0.03)
    for i in range(3):
        boite('GrilleArriere' + cote, (s * 0.72, 3.355, 0.615 + i * 0.045),
              (0.38, 0.015, 0.018), JANTE, bevel=0)
    # Double échappement métallique
    for dx in (-0.085, 0.085):
        cylindre('Echappement' + cote, (s * 0.68 + dx, 3.36, 0.335), 0.062, 0.24,
                 M['chrome'], rot=(math.pi / 2, 0, 0), sommets=20)
        cylindre('EchappementInterieur' + cote, (s * 0.68 + dx, 3.475, 0.335),
                 0.046, 0.025, NOIR, rot=(math.pi / 2, 0, 0), sommets=20)
# Diffuseur + ailettes verticales
boite('Diffuseur', (0, 3.26, 0.30), (1.84, 0.14, 0.34), CARB,
      rot=(math.radians(-10), 0, 0), bevel=0.04)
boites_fusionnees('AilettesDiffuseur',
                  [((-0.78 + i * 0.26, 3.33, 0.28), (0.035, 0.20, 0.30),
                    (math.radians(-10), 0, 0)) for i in range(7)], NOIR)
# Tuyère de jet centrale : corps, anneau, cône intérieur, déflecteur
cylindre('TuyereJet', (0, 3.36, 0.335), 0.205, 0.36, M['metal'],
         rot=(math.pi / 2, 0, 0), sommets=32)
tore('AnneauTuyere', (0, 3.545, 0.335), 0.185, 0.032, M['chrome'],
     rot=(math.pi / 2, 0, 0))
cylindre('TuyereInterieur', (0, 3.53, 0.335), 0.155, 0.05, NOIR,
         rot=(math.pi / 2, 0, 0), sommets=28)
sphere('ConeTuyere', (0, 3.50, 0.335), (0.075, 0.10, 0.075), JANTE)
boite('DeflecteurJet', (0, 3.44, 0.565), (0.36, 0.28, 0.06), CARB,
      rot=(math.radians(20), 0, 0), bevel=0.02)
segment('VerinDeflecteur', (0, 3.30, 0.62), (0, 3.42, 0.58), 0.018, M['chrome'])

# ------------------------------------------------- pare-brise galbé teinté
def pare_brise():
    cols, rows = 10, 5
    verts, faces = [], []
    for j in range(rows):
        t = j / (rows - 1)
        for i in range(cols):
            u = i / (cols - 1) * 2 - 1
            x = u * (0.83 - 0.07 * t)
            y = -0.90 + 0.46 * t - 0.075 * (1 - u * u) * (1 - 0.4 * t)
            z = 0.97 + 0.47 * t - 0.035 * u * u
            verts.append((x, y, z))
    for j in range(rows - 1):
        for i in range(cols - 1):
            a = j * cols + i
            faces.append((a, a + 1, a + cols + 1, a + cols))
    obj = _mesh_obj('PareBrise', verts, faces, M['verre'])
    mod = obj.modifiers.new('solidify', 'SOLIDIFY')
    mod.thickness = 0.014
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

pare_brise()
for s, cote in ((-1, 'G'), (1, 'D')):
    segment('MontantPareBrise' + cote, (s * 0.835, -0.90, 0.96),
            (s * 0.80, -0.66, 1.22), 0.032, CARB)
    segment('MontantPareBriseHaut' + cote, (s * 0.80, -0.66, 1.22),
            (s * 0.765, -0.445, 1.405), 0.028, CARB)
    # Rétroviseur profilé sur bras fin
    segment('BrasRetro' + cote, (s * 0.88, -0.82, 1.02), (s * 1.09, -0.76, 1.10),
            0.020, CARB)
    sphere('Retroviseur' + cote, (s * 1.15, -0.73, 1.12), (0.055, 0.115, 0.07),
           JAUNE)
    boite('Miroir' + cote, (s * 1.15, -0.622, 1.12), (0.085, 0.015, 0.105),
          M['chrome'], bevel=0.01)
    boite('ClignotantRetro' + cote, (s * 1.20, -0.76, 1.08), (0.02, 0.14, 0.025),
          DET, bevel=0)
segment('TraversePareBriseG', (-0.765, -0.445, 1.405), (0, -0.50, 1.44), 0.030, CARB)
segment('TraversePareBriseD', (0, -0.50, 1.44), (0.765, -0.445, 1.405), 0.030, CARB)
boite('Auvent', (0, -0.88, 0.955), (1.70, 0.22, 0.05), CARB, bevel=0.02)
segment('EssuieGlace', (-0.48, -0.93, 1.00), (0.02, -0.86, 1.06), 0.013, NOIR)
boite('RetroInterieur', (0, -0.52, 1.36), (0.32, 0.035, 0.10), NOIR, bevel=0.02)

# ------------------------------------------------------------------ cockpit
boite('PlancherCockpit', (0, 0.05, 0.46), (1.60, 2.05, 0.12), M['cuirNoir'],
      bevel=0.05)
prisme_yz('CloisonArriere', [(0.94, 0.50), (1.06, 0.50), (1.06, 1.02), (0.94, 1.02)],
          -0.80, 0.80, M['cuirNoir'], bevel=0.04)
for s, cote in ((-1, 'G'), (1, 'D')):
    boite('PanneauPorte' + cote, (s * 0.745, 0.05, 0.70), (0.07, 1.80, 0.44),
          M['cuirClair'], bevel=0.035)
    boite('InsertPorte' + cote, (s * 0.705, -0.05, 0.80), (0.03, 1.15, 0.16),
          CARB, bevel=0.02)
    boite('Accoudoir' + cote, (s * 0.69, 0.28, 0.87), (0.15, 0.80, 0.08),
          M['cuirNoir'], bevel=0.035)
    boite('PoigneeInterieure' + cote, (s * 0.695, 0.62, 0.90), (0.025, 0.26, 0.035),
          M['chrome'], bevel=0.01)
    cylindre('HautParleur' + cote, (s * 0.70, -0.62, 0.62), 0.085, 0.03, NOIR,
             rot=(0, math.pi / 2, 0), sommets=24)
    segment('SurpiqurePorte' + cote, (s * 0.705, -0.80, 0.90), (s * 0.705, 0.85, 0.90),
            0.006, DET)
# Tableau de bord sculpté + surpiqûre
prisme_yz('TableauDeBord',
          [(-0.96, 0.76), (-0.94, 0.99), (-0.72, 1.055), (-0.52, 1.02),
           (-0.50, 0.80), (-0.70, 0.74)],
          -0.82, 0.82, M['cuirNoir'], bevel=0.045)
segment('SurpiqureTDB', (-0.78, -0.60, 1.035), (0.78, -0.60, 1.035), 0.006, DET)
boite('InsertTDB', (0.42, -0.525, 0.92), (0.72, 0.03, 0.13), CARB, bevel=0.02)
# Casquette + 3 compteurs à lentilles (cerclage, cadran, aiguille, verre)
boite('CasquetteCompteurs', (-0.42, -0.64, 1.075), (0.60, 0.32, 0.07), CARB,
      bevel=0.035)
for dx, rayon in ((-0.165, 0.068), (0.0, 0.092), (0.165, 0.068)):
    cylindre('Compteur', (-0.42 + dx, -0.515, 0.995), rayon, 0.045, M['chrome'],
             rot=(math.pi / 2, 0, 0), sommets=28)
    cylindre('Cadran', (-0.42 + dx, -0.492, 0.995), rayon * 0.84, 0.02, NOIR,
             rot=(math.pi / 2, 0, 0), sommets=28)
    for k in range(5):
        a = math.radians(210 - k * 60)
        boite('Graduation', (-0.42 + dx + rayon * 0.66 * math.cos(a), -0.48,
                             0.995 + rayon * 0.66 * math.sin(a)),
              (0.012, 0.008, 0.028), M['blanc'], rot=(0, 0, a - math.pi / 2), bevel=0)
    boite('Aiguille', (-0.42 + dx + rayon * 0.22, -0.478, 0.995 + rayon * 0.30),
          (0.010, 0.008, rayon * 0.85), DET, rot=(0, 0, math.radians(-38)), bevel=0)
    cylindre('VerreCompteur', (-0.42 + dx, -0.475, 0.995), rayon * 0.88, 0.008,
             M['verre'], rot=(math.pi / 2, 0, 0), sommets=28)
# Écran central + interface, bouches d'air turbine
boite('EcranCentral', (0.30, -0.56, 1.02), (0.48, 0.045, 0.30), NOIR,
      rot=(math.radians(-13), 0, 0), bevel=0.02)
boite('EcranAffichage', (0.30, -0.532, 1.028), (0.42, 0.015, 0.24),
      materiau('EcranUI', (0.01, 0.10, 0.16), 0.2, 0.15),
      rot=(math.radians(-13), 0, 0), bevel=0)
for i, (ux, uz, ul) in enumerate(((0.16, 1.09, 0.20), (0.16, 1.03, 0.28),
                                  (0.16, 0.97, 0.14))):
    boite('BarreUI', (ux + ul / 2, -0.522, uz), (ul, 0.008, 0.022),
          DET if i == 1 else M['blanc'], rot=(math.radians(-13), 0, 0), bevel=0)
for s, cote in ((-1, 'G'), (1, 'D')):
    tore('BoucheAir' + cote, (s * 0.72, -0.525, 0.97), 0.055, 0.018, M['chrome'],
         rot=(math.pi / 2, 0, 0))
    cylindre('BoucheAirFond' + cote, (s * 0.72, -0.545, 0.97), 0.05, 0.03, NOIR,
             rot=(math.pi / 2, 0, 0), sommets=20)
    boite('AiletteBoucheAir' + cote, (s * 0.72, -0.515, 0.97), (0.09, 0.012, 0.016),
          JANTE, bevel=0)
# Console centrale : levier, boutons, porte-gobelets, accoudoir
prisme_yz('ConsoleCentrale',
          [(-0.62, 0.52), (-0.55, 0.80), (0.55, 0.82), (0.78, 0.76), (0.78, 0.52)],
          -0.19, 0.19, M['cuirNoir'], bevel=0.04)
boite('ConsoleDessus', (0, 0.02, 0.825), (0.30, 1.20, 0.03), CARB, bevel=0.012)
segment('LevierVitesse', (0, -0.30, 0.83), (0, -0.35, 0.98), 0.020, M['chrome'])
sphere('Pommeau', (0, -0.355, 1.005), (0.042, 0.042, 0.048), M['cuirNoir'])
boite('BaguePommeau', (0, -0.352, 0.965), (0.07, 0.07, 0.018), DET, bevel=0.008)
for i in range(4):
    cylindre('BoutonConsole', (-0.09 + i * 0.06, -0.08, 0.845), 0.016, 0.018,
             DET if i == 1 else JANTE, sommets=14)
for dy in (0.30, 0.55):
    cylindre('PorteGobelet', (0, dy, 0.84), 0.062, 0.025, NOIR, sommets=22)
    tore('AnneauGobelet', (0, dy, 0.852), 0.062, 0.008, M['chrome'])
boite('AccoudoirCentral', (0, 0.72, 0.86), (0.32, 0.34, 0.09), M['cuirClair'],
      bevel=0.04)
# Volant à branches + repère, pédales métalliques
segment('ColonneDirection', (-0.42, -0.66, 0.94), (-0.42, -0.48, 1.00), 0.033, CARB)
tore('Volant', (-0.42, -0.44, 1.015), 0.20, 0.026, M['cuirNoir'],
     rot=(math.radians(70), 0, 0))
cylindre('MoyeuVolant', (-0.42, -0.455, 1.015), 0.062, 0.07, CARB,
         rot=(math.radians(70), 0, 0), sommets=22)
boite('BrancheVolantH', (-0.42, -0.448, 1.015), (0.37, 0.035, 0.05), JANTE,
      rot=(math.radians(70), 0, 0), bevel=0.012)
boite('BrancheVolantB', (-0.42, -0.475, 0.925), (0.05, 0.035, 0.17), JANTE,
      rot=(math.radians(70), 0, 0), bevel=0.012)
boite('RepereVolant', (-0.42, -0.505, 1.20), (0.035, 0.03, 0.045), DET,
      rot=(math.radians(70), 0, 0), bevel=0)
for px in (-0.54, -0.34):
    boite('Pedale', (px, -0.80, 0.58), (0.11, 0.025, 0.17), M['metal'],
          rot=(math.radians(38), 0, 0), bevel=0.01)
boite('ReposePied', (-0.68, -0.80, 0.57), (0.10, 0.025, 0.20), CARB,
      rot=(math.radians(38), 0, 0), bevel=0.01)
# Sièges baquet cuir clair : assise, dossier profilé, bourrelets, surpiqûres
for s, cote in ((-1, 'G'), (1, 'D')):
    x = s * 0.42
    boite('Assise' + cote, (x, 0.38, 0.60), (0.56, 0.60, 0.16), M['cuirClair'],
          bevel=0.06)
    prisme_yz('Dossier' + cote,
              [(0.60, 0.60), (0.78, 0.60), (0.94, 1.26), (0.87, 1.37),
               (0.74, 1.34), (0.60, 0.95)],
              x - 0.26, x + 0.26, M['cuirClair'], bevel=0.055)
    boite('BandeSiege' + cote, (x, 0.72, 1.00), (0.15, 0.035, 0.62), SECOND,
          rot=(math.radians(-13), 0, 0), bevel=0.012)
    for b in (-1, 1):
        boite('BourreletAssise' + cote, (x + b * 0.26, 0.38, 0.68),
              (0.11, 0.52, 0.20), M['cuirClair'], bevel=0.05)
        boite('BourreletDossier' + cote, (x + b * 0.26, 0.76, 1.02),
              (0.11, 0.16, 0.66), M['cuirClair'],
              rot=(math.radians(-13), 0, 0), bevel=0.05)
        segment('SurpiqureSiege' + cote, (x + b * 0.20, 0.685, 0.72),
                (x + b * 0.20, 0.82, 1.30), 0.006, DET)
        boite('FenteHarnais' + cote, (x + b * 0.13, 0.815, 1.27),
              (0.09, 0.04, 0.05), NOIR, rot=(math.radians(-13), 0, 0), bevel=0.01)
    boite('RailSiege' + cote, (x, 0.42, 0.505), (0.44, 0.55, 0.05), JANTE,
          bevel=0.015)
    tore('Arceau' + cote, (x, 1.04, 1.04), 0.26, 0.034, CARB, rot=(math.pi / 2, 0, 0))
boite('CoupeVent', (0, 1.05, 1.16), (0.72, 0.02, 0.30), M['verre'], bevel=0.01)
boite('Antenne', (0, 1.28, 1.09), (0.045, 0.28, 0.15), CARB,
      rot=(math.radians(-16), 0, 0), bevel=0.02)
cylindre('TrappeCarburant', (-0.74, 1.52, 1.015), 0.085, 0.025, M['chrome'],
         sommets=24)

# ----------------------------------------------------------------- occupants
personne('Conducteur', M, (-0.42, 0.34, 0.65),
         mains=((-0.615, -0.43, 1.04), (-0.225, -0.43, 1.04)),
         pieds=((-0.54, -0.68, 0.52), (-0.34, -0.68, 0.52)))
personne('Passager', M, (0.42, 0.34, 0.65),
         mains=((0.24, -0.04, 0.84), (0.62, -0.04, 0.84)),
         pieds=((0.34, -0.68, 0.52), (0.54, -0.68, 0.52)),
         couleur_gilet=materiau('GiletPassager', (0.72, 0.06, 0.015), 0.0, 0.6),
         casquette=False)

# ------------------------------------------- allègement + ombrage par angle
def _decimer(obj, ratio):
    mod = obj.modifiers.new('alleger', 'DECIMATE')
    mod.ratio = ratio
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


for _obj in list(bpy.context.scene.objects):
    if _obj.type != 'MESH':
        continue
    _polys = len(_obj.data.polygons)
    if _obj.name.startswith(('Conducteur', 'Passager')) and _polys > 120:
        _decimer(_obj, 0.20)
    elif _obj.name.endswith(('_a', '_b')) and _polys > 60:
        _decimer(_obj, 0.15)
    elif _obj.name in ('Coque', 'Capot', 'PontArriere', 'PareBrise') or \
            _obj.name.endswith(('Pneu', 'FutJante')) or \
            _obj.name.startswith(('Portiere', 'Dossier')):
        if _polys > 500:
            _decimer(_obj, 0.65)
    elif any(k in _obj.name for k in ('Arche', 'Rainure', 'Anneau', 'Levre',
                                      'Volant', 'Arceau', 'BoucheAir',
                                      'JointCapot', 'Crease', 'RailPortiere',
                                      'FiletLateral', 'Surpiqure', 'Montant',
                                      'Traverse', 'Pylone', 'LevrePriseAir')):
        _decimer(_obj, 0.20)
    elif _polys > 70:
        _decimer(_obj, 0.34)

for _obj in list(bpy.context.scene.objects):
    if _obj.type != 'MESH':
        continue
    # Arêtes vives au-delà de 42° : panneaux nets, courbes douces.
    # (set_sharp_from_angle direct : l'opérateur par objet est trop lent ici)
    try:
        _obj.data.shade_smooth()
        _obj.data.set_sharp_from_angle(angle=math.radians(42))
    except Exception:
        pass

exporter_glb('jet-car.glb')
if os.environ.get('MV_RENDUS', '1') != '0':
    rendre_vues('blender-jetcar', distance=10.5, hauteur_cible=0.55)
print('JET-CAR OK')
