"""
Personajes explorador (hombre) y exploradora (mujer) en estilo cuento,
con formas suaves, esqueleto y animaciones. Estilo NPR acuarela (Maggi) para
Blender, pensado para exportar a glTF y usarlo en el juego (Three.js).

Uso: pegar en la pestaña Scripting de Blender (4.2+ / 5.x) y ejecutar.

Los dos personajes son opcionales e intercambiables: tienen los mismos huesos y
las mismas animaciones, así el juego puede elegir uno u otro con el mismo código.

  CREAR = ("hombre", "mujer")  ->  elige cuáles generar

Esqueleto (Blender, mira hacia -Y; .L = +X):
  Hips > Pierna.L/R, Torso > Cabeza, Brazo.L/R, Mochila, Bufanda
  Cabeza > Sombrero, Ojo.L/R (parpadeo), Coleta (solo mujer)

Animaciones (acciones): Reposo, Caminar, Correr, Saltar, Saludar
  (24 fps; Reposo/Caminar/Correr/Saludar son bucles)

Exportar al juego: pon EXPORTAR_GLB = "/ruta/carpeta" y se guarda un .glb por
personaje (sin contorno ni material acuarela: el juego los recrea con su toon).
"""

import math
import traceback

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# --------------------------------------------------------------------------
# Parámetros
# --------------------------------------------------------------------------
CREAR = ("hombre", "mujer")
SEPARACION = 3.0
EXPORTAR_GLB = None          # ej. "/home/usuario/modelos" para guardar los .glb
OUTLINE = 0.018              # grosor del contorno
OUTLINE_COLOR = (0.16, 0.08, 0.04, 1.0)  # café sepia
PAPER_NOISE_SCALE = 250.0
PAPER_NOISE_STRENGTH = 0.30
LIMPIAR_ESCENA = True
SUN_ENERGY = 2.0
SUN_ROTATION_DEG = (55.0, 10.0, 40.0)
FPS = 24

SKINS = {"clara": 0xF1C9A5, "media": 0xE0A57C, "canela": 0xC58B62}

LOOKS = {
    "hombre": dict(
        nombre="Explorador_Hombre", skin=SKINS["media"], hair=0x4A2F1B, hat=0xB98A4E, band=0x5A3A1C,
        shirt=0x6B7A3A, vest=0x7A6A45, pants=0xA6875A, shoes=0x4A3320, cuff=0xD8C9A0, scarf=0xC0392B,
        pack=0x8B5A2B, leather=0x4A3320, bedroll=0x5B7A8A, metal=0x6E7378, k=1.0, fem=False,
    ),
    "mujer": dict(
        nombre="Exploradora_Mujer", skin=SKINS["canela"], hair=0x2A1A10, hat=0xC9A46A, band=0x7A3B3B,
        shirt=0xE9DCC0, vest=0x7A8A4A, pants=0x8A7350, shoes=0x4A3320, cuff=0xE9DCC0, scarf=0x2FB5C9,
        pack=0x6B4A2E, leather=0x4A3320, bedroll=0xC9A46A, metal=0x6E7378, k=0.93, fem=True,
    ),
}


# --------------------------------------------------------------------------
# Materiales NPR desde colores hex
# --------------------------------------------------------------------------
def srgb_a_lineal(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_lineal(h):
    return tuple(srgb_a_lineal(((h >> s) & 255) / 255.0) for s in (16, 8, 0))


def paleta_desde_hex(h):
    base = rgb_lineal(h)
    luz = tuple(c + (w - c) * 0.40 for c, w in zip(base, (1.0, 0.90, 0.70)))
    sombra = tuple(c * 0.55 * 0.65 + v * 0.35 for c, v in zip(base, (0.10, 0.08, 0.28)))
    return sombra, base, luz


def _material(nombre):
    mat = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def material_pintura(h):
    mat = _material(f"NPR_Cuento_{h:06X}")
    nt = mat.node_tree
    new, link = nt.nodes.new, nt.links.new
    sombra, medio, luz = paleta_desde_hex(h)
    diffuse = new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (1, 1, 1, 1)
    to_rgb = new("ShaderNodeShaderToRGB")
    to_bw = new("ShaderNodeRGBToBW")
    ramp = new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*sombra, 1.0)
    els[1].position, els[1].color = 1.0, (*luz, 1.0)
    els.new(0.5).color = (*medio, 1.0)
    noise = new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = PAPER_NOISE_SCALE
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    paper = new("ShaderNodeMapRange")
    paper.inputs["To Min"].default_value = 0.82
    paper.inputs["To Max"].default_value = 1.0
    mix = new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = PAPER_NOISE_STRENGTH
    emission = new("ShaderNodeEmission")
    out = new("ShaderNodeOutputMaterial")
    link(diffuse.outputs["BSDF"], to_rgb.inputs["Shader"])
    link(to_rgb.outputs["Color"], to_bw.inputs["Color"])
    link(to_bw.outputs["Val"], ramp.inputs["Fac"])
    link(noise.outputs["Fac"], paper.inputs["Value"])
    link(ramp.outputs["Color"], mix.inputs[6])
    link(paper.outputs["Result"], mix.inputs[7])
    link(mix.outputs[2], emission.inputs["Color"])
    link(emission.outputs["Emission"], out.inputs["Surface"])
    for node, x, y in ((diffuse, -1000, 100), (to_rgb, -780, 100), (to_bw, -580, 100), (ramp, -400, 100),
                       (noise, -780, -250), (paper, -580, -250), (mix, -150, 0),
                       (emission, 50, 0), (out, 250, 0)):
        node.location = (x, y)
    return mat


def material_contorno():
    mat = _material("NPR_Contorno_Sepia")
    nt = mat.node_tree
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = OUTLINE_COLOR
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em.location, out.location = (-200, 0), (0, 0)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat.use_backface_culling = True
    return mat


# --------------------------------------------------------------------------
# Constructor de malla con asignación de huesos
# --------------------------------------------------------------------------
class Builder:
    """Una sola malla. Slots en pares: pintura (par) + contorno (impar).
    `hueso` es el hueso al que se asignan las piezas que se agregan."""

    def __init__(self):
        self.bm = bmesh.new()
        self.colores = []
        self.piezas = []     # (vértices, hueso): los vértices reales, no posiciones
        self.hueso = "Hips"

    def slot(self, color):
        if color not in self.colores:
            self.colores.append(color)
        return 2 * self.colores.index(color)

    def cara(self, verts, color):
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return
        f.material_index = self.slot(color)
        f.smooth = True

    def vert(self, co, lista):
        v = self.bm.verts.new(co)
        lista.append(v)
        return v

    def reg(self, verts):
        self.piezas.append((list(verts), self.hueso))


def M(centro=(0, 0, 0), rot=None, escala=(1, 1, 1)):
    m = Matrix.Translation(centro)
    if rot is not None:
        m = m @ rot
    return m @ Matrix.Diagonal((*escala, 1.0))


def rotx(a): return Matrix.Rotation(a, 4, "X")
def roty(a): return Matrix.Rotation(a, 4, "Y")
def rotz(a): return Matrix.Rotation(a, 4, "Z")


def elip(b, centro, escala, color, rot=None, seg=14, anillos=10):
    res = bmesh.ops.create_uvsphere(b.bm, u_segments=seg, v_segments=anillos, radius=1.0)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = b.slot(color)
        f.smooth = True
    bmesh.ops.transform(b.bm, matrix=M(centro, rot, escala), verts=res["verts"])
    b.reg(res["verts"])


def torno(b, perfil, color, centro=(0, 0, 0), rot=None, seg=16, escala=(1, 1, 1)):
    """Superficie de revolución sobre Z; perfil [(radio, z)] con el sólido a la izquierda
    (hacia arriba = cara exterior hacia afuera)."""
    vs = []
    m = M(centro, rot, escala)
    anillos = []
    for r0, z in perfil:
        anillo = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            r = max(r0, 5e-4)
            anillo.append(b.vert(m @ Vector((r * math.cos(a), r * math.sin(a), z)), vs))
        anillos.append(anillo)
    for i in range(len(perfil) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            b.cara((anillos[i][k], anillos[i][k2], anillos[i + 1][k2], anillos[i + 1][k]), color)
    b.reg(vs)


def _sp(x, e):
    return math.copysign(abs(x) ** e, x)


def superel(b, centro, tam, n, color, rot=None, seg=16, anillos=10):
    """Caja redondeada (superelipsoide). tam = semiejes; n alto = más cuadrada."""
    vs = []
    m = M(centro, rot)
    e = 2.0 / n
    filas = []
    for j in range(1, anillos):
        phi = -math.pi / 2 + math.pi * j / anillos
        fila = []
        for k in range(seg):
            th = 2 * math.pi * k / seg
            p = Vector((tam[0] * _sp(math.cos(phi), e) * _sp(math.cos(th), e),
                        tam[1] * _sp(math.cos(phi), e) * _sp(math.sin(th), e),
                        tam[2] * _sp(math.sin(phi), e)))
            fila.append(b.vert(m @ p, vs))
        filas.append(fila)
    polo_s = b.vert(m @ Vector((0, 0, -tam[2])), vs)
    polo_n = b.vert(m @ Vector((0, 0, tam[2])), vs)
    for k in range(seg):
        k2 = (k + 1) % seg
        b.cara((polo_s, filas[0][k2], filas[0][k]), color)
        b.cara((filas[-1][k], filas[-1][k2], polo_n), color)
        for j in range(len(filas) - 1):
            b.cara((filas[j][k], filas[j][k2], filas[j + 1][k2], filas[j + 1][k]), color)
    b.reg(vs)


def tubo(b, pts, radios, color, sides=10, redondo=True):
    """Tubo por polilínea con extremos redondeados."""
    vs = []
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    rot = tans[0].to_track_quat("Z", "Y")
    anillos = []
    for i in range(n):
        if i > 0:
            rot = tans[i - 1].rotation_difference(tans[i]) @ rot
        rm = rot.to_matrix()
        anillo = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            r = max(radios[i], 5e-4)
            anillo.append(b.vert(pts[i] + rm @ Vector((r * math.cos(a), r * math.sin(a), 0.0)), vs))
        anillos.append(anillo)
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            b.cara((anillos[i][k], anillos[i][k2], anillos[i + 1][k2], anillos[i + 1][k]), color)
    b.cara(list(reversed(anillos[0])), color)
    b.cara(anillos[-1], color)
    b.reg(vs)
    if redondo:
        elip(b, pts[0], (radios[0],) * 3, color, seg=10, anillos=7)
        elip(b, pts[-1], (radios[-1],) * 3, color, seg=10, anillos=7)


def toro(b, centro, R, r, color, rot=None, ts=20, rs=8):
    vs = []
    m = M(centro, rot)
    g = [[b.vert(m @ Vector(((R + r * math.cos(2 * math.pi * j / rs)) * math.cos(2 * math.pi * i / ts),
                                       (R + r * math.cos(2 * math.pi * j / rs)) * math.sin(2 * math.pi * i / ts),
                                       r * math.sin(2 * math.pi * j / rs))), vs) for j in range(rs)] for i in range(ts)]
    for i in range(ts):
        for j in range(rs):
            b.cara((g[i][j], g[(i + 1) % ts][j], g[(i + 1) % ts][(j + 1) % rs], g[i][(j + 1) % rs]), color)
    b.reg(vs)


def hueso(b, nombre):
    b.hueso = nombre


# --------------------------------------------------------------------------
# Esqueleto: nombre -> (cabeza, cola, padre)
# --------------------------------------------------------------------------
def definir_huesos(L):
    k = L["k"]
    h = {
        "Hips": ((0, 0, 0.95), (0, 0, 1.2), None),
        "Pierna.L": ((0.17 * k, 0, 0.95), (0.17 * k, 0, 0.2), "Hips"),
        "Pierna.R": ((-0.17 * k, 0, 0.95), (-0.17 * k, 0, 0.2), "Hips"),
        "Torso": ((0, 0, 1.2), (0, 0, 1.6), "Hips"),
        "Cabeza": ((0, 0, 1.6), (0, 0, 2.5), "Torso"),
        "Brazo.L": ((0.36 * k, 0, 1.45), (0.46 * k, 0, 0.85), "Torso"),
        "Brazo.R": ((-0.36 * k, 0, 1.45), (-0.46 * k, 0, 0.85), "Torso"),
        "Mochila": ((0, 0.3, 1.2), (0, 0.3, 1.55), "Torso"),
        "Bufanda": ((0.1, 0.22, 1.55), (0.1, 0.3, 1.1), "Torso"),
        "Sombrero": ((0, 0, 2.3), (0, 0, 2.65), "Cabeza"),
        "Ojo.L": ((0.17, -0.46, 2.0), (0.17, -0.46, 2.12), "Cabeza"),
        "Ojo.R": ((-0.17, -0.46, 2.0), (-0.17, -0.46, 2.12), "Cabeza"),
    }
    if L["fem"]:
        h["Coleta"] = ((0, 0.42, 2.1), (0, 0.55, 1.6), "Cabeza")
    return h


# --------------------------------------------------------------------------
# Modelado
# --------------------------------------------------------------------------
def modelar(b, L):
    k = L["k"]
    skin, fem = L["skin"], L["fem"]

    # ---- Cabeza (estilo cuento: grande, con ojos grandes) ----
    hueso(b, "Cabeza")
    elip(b, (0, 0, 1.98), (0.52, 0.49, 0.5), skin, seg=20, anillos=14)
    for s in (-1, 1):
        elip(b, (s * 0.5, 0.02, 1.98), (0.07, 0.05, 0.09), skin, seg=8, anillos=6)               # orejas
        elip(b, (s * 0.3, -0.4, 1.88), (0.09, 0.03, 0.06), 0xE58F7A, seg=8, anillos=6)           # mejillas
        elip(b, (s * 0.17, -0.455, 2.22), (0.085, 0.02, 0.02 if fem else 0.03), L["hair"],
             rot=roty(s * 0.18), seg=8, anillos=5)                                                # cejas
        if fem:
            elip(b, (s * 0.17, -0.46, 2.1), (0.1, 0.02, 0.018), 0x1A1410, rot=roty(-s * 0.3), seg=8, anillos=5)  # pestañas
    elip(b, (0, -0.495, 1.94), (0.045, 0.04, 0.04), skin, seg=8, anillos=6)                      # nariz
    elip(b, (0, -0.485, 1.8), (0.05, 0.015, 0.015), 0xB5524A if fem else 0x6A3A2A, seg=8, anillos=5)  # boca
    # pelo
    perfil_pelo = [(0.57 * math.sin(math.radians(a)), 0.55 * math.cos(math.radians(a))) for a in range(112, -1, -14)]
    torno(b, perfil_pelo, L["hair"], centro=(0, 0.05, 2.0), rot=rotx(-0.5), seg=18)
    if fem:
        elip(b, (0, -0.33, 2.3), (0.36, 0.13, 0.14), L["hair"], rot=rotx(0.3), seg=12, anillos=8)       # flequillo
        for s in (-1, 1):
            elip(b, (s * 0.46, -0.02, 1.88), (0.1, 0.12, 0.3), L["hair"], seg=10, anillos=8)             # mechones
    # ojos grandes (hueso propio para parpadear)
    for s, nombre in ((1, "Ojo.L"), (-1, "Ojo.R")):
        hueso(b, nombre)
        elip(b, (s * 0.17, -0.455, 2.0), (0.12, 0.045, 0.16), 0xFAF6EE, seg=14, anillos=10)
        elip(b, (s * 0.17, -0.488, 2.0), (0.078, 0.03, 0.115), 0x4A2F1B if not fem else 0x3A5A3A, seg=12, anillos=8)
        elip(b, (s * 0.17, -0.505, 2.0), (0.04, 0.02, 0.07), 0x1A1410, seg=10, anillos=7)
        elip(b, (s * 0.2, -0.52, 2.06), (0.026, 0.012, 0.03), 0xFFFFFF, seg=8, anillos=6)

    # ---- Sombrero de explorador ----
    hueso(b, "Sombrero")
    torno(b, [(0.43, 0.0), (0.70, -0.03), (0.98, 0.0), (1.03, 0.09), (0.98, 0.13), (0.70, 0.07), (0.50, 0.06),
              (0.47, 0.14), (0.455, 0.34), (0.38, 0.47), (0.22, 0.51), (0.0, 0.46)],
          L["hat"], centro=(0, 0, 2.3), rot=rotx(-0.06), seg=22)
    torno(b, [(0.477, 0.08), (0.482, 0.18)], L["band"], centro=(0, 0, 2.3), rot=rotx(-0.06), seg=22)
    if not fem:
        for s in (-1, 1):
            toro(b, (s * 0.14, -0.46, 2.5), 0.07, 0.022, 0x2B2B2B, rot=rotx(math.pi / 2), ts=12, rs=6)
            torno(b, [(0.0, 0.0), (0.06, 0.0)], 0xA8D8E8, centro=(s * 0.14, -0.475, 2.5), rot=rotx(-math.pi / 2), seg=12)
    else:
        tubo(b, [(0.47, -0.05, 2.42), (0.62, 0.05, 2.62), (0.7, 0.15, 2.58)], [0.03, 0.04, 0.02], 0xE8372C, sides=6)
    if fem:
        hueso(b, "Coleta")
        tubo(b, [(0, 0.42, 2.1), (0, 0.56, 1.95), (0, 0.6, 1.7), (0, 0.55, 1.5)], [0.08, 0.11, 0.1, 0.05], L["hair"], sides=10)
        elip(b, (0, 0.46, 2.08), (0.07, 0.07, 0.07), 0xE8372C, seg=8, anillos=6)

    # ---- Torso (suave, con chaleco) ----
    hueso(b, "Torso")
    elip(b, (0, 0, 1.22), (0.31 * k, 0.25, 0.37), L["shirt"], seg=18, anillos=12)
    elip(b, (0, 0, 1.58), (0.12, 0.12, 0.08), skin, seg=10, anillos=6)                            # cuello
    torno(b, [(0.30 * k, 0.99), (0.335 * k, 1.1), (0.34 * k, 1.28), (0.31 * k, 1.42), (0.23 * k, 1.45)],
          L["vest"], seg=18, escala=(1, 0.8, 1))
    toro(b, (0, 0, 1.62), 0.19 * k, 0.075, L["scarf"], ts=20, rs=8)                                # bufanda
    for s in (-1, 1):                                                                              # bolsillos de pecho
        superel(b, (s * 0.14 * k, -0.2, 1.22), (0.08, 0.03, 0.07), 4, L["vest"], seg=10, anillos=6)
    for s in (-1, 1):                                                                              # correas de mochila
        tubo(b, [(s * 0.2 * k, 0.24, 1.5), (s * 0.22 * k, 0.0, 1.55), (s * 0.19 * k, -0.2, 1.2)],
             [0.035, 0.035, 0.035], L["leather"], sides=6)
    if fem:
        tubo(b, [(0.14, -0.05, 1.62), (0.09, -0.22, 1.38)], [0.014, 0.014], L["leather"], sides=5)
        tubo(b, [(-0.14, -0.05, 1.62), (-0.09, -0.22, 1.38)], [0.014, 0.014], L["leather"], sides=5)
        for s in (-1, 1):
            tubo(b, [(s * 0.075, -0.2, 1.33), (s * 0.075, -0.36, 1.33)], [0.052, 0.058], 0x2B2B2B, sides=8)
    # ---- Mochila (secundaria) ----
    hueso(b, "Mochila")
    superel(b, (0, 0.36, 1.22), (0.29, 0.16, 0.36), 4, L["pack"], seg=16, anillos=10)
    superel(b, (0, 0.37, 1.52), (0.3, 0.18, 0.11), 4, L["pack"], seg=16, anillos=8)
    superel(b, (0, 0.52, 1.18), (0.17, 0.05, 0.12), 4, 0x3A2A18, seg=12, anillos=8)
    for s in (-1, 1):
        superel(b, (s * 0.31, 0.36, 1.1), (0.07, 0.11, 0.17), 3, L["pack"], seg=10, anillos=8)
    if not fem:
        tubo(b, [(-0.3, 0.36, 1.78), (0.3, 0.36, 1.78)], [0.105, 0.105], L["bedroll"], sides=10)
        for x in (-0.17, 0.17):
            tubo(b, [(x, 0.36, 1.78), (x + 0.001, 0.36, 1.78)], [0.112, 0.112], L["leather"], sides=10, redondo=False)
    # ---- Bufanda (cola que ondea) ----
    hueso(b, "Bufanda")
    tubo(b, [(0.1, 0.24, 1.55), (0.12, 0.3, 1.4), (0.12, 0.34, 1.2)], [0.06, 0.055, 0.04], L["scarf"], sides=8)

    # ---- Cadera y equipo ----
    hueso(b, "Hips")
    elip(b, (0, 0, 1.0), (0.31 * k, 0.24, 0.19), L["pants"], seg=16, anillos=10)
    torno(b, [(0.325 * k, 0.96), (0.33 * k, 1.04)], L["leather"], seg=16, escala=(1, 0.8, 1))       # cinturón
    superel(b, (0, -0.2, 1.0), (0.05, 0.015, 0.04), 4, L["metal"], seg=8, anillos=6)               # hebilla
    superel(b, (0.3 * k, -0.15, 0.95), (0.08, 0.06, 0.08), 4, L["leather"], seg=10, anillos=8)      # bolsa
    if not fem:
        elip(b, (-0.36, -0.05, 0.92), (0.05, 0.12, 0.14), L["metal"], seg=12, anillos=8)             # cantimplora
        tubo(b, [(-0.36, -0.12, 1.02), (-0.36, -0.12, 1.06)], [0.025, 0.025], L["leather"], sides=6)

    # ---- Piernas ----
    for s, nombre in ((1, "Pierna.L"), (-1, "Pierna.R")):
        hueso(b, nombre)
        x = s * 0.17 * k
        tubo(b, [(x, 0, 0.9), (x, 0, 0.55), (x, 0, 0.36)], [0.135 * (k ** 0.5), 0.115, 0.105], L["pants"], sides=10)
        torno(b, [(0.12, 0.3), (0.125, 0.4)], L["cuff"], centro=(x, 0, 0), seg=12)                    # puño
        tubo(b, [(x, 0, 0.34), (x, 0, 0.18)], [0.115, 0.12], L["shoes"], sides=10)                    # caña de bota
        elip(b, (x, -0.09, 0.11), (0.14, 0.24, 0.115), L["shoes"], seg=12, anillos=8)                  # pie
        superel(b, (x + s * 0.12 * k, 0.02, 0.62), (0.03, 0.065, 0.075), 4, L["pants"], seg=8, anillos=6)  # bolsillo cargo

    # ---- Brazos ----
    for s, nombre in ((1, "Brazo.L"), (-1, "Brazo.R")):
        hueso(b, nombre)
        sh = (s * 0.36 * k, 0, 1.45)
        mano = (s * 0.46 * k, 0, 0.9)
        elip(b, sh, (0.15, 0.15, 0.15), L["shirt"], seg=10, anillos=8)
        tubo(b, [sh, (s * 0.41 * k, 0, 1.18), (s * 0.45 * k, 0, 0.95)], [0.11, 0.1, 0.09], L["shirt"], sides=10)
        torno(b, [(0.095, 0.0), (0.098, 0.07)], L["leather"], centro=(s * 0.455 * k, 0, 0.9), seg=10)  # muñequera
        elip(b, (s * 0.47 * k, 0, 0.8), (0.12, 0.115, 0.125), skin, seg=10, anillos=8)                  # mano
        elip(b, (s * 0.37 * k, -0.07, 0.82), (0.05, 0.05, 0.07), skin, rot=roty(s * 0.5), seg=8, anillos=6)  # pulgar


# --------------------------------------------------------------------------
# Armadura y pesos
# --------------------------------------------------------------------------
def crear_armadura(nombre, huesos, loc):
    for viejo in [o for o in bpy.data.objects if o.name == nombre]:
        bpy.data.objects.remove(viejo, do_unlink=True)
    data = bpy.data.armatures.new(nombre)
    obj = bpy.data.objects.new(nombre, data)
    obj.location = loc
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        if o is not None:
            o.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (cab, col, padre) in huesos.items():
        eb = data.edit_bones.new(n)
        eb.head, eb.tail = Vector(cab), Vector(col)
        if padre:
            eb.parent = data.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.show_in_front = True
    return obj


def crear_malla(b, nombre, arm, grosor):
    for viejo in [o for o in bpy.data.objects if o.name == nombre]:
        bpy.data.objects.remove(viejo, do_unlink=True)
    contorno = material_contorno()
    mesh = bpy.data.meshes.new(nombre)
    for color in b.colores:
        mesh.materials.append(material_pintura(color))
        mesh.materials.append(contorno)
    b.bm.verts.index_update()
    por_hueso = {}
    for verts, hu in b.piezas:
        por_hueso.setdefault(hu, []).extend(v.index for v in verts)
    b.bm.to_mesh(mesh)
    b.bm.free()
    obj = bpy.data.objects.new(nombre, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = arm
    for hu, idx in por_hueso.items():
        obj.vertex_groups.new(name=hu).add(idx, 1.0, "REPLACE")
    mod = obj.modifiers.new("Armadura", "ARMATURE")
    mod.object = arm
    sol = obj.modifiers.new("NPR_Contorno", "SOLIDIFY")
    sol.thickness = -grosor
    sol.use_flip_normals = True
    sol.use_quality_normals = True
    sol.material_offset = 1
    sol.material_offset_rim = 1
    return obj


# --------------------------------------------------------------------------
# Animaciones (poses por fórmula; rotaciones en ejes del mundo)
# --------------------------------------------------------------------------
def pose_cero():
    return {"rot": {}, "loc": {}, "esc": {}}


def aplicar_pose(arm, pose, frame):
    for pb in arm.pose.bones:
        B = pb.bone.matrix_local.to_3x3()
        rx, ry, rz = pose["rot"].get(pb.name, (0.0, 0.0, 0.0))
        Rw = Euler((rx, ry, rz), "XYZ").to_matrix()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (B.inverted() @ Rw @ B).to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        if pb.name in pose["loc"]:
            pb.location = B.inverted() @ Vector(pose["loc"][pb.name])
            pb.keyframe_insert("location", frame=frame)
        if pb.name in pose["esc"]:
            pb.scale = pose["esc"][pb.name]
            pb.keyframe_insert("scale", frame=frame)


def parpadeo(f, inicio=30, dur=4):
    """Escala vertical de los ojos: abre, cierra, abre."""
    if inicio <= f <= inicio + dur:
        u = (f - inicio) / dur
        y = 1.0 - 0.9 * math.sin(math.pi * u)
        return (1.0, y, 1.0)
    return (1.0, 1.0, 1.0)


def anim_reposo(f, N=48):
    t, s = 2 * math.pi * f / N, math.sin
    p = pose_cero()
    p["loc"]["Hips"] = (0, 0, 0.012 * s(2 * t))
    p["rot"] = {
        "Torso": (0.02 * s(t), 0, 0.02 * s(t + 1)),
        "Cabeza": (0.015 * s(t + 0.6), 0.025 * s(t + 0.5), 0.05 * s(t)),
        "Brazo.L": (0.05 * s(t + 0.5), -0.03 * s(t), 0),
        "Brazo.R": (-0.05 * s(t + 0.5), 0.03 * s(t), 0),
        "Sombrero": (-0.04 * s(t - 0.8), 0.02 * s(t), 0.03 * s(t - 0.5)),
        "Coleta": (0.1 * s(t - 1.0), 0.04 * s(2 * t), 0.06 * s(t - 0.8)),
        "Bufanda": (0.12 * s(t - 0.9), 0.05 * s(2 * t), 0.06 * s(t - 0.4)),
        "Mochila": (0.015 * s(t - 0.6), 0, 0),
    }
    p["esc"]["Ojo.L"] = p["esc"]["Ojo.R"] = parpadeo(f)
    return p


def _ciclo_marcha(f, N, amp, brazos, rebote, inclina):
    t, s = 2 * math.pi * f / N, math.sin
    p = pose_cero()
    p["loc"]["Hips"] = (0, 0, rebote * 0.5 * (1 + math.cos(2 * t)) - rebote * 0.5)
    p["rot"] = {
        "Hips": (inclina * 0.4, 0.04 * s(t), 0.06 * s(t)),
        "Pierna.L": (-amp * s(t), 0, 0),
        "Pierna.R": (amp * s(t), 0, 0),
        "Brazo.L": (brazos * s(t), 0.08, 0),
        "Brazo.R": (-brazos * s(t), -0.08, 0),
        "Torso": (inclina * 0.6, 0.03 * s(t), -0.1 * amp * s(t)),
        "Cabeza": (-inclina * 0.6 + 0.02 * s(2 * t), 0, 0.1 * amp * s(t)),
        "Sombrero": (-0.12 * s(2 * t - 0.8) * (0.5 + amp), 0, 0.04 * s(t - 0.6)),
        "Coleta": (0.25 * s(2 * t - 1.0) * (0.5 + amp) + 0.1, 0.1 * s(t - 0.6), 0.2 * s(t - 0.8)),
        "Bufanda": (0.3 * s(2 * t - 0.9) * (0.5 + amp) + 0.1, 0.1 * s(t - 0.4), 0.15 * s(t - 0.6)),
        "Mochila": (0.05 * s(2 * t - 0.5), 0, 0.05 * s(t)),
    }
    p["esc"]["Ojo.L"] = p["esc"]["Ojo.R"] = (1.0, 1.0, 1.0)
    return p


def anim_caminar(f):
    return _ciclo_marcha(f, 24, 0.55, 0.5, 0.05, 0.03)


def anim_correr(f):
    return _ciclo_marcha(f, 16, 0.95, 1.0, 0.1, 0.22)


def anim_saludar(f, N=48):
    t, s = 2 * math.pi * f / N, math.sin
    p = anim_reposo(f, N)
    p["rot"]["Brazo.R"] = (0.0, 2.35 + 0.28 * s(4 * t), 0.0)
    p["rot"]["Cabeza"] = (0.02, 0.0, 0.12 * s(t))
    p["rot"]["Torso"] = (0.0, 0.0, 0.05 * s(t))
    return p


SALTO = {  # frame: (hips_z, pierna_L, pierna_R, brazos, torso_x, sombrero_x)
    1: (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    6: (-0.14, 0.0, 0.0, 0.7, 0.18, 0.1),
    11: (0.28, -0.4, 0.2, -2.7, -0.05, -0.2),
    17: (0.5, -0.65, 0.1, -2.9, -0.1, -0.35),
    24: (-0.1, 0.0, 0.0, 0.3, 0.12, 0.2),
    30: (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
}


def anim_saltar(f):
    p = pose_cero()
    h, pl, pr, br, tx, sx = SALTO[f]
    p["loc"]["Hips"] = (0, 0, h)
    p["rot"] = {"Pierna.L": (pl, 0, 0), "Pierna.R": (pr, 0, 0), "Brazo.L": (br, 0.15 if br < -1 else 0, 0),
                "Brazo.R": (br, -0.15 if br < -1 else 0, 0), "Torso": (tx, 0, 0), "Cabeza": (-tx * 0.6, 0, 0),
                "Sombrero": (sx, 0, 0), "Coleta": (sx * 1.2, 0, 0), "Bufanda": (sx * 1.2, 0, 0), "Mochila": (-sx * 0.3, 0, 0)}
    p["esc"]["Ojo.L"] = p["esc"]["Ojo.R"] = (1.0, 1.0, 1.0)
    return p


ANIMACIONES = {
    "Reposo": (range(0, 49), anim_reposo),
    "Caminar": (range(0, 25), anim_caminar),
    "Correr": (range(0, 17), anim_correr),
    "Saludar": (range(0, 49), anim_saludar),
    "Saltar": (sorted(SALTO), anim_saltar),
}


def crear_animaciones(arm, existentes):
    ad = arm.animation_data_create()
    prefijo = arm.name + "_"
    for nombre, (frames, fn) in ANIMACIONES.items():
        for a in [a for a in bpy.data.actions if a.name == prefijo + nombre]:
            bpy.data.actions.remove(a)
        accion = bpy.data.actions.new(prefijo + nombre)
        accion.use_fake_user = True
        ad.action = accion
        for f in frames:
            pose = fn(f)
            pose["rot"] = {k: v for k, v in pose["rot"].items() if k in existentes}
            aplicar_pose(arm, pose, f if nombre == "Saltar" else 1 + f)
        pista = ad.nla_tracks.new()
        pista.name = nombre
        pista.strips.new(nombre, 1, accion)
    ad.action = None
    # vuelve a la pose de reposo
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


# --------------------------------------------------------------------------
# Exportar a glTF (materiales simples: el juego aplica su propio toon)
# --------------------------------------------------------------------------
def exportar_glb(malla, arm, carpeta):
    import os
    originales = list(malla.data.materials)
    gris = bpy.data.materials.get("GLB_Contorno") or bpy.data.materials.new("GLB_Contorno")
    simples = []
    for m in originales:
        if m.name.startswith("NPR_Cuento_"):
            h = int(m.name.split("_")[-1], 16)
            s = bpy.data.materials.get(f"GLB_{h:06X}") or bpy.data.materials.new(f"GLB_{h:06X}")
            s.use_nodes = True
            s.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb_lineal(h), 1.0)
            s.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
            simples.append(s)
        else:
            simples.append(gris)
    for i, s in enumerate(simples):
        malla.data.materials[i] = s
    sol = malla.modifiers.get("NPR_Contorno")
    if sol:
        sol.show_viewport = sol.show_render = False
    for o in bpy.context.view_layer.objects:
        if o is not None:
            o.select_set(False)
    malla.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    ruta = os.path.join(carpeta, arm.name + ".glb")
    try:
        bpy.ops.export_scene.gltf(filepath=ruta, export_format="GLB", use_selection=True,
                                  export_animations=True, export_animation_mode="NLA_TRACKS", export_apply=False)
    finally:
        for i, m in enumerate(originales):
            malla.data.materials[i] = m
        if sol:
            sol.show_viewport = sol.show_render = True
    return ruta


# --------------------------------------------------------------------------
# Escena y principal
# --------------------------------------------------------------------------
def preparar_escena():
    scene = bpy.context.scene
    scene.render.fps = FPS
    if LIMPIAR_ESCENA:
        for o in list(bpy.data.objects):
            if o.name.split(".")[0] in ("Cube", "Light", "Sol_Acuarela"):
                bpy.data.objects.remove(o, do_unlink=True)
        sd = bpy.data.lights.get("Sol_Acuarela") or bpy.data.lights.new("Sol_Acuarela", "SUN")
        sd.energy = SUN_ENERGY
        sd.angle = math.radians(8.0)
        sun = bpy.data.objects.new("Sol_Acuarela", sd)
        sun.rotation_euler = [math.radians(a) for a in SUN_ROTATION_DEG]
        sun.location = (3.0, -3.0, 4.0)
        scene.collection.objects.link(sun)
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if engine in engines:
            scene.render.engine = engine
            break
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces[0].shading.type = "RENDERED"


def construir(clave, x):
    L = LOOKS[clave]
    for viejo in [o for o in bpy.data.objects if o.name.startswith(L["nombre"])]:
        bpy.data.objects.remove(viejo, do_unlink=True)
    huesos = definir_huesos(L)
    arm = crear_armadura(L["nombre"], huesos, (x, 0, 0))
    b = Builder()
    modelar(b, L)
    malla = crear_malla(b, L["nombre"] + "_Malla", arm, OUTLINE)
    crear_animaciones(arm, set(huesos))
    if EXPORTAR_GLB:
        print("[Cuento] glb:", exportar_glb(malla, arm, EXPORTAR_GLB))
    return arm


def step(nombre, fn, *args):
    try:
        res = fn(*args)
        print(f"[Cuento] OK: {nombre}")
        return res
    except Exception:
        print(f"[Cuento] ERROR en '{nombre}':")
        traceback.print_exc()
        return None


def main():
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    step("Escena", preparar_escena)
    n = len(CREAR)
    for i, clave in enumerate(CREAR):
        step(clave, construir, clave, (i - (n - 1) / 2) * SEPARACION)
    print("[Cuento] Terminado. Revisa la consola del sistema por errores.")


main()
