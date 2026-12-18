"""MARÉE VIVE : hydrofoil de course (vedette du jeu), design 100 % original.

Passe réalisme (2026-12-12) : coque tendue à redan net (profil en V,
flancs quasi verticaux, nez fin et long) inspirée de l'image du menu
argent / bleu profond / corail, verrière teintée fuselée, foils en
profil d'aile effilé, détails fins (phares LED à lentilles, grilles à
lamelles, vis, essuie-glace, rétroviseurs, hélice 4 pales).
Réalisme stylisé haut de gamme, pas du photoréalisme AAA.

Longueur 7,6 m, largeur coque 1,92 m. Nez vers -Y, z=0 flottaison.
Matériaux garage : PeinturePrincipale (bandes corail), PeintureSecondaire
(bas de coque bleu profond), Details (accents) ; l'argent est fixe.
Produit assets/modeles/hydrofoil.glb + rendus evidence/vehicules/.
MV_RENDUS=0 pour sauter les rendus (itérations rapides).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from commun import (boite, compter_triangles, cylindre, exporter_glb,
                    materiau, materiaux_base, personne, rendre_vues, segment,
                    sphere, tore, vider_scene)

vider_scene()
m = materiaux_base()
R = math.radians

# Matériaux propres à l'hydrofoil (palette de l'image du menu).
m['secondaire'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.003, 0.028, 0.065, 1.0)
argent = materiau('ArgentPeinture', (0.34, 0.38, 0.44), 0.88, 0.26, vernis=1.0)
argent_sombre = materiau('ArgentSombre', (0.30, 0.34, 0.39), 0.85, 0.32, vernis=0.8)
verre_teinte = materiau('VerreTeinte', (0.04, 0.10, 0.16), 0.15, 0.05, alpha=0.40)
led = materiau('PhareLED', (0.95, 0.97, 1.0), 0.0, 0.18)
try:  # Émission douce des LED (rendu Blender ; le jeu garde le PBR de base)
    bsdf = led.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Emission Color'].default_value = (0.9, 0.95, 1.0, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 1.6
except Exception:
    pass


# ------------------------------------------------------------ mesh helpers
def _finir_mesh(nom, verts, faces, mat, angle_vif=32.0):
    mesh = bpy.data.meshes.new(nom)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nom, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = True
    if angle_vif:  # arêtes nettes (redan, joints) + courbes lisses
        mod = obj.modifiers.new('aretes', 'EDGE_SPLIT')
        mod.split_angle = R(angle_vif)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def ruban(nom, points, mat):
    """Surface entre deux rangées de points [(bas, haut), ...]."""
    verts, faces = [], []
    for bas, haut in points:
        verts += [bas, haut]
    for i in range(len(points) - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2
        faces.append((a, b, c, d))
    return _finir_mesh(nom, verts, faces, mat, angle_vif=0)


def profil_aile(u, epaisseur):
    """Demi-épaisseur NACA symétrique à l'abscisse u (0=nez, 1=fuite)."""
    return 5 * epaisseur * (0.2969 * math.sqrt(max(u, 0.0)) - 0.126 * u
                            - 0.3516 * u * u + 0.2843 * u ** 3
                            - 0.1036 * u ** 4)


def aile(nom, centre, envergure, corde_racine, corde_bout, epaisseur, mat,
         fleche=0.10, diedre=0.05, incidence=0.0):
    """Aile horizontale effilée, profil NACA, bouts arrondis par sections."""
    cx, cy, cz = centre
    sections = []
    for fx in (-1.0, -0.72, -0.38, 0.0, 0.38, 0.72, 1.0):
        corde = corde_racine + (corde_bout - corde_racine) * abs(fx)
        x = cx + fx * envergure / 2
        y0 = cy - corde / 2 + fleche * abs(fx)          # bord d'attaque
        z0 = cz + diedre * abs(fx)
        boucle = []
        us = [0.0, 0.08, 0.2, 0.35, 0.55, 0.75, 0.92, 1.0]
        for u in us:                                     # extrados
            boucle.append((x, y0 + u * corde,
                           z0 + profil_aile(u, epaisseur) * corde
                           - incidence * (u - 0.3) * corde))
        for u in reversed(us[1:-1]):                     # intrados
            boucle.append((x, y0 + u * corde,
                           z0 - profil_aile(u, epaisseur) * corde
                           - incidence * (u - 0.3) * corde))
        sections.append(boucle)
    verts, faces = [], []
    for boucle in sections:
        verts += boucle
    n = len(sections[0])
    for s in range(len(sections) - 1):
        for i in range(n):
            faces.append((s * n + i, s * n + (i + 1) % n,
                          (s + 1) * n + (i + 1) % n, (s + 1) * n + i))
    for s, inv in ((0, True), (len(sections) - 1, False)):
        boucle = sections[s]
        centre_i = len(verts)
        verts.append(tuple(sum(p[k] for p in boucle) / n for k in range(3)))
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            faces.append((centre_i, b, a) if inv else (centre_i, a, b))
    return _finir_mesh(nom, verts, faces, mat)


def mat_foil(nom, y_haut, y_bas, z_haut, z_bas, corde, epaisseur, mat):
    """Mât vertical en profil d'aile (corde selon Y, épaisseur selon X)."""
    sections = []
    for fz in (0.0, 0.5, 1.0):
        z = z_bas + (z_haut - z_bas) * fz
        yc = y_bas + (y_haut - y_bas) * fz
        c = corde * (1.0 - 0.18 * fz)
        boucle = []
        us = [0.0, 0.1, 0.25, 0.45, 0.7, 0.9, 1.0]
        for u in us:
            boucle.append((profil_aile(u, epaisseur) * c,
                           yc - c / 2 + u * c, z))
        for u in reversed(us[1:-1]):
            boucle.append((-profil_aile(u, epaisseur) * c,
                           yc - c / 2 + u * c, z))
        sections.append(boucle)
    verts, faces = [], []
    for boucle in sections:
        verts += boucle
    n = len(sections[0])
    for s in range(len(sections) - 1):
        for i in range(n):
            faces.append((s * n + i, (s + 1) * n + i,
                          (s + 1) * n + (i + 1) % n, s * n + (i + 1) % n))
    for s, inv in ((0, False), (len(sections) - 1, True)):
        boucle = sections[s]
        centre_i = len(verts)
        verts.append(tuple(sum(p[k] for p in boucle) / n for k in range(3)))
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            faces.append((centre_i, b, a) if inv else (centre_i, a, b))
    return _finir_mesh(nom, verts, faces, mat)


def vis(nom, loc, rot=(0, 0, 0), rayon=0.013):
    cylindre(nom, loc, rayon, 0.010, m['metal'], rot=rot, sommets=10)


# ------------------------------------------------------------------- coque
# Stations (y, demi-largeur, z pont, z redan, z quille) : nez fin et long,
# flancs tendus, redan net, V profond qui se relève à l'étrave.
stations = [
    (-3.80, 0.020, 0.50, 0.43, 0.40),
    (-3.55, 0.165, 0.545, 0.33, 0.20),
    (-3.15, 0.345, 0.580, 0.215, 0.01),
    (-2.65, 0.525, 0.610, 0.125, -0.125),
    (-2.05, 0.705, 0.640, 0.055, -0.205),
    (-1.40, 0.835, 0.660, 0.010, -0.255),
    (-0.70, 0.910, 0.680, -0.010, -0.280),
    (0.00, 0.950, 0.690, -0.020, -0.290),
    (0.80, 0.960, 0.700, -0.020, -0.290),
    (1.60, 0.950, 0.710, -0.010, -0.270),
    (2.40, 0.920, 0.720, 0.010, -0.220),
    (3.10, 0.880, 0.730, 0.040, -0.140),
    (3.80, 0.820, 0.740, 0.080, -0.020),
]


def demi_profil(st):
    """Demi-section du pont à la quille : (facteur x, z)."""
    y, dl, zp, zr, zq = st
    return [
        (0.00, zp + 0.038),
        (0.40, zp + 0.030),
        (0.70, zp + 0.012),
        (0.89, zp - 0.028),
        (0.985, (zp + zr) / 2 + 0.055),
        (1.00, zr + 0.050),
        (0.985, zr),                              # redan net
        (0.80, zr - (zr - zq) * 0.45),
        (0.52, zq + (zr - zq) * 0.30),
        (0.26, zq + (zr - zq) * 0.07),
        (0.00, zq),
    ]


def boucle_coque(st, ecart=0.0):
    y, dl, zp, zr, zq = st
    demi = demi_profil(st)
    pts = [(fx * (dl + ecart), y, z) for fx, z in demi]
    pts += [(-fx * (dl + ecart), y, z) for fx, z in reversed(demi[1:-1])]
    return pts


verts, faces = [], []
boucles = [boucle_coque(st) for st in stations]
for boucle in boucles:
    verts += boucle
n = len(boucles[0])
for s in range(len(boucles) - 1):
    for i in range(n):
        faces.append((s * n + i, s * n + (i + 1) % n,
                      (s + 1) * n + (i + 1) % n, (s + 1) * n + i))
for s, inv in ((0, True), (len(boucles) - 1, False)):   # étrave + tableau
    boucle = boucles[s]
    centre_i = len(verts)
    verts.append(tuple(sum(p[k] for p in boucle) / n for k in range(3)))
    for i in range(n):
        a, b = s * n + i, s * n + (i + 1) % n
        faces.append((centre_i, b, a) if inv else (centre_i, a, b))
_finir_mesh('Coque', verts, faces, argent)

# Bas de coque bleu profond : du redan à la quille, légèrement en saillie.
for cote, s in (('G', -1), ('D', 1)):
    pts = []
    for st in stations:
        y, dl, zp, zr, zq = st
        demi = demi_profil(st)[5:]                # du flanc bas à la quille
        pts.append([(s * fx * (dl + 0.010), y, z - 0.004) for fx, z in demi])
    v2, f2 = [], []
    for rang in pts:
        v2 += rang
    n2 = len(pts[0])
    for i in range(len(pts) - 1):
        for j in range(n2 - 1):
            a, b = i * n2 + j, i * n2 + j + 1
            c, d = (i + 1) * n2 + j + 1, (i + 1) * n2 + j
            f2.append((a, b, c, d) if s > 0 else (a, d, c, b))
    _finir_mesh('BasCoque' + cote, v2, f2, m['secondaire'])

# Bande corail qui remonte le flanc + fin liseré bleu au-dessus (menu).
for cote, s in (('G', -1), ('D', 1)):
    corail, panneau = [], []
    for (y, dl, zp, zr, zq) in stations:
        t = (y + 3.80) / 7.60
        zc = 0.285 + 0.215 * t * t               # swoosh montant
        x = s * (dl * 0.997 + 0.013)
        corail.append(((x, y, zc), (x, y, zc + 0.042)))
        panneau.append(((s * (dl * 0.99 + 0.010), y, zr + 0.03), (x, y, zc)))
    ruban('BandeCorail' + cote, corail, m['principale'])
    ruban('PanneauFlanc' + cote, panneau, m['secondaire'])

# Ligne de carrosserie : pli fin le long du flanc, du nez à la poupe.
for cote, s in (('G', -1), ('D', 1)):
    pli = []
    for (y, dl, zp, zr, zq) in stations[1:]:
        x = s * (dl * 0.99 + 0.008)
        pli.append(((x, y, zp - 0.155), (x, y, zp - 0.138)))
    ruban('PliFlanc' + cote, pli, argent_sombre)

# ------------------------------------------------------------- pont avant
# Épine carbone centrale + filets corail qui convergent vers l'étrave.
def bande_pont(nom, x_centre, demi_larg, mat, y_debut=-3.45, y_fin=-0.80):
    pts = []
    for (y, dl, zp, zr, zq) in stations:
        if y < y_debut - 0.01 or y > y_fin + 0.01:
            continue
        f = min(1.0, max(0.12, dl / 0.95))
        z = zp + 0.045
        pts.append(((x_centre * f - demi_larg * f, y, z),
                    (x_centre * f + demi_larg * f, y, z)))
    ruban(nom, pts, mat)


bande_pont('EpinePont', 0.0, 0.085, m['carbone'])
for cote, s in (('G', -1), ('D', 1)):
    bande_pont('FiletPont' + cote, s * 0.155, 0.026, m['principale'])

# Joints de panneaux du pont + trappe avant avec vis.
for i, (yj, zj, lj) in enumerate([(-2.65, 0.628, 0.72), (-1.85, 0.662, 1.02),
                                  (-1.05, 0.688, 1.20)]):
    boite(f'JointPont{i}', (0, yj, zj), (lj, 0.022, 0.010), m['noir'],
          bevel=0.004)
boite('TrappeAvant', (0, -2.25, 0.652), (0.52, 0.62, 0.018), argent_sombre,
      rot=(R(2.2), 0, 0), bevel=0.03)
for sx in (-0.21, 0.21):
    for sy in (-2.50, -2.00):
        vis('VisTrappe', (sx, sy, 0.668 + (sy + 2.25) * -0.038))

# Ouïes latérales du pont avant (fentes noires du menu) + lamelles.
for cote, s in (('G', -1), ('D', 1)):
    boite('OuiesPont' + cote, (s * 0.47, -1.95, 0.655), (0.16, 0.58, 0.018),
          m['noir'], rot=(R(2), 0, R(-s * 6)), bevel=0.01)
    for i in range(3):
        boite(f'LamellePont{cote}{i}', (s * 0.47, -2.12 + i * 0.17, 0.666),
              (0.13, 0.045, 0.012), m['metal'], rot=(R(2), 0, R(-s * 6)),
              bevel=0.004)

# Phares LED affleurants : boîtier noir, lentilles verre, réflecteur chrome.
for cote, s in (('G', -1), ('D', 1)):
    boite('BoitierPhare' + cote, (s * 0.375, -3.02, 0.435),
          (0.30, 0.10, 0.11), m['noir'], rot=(0, R(s * 32), 0), bevel=0.035)
    for i, dx in enumerate((-0.075, 0.0, 0.075)):
        lx = s * 0.375 + dx * math.cos(R(32))
        ly = -3.075 + abs(dx) * 0.55 * (1 if dx * s > 0 else -1) * 0.0 \
            - dx * s * math.sin(R(32))
        cylindre(f'Reflecteur{cote}{i}', (lx, ly, 0.435), 0.034, 0.03,
                 m['chrome'], rot=(R(90), 0, R(-s * 32)), sommets=16)
        sphere(f'Lentille{cote}{i}', (lx - s * 0.004, ly - 0.018, 0.435),
               (0.030, 0.020, 0.030), led)
    boite('FeuJour' + cote, (s * 0.40, -3.04, 0.355), (0.30, 0.030, 0.022),
          led, rot=(0, R(s * 32), 0), bevel=0.008)

# Taquets, bouchon de réservoir, feux de navigation.
for cote, s in (('G', -1), ('D', 1)):
    for yj, zj in ((-2.9, 0.60), (3.35, 0.755)):
        segment(f'Taquet{cote}', (s * 0.62 if yj < 0 else s * 0.70, yj - 0.09, zj),
                (s * 0.62 if yj < 0 else s * 0.70, yj + 0.09, zj), 0.016,
                m['chrome'])
cylindre('BouchonReservoir', (-0.52, -0.95, 0.70), 0.055, 0.018, m['chrome'],
         sommets=20)
vert = materiau('FeuVert', (0.05, 0.65, 0.25), 0.1, 0.25)
sphere('FeuNavG', (-0.83, -1.55, 0.60), (0.030, 0.055, 0.030), m['feuRouge'])
sphere('FeuNavD', (0.83, -1.55, 0.60), (0.030, 0.055, 0.030), vert)

# Plaques numéro de course sur les flancs arrière + cadre + vis.
for cote, s in (('G', -1), ('D', 1)):
    boite('CadrePlaque' + cote, (s * 0.945, 1.55, 0.36), (0.030, 0.56, 0.38),
          m['carbone'], rot=(0, R(s * 5), 0), bevel=0.012)
    boite('PlaqueNumero' + cote, (s * 0.958, 1.55, 0.36), (0.022, 0.50, 0.32),
          m['blanc'], rot=(0, R(s * 5), 0), bevel=0.010)
    for dy in (-0.20, 0.20):
        for dz in (-0.11, 0.11):
            vis('VisPlaque', (s * 0.974, 1.55 + dy, 0.36 + dz),
                rot=(0, R(90), 0), rayon=0.011)

# ---------------------------------------------------------------- cockpit
# Baignoire carbone en retrait sous la verrière.
boite('RebordCockpit', (0, 0.55, 0.66), (1.16, 2.15, 0.26), m['secondaire'],
      bevel=0.10)
boite('BaignoireCockpit', (0, 0.55, 0.64), (0.98, 1.98, 0.30), m['carbone'],
      bevel=0.08)
boite('PlancherCockpit', (0, 0.25, 0.52), (0.82, 1.10, 0.06), m['noir'],
      bevel=0.02)

# Siège baquet cuir, renforts, harnais 4 points avec boucle centrale.
boite('SiegeAssise', (0, 0.92, 0.50), (0.54, 0.58, 0.15), m['cuirNoir'],
      bevel=0.05)
boite('SiegeDossier', (0, 1.22, 0.84), (0.56, 0.15, 0.82), m['cuirNoir'],
      rot=(R(-14), 0, 0), bevel=0.06)
boite('SiegeAppuieTete', (0, 1.34, 1.27), (0.34, 0.13, 0.24), m['cuirNoir'],
      rot=(R(-14), 0, 0), bevel=0.05)
for cote, s in (('G', -1), ('D', 1)):
    boite('Harnais' + cote, (s * 0.14, 1.13, 0.88), (0.09, 0.03, 0.68),
          m['principale'], rot=(R(-14), 0, 0), bevel=0.01)
    boite('SiegeRenfort' + cote, (s * 0.30, 0.94, 0.58), (0.10, 0.56, 0.24),
          m['cuirNoir'], bevel=0.04)
    boite('SiegeCouture' + cote, (s * 0.19, 0.92, 0.582), (0.012, 0.44, 0.012),
          m['details'], bevel=0.004)
boite('HarnaisBoucle', (0, 0.82, 0.62), (0.10, 0.05, 0.07), m['metal'],
      bevel=0.012)

# Tableau de bord, compteurs à aiguilles, écran, boutons.
boite('TableauDeBord', (0, -0.18, 0.86), (0.88, 0.30, 0.30), m['carbone'],
      rot=(R(16), 0, 0), bevel=0.05)
for i, (xg, rg) in enumerate([(-0.28, 0.072), (-0.03, 0.092), (0.22, 0.072)]):
    cylindre(f'CompteurCerclage{i}', (xg, -0.028, 0.93), rg, 0.035,
             m['chrome'], rot=(R(74), 0, 0), sommets=24)
    cylindre(f'CompteurCadran{i}', (xg, -0.015, 0.934), rg * 0.82, 0.038,
             m['noir'], rot=(R(74), 0, 0), sommets=24)
    for k in range(5):  # graduations
        a = R(-120 + k * 60)
        boite(f'Graduation{i}_{k}',
              (xg + math.sin(a) * rg * 0.62, 0.006,
               0.934 + math.cos(a) * rg * 0.62),
              (0.008, 0.008, 0.020), m['blanc'], rot=(R(16), 0, -a),
              bevel=0.002)
    boite(f'CompteurAiguille{i}', (xg + 0.016, 0.008, 0.942),
          (0.010, 0.010, rg * 1.1), m['principale'], rot=(R(16), 0, R(-38)),
          bevel=0.003)
boite('EcranBord', (0.32, -0.02, 0.80), (0.24, 0.025, 0.15), verre_teinte,
      rot=(R(16), 0, 0), bevel=0.008)
for i in range(4):
    cylindre(f'BoutonBord{i}', (-0.30 + i * 0.09, 0.02, 0.78), 0.016, 0.02,
             m['principale'] if i == 0 else m['metal'], rot=(R(74), 0, 0),
             sommets=12)

# Volant cuir/carbone, branches, moyeu, colonne, palettes.
tore('Volant', (0, 0.10, 0.96), 0.185, 0.024, m['cuirNoir'], rot=(R(62), 0, 0))
boite('VolantBrancheH', (0, 0.10, 0.96), (0.35, 0.028, 0.042), m['carbone'],
      rot=(R(62), 0, 0), bevel=0.012)
boite('VolantBrancheB', (0, 0.132, 0.878), (0.042, 0.028, 0.19), m['carbone'],
      rot=(R(62), 0, 0), bevel=0.012)
cylindre('VolantMoyeu', (0, 0.098, 0.96), 0.052, 0.065, m['principale'],
         rot=(R(62), 0, 0), sommets=20)
segment('ColonneDirection', (0, -0.08, 0.84), (0, 0.085, 0.95), 0.030,
        m['metal'])
for cote, s in (('G', -1), ('D', 1)):
    boite('Palette' + cote, (s * 0.13, 0.045, 0.99), (0.07, 0.015, 0.11),
          m['carbone'], rot=(R(62), 0, R(-s * 18)), bevel=0.006)

# Pilote casqué, gilet sanglé, mains exactement sur la jante du volant.
personne('Pilote', m, siege=(0, 0.88, 0.50),
         mains=((-0.180, 0.10, 0.96), (0.180, 0.10, 0.96)),
         pieds=((-0.17, -0.02, 0.47), (0.17, -0.02, 0.47)),
         couleur_gilet=m['principale'], casque=True)
# Casque racing bien lisible : coque corail, visière teintée, bande claire.
sphere('CasquePilote', (0, 0.862, 1.328), (0.130, 0.142, 0.148),
       m['details'])
boite('CasqueVisiere', (0, 0.738, 1.342), (0.195, 0.055, 0.082),
      verre_teinte, rot=(R(8), 0, 0), bevel=0.02)
boite('CasqueBande', (0, 0.862, 1.468), (0.052, 0.23, 0.022), m['principale'],
      bevel=0.008)

# --------------------------------------------------------------- verrière
# Bulle teintée fuselée (menu) : sections en arche, toit argenté, montants.
verriere_stations = [
    (-0.88, 0.30, 0.655, 0.88),
    (-0.58, 0.47, 0.660, 1.10),
    (-0.18, 0.555, 0.670, 1.34),
    (0.32, 0.585, 0.680, 1.47),
    (0.82, 0.575, 0.690, 1.51),
    (1.28, 0.525, 0.700, 1.46),
    (1.68, 0.425, 0.720, 1.30),
    (1.98, 0.285, 0.740, 1.090),
]


def arche(st, ecart=0.0, t_max=1.0, nb=15):
    y, dl, zb, zt = st
    pts = []
    for i in range(nb):
        t = -t_max + 2 * t_max * i / (nb - 1)
        x = t * (dl + ecart)
        z = zb + (zt - zb + ecart) * (max(0.0, 1 - t * t) ** 0.52)
        pts.append((x, y, z))
    return pts


def coque_arche(nom, stations_arche, mat, ecart=0.0, t_max=1.0):
    v3, f3 = [], []
    boucles_a = [arche(st, ecart, t_max) for st in stations_arche]
    for boucle in boucles_a:
        v3 += boucle
    na = len(boucles_a[0])
    for i in range(len(boucles_a) - 1):
        for j in range(na - 1):
            f3.append((i * na + j, (i + 1) * na + j,
                       (i + 1) * na + j + 1, i * na + j + 1))
    return _finir_mesh(nom, v3, f3, mat)


coque_arche('Verriere', verriere_stations, verre_teinte)
coque_arche('ToitVerriere', verriere_stations[2:7], argent,
            ecart=0.014, t_max=0.54)
# Filet corail sur le toit, dans le prolongement de l'épine du pont.
coque_arche('FiletToit', verriere_stations[2:7], m['principale'],
            ecart=0.020, t_max=0.10)
# Montants avant et joint de verrière.
for cote, s in (('G', -1), ('D', 1)):
    segment('MontantVerriere' + cote, (s * 0.30, -0.86, 0.68),
            (s * 0.475, -0.20, 1.30), 0.026, m['carbone'])
    segment('JointVerriere' + cote, (s * 0.30, -0.86, 0.665),
            (s * 0.285, 1.96, 0.755), 0.018, m['noir'])
# Essuie-glace sur le pare-brise.
segment('EssuieGlaceBras', (-0.20, -0.79, 0.75), (0.02, -0.72, 0.93), 0.007,
        m['noir'])
segment('EssuieGlaceBalai', (0.02, -0.72, 0.93), (0.20, -0.66, 1.00), 0.010,
        m['caoutchouc'])
# Rétroviseurs sur tiges fines.
for cote, s in (('G', -1), ('D', 1)):
    segment('TigeRetro' + cote, (s * 0.52, -0.42, 1.02),
            (s * 0.63, -0.48, 1.06), 0.011, m['carbone'])
    boite('Retroviseur' + cote, (s * 0.67, -0.47, 1.07), (0.14, 0.045, 0.09),
          m['carbone'], rot=(0, R(-s * 14), 0), bevel=0.02)
    boite('Miroir' + cote, (s * 0.67, -0.442, 1.07), (0.11, 0.012, 0.068),
          m['chrome'], rot=(0, R(-s * 14), 0), bevel=0.008)

# ------------------------------------------------- capot moteur / arrière
coque_arche('CapotMoteur', [
    (1.55, 0.60, 0.68, 1.02),
    (2.20, 0.63, 0.69, 1.06),
    (2.90, 0.57, 0.70, 1.00),
    (3.45, 0.48, 0.71, 0.92),
    (3.78, 0.40, 0.72, 0.86),
], argent)
# Prise d'air dorsale + bouche + grille à lamelles.
boite('PriseAirDorsale', (0, 2.05, 1.10), (0.30, 0.62, 0.15), m['carbone'],
      rot=(R(3), 0, 0), bevel=0.055)
boite('PriseAirBouche', (0, 1.76, 1.11), (0.22, 0.05, 0.095), m['noir'],
      bevel=0.018)
for i in range(3):
    boite(f'LamelleDorsale{i}', (0, 1.755, 1.085 + i * 0.032),
          (0.20, 0.02, 0.014), m['metal'], bevel=0.004)
# Ouïes de refroidissement sur le capot + vis de capot.
for cote, s in (('G', -1), ('D', 1)):
    for i in range(4):
        boite(f'OuieCapot{cote}{i}', (s * 0.34, 2.72 + i * 0.16, 0.985),
              (0.30, 0.07, 0.018), m['noir'], rot=(R(-4), R(s * 16), 0),
              bevel=0.006)
    for yv in (1.85, 2.45, 3.05, 3.55):
        vis('VisCapot', (s * 0.50, yv, 0.90 - (yv - 1.85) * 0.035),
            rot=(0, R(s * 38), 0), rayon=0.011)
# Prises d'air latérales arrière avec lamelles (derrière la verrière).
for cote, s in (('G', -1), ('D', 1)):
    boite('PriseAir' + cote, (s * 0.75, 2.05, 0.66), (0.22, 0.82, 0.28),
          m['secondaire'], rot=(0, 0, R(-s * 10)), bevel=0.08)
    boite('GrilleAir' + cote, (s * 0.862, 2.05, 0.70), (0.040, 0.56, 0.17),
          m['noir'], rot=(0, 0, R(-s * 10)), bevel=0.018)
    for i in range(4):
        boite(f'LamelleAir{cote}{i}', (s * 0.880, 2.05, 0.645 + i * 0.04),
              (0.025, 0.52, 0.020), m['metal'], rot=(0, 0, R(-s * 10)),
              bevel=0.006)

# Tableau arrière : barre de feux LED, échappements métal, marchepied.
boite('TableauArriere', (0, 3.808, 0.40), (1.38, 0.030, 0.56),
      m['secondaire'], bevel=0.04)
boite('BarreFeuxArriere', (0, 3.828, 0.62), (1.05, 0.035, 0.075),
      m['feuRouge'], bevel=0.015)
boite('DiffuseurArriere', (0, 3.80, 0.16), (1.15, 0.06, 0.30), m['carbone'],
      bevel=0.03)
for i in range(5):
    boite(f'AiletteDiffuseur{i}', (-0.44 + i * 0.22, 3.83, 0.16),
          (0.025, 0.09, 0.26), m['carbone'], bevel=0.006)
for cote, s in (('G', -1), ('D', 1)):
    cylindre('Echappement' + cote, (s * 0.32, 3.82, 0.44), 0.068, 0.17,
             m['metal'], rot=(R(90), 0, 0), sommets=20)
    cylindre('EchappementEmbout' + cote, (s * 0.32, 3.895, 0.44), 0.072, 0.035,
             m['chrome'], rot=(R(90), 0, 0), sommets=20)
    cylindre('EchappementTrou' + cote, (s * 0.32, 3.905, 0.44), 0.052, 0.02,
             m['noir'], rot=(R(90), 0, 0), sommets=16)
# Antenne aileron de requin + fouet fin.
boite('AntenneAileron', (0, 1.78, 1.16), (0.035, 0.30, 0.16), m['carbone'],
      rot=(R(-16), 0, 0), bevel=0.015)
cylindre('AntenneFouet', (0.36, 3.42, 1.18), 0.006, 0.62, m['noir'],
         rot=(R(7), 0, 0), sommets=8)
sphere('AntenneBout', (0.36, 3.46, 1.49), (0.016, 0.016, 0.016),
       m['principale'])

# ----------------------------------------------------------------- aileron
for cote, s in (('G', -1), ('D', 1)):
    boite('PyloneAileron' + cote, (s * 0.46, 3.05, 1.10), (0.035, 0.26, 0.56),
          m['carbone'], rot=(R(-14), 0, 0), bevel=0.02)
aile('Aileron', (0, 3.22, 1.42), 1.86, 0.44, 0.36, 0.10, m['secondaire'],
     fleche=0.06, diedre=0.0, incidence=-0.10)
aile('AileronVolet', (0, 3.46, 1.455), 1.86, 0.15, 0.13, 0.09, m['carbone'],
     fleche=0.05, diedre=0.0, incidence=-0.22)
for cote, s in (('G', -1), ('D', 1)):
    boite('AileronJoue' + cote, (s * 0.925, 3.26, 1.42), (0.026, 0.54, 0.18),
          m['principale'], rot=(R(4), 0, 0), bevel=0.012)
    for dy in (-0.18, 0.18):
        vis('VisAileron', (s * 0.945, 3.26 + dy, 1.42), rot=(0, R(90), 0),
            rayon=0.010)

# ------------------------------------------------------------------- foils
# Foil avant : mât profilé balayé, aile effilée, winglets.
mat_foil('MatAvant', -1.42, -1.62, -0.10, -0.92, 0.40, 0.11, m['carbone'])
sphere('MatAvantCarenage', (0, -1.48, -0.16), (0.085, 0.30, 0.11),
       m['carbone'])
aile('AileAvant', (0, -1.62, -0.95), 2.50, 0.40, 0.26, 0.10, m['carbone'],
     fleche=0.16, diedre=0.07, incidence=0.03)
for cote, s in (('G', -1), ('D', 1)):
    boite('WingletAvant' + cote, (s * 1.24, -1.50, -0.82),
          (0.028, 0.28, 0.21), m['carbone'], rot=(R(-3), 0, R(-s * 20)),
          bevel=0.012)
    boite('WingletAvantBout' + cote, (s * 1.285, -1.50, -0.72),
          (0.034, 0.30, 0.07), m['principale'], rot=(R(-3), 0, R(-s * 20)),
          bevel=0.01)

# Foil arrière : mât-gouvernail, torpille, aile, hélice 4 pales.
mat_foil('MatArriere', 2.98, 3.10, -0.05, -0.95, 0.44, 0.11, m['carbone'])
sphere('MatArriereCarenage', (0, 3.02, -0.10), (0.095, 0.32, 0.12),
       m['carbone'])
sphere('TorpilleArriere', (0, 3.10, -0.97), (0.105, 0.56, 0.105), m['metal'])
sphere('TorpilleNez', (0, 2.56, -0.97), (0.07, 0.16, 0.07), m['chrome'])
aile('AileArriere', (0, 3.14, -0.97), 2.10, 0.36, 0.24, 0.10, m['carbone'],
     fleche=0.13, diedre=0.06, incidence=0.02)
for cote, s in (('G', -1), ('D', 1)):
    boite('WingletArriere' + cote, (s * 1.04, 3.24, -0.86),
          (0.030, 0.26, 0.22), m['carbone'], rot=(R(-3), 0, R(-s * 20)),
          bevel=0.012)
# Hélice : arbre, moyeu conique, 4 pales vrillées.
cylindre('ArbreHelice', (0, 3.70, -0.97), 0.028, 0.22, m['chrome'],
         rot=(R(90), 0, 0), sommets=14)
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.062, radius2=0.012,
                                depth=0.24, location=(0, 3.86, -0.97),
                                rotation=(R(-90), 0, 0))
moyeu = bpy.context.active_object
moyeu.name = 'HeliceMoyeu'
moyeu.data.materials.append(m['chrome'])
for p in moyeu.data.polygons:
    p.use_smooth = True
for i in range(4):
    a = R(i * 90 + 25)
    cx, cz = math.sin(a) * 0.20, -0.97 + math.cos(a) * 0.20
    sphere(f'HelicePale{i}', (cx, 3.80, cz), (0.085, 0.016, 0.21),
           argent_sombre, rot=(R(30), a, 0))

# ------------------------------------------------- budget triangles iPhone
# Décimation douce des pièces lourdes (sphères du pilote, tores) ; les
# surfaces profilées (coque, verrière, ailes) gardent leur résolution.
print('Triangles avant décimation :', compter_triangles())
protegees = ('Coque', 'BasCoque', 'Verriere', 'ToitVerriere', 'CapotMoteur',
             'Aile', 'Aileron', 'Mat', 'Bande', 'Lisere', 'Pli', 'Epine',
             'Filet')
for obj in list(bpy.context.scene.objects):
    if obj.type != 'MESH' or obj.name.startswith(protegees):
        continue
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tris > 260:
        mod = obj.modifiers.new('decime', 'DECIMATE')
        mod.ratio = 260 / tris
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
print('Triangles après décimation :', compter_triangles())

# ------------------------------------------------------------------- sortie
exporter_glb('hydrofoil.glb')

if os.environ.get('MV_RENDUS', '1') != '0':
    # Studio seulement (après export) : lever le bateau au-dessus de l'eau
    # du studio pour montrer les foils, comme en vol dans le jeu.
    for obj in bpy.context.scene.objects:
        if obj.parent is None:
            obj.location.z += 1.30
    rendre_vues('blender-hydrofoil', distance=12.5, hauteur_cible=1.55)
