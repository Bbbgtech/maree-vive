"""MARÉE VIVE : helpers partagés pour les modèles Blender des véhicules.

Conventions (important pour l'intégration Three.js) :
- Nez du véhicule vers -Y dans Blender (devient +Z en glTF, l'avant du jeu).
- Haut = +Z Blender (devient +Y glTF). Largeur = X.
- Origine au centre du véhicule, z=0 = ligne de flottaison.
- Matériaux de peinture nommés exactement : PeinturePrincipale,
  PeintureSecondaire, Details (modifiables par le garage en jeu).
- Occupants : objets racines nommés Pilote / Conducteur / Passager,
  enfants suffixés _Torse, _Tete, _BrasG, _BrasD (origine à l'épaule,
  pour l'animation victoire), _JambeG, _JambeD.
Aucun logo, aucune plaque, aucune marque : designs 100 % originaux.
"""
import math
import os
import bpy
from mathutils import Vector

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def vider_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for bloc in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                 bpy.data.cameras, bpy.data.lights):
        for item in list(bloc):
            if item.users == 0:
                bloc.remove(item)


def materiau(nom, couleur, metallic=0.0, roughness=0.45, alpha=1.0,
             vernis=0.0, bruit=0.0, echelle_bruit=60.0):
    mat = bpy.data.materials.get(nom)
    if mat is None:
        mat = bpy.data.materials.new(nom)
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*couleur, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if vernis > 0:
        # Peinture metallisee vernie (reflets profonds)
        bsdf.inputs['Coat Weight'].default_value = vernis
        bsdf.inputs['Coat Roughness'].default_value = 0.08
    if bruit > 0:
        # Grain procedural (caoutchouc, cuir) : visible au rendu Blender,
        # le GLB garde les parametres PBR de base pour le jeu.
        noeuds = mat.node_tree.nodes
        liens = mat.node_tree.links
        tex = noeuds.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = echelle_bruit
        tex.inputs['Detail'].default_value = 4.0
        bosse = noeuds.new('ShaderNodeBump')
        bosse.inputs['Strength'].default_value = bruit
        bosse.inputs['Distance'].default_value = 0.012
        liens.new(tex.outputs['Fac'], bosse.inputs['Height'])
        liens.new(bosse.outputs['Normal'], bsdf.inputs['Normal'])
    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        mat.surface_render_method = 'DITHERED'
    return mat


def materiaux_base():
    return {
        'principale': materiau('PeinturePrincipale', (0.82, 0.16, 0.02), 0.35, 0.28, vernis=1.0),
        'secondaire': materiau('PeintureSecondaire', (0.02, 0.14, 0.26), 0.35, 0.28, vernis=1.0),
        'details': materiau('Details', (0.95, 0.58, 0.02), 0.3, 0.3, vernis=0.8),
        'noir': materiau('NoirMat', (0.03, 0.03, 0.04), 0.0, 0.55),
        'carbone': materiau('Carbone', (0.04, 0.045, 0.06), 0.45, 0.32, vernis=0.7, bruit=0.25, echelle_bruit=220.0),
        'metal': materiau('Metal', (0.58, 0.62, 0.67), 0.95, 0.34, bruit=0.12, echelle_bruit=300.0),
        'chrome': materiau('Chrome', (0.85, 0.88, 0.92), 1.0, 0.12),
        'verre': materiau('Verre', (0.22, 0.45, 0.58), 0.1, 0.05, alpha=0.42),
        'caoutchouc': materiau('Caoutchouc', (0.018, 0.018, 0.022), 0.0, 0.95, bruit=0.5, echelle_bruit=90.0),
        'cuirClair': materiau('CuirClair', (0.88, 0.80, 0.66), 0.0, 0.55, bruit=0.35, echelle_bruit=140.0),
        'cuirNoir': materiau('CuirNoir', (0.05, 0.05, 0.065), 0.0, 0.52, bruit=0.35, echelle_bruit=140.0),
        'blanc': materiau('Blanc', (0.96, 0.97, 0.98), 0.0, 0.35),
        'phare': materiau('Phare', (1.0, 0.95, 0.78), 0.1, 0.15),
        'feuRouge': materiau('FeuRouge', (0.75, 0.05, 0.05), 0.1, 0.25),
        'peau': materiau('Peau', (0.55, 0.36, 0.24), 0.0, 0.65),
        'gilet': materiau('GiletSauvetage', (0.90, 0.30, 0.01), 0.0, 0.6),
        'giletBande': materiau('GiletBande', (0.85, 0.88, 0.9), 0.4, 0.35),
        'cheveux': materiau('Cheveux', (0.05, 0.03, 0.02), 0.0, 0.8),
        'vetement': materiau('Vetement', (0.05, 0.28, 0.38), 0.0, 0.75),
        'pantalon': materiau('Pantalon', (0.10, 0.12, 0.20), 0.0, 0.8),
    }


def _finir(obj, nom, mat, parent=None, lisse=True):
    obj.name = nom
    if mat is not None:
        obj.data.materials.append(mat)
    if lisse and hasattr(obj.data, 'polygons'):
        for p in obj.data.polygons:
            p.use_smooth = True
    if parent is not None:
        obj.parent = parent
        bpy.context.view_layer.update()
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def boite(nom, loc, dims, mat, parent=None, rot=(0, 0, 0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new('bevel', 'BEVEL')
        mod.width = min(bevel, min(dims) * 0.45)
        mod.segments = 3
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return _finir(obj, nom, mat, parent)


def cylindre(nom, loc, rayon, hauteur, mat, parent=None, rot=(0, 0, 0), sommets=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sommets, radius=rayon, depth=hauteur,
                                        location=loc, rotation=rot)
    return _finir(bpy.context.active_object, nom, mat, parent)


def sphere(nom, loc, echelle, mat, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0,
                                         location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = echelle
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finir(obj, nom, mat, parent)


def tore(nom, loc, grand_rayon, petit_rayon, mat, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=grand_rayon, minor_radius=petit_rayon,
                                     major_segments=36, minor_segments=14,
                                     location=loc, rotation=rot)
    return _finir(bpy.context.active_object, nom, mat, parent)


def segment(nom, a, b, rayon, mat, parent=None):
    """Capsule (cylindre + sphères) entre deux points, origine au point a."""
    a, b = Vector(a), Vector(b)
    direction = b - a
    longueur = direction.length
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=rayon, depth=longueur,
                                        location=(a + b) / 2)
    obj = bpy.context.active_object
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction.normalized())
    _finir(obj, nom, mat, parent)
    # Origine à l'articulation a, pour pouvoir pivoter le membre en jeu.
    bpy.context.scene.cursor.location = a
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    obj.select_set(False)
    bpy.context.view_layer.update()
    for suffixe, point in (('_a', a), ('_b', b)):
        s = sphere(nom + suffixe, tuple(point), (rayon, rayon, rayon), mat)
        s.parent = obj
        bpy.context.view_layer.update()
        s.matrix_parent_inverse = obj.matrix_world.inverted()
    return obj


def loft(nom, sections, mat, parent=None, points_par_section=18, plat_dessus=0.0):
    """Coque/carrosserie par sections elliptiques le long de Y.

    sections : liste de (y, demi_largeur, z_bas, z_haut).
    plat_dessus : 0 = ellipse, 1 = dessus aplati (pont).
    """
    verts, faces = [], []
    for (y, demi_l, z_bas, z_haut) in sections:
        zc = (z_bas + z_haut) / 2
        rz = (z_haut - z_bas) / 2
        for i in range(points_par_section):
            t = i / points_par_section * math.tau
            x = math.cos(t) * demi_l
            sz = math.sin(t)
            if sz > 0 and plat_dessus > 0:
                sz = sz ** (1.0 - plat_dessus * 0.55)
            verts.append((x, y, zc + sz * rz))
    n = points_par_section
    for s in range(len(sections) - 1):
        for i in range(n):
            a = s * n + i
            b = s * n + (i + 1) % n
            c = (s + 1) * n + (i + 1) % n
            d = (s + 1) * n + i
            faces.append((a, d, c, b))
    # Bouchons d'extrémité
    for s, inverse in ((0, True), (len(sections) - 1, False)):
        y, demi_l, z_bas, z_haut = sections[s]
        centre = len(verts)
        verts.append((0, y, (z_bas + z_haut) / 2))
        for i in range(n):
            a = s * n + i
            b = s * n + (i + 1) % n
            faces.append((centre, b, a) if inverse else (centre, a, b))
    mesh = bpy.data.meshes.new(nom)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nom, mesh)
    bpy.context.collection.objects.link(obj)
    mod = obj.modifiers.new('subdiv', 'SUBSURF')
    mod.levels = 1
    mod.render_levels = 1
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return _finir(obj, nom, mat, parent)


def personne(nom, mats, siege, mains, pieds, couleur_gilet=None, casquette=True, casque=False):
    """Occupant assis articulé. siege=(x,y,z) assise, mains=(gauche,droite)
    points visés (guidon/volant), pieds=(gauche,droite) points au sol."""
    racine = bpy.data.objects.new(nom, None)
    bpy.context.collection.objects.link(racine)
    racine.location = siege
    x, y, z = siege
    gilet = couleur_gilet or mats['gilet']
    # Torse légèrement penché vers l'avant (-Y)
    torse = sphere(nom + '_Torse', (x, y + 0.03, z + 0.34), (0.175, 0.125, 0.30),
                   mats['vetement'], racine, rot=(math.radians(10), 0, 0))
    # Bassin et epaules : silhouette adulte, pas gonflee
    sphere(nom + '_Bassin', (x, y + 0.02, z + 0.07), (0.16, 0.12, 0.11),
           mats['pantalon'], racine)
    sphere(nom + '_Epaules', (x, y + 0.01, z + 0.55), (0.20, 0.11, 0.09),
           mats['vetement'], racine)
    # Gilet de sauvetage : panneaux avant/arrière + bandes réfléchissantes
    boite(nom + '_GiletAvant', (x, y - 0.115, z + 0.36), (0.30, 0.075, 0.46), gilet,
          racine, rot=(math.radians(10), 0, 0), bevel=0.035)
    boite(nom + '_GiletArriere', (x, y + 0.145, z + 0.36), (0.30, 0.07, 0.46), gilet,
          racine, rot=(math.radians(10), 0, 0), bevel=0.035)
    # Sangles du gilet : ceinture + bretelles sombres avec boucle
    boite(nom + '_GiletCeinture', (x, y - 0.155, z + 0.17), (0.31, 0.02, 0.055),
          mats['noir'], racine, rot=(math.radians(10), 0, 0), bevel=0.008)
    for sx in (-0.085, 0.085):
        boite(nom + '_GiletSangle', (x + sx, y - 0.155, z + 0.38), (0.045, 0.02, 0.42),
              mats['noir'], racine, rot=(math.radians(10), 0, 0), bevel=0.008)
    boite(nom + '_GiletBoucle', (x, y - 0.17, z + 0.17), (0.07, 0.025, 0.06),
          mats['metal'], racine, bevel=0.008)
    for dz in (0.22, 0.46):
        boite(nom + '_GiletBande', (x, y - 0.158, z + dz), (0.31, 0.018, 0.045),
              mats['giletBande'], racine, rot=(math.radians(10), 0, 0), bevel=0.008)
    # Tête, cheveux, casquette, lunettes
    tete = bpy.data.objects.new(nom + '_Tete', None)
    bpy.context.collection.objects.link(tete)
    tete.location = (x, y - 0.02, z + 0.78)
    tete.parent = racine
    bpy.context.view_layer.update()
    tete.matrix_parent_inverse = racine.matrix_world.inverted()
    sphere(nom + '_Crane', (x, y - 0.02, z + 0.80), (0.098, 0.108, 0.12), mats['peau'], tete)
    cylindre(nom + '_Cou', (x, y - 0.01, z + 0.665), 0.045, 0.09, mats['peau'], tete)
    sphere(nom + '_Cheveux', (x, y + 0.015, z + 0.845), (0.11, 0.12, 0.115), mats['cheveux'], tete)
    if casque:
        sphere(nom + '_Casque', (x, y - 0.005, z + 0.825), (0.125, 0.135, 0.14),
               mats['principale'], tete)
        boite(nom + '_VisiereCasque', (x, y - 0.125, z + 0.82), (0.19, 0.05, 0.075),
              mats['verre'], tete, rot=(math.radians(8), 0, 0), bevel=0.02)
    elif casquette:
        sphere(nom + '_Casquette', (x, y - 0.01, z + 0.885), (0.115, 0.125, 0.07),
               mats['details'], tete)
        boite(nom + '_Visiere', (x, y - 0.16, z + 0.855), (0.17, 0.13, 0.02),
              mats['details'], tete, bevel=0.01)
    boite(nom + '_Lunettes', (x, y - 0.125, z + 0.815), (0.19, 0.03, 0.055),
          mats['noir'], tete, bevel=0.012)
    # Bras : épaule -> coude -> main sur la commande
    for cote, main in zip(('G', 'D'), mains):
        signe = -1 if cote == 'G' else 1
        epaule = (x + signe * 0.21, y - 0.01, z + 0.56)
        coude = ((epaule[0] + main[0]) / 2 + signe * 0.07,
                 (epaule[1] + main[1]) / 2 + 0.03,
                 (epaule[2] + main[2]) / 2 - 0.13)
        bras = segment(nom + '_Bras' + cote, epaule, coude, 0.054, mats['vetement'], racine)
        segment(nom + '_AvantBras' + cote, coude, main, 0.045, mats['peau'], bras)
        sphere(nom + '_Main' + cote, main, (0.055, 0.065, 0.045), mats['peau'], bras)
    # Jambes : hanche -> genou -> pied posé
    for cote, pied in zip(('G', 'D'), pieds):
        signe = -1 if cote == 'G' else 1
        hanche = (x + signe * 0.11, y - 0.05, z + 0.06)
        genou = ((hanche[0] + pied[0]) / 2 + signe * 0.05,
                 (hanche[1] + pied[1]) / 2 - 0.04,
                 max(hanche[2], pied[2]) + 0.10)
        jambe = segment(nom + '_Jambe' + cote, hanche, genou, 0.075, mats['pantalon'], racine)
        segment(nom + '_Tibia' + cote, genou, (pied[0], pied[1] + 0.05, pied[2] + 0.07),
                0.056, mats['pantalon'], jambe)
        boite(nom + '_Chaussure' + cote, (pied[0], pied[1] - 0.03, pied[2] + 0.035),
              (0.11, 0.27, 0.07), mats['blanc'], jambe, bevel=0.03)
    return racine


def compter_triangles():
    total = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.evaluated_get(dg).to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
    return total


def exporter_glb(nom_fichier):
    dossier = os.path.join(RACINE, 'assets', 'modeles')
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, nom_fichier)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=chemin, export_format='GLB',
                              export_apply=True, use_selection=True)
    taille = os.path.getsize(chemin)
    print(f'GLB {nom_fichier} : {taille/1024:.0f} Ko, {compter_triangles()} triangles')
    return chemin


def rendre_vues(prefixe, distance=11.0, hauteur_cible=0.55):
    """Rendus studio EEVEE : face, profil, dos, trois quarts."""
    scene = bpy.context.scene
    # EEVEE exige EGL/GPU, absent de cette machine : Cycles CPU.
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 20
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.film_transparent = False
    # Studio archipel : ciel dégradé procédural, eau réfléchissante,
    # îles et palmiers lointains, éclairage trois points. Non exporté.
    monde = bpy.data.worlds.new('Studio') if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = monde
    monde.use_nodes = True
    noeuds = monde.node_tree.nodes
    liens = monde.node_tree.links
    fond = noeuds['Background']
    fond.inputs[1].default_value = 0.55
    coord = noeuds.new('ShaderNodeTexCoord')
    separateur = noeuds.new('ShaderNodeSeparateXYZ')
    rampe = noeuds.new('ShaderNodeValToRGB')
    rampe.color_ramp.elements[0].position = 0.42
    rampe.color_ramp.elements[0].color = (0.98, 0.85, 0.62, 1)
    rampe.color_ramp.elements[1].position = 0.72
    rampe.color_ramp.elements[1].color = (0.16, 0.45, 0.78, 1)
    liens.new(coord.outputs['Generated'], separateur.inputs['Vector'])
    liens.new(separateur.outputs['Z'], rampe.inputs['Fac'])
    liens.new(rampe.outputs['Color'], fond.inputs['Color'])
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -0.02))
    eau = bpy.context.active_object
    eau.name = 'StudioEau'
    mat_eau = materiau('StudioTurquoise', (0.02, 0.42, 0.50), 0.0, 0.07,
                       bruit=0.35, echelle_bruit=2.2)
    eau.data.materials.append(mat_eau)
    # Îles lointaines + palmiers (silhouettes, hors cadre proche)
    mat_sable = materiau('StudioSable', (0.85, 0.74, 0.52), 0.0, 0.95)
    mat_vert = materiau('StudioVert', (0.10, 0.42, 0.20), 0.0, 0.9)
    mat_tronc = materiau('StudioTronc', (0.35, 0.24, 0.14), 0.0, 0.9)
    for ix, iy, ir in ((-26, 34, 13), (30, 26, 10), (-34, -20, 9), (36, -28, 12)):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=ir, radius2=ir*0.25,
                                        depth=ir*0.34, location=(ix, iy, ir*0.10))
        ile = bpy.context.active_object
        ile.name = 'StudioIle'
        ile.data.materials.append(mat_sable)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=ir*0.72, radius2=ir*0.16,
                                        depth=ir*0.30, location=(ix, iy, ir*0.20))
        verdure = bpy.context.active_object
        verdure.name = 'StudioVerdure'
        verdure.data.materials.append(mat_vert)
        for px, py in ((ix-2, iy+1), (ix+2.4, iy-1.4), (ix+0.6, iy+2.6)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.14, depth=3.4,
                                                location=(px, py, ir*0.30+1.4),
                                                rotation=(0.10, 0.14, 0))
            tronc = bpy.context.active_object
            tronc.name = 'StudioPalmier'
            tronc.data.materials.append(mat_tronc)
            bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=1.7, radius2=0.12,
                                            depth=0.9, location=(px+0.45, py, ir*0.30+3.2))
            feuilles = bpy.context.active_object
            feuilles.name = 'StudioFeuilles'
            feuilles.data.materials.append(mat_vert)
    bpy.ops.object.light_add(type='SUN', location=(-8, -6, 12))
    soleil = bpy.context.active_object
    soleil.data.energy = 3.4
    soleil.data.angle = 0.06
    soleil.rotation_euler = (math.radians(48), math.radians(12), math.radians(-38))
    bpy.ops.object.light_add(type='AREA', location=(9, -7, 6))
    remplissage = bpy.context.active_object
    remplissage.data.energy = 260
    remplissage.data.size = 7
    remplissage.rotation_euler = (math.radians(65), 0, math.radians(38))
    bpy.ops.object.light_add(type='AREA', location=(2, 11, 7))
    contre = bpy.context.active_object
    contre.data.energy = 320
    contre.data.size = 6
    contre.rotation_euler = (math.radians(115), 0, math.radians(180))
    bpy.ops.object.camera_add()
    camera = bpy.context.active_object
    scene.camera = camera
    camera.data.lens = 42
    dossier = os.path.join(RACINE, 'evidence', 'vehicules')
    os.makedirs(dossier, exist_ok=True)
    vues = {
        'face': (0, -distance, hauteur_cible + 1.1),
        'profil': (distance, 0, hauteur_cible + 0.9),
        'dos': (0, distance, hauteur_cible + 1.3),
        'trois-quarts': (distance * 0.72, -distance * 0.72, hauteur_cible + 2.6),
    }
    for angle, pos in vues.items():
        camera.location = pos
        direction = Vector((0, 0, hauteur_cible)) - Vector(pos)
        camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(dossier, f'{prefixe}-{angle}.png')
        bpy.ops.render.render(write_still=True)
        print('rendu', scene.render.filepath)
