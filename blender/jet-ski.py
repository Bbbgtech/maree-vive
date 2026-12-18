"""MARÉE VIVE : jet-ski sportif réaliste stylisé, design 100 % original.

Nez vers -Y, haut +Z, origine centre, z=0 flottaison.
Longueur ~3,44 m, largeur ~1,24 m. Aucun logo, aucune marque.
Produit assets/modeles/jet-ski.glb + rendus evidence/vehicules/blender-jetski-*.png
MV_RENDUS=0 pour sauter les rendus.

Passe réalisme : coque à sections profilées (quille en V, redan marqué,
plat-bord net) ombrée par angle pour garder les arêtes, capot sculpté
avec joints/ouïes/phares à lentilles, selle étagée surpiquée, guidon
complet (poignées striées, leviers, compteur à lentille), repose-pieds
à picots, tuyère de jet métallique détaillée, pilote casqué mains
exactement sur les poignées.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from commun import (vider_scene, materiaux_base, materiau, cylindre, sphere,
                    tore, loft, personne, exporter_glb, rendre_vues, _finir)

vider_scene()
m = materiaux_base()
D = math.radians

# Matériaux complémentaires (le garage ne touche que principale/secondaire/details)
m['ecran'] = materiau('EcranLCD', (0.015, 0.045, 0.065), 0.25, 0.08, vernis=1.0)
m['lentille'] = materiau('LentillePhare', (0.75, 0.85, 0.90), 0.15, 0.05, alpha=0.55)
m['reflechissant'] = materiau('Reflecteur', (0.90, 0.92, 0.95), 1.0, 0.18)
m['joint'] = materiau('JointNoir', (0.012, 0.012, 0.015), 0.0, 0.85, bruit=0.3,
                       echelle_bruit=120.0)
m['combinaison'] = materiau('Combinaison', (0.035, 0.055, 0.075), 0.0, 0.62,
                            bruit=0.3, echelle_bruit=160.0)
m['gant'] = materiau('Gant', (0.02, 0.02, 0.025), 0.0, 0.8, bruit=0.4,
                     echelle_bruit=140.0)


# ---------------------------------------------------------------- helpers locaux
def boite_eco(nom, loc, dims, mat, parent=None, rot=(0, 0, 0), bevel=0.03):
    """Boîte biseautée à 1 segment : douceur visuelle, peu de triangles."""
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new('bevel', 'BEVEL')
        mod.width = min(bevel, min(dims) * 0.45)
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return _finir(obj, nom, mat, parent)


def ombrage_angle(obj, angle_deg=38):
    """Ombrage lisse mais arêtes vives au-delà de l'angle : carrosserie
    tendue plutôt que blob subdivisé."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=D(angle_deg))
    except Exception:
        for p in obj.data.polygons:
            p.use_smooth = True
    obj.select_set(False)
    return obj


def loft_profil(nom, sections, mats_bandes):
    """Loft à profil explicite. sections : [(y, [(x, z), ...]), ...] même
    nombre de points par section, boucle fermée. mats_bandes : matériau
    par bande entre point i et i+1 (liste) ou matériau unique.
    Aucune subdivision : les arêtes du profil restent nettes."""
    verts, faces, mat_idx = [], [], []
    n = len(sections[0][1])
    for y, pts in sections:
        for x, z in pts:
            verts.append((x, y, z))
    if not isinstance(mats_bandes, (list, tuple)):
        mats_bandes = [mats_bandes] * n
    for si in range(len(sections) - 1):
        for i in range(n):
            a = si * n + i
            b = si * n + (i + 1) % n
            faces.append((a, (si + 1) * n + i, (si + 1) * n + (i + 1) % n, b))
            mat_idx.append(i)
    for si, inverse in ((0, True), (len(sections) - 1, False)):
        y, pts = sections[si]
        centre = len(verts)
        verts.append((sum(p[0] for p in pts) / n, y, sum(p[1] for p in pts) / n))
        for i in range(n):
            a, b = si * n + i, si * n + (i + 1) % n
            faces.append((centre, b, a) if inverse else (centre, a, b))
            mat_idx.append(i)
    mesh = bpy.data.meshes.new(nom)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nom, mesh)
    bpy.context.collection.objects.link(obj)
    # Matériaux uniques dans l'ordre, indices par face
    uniques = []
    for mat in mats_bandes:
        if mat not in uniques:
            uniques.append(mat)
            mesh.materials.append(mat)
    for poly, bande in zip(mesh.polygons, mat_idx):
        poly.material_index = uniques.index(mats_bandes[bande])
    obj.name = nom
    return ombrage_angle(obj)


def profil_coque(demi_l, z_quille, z_redan, z_plat, z_pont):
    """Demi-profil quille -> pont, miré. 18 points, redan et plat-bord nets."""
    demi = [
        (0.0, z_quille),
        (0.36 * demi_l, z_quille + 0.035),
        (0.70 * demi_l, z_redan - 0.055),
        (0.96 * demi_l, z_redan),                # redan / spray rail
        (1.00 * demi_l, z_redan + 0.07),         # évasement bas de flanc
        (0.982 * demi_l, min(z_redan + 0.24, z_plat - 0.05)),  # crease mi-flanc
        (0.965 * demi_l, z_plat - 0.045),        # flanc qui rentre
        (0.89 * demi_l, z_plat),                 # arête de plat-bord
        (0.56 * demi_l, z_pont - 0.012),
        (0.0, z_pont),
    ]
    return demi + [(-x, z) for x, z in reversed(demi[1:-1])]


def tube(nom, a, b, rayon, mat, sommets=10):
    """Cylindre orienté entre deux points, sans sphères d'extrémité."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=sommets, radius=rayon,
                                        depth=d.length, location=(a + b) / 2)
    obj = bpy.context.active_object
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return _finir(obj, nom, mat)


def chemin(nom, points, rayon, mat, sommets=8):
    for i in range(len(points) - 1):
        tube(f'{nom}{i}', points[i], points[i + 1], rayon, mat, sommets)


def cone(nom, loc, r1, r2, hauteur, mat, rot=(0, 0, 0), sommets=24):
    bpy.ops.mesh.primitive_cone_add(vertices=sommets, radius1=r1, radius2=r2,
                                    depth=hauteur, location=loc, rotation=rot)
    return _finir(bpy.context.active_object, nom, mat)


def sphere_basse(nom, loc, echelle, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=1.0,
                                         location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = echelle
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finir(obj, nom, mat)


def vis(nom, loc, rot=(D(90), 0, 0)):
    cylindre(nom, loc, 0.011, 0.009, m['chrome'], rot=rot, sommets=10)


# ---------------------------------------------------------------- coque
# (y, demi-largeur, z quille, z redan, z plat-bord, z pont)
SECTIONS_COQUE = [
    (-1.72, 0.03, 0.20, 0.27, 0.385, 0.405),
    (-1.58, 0.235, 0.015, 0.145, 0.465, 0.495),
    (-1.35, 0.43, -0.17, 0.055, 0.49, 0.515),
    (-1.05, 0.545, -0.29, -0.01, 0.48, 0.50),
    (-0.65, 0.60, -0.34, -0.035, 0.462, 0.485),
    (-0.20, 0.62, -0.355, -0.035, 0.45, 0.47),
    (0.30, 0.62, -0.355, -0.035, 0.45, 0.47),
    (0.80, 0.615, -0.34, -0.025, 0.45, 0.47),
    (1.25, 0.60, -0.32, -0.005, 0.46, 0.48),
    (1.58, 0.56, -0.26, 0.04, 0.47, 0.49),
    (1.72, 0.53, -0.17, 0.085, 0.47, 0.49),
]
# Bandes : fond secondaire, flanc principale, pont carbone (miroir idem)
# Fond + bas de flanc sombres jusqu'à la crease, bande haute principale,
# pont secondaire (pas de grands triangles noirs autour du capot).
BANDES_COQUE = [m['secondaire']] * 5 + [m['principale']] * 2 + \
               [m['secondaire']] * 4 + [m['principale']] * 2 + [m['secondaire']] * 5
loft_profil('Coque',
            [(y, profil_coque(l, q, r, p, pont))
             for (y, l, q, r, p, pont) in SECTIONS_COQUE],
            BANDES_COQUE)

# Lisse de frottement noire sur l'arête de plat-bord + rail de redan
for cote, s in (('G', -1), ('D', 1)):
    chemin('LissePlatBord' + cote,
           [(s * 0.89 * l, y, p + 0.004) for (y, l, q, r, p, pont)
            in SECTIONS_COQUE[1:]], 0.021, m['joint'])
    chemin('RailRedan' + cote,
           [(s * 0.985 * l, y, r + 0.01) for (y, l, q, r, p, pont)
            in SECTIONS_COQUE[1:-1]], 0.014, m['joint'])
    # Filet ambré fin au-dessus du redan, sur le flanc
    chemin('FiletFlanc' + cote,
           [(s * (0.99 * l + 0.002), y, min(r + 0.245, p - 0.045)) for (y, l, q, r, p, pont)
            in SECTIONS_COQUE[2:-2]], 0.008, m['details'])

# Pare-chocs de nez + anneau d'amarrage
boite_eco('PareChocsNez', (0, -1.685, 0.335), (0.30, 0.09, 0.075), m['joint'],
          rot=(D(-24), 0, 0), bevel=0.03)
bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.011,
                                 major_segments=20, minor_segments=8,
                                 location=(0, -1.735, 0.17), rotation=(D(90), 0, 0))
_finir(bpy.context.active_object, 'AnneauAmarrage', m['chrome'])
cylindre('PlatineAmarrage', (0, -1.70, 0.17), 0.032, 0.03, m['metal'],
         rot=(D(90), 0, 0), sommets=14)

# Slashs décoratifs ambrés sur les flancs arrière (plaqués sur le flanc)
for cote, s in (('G', -1), ('D', 1)):
    boite_eco('SlashFlanc' + cote, (s * 0.600, 0.92, 0.30), (0.018, 0.62, 0.065),
              m['details'], rot=(0, D(s * 4), D(s * 7)), bevel=0.007)
    boite_eco('SlashFlancFin' + cote, (s * 0.605, 0.86, 0.255), (0.016, 0.50, 0.028),
              m['blanc'], rot=(0, D(s * 4), D(s * 7)), bevel=0.006)

# ---------------------------------------------------------------- capot avant
def profil_capot(demi_l, z_base, z_top):
    demi = [
        (0.0, z_base - 0.06),
        (0.82 * demi_l, z_base - 0.04),
        (1.00 * demi_l, z_base + 0.035),      # jupe basse
        (0.97 * demi_l, z_base + 0.11),       # flanc capot
        (0.74 * demi_l, z_top - 0.055),       # épaule sculptée
        (0.34 * demi_l, z_top - 0.012),
        (0.0, z_top + 0.012),                 # arête centrale
    ]
    return demi + [(-x, z) for x, z in reversed(demi[1:-1])]


SECTIONS_CAPOT = [
    (-1.58, 0.09, 0.46, 0.525),
    (-1.42, 0.285, 0.465, 0.585),
    (-1.15, 0.40, 0.455, 0.62),
    (-0.85, 0.44, 0.45, 0.645),
    (-0.58, 0.425, 0.46, 0.665),
    (-0.38, 0.365, 0.465, 0.655),
    (-0.26, 0.26, 0.47, 0.615),
]
# jupe noire, flanc secondaire, épaule + dessus principale
BANDES_CAPOT = [m['joint'], m['joint'], m['secondaire'], m['principale'],
                m['secondaire'], m['secondaire'], m['secondaire'],
                m['secondaire'], m['principale'], m['secondaire'],
                m['joint'], m['joint']]
loft_profil('Capot',
            [(y, profil_capot(l, b, t)) for (y, l, b, t) in SECTIONS_CAPOT],
            BANDES_CAPOT)

# Joint périphérique du capot + lignes de carrosserie sur les épaules
for cote, s in (('G', -1), ('D', 1)):
    chemin('JointCapot' + cote,
           [(s * (l + 0.004), y, b + 0.045) for (y, l, b, t) in SECTIONS_CAPOT],
           0.009, m['joint'])
    chemin('CreaseCapot' + cote,
           [(s * 0.74 * l, y, t - 0.048) for (y, l, b, t) in SECTIONS_CAPOT[1:]],
           0.007, m['joint'])
    # Ouïes d'admission : 4 lamelles inclinées dans un renfoncement noir
    boite_eco('RenfoncementOuies' + cote, (s * 0.432, -0.82, 0.545),
              (0.03, 0.42, 0.11), m['joint'], rot=(D(6), D(-s * 10), 0), bevel=0.012)
    for i in range(4):
        boite_eco(f'LamelleOuies{cote}{i}', (s * 0.445, -0.955 + i * 0.09, 0.55),
                  (0.022, 0.055, 0.085), m['carbone'],
                  rot=(D(6), D(-s * 10), D(s * 24)), bevel=0.008)

# Trappe de rangement sur le dessus : cadre joint + loquet + charnières
for cote, s in (('G', -1), ('D', 1)):
    boite_eco('JointTrappe' + cote, (s * 0.185, -0.92, 0.638), (0.014, 0.62, 0.012),
              m['joint'], rot=(D(9), 0, D(-s * 4)), bevel=0.005)
boite_eco('JointTrappeAvant', (0, -1.225, 0.60), (0.33, 0.014, 0.012), m['joint'],
          rot=(D(9), 0, 0), bevel=0.005)
boite_eco('JointTrappeArriere', (0, -0.615, 0.668), (0.39, 0.014, 0.012), m['joint'],
          rot=(D(9), 0, 0), bevel=0.005)
boite_eco('LoquetTrappe', (0, -0.63, 0.678), (0.09, 0.05, 0.02), m['carbone'],
          rot=(D(9), 0, 0), bevel=0.008)
# Bande centrale ambrée + bouchon de réservoir à vis
boite_eco('BandeCapot', (0, -0.95, 0.648), (0.055, 0.85, 0.016), m['details'],
          rot=(D(9.5), 0, 0), bevel=0.007)
cylindre('BouchonReservoir', (0.215, -0.52, 0.668), 0.042, 0.028, m['carbone'],
         rot=(D(-10), 0, D(-14)), sommets=18)
cylindre('BouchonReservoirCentre', (0.222, -0.515, 0.678), 0.024, 0.014, m['metal'],
         rot=(D(-10), 0, D(-14)), sommets=14)

# Phares anguleux à lentille : boîtier, réflecteur, 3 LED, lentille verre
for cote, s in (('G', -1), ('D', 1)):
    rot = (D(-24), D(s * 20), D(-s * 10))
    boite_eco('BoitierPhare' + cote, (s * 0.20, -1.42, 0.535), (0.23, 0.07, 0.09),
              m['joint'], rot=rot, bevel=0.028)
    boite_eco('ReflecteurPhare' + cote, (s * 0.20, -1.448, 0.54), (0.19, 0.03, 0.062),
              m['ecran'], rot=rot, bevel=0.018)
    for i in range(3):
        sphere_basse(f'LEDPhare{cote}{i}',
                     (s * (0.14 + i * 0.06), -1.465 - i * 0.004, 0.543),
                     (0.021, 0.014, 0.021), m['phare'])
    boite_eco('PhareAvant' + cote, (s * 0.20, -1.465, 0.545), (0.195, 0.018, 0.065),
              m['lentille'], rot=rot, bevel=0.016)
    # Feu de position ambré sous le phare
    boite_eco('FeuPosition' + cote, (s * 0.255, -1.405, 0.47), (0.12, 0.03, 0.026),
              m['details'], rot=(D(-18), D(s * 24), D(-s * 10)), bevel=0.01)

# Grille d'admission frontale basse + lamelles
boite_eco('GrilleAvant', (0, -1.53, 0.455), (0.28, 0.05, 0.08), m['joint'],
          rot=(D(-28), 0, 0), bevel=0.02)
for i in range(3):
    boite_eco(f'LamelleGrille{i}', (0, -1.555, 0.432 + i * 0.026), (0.24, 0.016, 0.012),
              m['metal'], rot=(D(-28), 0, 0), bevel=0.004)

# Plaques numéro plaquées sur les flancs avant (noms garage)
for cote, s in (('G', -1), ('D', 1)):
    rot = (0, D(-s * 13), D(-s * 8))
    boite_eco('PlaqueNumero' + cote, (s * 0.535, -1.02, 0.33), (0.022, 0.36, 0.19),
              m['details'], rot=rot, bevel=0.01)
    boite_eco('PlaqueNumeroInsert' + cote, (s * 0.548, -1.02, 0.33), (0.014, 0.30, 0.14),
              m['blanc'], rot=rot, bevel=0.007)
    for i, dy in enumerate((-0.065, 0.04)):
        boite_eco(f'PlaqueNumeroBarre{cote}{i}', (s * 0.557, -1.02 + dy, 0.33),
                  (0.012, 0.042, 0.10), m['joint'], rot=rot, bevel=0.004)
    vis('VisPlaque' + cote + 'A', (s * 0.552, -1.16, 0.395), rot=(0, D(90), 0))
    vis('VisPlaque' + cote + 'B', (s * 0.552, -0.88, 0.265), rot=(0, D(90), 0))

# Rétroviseurs sport : pied, tige, coque anguleuse, miroir teinté
for cote, s in (('G', -1), ('D', 1)):
    cylindre('PiedRetro' + cote, (s * 0.40, -0.60, 0.645), 0.032, 0.025, m['joint'],
             rot=(0, D(s * 18), 0), sommets=14)
    tube('TigeRetro' + cote, (s * 0.41, -0.60, 0.65), (s * 0.50, -0.62, 0.78),
         0.014, m['joint'])
    boite_eco('Retroviseur' + cote, (s * 0.53, -0.62, 0.80), (0.155, 0.045, 0.095),
              m['carbone'], rot=(D(-6), D(s * 16), D(-s * 5)), bevel=0.026)
    boite_eco('Miroir' + cote, (s * 0.53, -0.592, 0.80), (0.128, 0.014, 0.072),
              m['lentille'], rot=(D(-6), D(s * 16), D(-s * 5)), bevel=0.01)

# ---------------------------------------------------------------- repose-pieds
for cote, s in (('G', -1), ('D', 1)):
    # Bac enfoncé noir, panneau intérieur incliné, lèvre extérieure peinte
    boite_eco('ReposePieds' + cote, (s * 0.435, 0.48, 0.40), (0.345, 1.66, 0.045),
              m['caoutchouc'], bevel=0.018)
    boite_eco('PanneauLateral' + cote, (s * 0.278, 0.48, 0.49), (0.045, 1.30, 0.22),
              m['carbone'], rot=(0, D(s * 13), 0), bevel=0.018)
    boite_eco('Genouillere' + cote, (s * 0.30, -0.02, 0.52), (0.035, 0.34, 0.20),
              m['caoutchouc'], rot=(0, D(s * 13), 0), bevel=0.03)
    boite_eco('BordReposePieds' + cote, (s * 0.60, 0.48, 0.445), (0.055, 1.55, 0.07),
              m['principale'], bevel=0.022)
    # Cale-pied avant incliné strié
    boite_eco('CalePied' + cote, (s * 0.435, -0.38, 0.465), (0.32, 0.26, 0.045),
              m['caoutchouc'], rot=(D(40), 0, 0), bevel=0.018)
    for i in range(3):
        boite_eco(f'StrieCale{cote}{i}',
                  (s * 0.435, -0.45 + i * 0.07, 0.44 + i * 0.058),
                  (0.28, 0.03, 0.018), m['joint'], rot=(D(40), 0, 0), bevel=0.006)
    # Picots antidérapants : grille 3 x 10 + plateforme arrière
    for rang in range(10):
        for col in range(3):
            cylindre(f'Picot{cote}{rang}_{col}',
                     (s * (0.345 + col * 0.09), -0.22 + rang * 0.155, 0.428),
                     0.013, 0.014, m['joint'], sommets=8)
    for rang in range(3):
        for col in range(3):
            cylindre(f'PicotArriere{cote}{rang}_{col}',
                     (s * (0.345 + col * 0.09), 1.38 + rang * 0.14, 0.428),
                     0.013, 0.014, m['joint'], sommets=8)
    # Rainures longitudinales entre les picots
    for col in range(2):
        boite_eco(f'Rainure{cote}{col}', (s * (0.39 + col * 0.09), 0.48, 0.424),
                  (0.018, 1.5, 0.008), m['joint'], bevel=0.003)
    vis('VisReposePieds' + cote + 'A', (s * 0.56, -0.28, 0.428), rot=(0, 0, 0))
    vis('VisReposePieds' + cote + 'B', (s * 0.56, 1.24, 0.428), rot=(0, 0, 0))

# ---------------------------------------------------------------- selle étagée
def profil_selle(demi_l, z_base, z_top):
    demi = [
        (0.0, z_base - 0.05),
        (0.85 * demi_l, z_base - 0.03),
        (1.00 * demi_l, z_base + 0.05),
        (0.98 * demi_l, z_top - 0.085),       # flanc de selle
        (0.80 * demi_l, z_top - 0.018),       # bourrelet latéral
        (0.38 * demi_l, z_top + 0.004),
        (0.0, z_top - 0.014),                 # creux central
    ]
    return demi + [(-x, z) for x, z in reversed(demi[1:-1])]


SECTIONS_SELLE = [
    (-0.36, 0.07, 0.50, 0.565),
    (-0.20, 0.185, 0.47, 0.615),
    (0.05, 0.24, 0.46, 0.64),
    (0.38, 0.255, 0.46, 0.645),
    (0.68, 0.255, 0.46, 0.66),
    (0.80, 0.26, 0.46, 0.715),                # marche passager
    (1.10, 0.27, 0.46, 0.728),
    (1.40, 0.25, 0.46, 0.712),
    (1.62, 0.205, 0.47, 0.678),
    (1.70, 0.13, 0.49, 0.635),
]
BANDES_SELLE = [m['joint'], m['joint'], m['cuirNoir'], m['cuirNoir'],
                m['cuirNoir'], m['cuirNoir'], m['cuirNoir'], m['cuirNoir'],
                m['cuirNoir'], m['joint'], m['joint']]
# 12 points de profil -> 12 bandes ; ajuster si besoin
BANDES_SELLE = (BANDES_SELLE + [m['cuirNoir']])[:12]
loft_profil('Selle',
            [(y, profil_selle(l, b, t)) for (y, l, b, t) in SECTIONS_SELLE],
            BANDES_SELLE)
# Base de selle peinte + inserts latéraux ambrés
for cote, s in (('G', -1), ('D', 1)):
    boite_eco('BaseSelle' + cote, (s * 0.262, 0.62, 0.50), (0.03, 1.55, 0.10),
              m['carbone'], rot=(0, D(s * 10), 0), bevel=0.014)
    boite_eco('InsertSelle' + cote, (s * 0.272, 1.12, 0.625), (0.022, 0.55, 0.035),
              m['details'], rot=(0, D(s * 14), D(s * 3)), bevel=0.01)
    # Surpiqûres en pointillés le long du bourrelet
    for i in range(13):
        y = -0.08 + i * 0.125
        z = 0.626 if y < 0.72 else (0.662 if y < 0.86 else 0.716)
        if y > 1.5:
            z = 0.694
        boite_eco(f'Surpiqure{cote}{i}', (s * 0.195, y, z), (0.008, 0.032, 0.006),
                  m['details'], bevel=0.003)
# Couture transversale à la marche + sangle passager
chemin('CoutureMarche', [(-0.20, 0.755, 0.688), (-0.10, 0.745, 0.70),
                         (0.0, 0.74, 0.695), (0.10, 0.745, 0.70),
                         (0.20, 0.755, 0.688)], 0.007, m['details'])
boite_eco('SangleSelle', (0, 1.02, 0.735), (0.30, 0.055, 0.016), m['joint'],
          bevel=0.007)

# ---------------------------------------------------------------- direction
# Colonne inclinée : fût carbone + carénage anguleux sculpté (pas d'œuf)
cylindre('ColonneDirection', (0, -0.475, 0.80), 0.045, 0.55, m['carbone'],
         rot=(D(-17), 0, 0), sommets=16)
boite_eco('CarenageColonne', (0, -0.50, 0.76), (0.24, 0.20, 0.42), m['secondaire'],
          rot=(D(-17), 0, 0), bevel=0.055)
boite_eco('FaceColonne', (0, -0.575, 0.78), (0.16, 0.05, 0.34), m['carbone'],
          rot=(D(-17), 0, 0), bevel=0.03)
boite_eco('CreaseColonne', (0, -0.605, 0.78), (0.035, 0.02, 0.30), m['details'],
          rot=(D(-17), 0, 0), bevel=0.008)
for cote, s in (('G', -1), ('D', 1)):
    boite_eco('OuiesColonne' + cote, (s * 0.125, -0.50, 0.72), (0.02, 0.12, 0.16),
              m['joint'], rot=(D(-17), D(s * 8), 0), bevel=0.01)
# Soufflet caoutchouc à la base de la colonne
cone('SouffletColonne', (0, -0.42, 0.585), 0.13, 0.085, 0.10, m['caoutchouc'],
     rot=(D(-17), 0, 0), sommets=18)

# Console supérieure : écran LCD sous lentille, boutons, voyant
boite_eco('Console', (0, -0.44, 0.985), (0.27, 0.22, 0.11), m['joint'],
          rot=(D(-20), 0, 0), bevel=0.04)
boite_eco('EcranConsole', (0, -0.415, 1.032), (0.19, 0.13, 0.018), m['ecran'],
          rot=(D(-52), 0, 0), bevel=0.012)
boite_eco('LentilleConsole', (0, -0.408, 1.040), (0.20, 0.14, 0.008), m['lentille'],
          rot=(D(-52), 0, 0), bevel=0.01)
for i, (dx, mat) in enumerate(((-0.075, m['feuRouge']), (0.0, m['details']),
                               (0.075, m['metal']))):
    cylindre(f'BoutonConsole{i}', (dx, -0.345, 0.985), 0.016, 0.016, mat,
             rot=(D(-52), 0, 0), sommets=12)

# Guidon cintré : pontets, barre, poignées striées, leviers, câbles
for cote, s in (('G', -1), ('D', 1)):
    boite_eco('PontetGuidon' + cote, (s * 0.055, -0.435, 1.045), (0.045, 0.06, 0.07),
              m['metal'], rot=(D(-14), 0, 0), bevel=0.012)
    vis('VisPontet' + cote, (s * 0.055, -0.415, 1.082), rot=(D(-14), 0, 0))
tube('GuidonCentre', (-0.16, -0.44, 1.075), (0.16, -0.44, 1.075), 0.021, m['metal'], 12)
POIGNEES = {}
for cote, s in (('G', -1), ('D', 1)):
    tube('GuidonCintre' + cote, (s * 0.15, -0.44, 1.075), (s * 0.255, -0.425, 1.075),
         0.020, m['metal'], 12)
    # Poignée caoutchouc inclinée vers l'arrière, main au milieu
    a = Vector((s * 0.25, -0.427, 1.075))
    b = Vector((s * 0.405, -0.345, 1.075))
    tube('Poignee' + cote, tuple(a), tuple(b), 0.034, m['caoutchouc'], 16)
    # Stries : anneaux rapprochés sur la poignée
    for i in range(6):
        p = a.lerp(b, 0.14 + i * 0.145)
        q = a.lerp(b, 0.14 + i * 0.145 + 0.045)
        tube(f'StriePoignee{cote}{i}', tuple(p), tuple(q), 0.0375, m['joint'], 14)
    # Collerette intérieure + embout ambré
    tube('CollerettePoignee' + cote, tuple(a.lerp(b, -0.02)), tuple(a.lerp(b, 0.05)),
         0.047, m['joint'], 16)
    tube('EmboutGuidon' + cote, tuple(b), tuple(a.lerp(b, 1.10)), 0.036,
         m['details'], 14)
    POIGNEES[cote] = tuple(a.lerp(b, 0.55))
    # Levier (frein à gauche, inverseur à droite) sous la poignée
    boite_eco('Levier' + cote, (s * 0.30, -0.375, 1.012), (0.028, 0.15, 0.016),
              m['metal'], rot=(D(18), 0, D(-s * 28)), bevel=0.006)
    cylindre('PivotLevier' + cote, (s * 0.265, -0.415, 1.045), 0.020, 0.035,
             m['joint'], rot=(0, D(90), 0), sommets=12)
    # Câble qui descend le long de la colonne
    chemin('Cable' + cote,
           [(s * 0.24, -0.42, 1.05), (s * 0.13, -0.40, 0.94),
            (s * 0.09, -0.42, 0.78), (s * 0.07, -0.40, 0.62)],
           0.008, m['joint'])
# Mousse de guidon centrale + bande ambrée + bouton d'arrêt rouge
boite_eco('MousseGuidon', (0, -0.44, 1.075), (0.24, 0.10, 0.115), m['joint'],
          bevel=0.04)
boite_eco('BandeMousseGuidon', (0, -0.495, 1.075), (0.17, 0.018, 0.045),
          m['details'], bevel=0.007)
cylindre('BoutonArret', (0.185, -0.405, 1.095), 0.018, 0.02, m['feuRouge'],
         rot=(D(-30), 0, 0), sommets=12)
# Gâchette d'accélérateur sous la poignée droite
boite_eco('Gachette', (0.315, -0.36, 1.018), (0.032, 0.10, 0.018), m['details'],
          rot=(D(28), 0, D(-24)), bevel=0.007)

# Compteur rond sur support, cerclage chrome, cadran, aiguille, lentille
tube('SupportCompteur', (0, -0.44, 1.06), (0, -0.42, 1.15), 0.016, m['joint'], 10)
cylindre('Compteur', (0, -0.415, 1.175), 0.088, 0.045, m['joint'],
         rot=(D(-58), 0, 0), sommets=24)
cylindre('CerclageCompteur', (0, -0.402, 1.188), 0.084, 0.018, m['chrome'],
         rot=(D(-58), 0, 0), sommets=24)
cylindre('CadranCompteur', (0, -0.397, 1.192), 0.070, 0.010, m['ecran'],
         rot=(D(-58), 0, 0), sommets=24)
for i in range(7):  # graduations du cadran
    ang = D(-120 + i * 40)
    boite_eco(f'Graduation{i}',
              (math.sin(ang) * 0.052, -0.391 - math.cos(ang) * 0.012,
               1.198 + math.cos(ang) * 0.030),
              (0.007, 0.006, 0.016), m['blanc'], rot=(D(-58), 0, -ang), bevel=0.002)
boite_eco('AiguilleCompteur', (0.016, -0.389, 1.204), (0.010, 0.010, 0.05),
          m['feuRouge'], rot=(D(-58), 0, D(-38)), bevel=0.003)
cylindre('VerreCompteur', (0, -0.390, 1.198), 0.072, 0.006, m['lentille'],
         rot=(D(-58), 0, 0), sommets=24)

# ---------------------------------------------------------------- arrière
# Panneau de tableau arrière noir + feu arrière à lentille + réflecteurs
boite_eco('TableauArriere', (0, 1.705, 0.30), (0.78, 0.045, 0.34), m['joint'],
          bevel=0.03)
boite_eco('FeuArriere', (0, 1.735, 0.435), (0.34, 0.03, 0.07), m['feuRouge'],
          bevel=0.02)
boite_eco('LentilleFeuArriere', (0, 1.752, 0.435), (0.35, 0.012, 0.075),
          m['feuRouge'], bevel=0.018)
for cote, s in (('G', -1), ('D', 1)):
    boite_eco('ReflecteurArriere' + cote, (s * 0.36, 1.73, 0.36), (0.12, 0.025, 0.045),
              m['feuRouge'], bevel=0.012)
    cylindre('BouchonVidange' + cote, (s * 0.34, 1.735, 0.13), 0.028, 0.025,
             m['chrome'], rot=(D(90), 0, 0), sommets=14)
    vis('VisTableau' + cote, (s * 0.44, 1.735, 0.42))

# Tuyère de jet : corps métallique conique, tuyère orientable, stator, casquette
cone('CorpsTuyere', (0, 1.72, 0.17), 0.165, 0.145, 0.16, m['metal'],
     rot=(D(90), 0, 0), sommets=28)
cylindre('BrideTuyere', (0, 1.665, 0.17), 0.175, 0.035, m['carbone'],
         rot=(D(90), 0, 0), sommets=28)
for i in range(6):  # boulons de bride
    ang = i / 6 * math.tau
    vis(f'BoulonTuyere{i}', (math.cos(ang) * 0.152, 1.685, 0.17 + math.sin(ang) * 0.152))
cone('TuyereOrientable', (0, 1.845, 0.17), 0.148, 0.128, 0.13, m['secondaire'],
     rot=(D(-90), 0, 0), sommets=28)
cylindre('AnneauTuyere', (0, 1.905, 0.17), 0.130, 0.028, m['metal'],
         rot=(D(90), 0, 0), sommets=28)
cylindre('BuseJet', (0, 1.905, 0.17), 0.112, 0.035, m['joint'],
         rot=(D(90), 0, 0), sommets=24)
cone('ConeStator', (0, 1.895, 0.17), 0.045, 0.012, 0.09, m['metal'],
     rot=(D(-90), 0, 0), sommets=18)
for i in range(5):  # ailettes du stator visibles dans la buse
    ang = i / 5 * math.tau + 0.3
    boite_eco(f'AiletteStator{i}',
              (math.cos(ang) * 0.072, 1.90, 0.17 + math.sin(ang) * 0.072),
              (0.075, 0.02, 0.012), m['metal'], rot=(0, 0, ang), bevel=0.004)
# Casquette de marche arrière relevée + bras + axe
boite_eco('CasquetteMarcheArriere', (0, 1.83, 0.365), (0.31, 0.24, 0.045),
          m['secondaire'], rot=(D(30), 0, 0), bevel=0.02)
boite_eco('RenfortCasquette', (0, 1.80, 0.39), (0.10, 0.18, 0.03), m['carbone'],
          rot=(D(30), 0, 0), bevel=0.012)
cylindre('AxeTuyere', (0, 1.72, 0.345), 0.026, 0.34, m['metal'],
         rot=(0, D(90), 0), sommets=14)
for cote, s in (('G', -1), ('D', 1)):
    tube('BrasCasquette' + cote, (s * 0.15, 1.72, 0.345), (s * 0.15, 1.86, 0.33),
         0.016, m['metal'], 10)
    # Sponson arrière anguleux + volet de trim
    boite_eco('Sponson' + cote, (s * 0.565, 1.40, 0.055), (0.075, 0.46, 0.13),
              m['carbone'], rot=(D(-6), D(s * 8), D(s * 6)), bevel=0.028)
    boite_eco('VoletTrim' + cote, (s * 0.37, 1.66, -0.10), (0.24, 0.30, 0.024),
              m['carbone'], rot=(D(-5), 0, D(s * 3)), bevel=0.01)
    cylindre('TaquetArriere' + cote, (s * 0.43, 1.58, 0.475), 0.018, 0.15,
             m['chrome'], rot=(0, D(90), 0), sommets=12)
    cylindre('PiedTaquet' + cote, (s * 0.43, 1.58, 0.455), 0.032, 0.025,
             m['joint'], sommets=12)
# Plaque de ride + grille d'admission sous la poupe
boite_eco('PlaqueRide', (0, 1.56, -0.205), (0.46, 0.66, 0.028), m['metal'],
          rot=(D(-4), 0, 0), bevel=0.012)
boite_eco('GrilleAdmission', (0, 1.18, -0.325), (0.34, 0.55, 0.03), m['joint'],
          rot=(D(3), 0, 0), bevel=0.012)
for i in range(5):
    boite_eco(f'BarreauAdmission{i}', (-0.128 + i * 0.064, 1.18, -0.345),
              (0.028, 0.50, 0.018), m['metal'], rot=(D(3), 0, 0), bevel=0.006)

# Poignée passager tubulaire cintrée + montants
chemin('PoigneePassager', [(-0.23, 1.70, 0.60), (-0.23, 1.78, 0.685),
                           (0.23, 1.78, 0.685), (0.23, 1.70, 0.60)],
       0.024, m['joint'], 12)
for cote, s in (('G', -1), ('D', 1)):
    cylindre('EmbasePoignee' + cote, (s * 0.23, 1.70, 0.585), 0.04, 0.035,
             m['carbone'], sommets=14)

# ---------------------------------------------------------------- pilote
# Combinaison sombre (pas le t-shirt turquoise), casque intégral,
# mains EXACTEMENT sur les poignées, pieds sur les picots (sole z=0,435).
mats_pilote = dict(m)
mats_pilote['vetement'] = m['combinaison']
mats_pilote['pantalon'] = m['combinaison']
personne('Pilote', mats_pilote,
         siege=(0, 0.16, 0.605),
         mains=(POIGNEES['G'], POIGNEES['D']),
         pieds=((-0.435, -0.16, 0.435), (0.435, -0.16, 0.435)),
         couleur_gilet=materiau('GiletOrange', (0.62, 0.11, 0.004), 0.0, 0.6),
         casquette=False, casque=True)
# Avant-bras en combinaison (personne() les fait en peau), cheveux et
# lunettes retirés : le casque intégral les couvrirait en les laissant
# dépasser à l'arrière.
for obj in list(bpy.data.objects):
    if obj.name.startswith('Pilote_AvantBras') and obj.type == 'MESH':
        obj.data.materials.clear()
        obj.data.materials.append(m['combinaison'])
    if obj.name in ('Pilote_Cheveux', 'Pilote_Lunettes'):
        bpy.data.objects.remove(obj, do_unlink=True)
# Sangles et bande réfléchissante au dos du gilet (casse le panneau uni)
for sx in (-0.085, 0.085):
    boite_eco('SangleDosGilet', (sx, 0.348, 0.965), (0.045, 0.02, 0.42),
              m['joint'], rot=(D(10), 0, 0), bevel=0.008)
boite_eco('BandeDosGilet', (0, 0.352, 1.06), (0.31, 0.018, 0.045),
          m['giletBande'], rot=(D(10), 0, 0), bevel=0.008)
boite_eco('CeintureDosGilet', (0, 0.345, 0.775), (0.31, 0.02, 0.055),
          m['joint'], rot=(D(10), 0, 0), bevel=0.008)
# Gants noirs enveloppant les poignées + bottillons sur les chaussures
for cote, s in (('G', -1), ('D', 1)):
    p = POIGNEES[cote]
    sphere_basse('Gant' + cote, p, (0.062, 0.072, 0.052), m['gant'],
                 rot=(0, 0, D(-s * 28)))
    boite_eco('Bottillon' + cote, (s * 0.435, -0.19, 0.475), (0.115, 0.28, 0.085),
              m['gant'], bevel=0.032)
    boite_eco('Semelle' + cote, (s * 0.435, -0.19, 0.44), (0.12, 0.29, 0.025),
              m['joint'], bevel=0.01)

# Décimation du pilote : les sphères/segments de commun.py sont très
# denses (~950 tris par sphère) ; 0,42 garde la silhouette, libère le budget.
for obj in list(bpy.data.objects):
    if obj.name.startswith('Pilote') and obj.type == 'MESH':
        mod = obj.modifiers.new('decim', 'DECIMATE')
        mod.ratio = 0.42
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

exporter_glb('jet-ski.glb')
if os.environ.get('MV_RENDUS', '1') != '0':
    rendre_vues('blender-jetski', distance=6.2, hauteur_cible=0.55)
