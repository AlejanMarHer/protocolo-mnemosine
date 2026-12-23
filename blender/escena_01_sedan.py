"""Protocolo Mnemosine · Escena 01: Sedán accidentado (23:40).

Construye la escena completa por código en una ESCENA NUEVA llamada "Mnemosine 01 - Sedan".
No borra ni modifica nada de lo que ya exista en el archivo.

En Blender: pestaña Scripting > Open > este archivo > Run Script (Alt+P).
Por consola: blender -b -P escena_01_sedan.py -- salida.blend [render.png]
Requiere Blender 4.2 o posterior.
"""
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise

NOMBRE = "Mnemosine 01 - Sedan"
rnd = random.Random(2340)          # 23:40
R = math.radians

# ------------------------------------------------------------------ escena
esc = bpy.data.scenes.new(NOMBRE)
def coleccion(n, padre=None):
    c = bpy.data.collections.new(n)
    (padre or esc.collection).children.link(c)
    return c
C = {k: coleccion(v) for k, v in dict(
    auto="Sedan", entorno="Entorno", instituto="Instituto San Marcos", reja="Reja",
    bosque="Bosque", clima="Lluvia, humo y rayo", luces="Luces y camara", util="Auxiliares").items()}

def objeto(nombre, datos, col, mat=None, loc=(0, 0, 0), padre=None):
    o = bpy.data.objects.new(nombre, datos)
    o.location = loc
    C[col].objects.link(o)
    if mat is not None and hasattr(datos, "materials"):
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            datos.materials.append(m)
    if padre: o.parent = padre
    return o

def malla(nombre, v, f, col, mat=None, suave=False, idx=None, **k):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(p) for p in v], [], f)
    if idx: me.polygons.foreach_set("material_index", idx)
    if suave: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    return objeto(nombre, me, col, mat, **k)

def caja_vf(x0, x1, y0, y1, z0, z1):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, f
def caja(nombre, a, col, mat, bisel=0, **k):
    o = malla(nombre, *caja_vf(*a), col, mat, **k)
    if bisel:
        b = o.modifiers.new("Bisel", "BEVEL"); b.width = bisel; b.segments = 3; b.limit_method = "ANGLE"
    return o

def tubo(nombre, puntos, radio, col, mat, res=3, tipo="POLY", radios=None, **k):
    """puntos: lista de puntos o lista de polilineas."""
    cu = bpy.data.curves.new(nombre, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radio; cu.bevel_resolution = res; cu.use_fill_caps = True
    lineas = puntos if isinstance(puntos[0][0], (list, tuple, Vector)) else [puntos]
    for i, l in enumerate(lineas):
        s = cu.splines.new(tipo); s.points.add(len(l) - 1)
        for j, p in enumerate(l):
            s.points[j].co = (*p, 1)
            if radios: s.points[j].radius = radios[i][j]
        if tipo == "NURBS": s.use_endpoint_u = True; s.order_u = 4
    return objeto(nombre, cu, col, mat, **k)

class Bolsa:
    """Acumula geometria para crear un solo objeto."""
    def __init__(s): s.v, s.f = [], []
    def add(s, v, f):
        n = len(s.v); s.v += v; s.f += [tuple(i + n for i in q) for q in f]
    def cilindro(s, a, b, r0, r1=None, n=8):
        a, b = Vector(a), Vector(b); r1 = r0 if r1 is None else r1
        q = (b - a).to_track_quat("Z", "Y"); v = []
        for c, r in ((a, r0), (b, r1)):
            v += [c + q @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0)) for i in range(n)]
        s.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))])

def orienta(o):
    """Normales hacia afuera (imprescindible para los recortes booleanos)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

def suave(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def interp(xs, ys, x):
    """Interpolacion cubica monotona simple (suave por tramos)."""
    if x <= xs[0]: return ys[0]
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
            def m(j):
                if j == 0: return (ys[1] - ys[0]) / (xs[1] - xs[0])
                if j == len(xs) - 1: return (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
                return (ys[j + 1] - ys[j - 1]) / (xs[j + 1] - xs[j - 1])
            t2, t3 = t * t, t * t * t
            return (2*t3-3*t2+1)*ys[i] + (t3-2*t2+t)*h*m(i) + (-2*t3+3*t2)*ys[i+1] + (t3-t2)*h*m(i+1)
    return ys[-1]

# ------------------------------------------------------------------ materiales
NIEBLA, DENS = (0.010, 0.0135, 0.020, 1), 0.017

class Mat:
    def __init__(s, nombre, niebla=True):
        s.m = bpy.data.materials.new("MN " + nombre)
        s.m.use_nodes = True
        s.t = s.m.node_tree; s.t.nodes.clear()
        s.sal = s.t.nodes.new("ShaderNodeOutputMaterial"); s.niebla = niebla
    def n(s, tipo, _in=None, **k):
        nd = s.t.nodes.new("ShaderNode" + tipo)
        for a, b in k.items(): setattr(nd, a, b)
        for a, b in (_in or {}).items():
            if isinstance(b, bpy.types.NodeSocket): s.t.links.new(b, nd.inputs[a])
            else: nd.inputs[a].default_value = b
        return nd
    def rampa(s, fac, paradas):
        nd = s.n("ValToRGB", {0: fac}); e = nd.color_ramp.elements
        while len(e) < len(paradas): e.new(0.5)
        for el, (p, c) in zip(e, paradas):
            el.position = p; el.color = c if len(c) == 4 else (*c, 1)
        return nd.outputs[0]
    def mate(s, op, a, b=0.0):
        return s.n("Math", {0: a, 1: b}, operation=op).outputs[0]
    def fin(s, sh):
        """Niebla por distancia dentro del propio material: sin ruido y barata."""
        if s.niebla:
            d = s.n("CameraData").outputs["View Z Depth"]
            f = s.mate("SUBTRACT", 1.0, s.mate("EXPONENT", s.mate("MULTIPLY", d, -DENS)))
            lp = s.n("LightPath").outputs["Is Camera Ray"]
            em = s.n("Emission", {"Color": NIEBLA, "Strength": 1.0}).outputs[0]
            sh = s.n("MixShader", {0: s.mate("MULTIPLY", f, lp), 1: sh, 2: em}).outputs[0]
        s.t.links.new(sh, s.sal.inputs[0]); return s.m

def simple(nombre, color, rug=0.5, metal=0.0, capa=0.0, **k):
    M = Mat(nombre)
    return M.fin(M.n("BsdfPrincipled", {"Base Color": (*color, 1), "Roughness": rug, "Metallic": metal,
                 "Coat Weight": capa, "Coat Roughness": 0.05, **k}).outputs[0])
def emisor(nombre, color, fuerza, niebla=True):
    M = Mat(nombre, niebla)
    return M.fin(M.n("Emission", {"Color": (*color, 1), "Strength": fuerza}).outputs[0])

def m_pintura():
    M = Mat("Pintura negra mojada"); co = M.n("TexCoord").outputs["Object"]
    gotas = M.n("TexVoronoi", {"Vector": co, "Scale": 55.0}).outputs["Distance"]
    g = M.rampa(gotas, [(0.0, (1, 1, 1)), (0.32, (0, 0, 0))])
    b = M.n("Bump", {"Height": g, "Strength": 0.22, "Distance": 0.004}).outputs[0]
    return M.fin(M.n("BsdfPrincipled", {"Base Color": (0.006, 0.007, 0.009, 1), "Metallic": 0.35, "Roughness": 0.24,
                 "Coat Weight": 1.0, "Coat Roughness": 0.04, "Normal": b, "Coat Normal": b}).outputs[0])
def m_vidrio(nombre="Vidrio", op=0.30):
    M = Mat(nombre)
    g = M.n("BsdfGlossy", {"Color": (0.75, 0.85, 1, 1), "Roughness": 0.04}).outputs[0]
    t = M.n("BsdfTransparent", {"Color": (0.55, 0.62, 0.68, 1)}).outputs[0]
    f = M.n("LayerWeight", {"Blend": op}).outputs["Fresnel"]
    return M.fin(M.n("MixShader", {0: f, 1: t, 2: g}).outputs[0])
def m_asfalto():
    M = Mat("Asfalto mojado"); co = M.n("TexCoord").outputs["Object"]
    ch = M.n("TexNoise", {"Vector": co, "Scale": 0.55, "Detail": 5.0, "Roughness": 0.6}).outputs[0]
    charco = M.rampa(ch, [(0.38, (0, 0, 0)), (0.62, (1, 1, 1))])
    grano = M.n("TexNoise", {"Vector": co, "Scale": 90.0, "Detail": 3.0}).outputs[0]
    onda = M.n("TexNoise", {"Vector": co, "Scale": 9.0, "Detail": 3.0}).outputs[0]
    h = M.n("Mix", {0: charco, 2: grano, 3: onda}, data_type="FLOAT").outputs[0]
    b = M.n("Bump", {"Height": h, "Strength": 0.42, "Distance": 0.014}).outputs[0]
    rug = M.n("Mix", {0: charco, 2: 0.20, 3: 0.060}, data_type="FLOAT").outputs[0]
    return M.fin(M.n("BsdfPrincipled", {"Base Color": (0.011, 0.012, 0.014, 1), "Roughness": rug,
                 "Specular IOR Level": 0.85, "Normal": b}).outputs[0])
def m_hormigon():
    M = Mat("Hormigon"); co = M.n("TexCoord").outputs["Object"]
    est = M.n("Mapping", {"Vector": co, "Scale": (1.6, 1.6, 0.16)}).outputs[0]
    ch = M.n("TexNoise", {"Vector": est, "Scale": 1.4, "Detail": 8.0, "Roughness": 0.7}).outputs[0]
    col = M.rampa(ch, [(0.30, (0.018, 0.018, 0.019)), (0.52, (0.085, 0.083, 0.080)), (0.75, (0.15, 0.146, 0.138))])
    fino = M.n("TexNoise", {"Vector": co, "Scale": 14.0, "Detail": 8.0}).outputs[0]
    b = M.n("Bump", {"Height": fino, "Strength": 0.45, "Distance": 0.05}).outputs[0]
    return M.fin(M.n("BsdfPrincipled", {"Base Color": col, "Roughness": 0.62, "Normal": b}).outputs[0])
def m_corteza():
    M = Mat("Corteza"); co = M.n("TexCoord").outputs["Object"]
    est = M.n("Mapping", {"Vector": co, "Scale": (1, 1, 0.22)}).outputs[0]
    r = M.n("TexNoise", {"Vector": est, "Scale": 22.0, "Detail": 9.0, "Roughness": 0.7}).outputs[0]
    col = M.rampa(r, [(0.35, (0.008, 0.006, 0.005)), (0.62, (0.075, 0.050, 0.034))])
    b = M.n("Bump", {"Height": r, "Strength": 1.0, "Distance": 0.05}).outputs[0]
    return M.fin(M.n("BsdfPrincipled", {"Base Color": col, "Roughness": 0.5, "Normal": b}).outputs[0])
def m_terreno():
    M = Mat("Terreno y roca"); co = M.n("TexCoord").outputs["Object"]
    r = M.n("TexNoise", {"Vector": co, "Scale": 0.9, "Detail": 10.0, "Roughness": 0.68}).outputs[0]
    roca = M.rampa(r, [(0.35, (0.012, 0.012, 0.013)), (0.65, (0.050, 0.048, 0.045))])
    hierba = M.rampa(r, [(0.35, (0.006, 0.008, 0.005)), (0.7, (0.026, 0.030, 0.017))])
    nz = M.n("SeparateXYZ", {0: M.n("NewGeometry").outputs["Normal"]}).outputs[2]
    f = M.rampa(nz, [(0.62, (0, 0, 0)), (0.86, (1, 1, 1))])
    col = M.n("MixRGB", {0: f, 1: roca, 2: hierba}).outputs[0]
    b = M.n("Bump", {"Height": r, "Strength": 1.0, "Distance": 0.35}).outputs[0]
    return M.fin(M.n("BsdfPrincipled", {"Base Color": col, "Roughness": 0.8, "Specular IOR Level": 0.12, "Normal": b}).outputs[0])
def m_halo(nombre, color, fuerza, potencia=2.6):
    """Resplandor: disco transparente con caida radial (sustituye al glare del compositor)."""
    M = Mat(nombre, False); co = M.n("TexCoord").outputs["Object"]
    d = M.n("VectorMath", {0: co}, operation="LENGTH").outputs["Value"]
    f = M.mate("POWER", M.mate("MAXIMUM", M.mate("SUBTRACT", 1.0, d), 0.0), potencia)
    f = M.mate("MULTIPLY", f, M.n("LightPath").outputs["Is Camera Ray"])
    e = M.n("Emission", {"Color": (*color, 1), "Strength": M.mate("MULTIPLY", f, fuerza)}).outputs[0]
    return M.fin(M.n("AddShader", {0: M.n("BsdfTransparent").outputs[0], 1: e}).outputs[0])

PINTURA, VIDRIO = m_pintura(), m_vidrio()
HORMIGON, TERRENO, CORTEZA = m_hormigon(), m_terreno(), m_corteza()
NEGRO = simple("Plastico negro", (0.008, 0.008, 0.009), 0.45)
GOMA = simple("Goma", (0.010, 0.010, 0.010), 0.55)
LLANTA = simple("Llanta", (0.20, 0.20, 0.21), 0.28, 1.0)
HIERRO = simple("Hierro forjado", (0.012, 0.012, 0.013), 0.30, 0.7)
CUERO = simple("Cuero tostado", (0.33, 0.19, 0.095), 0.45)
TAPIZ = simple("Tapizado interior", (0.12, 0.075, 0.042), 0.7)
FARO = emisor("Faro encendido", (1.0, 0.66, 0.30), 13)
AMBAR = emisor("Ventana ambar", (1.0, 0.52, 0.14), 1.7)
LAMPARA = emisor("Lampara de pilar", (1.0, 0.62, 0.26), 11)
ROJO = emisor("Ventana roja", (1.0, 0.012, 0.010), 3.2)
RAYO = emisor("Rayo", (0.72, 0.82, 1.0), 26, False)

# ------------------------------------------------------------------ sedan
# Ejes locales: +X hacia el frente, +Y lado del conductor (el que se ve), Z arriba.
auto = objeto("SEDAN (mover todo)", None, "auto"); auto.empty_display_size = 1.2
auto.location = (-1.30, 1.2, 0); auto.rotation_euler[2] = math.atan2(-0.43, -0.90)

XS = [-2.32, -2.22, -1.75, -1.0, 0.0, 0.9, 1.5, 2.0, 2.2, 2.30]
WS = [0.66, 0.79, 0.88, 0.905, 0.91, 0.90, 0.885, 0.83, 0.75, 0.62]
ZT = [0.84, 0.955, 0.995, 0.975, 0.955, 0.935, 0.885, 0.80, 0.735, 0.66]
ZB = [0.44, 0.31, 0.25, 0.20, 0.19, 0.19, 0.20, 0.22, 0.27, 0.36]
def costado(x, z):
    """Semiancho de la carroceria a la altura z."""
    w, t, b = (interp(XS, a, x) for a in (WS, ZT, ZB))
    s = max(-1, min(1, (z - (t + b) / 2) / ((t - b) / 2)))
    y = w * (1 - abs(s) ** 4.2) ** (1 / 4.2)
    return y + 0.014 * math.exp(-((z - 0.72) / 0.05) ** 2)      # nervio lateral
def abolladura(p):
    """Choque frontal: comprime y arruga todo lo que hay delante de x=1.45."""
    x, y, z = p; s = max(0, (x - 1.45) / 0.85)
    if s <= 0: return p
    n = noise.noise_vector(Vector((x * 3.1, y * 3.3, z * 3.7)))
    n2 = noise.noise_vector(Vector((x * 8, y * 9, z * 9)))
    golpe = math.exp(-((y + 0.15) / 0.75) ** 2)
    return Vector((x - s ** 1.3 * (0.20 + 0.34 * golpe) + s * (0.13 * n.x + 0.05 * n2.x),
                   y + s * (0.11 * n.y + 0.04 * n2.y), z + s * (0.13 * n.z + 0.045 * n2.z) - 0.03 * s))

NX, NA = 150, 72
v, f = [], []
for i in range(NX):
    x = XS[0] + (XS[-1] - XS[0]) * i / (NX - 1)
    w, t, b = (interp(XS, a, x) for a in (WS, ZT, ZB)); e = 2 / 4.2
    for j in range(NA):
        a = 2 * math.pi * j / NA; c, s = math.cos(a), math.sin(a)
        z = (t + b) / 2 + (t - b) / 2 * math.copysign(abs(s) ** e, s)
        y = w * math.copysign(abs(c) ** e, c)
        y += math.copysign(0.014, y) * math.exp(-((z - 0.72) / 0.05) ** 2)
        v.append(abolladura(Vector((x, y, z))))
for i in range(NX - 1):
    for j in range(NA):
        f.append((i * NA + j, i * NA + (j + 1) % NA, (i + 1) * NA + (j + 1) % NA, (i + 1) * NA + j))
f += [tuple(range(NA))[::-1], tuple((NX - 1) * NA + j for j in range(NA))]
casco = malla("Carroceria", v, f, "auto", [PINTURA, TAPIZ, NEGRO], True, padre=auto)
orienta(casco)

def cortador(nombre, vf, mi):
    o = malla("Corte " + nombre, *vf, "util", [PINTURA, TAPIZ, NEGRO], idx=[mi] * len(vf[1]), padre=auto)
    orienta(o)
    o.display_type = "BOUNDS"; o.hide_render = True
    m = casco.modifiers.new(nombre, "BOOLEAN"); m.object = o; m.operation = "DIFFERENCE"; m.solver = "EXACT"
    return o
cortador("Habitaculo", caja_vf(-1.52, 0.84, -0.775, 0.775, 0.34, 1.3), 1)
cortador("Vano puerta", caja_vf(-0.20, 0.83, 0.60, 1.3, 0.345, 1.31), 1)
for x in (1.40, -1.42):
    for y in (1, -1):
        B = Bolsa(); B.cilindro((x, y * 0.56, 0.35), (x, y * 1.3, 0.35), 0.405, n=40)
        cortador(f"Paso de rueda {x} {y}", (B.v, B.f), 2)
C["util"].hide_viewport = False

# cristales, techo y pilares: un arco lateral define toda la cabina
AT = [0, 1, 2, 3, 4, 5, 6]
AX = [1.02, 0.62, 0.20, -0.42, -1.05, -1.48, -1.90]
AY = [0.80, 0.725, 0.645, 0.615, 0.62, 0.68, 0.765]
AZ = [0.925, 1.17, 1.375, 1.440, 1.385, 1.18, 0.985]
def arco(t): return Vector((interp(AT, AX, t), interp(AT, AY, t), interp(AT, AZ, t)))
def franja(nombre, t0, t1, mat, n=16, m=14, hundir=0.0):
    v = []
    for i in range(n + 1):
        p = arco(t0 + (t1 - t0) * i / n)
        for j in range(m + 1):
            u = -1 + 2 * j / m; k = 1 - u * u
            fr = 0.085 * (1 if p.x > -0.4 else -1) * suave(abs(p.x + 0.42) / 0.9)
            v.append((p.x + fr * k, p.y * u, p.z + 0.045 * k - hundir))
    q = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]
    return malla(nombre, v, q, "auto", mat, True, padre=auto), v
techo, _ = franja("Techo", 2.0, 4.05, PINTURA)
techo.modifiers.new("Grosor", "SOLIDIFY").thickness = 0.03
parabrisas, pv = franja("Parabrisas", 0.02, 2.02, VIDRIO)
franja("Luneta trasera", 4.03, 5.9, VIDRIO)
for y in (1, -1):
    tubo("Arco lateral", [(p.x, y * p.y, p.z) for p in (arco(6 * i / 40) for i in range(41))], 0.034, "auto", PINTURA, 4, padre=auto)

def lateral(nombre, x0, x1, lado, mat, col="auto", n=12):
    """Panel entre la linea de cintura y el arco."""
    ts = [i / 200 * 6 for i in range(201)]
    def en(x): return min((arco(t) for t in ts), key=lambda p: abs(p.x - x))
    v, q = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; p = en(x)
        v += [(x, lado * 0.815, 0.95), (x, lado * ((0.815 + p.y) / 2 + 0.018), (0.95 + p.z) / 2), (x, lado * p.y, p.z)]
        if i: q += [(3*i-3, 3*i, 3*i+1, 3*i-2), (3*i-2, 3*i+1, 3*i+2, 3*i-1)]
    return malla(nombre, v, q, col, mat, True, padre=auto)
for y in (1, -1):
    lateral("Ventana trasera", -1.36, -0.30, y, VIDRIO)
    lateral("Panel C", -1.86, -1.36, y, PINTURA)
    o = lateral("Pilar B", -0.32, -0.20, y, NEGRO); o.modifiers.new("Grosor", "SOLIDIFY").thickness = 0.05
lateral("Ventana del copiloto", -0.20, 0.95, -1, VIDRIO)

# grietas del parabrisas (geometria: se ven desde cualquier angulo)
def sobre_parabrisas(a, b):   # a: 0 abajo..1 arriba, b: -1..1
    t = 0.05 + 1.93 * max(0, min(1, a)); p = arco(t); b = max(-1, min(1, b)); k = 1 - b * b
    fr = 0.085 * suave(abs(p.x + 0.42) / 0.9)
    return Vector((p.x + fr * k + 0.006, p.y * b, p.z + 0.045 * k + 0.014))
gr, cen = [], (0.50, 0.30)
radios_g = []
for i in range(30):
    a = 2 * math.pi * i / 30 + rnd.uniform(-.08, .08); L = rnd.uniform(0.35, 1.0); l = []
    for s in range(9):
        r = L * s / 8; a += rnd.uniform(-.07, .07)
        l.append((cen[0] + r * math.sin(a) * 0.62, cen[1] + r * math.cos(a)))
    radios_g.append(l); gr.append([sobre_parabrisas(*q) for q in l])
for s in range(1, 8):
    for i in range(30):
        if rnd.random() < 0.72 - s * 0.05:
            gr.append([sobre_parabrisas(*radios_g[i][s]), sobre_parabrisas(*radios_g[(i + 1) % 30][min(8, s + rnd.choice((0, 0, 1)))])])
tubo("Grietas del parabrisas", gr, 0.0024, "auto", simple("Grieta", (0.80, 0.85, 0.92), 0.25, **{"Emission Color": (0.6, 0.7, 0.85, 1), "Emission Strength": 0.10}), 0, padre=auto)

# capo doblado en tienda de campaña
v, q, n, m = [], [], 34, 30
for i in range(n + 1):
    for j in range(m + 1):
        s, u = i / n, -1 + 2 * j / m
        x = 0.98 + 0.80 * s
        pliegue = 0.25 * max(0, 1 - abs(s - 0.52 - 0.10 * u) / 0.5) ** 1.15 * (1 - 0.35 * u * u)
        k = noise.noise_vector(Vector((x * 4.2, u * 2.6, 3.3))); k2 = noise.noise(Vector((x * 11, u * 7, 9)))
        v.append((x + 0.05 * k.x * s, u * (0.80 - 0.05 * s) + 0.05 * k.y * s, 0.945 - 0.05 * s + pliegue + s * (0.085 * k.z + 0.03 * k2)))
q = [(i*(m+1)+j, (i+1)*(m+1)+j, (i+1)*(m+1)+j+1, i*(m+1)+j+1) for i in range(n) for j in range(m)]
capo = malla("Capo arrugado", v, q, "auto", PINTURA, True, padre=auto)
capo.modifiers.new("Grosor", "SOLIDIFY").thickness = 0.016

# faros, parrilla y restos
def elipsoide(nombre, c, r, mat, rot=(0, 0, 0), n=20, col="auto", **k):
    v = [(r[0]*math.cos(a)*math.cos(b), r[1]*math.sin(a)*math.cos(b), r[2]*math.sin(b))
         for b in (math.pi*(j/n-.5) for j in range(n+1)) for a in (2*math.pi*i/n for i in range(n))]
    f = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i) for j in range(n) for i in range(n)]
    o = malla(nombre, v, f, col, mat, True, loc=c, **k); o.rotation_euler = rot; return o
elipsoide("Carcasa del faro", (1.86, 0.690, 0.670), (0.30, 0.175, 0.135), NEGRO, (0, 0.10, 0.42), padre=auto)
elipsoide("Faro izquierdo", (1.89, 0.735, 0.670), (0.245, 0.150, 0.100), FARO, (0, 0.10, 0.42), padre=auto)
elipsoide("Faro derecho roto", (1.72, -0.62, 0.62), (0.2, 0.16, 0.08), VIDRIO, (0.2, 0.1, -0.5), padre=auto)
v, f = [], []
for i in range(25):
    for j in range(7):
        u, z = -1 + 2 * i / 24, 0.20 + 0.26 * j / 6
        p = abolladura(Vector((2.30 - 0.55 * abs(u) ** 3.2, 0.86 * u, z)))
        v.append((p.x + 0.05, p.y, p.z - 0.09 * max(0, u) ** 2 + 0.03 * math.sin(9 * u + j)))
f = [(i*7+j, (i+1)*7+j, (i+1)*7+j+1, i*7+j+1) for i in range(24) for j in range(6)]
malla("Parachoques desprendido", v, f, "auto", PINTURA, True, padre=auto).modifiers.new("Grosor", "SOLIDIFY").thickness = 0.02
B = Bolsa()
for _ in range(120):
    a, d = rnd.uniform(0, 6.3), abs(rnd.gauss(0, 0.7)); c = Vector((1.75 + d * math.cos(a), 0.55 + d * math.sin(a), 0.045))
    t = rnd.uniform(0.012, 0.05); g = rnd.uniform(0, 6.3)
    B.add([c + Vector((t * math.cos(g + k * 2.1), t * math.sin(g + k * 2.1), rnd.uniform(0, 0.02))) for k in range(3)], [(0, 1, 2)])
malla("Vidrios en el suelo", B.v, B.f, "auto", simple("Vidrio molido", (0.5, 0.55, 0.6), 0.08, 0.6), padre=auto)

# ruedas
def rueda(x, y, giro=0):
    P = objeto(f"Rueda {x:+.1f} {y:+.1f}", None, "auto", padre=auto); P.empty_display_size = 0.1
    P.location = (x, y, 0.335); P.rotation_euler = (0, 0, giro + (math.pi if y < 0 else 0))
    perfil = [(0.215, -0.10), (0.30, -0.112), (0.325, -0.095), (0.335, -0.05), (0.335, 0.05), (0.325, 0.095), (0.30, 0.112), (0.215, 0.10)]
    def torno(per, mat, nom, n=56):
        v = [(r * math.cos(2*math.pi*i/n), h, r * math.sin(2*math.pi*i/n)) for i in range(n) for r, h in per]; k = len(per)
        malla(nom, v, [(i*k+j, i*k+j+1, ((i+1)%n)*k+j+1, ((i+1)%n)*k+j) for i in range(n) for j in range(k-1)], "auto", mat, True, padre=P)
    torno(perfil, GOMA, "Neumatico")
    torno([(0.20, -0.09), (0.208, 0.07), (0.222, 0.098), (0.212, 0.100), (0.198, 0.075)], LLANTA, "Aro")
    B = Bolsa()
    for i in range(10):
        a = 2 * math.pi * i / 10 + (0.12 if i % 2 else -0.12)
        B.cilindro((0.045 * math.cos(a), 0.070, 0.045 * math.sin(a)), (0.205 * math.cos(a), 0.082, 0.205 * math.sin(a)), 0.017, 0.012, 6)
    B.cilindro((0, 0.0, 0), (0, 0.088, 0), 0.055, 0.045, 20)
    malla("Radios", B.v, B.f, "auto", LLANTA, padre=P)
    B = Bolsa(); B.cilindro((0, -0.02, 0), (0, 0.0, 0), 0.15, n=28); malla("Disco", B.v, B.f, "auto", simple("Disco de freno", (0.08,)*3, 0.35, 1), padre=P)
rueda(1.40, 0.80, 0.30); rueda(1.40, -0.80, 0.30); rueda(-1.42, 0.80); rueda(-1.42, -0.80)

# puerta del conductor abierta (bisagra delantera)
bis = objeto("BISAGRA PUERTA (girar en Z)", None, "auto", padre=auto); bis.empty_display_size = 0.25
bis.location = (0.86, 0.885, 0); bis.rotation_euler[2] = R(-58)
v, n, m = [], 20, 16
for i in range(n + 1):
    x = 0.83 - 1.03 * i / n
    for j in range(m + 1):
        z = 0.30 + 0.65 * j / m
        v.append((x - 0.86, costado(x, max(0.245, min(0.925, z))) - 0.885, z))
q = [(i*(m+1)+j, i*(m+1)+j+1, (i+1)*(m+1)+j+1, (i+1)*(m+1)+j) for i in range(n) for j in range(m)]
o = malla("Puerta", v, q, "auto", [TAPIZ, PINTURA], True, padre=bis)
g = o.modifiers.new("Grosor", "SOLIDIFY"); g.thickness = 0.075; g.offset = 1; g.material_offset = 1; g.material_offset_rim = 1
mar = [Vector((p.x - 0.86, p.y - 0.885 + 0.02, p.z)) for p in (arco(t / 20 * 2.95 + 0.05) for t in range(21)) if p.x > -0.18]
marco = [Vector((-0.03, -0.065, 0.95))] + mar + [Vector((-1.05, -0.262, 1.42)), Vector((-1.05, -0.07, 0.95))]
tubo("Marco de ventana", marco, 0.019, "auto", NEGRO, 3, padre=bis)
vm = []
for p in mar + [Vector((-1.05, -0.262, 1.42))]: vm += [(p.x, -0.07, 0.95), tuple(p)]
malla("Vidrio de puerta", vm, [(2*i, 2*i+2, 2*i+3, 2*i+1) for i in range(len(vm)//2-1)], "auto", VIDRIO, True, padre=bis)
elipsoide("Espejo lateral", (-0.16, 0.13, 1.01), (0.07, 0.115, 0.075), PINTURA, padre=bis)
caja("Manija", (-0.99, -0.82, 0.018, 0.045, 0.775, 0.80), "auto", PINTURA, 0.01, padre=bis)
caja("Apoyabrazos", (-0.90, -0.30, -0.15, -0.075, 0.66, 0.72), "auto", CUERO, 0.02, padre=bis)
caja("Espejo del copiloto", (0.55, 0.68, -1.03, -0.82, 0.95, 1.08), "auto", PINTURA, 0.04, padre=auto)

# interior
def asiento(nombre, x, y, ancho=0.50):
    P = objeto(nombre, None, "auto", padre=auto); P.location = (x, y, 0.34); P.empty_display_size = 0.1
    a = ancho / 2
    caja(nombre + " base", (-0.27, 0.25, -a, a, 0.05, 0.24), "auto", CUERO, 0.07, padre=P)
    e = caja(nombre + " respaldo", (-0.09, 0.07, -a, a, 0, 0.62), "auto", CUERO, 0.07, padre=P); e.location = (-0.27, 0, 0.18); e.rotation_euler[1] = R(-17)
    if ancho < 0.8:
        e = caja(nombre + " reposacabezas", (-0.05, 0.05, -0.13, 0.13, 0, 0.18), "auto", CUERO, 0.045, padre=P); e.location = (-0.48, 0, 0.83); e.rotation_euler[1] = R(-10)
asiento("Asiento conductor", 0.02, 0.38); asiento("Asiento copiloto", 0.02, -0.38); asiento("Asiento trasero", -0.93, 0, 1.36)
caja("Tablero", (0.60, 0.98, -0.76, 0.76, 0.66, 0.90), "auto", NEGRO, 0.06, padre=auto)
caja("Consola central", (-0.35, 0.65, -0.10, 0.10, 0.34, 0.60), "auto", NEGRO, 0.03, padre=auto)
P = objeto("Volante", None, "auto", padre=auto); P.location = (0.47, 0.38, 0.83); P.rotation_euler[1] = R(-64); P.empty_display_size = 0.1
tubo("Aro del volante", [(0.18*math.cos(a), 0.18*math.sin(a), 0) for a in (2*math.pi*i/40 for i in range(41))], 0.016, "auto", NEGRO, 4, padre=P)
B = Bolsa(); [B.cilindro((0, 0, 0), (0.18*math.cos(a), 0.18*math.sin(a), 0), 0.014) for a in (0, math.pi, math.pi*1.5, math.pi/2)]
malla("Radios del volante", B.v, B.f, "auto", NEGRO, padre=P)
tx = bpy.data.curves.new("Reloj 23:40", "FONT"); tx.body = "23:40"; tx.size = 0.062; tx.align_x = "CENTER"
o = objeto("Reloj del tablero 23:40", tx, "auto", emisor("Reloj digital", (1.0, 0.32, 0.06), 9, False), (0.592, 0.0, 0.79), auto)
o.rotation_euler = (R(90), 0, R(-90))
o = caja("Retrovisor inclinado al techo", (-0.012, 0.012, -0.12, 0.12, -0.03, 0.03), "auto", NEGRO, 0.01, padre=auto); o.location = (0.27, 0, 1.33); o.rotation_euler = (R(8), R(-48), 0)
caja("Telefono con el mensaje", (-0.10, 0.04, -0.42, -0.35, 0.605, 0.615), "auto", emisor("Pantalla", (0.45, 0.70, 1.0), 5, False), padre=auto)
elipsoide("Placa #409-B", (0.02, -0.27, 0.605), (0.045, 0.035, 0.010), simple("Laton", (0.75, 0.50, 0.17), 0.25, 1), padre=auto)

# luces del coche
elipsoide("Piloto trasero", (-2.12, 0.755, 0.80), (0.15, 0.075, 0.055), emisor("Piloto", (1.0, 0.02, 0.01), 0.55), (0, 0, -0.5), padre=auto)

# ------------------------------------------------------------------ entorno
def borde_d(y): return interp([-14, -5, 0, 5, 9, 14, 20], [16.0, 12.6, 9.2, 6.7, 5.45, 5.0, 5.0], y)
def borde_i(y): return interp([-14, -5, 0, 4, 9, 14, 20], [-3.1, -2.9, -2.6, -2.1, -0.9, -0.6, -0.6], y)
def altura(x, y):
    p = Vector((x * 0.11, y * 0.11, 0)); n = noise.fractal(p * 1.0, 1.0, 2.1, 5)
    n2 = noise.fractal(Vector((x * 0.5, y * 0.5, 7)), 0.9, 2.1, 4)
    h = 0.05 + 0.07 * n2
    fuera = max(borde_i(y) - x, x - borde_d(y))
    h = -0.06 + (h + 0.10 + 0.10 * suave(fuera / 3)) * suave((fuera + 0.10) / 0.6) if y < 17 else h + 0.1
    borde = 0.535 * (y + 8.5) + 1.5 * n + 0.9 * n2
    mes = suave((y - 19.5 - 2.6 * n - 1.2 * n2 + 0.10 * max(0, -x)) / 5.0)
    h = h + mes * (5.35 + 0.35 * n2 - h)
    if x > -4: h += 0.55 * suave((x - 7) / 4) * suave((y - 7) / 6) * (1 - mes) * (1 + n2)
    cae = suave((x - borde) / 2.6) * suave((y - 12) / 8)
    return h * (1 - cae) + (-9 + n2) * cae
nx, ny = 300, 230
gx = [-52 + 92 * i / nx for i in range(nx + 1)]; gy = [-13 + 73 * (j / ny) ** 1.15 for j in range(ny + 1)]
v = [(x, y, altura(x, y)) for y in gy for x in gx]
q = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
malla("Terreno y acantilado", v, q, "entorno", TERRENO, True)
ys = [-13 + 33 * i / 90 for i in range(91)]
v = [p for y in ys for p in ((borde_i(y), y, 0.015), (borde_d(y), y, 0.015))]
malla("Carretera mojada", v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(90)], "entorno", m_asfalto())
M = Mat("Pintura vial gastada"); r = M.n("TexNoise", {"Vector": M.n("TexCoord").outputs["Object"], "Scale": 7.0, "Detail": 6.0}).outputs[0]
LINEA = M.fin(M.n("BsdfPrincipled", {"Base Color": M.rampa(r, [(0.42, (0.02, 0.02, 0.02)), (0.55, (0.36, 0.35, 0.33))]), "Roughness": 0.18}).outputs[0])
v = [p for y in ys for p in ((borde_d(y) - 1.35, y, 0.021), (borde_d(y) - 1.22, y, 0.021))]
malla("Linea de borde", v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(72)], "entorno", LINEA)
v = []
for y in ys[:64]:
    x = borde_d(y); v += [(x - .02, y, 0), (x, y, .13), (x + .20, y, .14), (x + .22, y, 0)]
malla("Bordillo", v, [(4*i+k, 4*i+k+1, 4*i+k+5, 4*i+k+4) for i in range(63) for k in range(3)], "entorno", HORMIGON)
M = Mat("Mar"); r = M.n("TexNoise", {"Vector": M.n("TexCoord").outputs["Object"], "Scale": 0.5, "Detail": 6.0}).outputs[0]
MAR = M.fin(M.n("BsdfPrincipled", {"Base Color": (0.004, 0.007, 0.010, 1), "Roughness": 0.16, "Normal": M.n("Bump", {"Height": r, "Strength": 1.0, "Distance": 0.8}).outputs[0]}).outputs[0])
malla("Mar", [(-60, 30, -5.5), (400, 30, -5.5), (400, 700, -5.5), (-60, 700, -5.5)], [(0, 1, 2, 3)], "entorno", MAR)

# ------------------------------------------------------------------ instituto brutalista
Y = 31.5
for nom, x0, x1, y0, y1, z1 in (("Ala oeste", -1.0, 4.8, Y, Y + 11, 8.95), ("Torre", 4.6, 8.3, Y - 1.3, Y + 9, 12.0),
                               ("Nexo", 8.2, 9.6, Y + 0.7, Y + 9, 9.7), ("Ala este", 9.4, 15.7, Y - 0.6, Y + 11, 10.4),
                               ("Contrafuerte", 13.9, 14.5, Y - 1.0, Y, 10.1), ("Contrafuerte 2", 15.1, 15.75, Y - 1.0, Y, 10.6),
                               ("Cornisa oeste", -1.15, 4.7, Y - .15, Y + 11.1, 0), ("Remate torre", 5.3, 7.2, Y - .6, Y + 7, 12.7)):
    a = (x0, x1, y0, y1, 3.5, z1) if nom != "Cornisa oeste" else (x0, x1, y0, y1, 8.75, 9.2)
    caja(nom, a, "instituto", HORMIGON, 0.04)
caja("Ventanal ambar", (1.35, 4.35, Y - 0.03, Y + 0.1, 6.35, 7.65), "instituto", AMBAR)
B = Bolsa()
for i in range(11): x = 1.35 + 3.0 * i / 10; B.add(*caja_vf(x - .035, x + .035, Y - .12, Y, 6.3, 7.7))
for z in (6.32, 7.22, 7.68): B.add(*caja_vf(1.3, 4.4, Y - .12, Y, z - .03, z + .03))
malla("Carpinteria del ventanal", B.v, B.f, "instituto", NEGRO)
caja("Ventana roja", (10.7, 11.55, Y - 0.64, Y - 0.5, 6.4, 8.7), "instituto", ROJO)
B = Bolsa(); B.add(*caja_vf(11.10, 11.15, Y - .72, Y - .6, 6.4, 8.7))
for z in (7.15, 7.95): B.add(*caja_vf(10.7, 11.55, Y - .72, Y - .6, z - .03, z + .03))
malla("Carpinteria roja", B.v, B.f, "instituto", NEGRO)

# ------------------------------------------------------------------ reja y muro
YG, X0, X1 = 9.0, -0.75, 5.35
for nom, x in (("Pilar oeste", X0 - 0.5), ("Pilar este", X1 + 0.5)):
    caja(nom, (x - .5, x + .5, YG - .5, YG + .5, -0.1, 2.95), "reja", HORMIGON, 0.025)
    caja(nom + " remate", (x - .58, x + .58, YG - .58, YG + .58, 2.95, 3.1), "reja", HORMIGON, 0.02)
    caja("Lampara " + nom, (x - .13, x + .13, YG - .60, YG - .52, 2.12, 2.46), "reja", LAMPARA)
    B = Bolsa()
    for a in ((x-.17, x+.17, YG-.66, YG-.5, 2.46, 2.51), (x-.17, x+.17, YG-.66, YG-.5, 2.07, 2.12), (x-.17, x-.13, YG-.64, YG-.5, 2.1, 2.48), (x+.13, x+.17, YG-.64, YG-.5, 2.1, 2.48)): B.add(*caja_vf(*a))
    malla("Marco " + nom, B.v, B.f, "reja", HIERRO)
caja("Muro oeste", (-16, X0 - 1, YG - .2, YG + .2, -0.1, 2.35), "reja", HORMIGON, 0.02)
caja("Muro este", (X1 + 1, X1 + 3.4, YG - .2, YG + .2, -0.1, 1.7), "reja", HORMIGON, 0.02)
B, cx = Bolsa(), (X0 + X1) / 2
n = 38
for i in range(n + 1):
    x = X0 + 0.06 + (X1 - X0 - 0.12) * i / n
    if abs(x - cx) < 0.05: continue
    al = 2.55 + 0.22 * math.cos((x - cx) / (X1 - X0) * math.pi)
    B.cilindro((x, YG, 0.10), (x, YG, al), 0.016, n=6); B.cilindro((x, YG, al), (x, YG, al + 0.05), 0.012, 0.034, 6); B.cilindro((x, YG, al + 0.05), (x, YG, al + 0.19), 0.034, 0.002, 6)
for z in (0.16, 0.42, 2.18, 2.46): B.add(*caja_vf(X0, X1, YG - .022, YG + .022, z - .025, z + .025))
for x in (X0 + .03, cx - .05, cx + .05, X1 - .03): B.add(*caja_vf(x - .035, x + .035, YG - .035, YG + .035, 0.06, 2.80))
B.add(*caja_vf(cx - .17, cx + .17, YG - .07, YG + .05, 1.12, 1.40))
malla("Reja de hierro", B.v, B.f, "reja", HIERRO)

# ------------------------------------------------------------------ pinos
def conifera(nombre, s, alto=7.0):
    g = random.Random(s); B = Bolsa(); B.cilindro((0, 0, 0), (0, 0, alto * .97), 0.11, 0.01, 6)
    pisos = 30
    for k in range(pisos):
        t = k / pisos; z = alto * (0.10 + 0.89 * t); L = 1.75 * (1 - t) ** 0.85 + 0.10
        for i in range(11):
            a = 2.399 * (k * 11 + i) + g.uniform(-.3, .3); l = L * g.uniform(.6, 1.12); d = Vector((math.cos(a), math.sin(a), 0)); p = Vector((-d.y, d.x, 0))
            z0 = z + g.uniform(-.09, .09); caida = 0.38 * l
            for u0, u1, w in ((0.1, 0.55, .22), (0.35, 0.8, .20), (0.6, 1.0, .13)):
                a0 = d * l * u0 + Vector((0, 0, z0 - caida * u0)); a1 = d * l * u1 + Vector((0, 0, z0 - caida * u1 ** .7))
                B.add([a0, a1 + p * w * l * .8 - Vector((0, 0, .12 * l)), a1 + d * .10, a1 - p * w * l * .8 - Vector((0, 0, .12 * l))], [(0, 1, 2), (0, 2, 3)])
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(p) for p in B.v], [], B.f); me.materials.append(AGUJA); return me
AGUJA = simple("Agujas de pino", (0.010, 0.016, 0.010), 0.55)
var = [conifera(f"Conifera {i}", i) for i in range(4)]
def planta(x, y, e, z=None):
    o = objeto("Pino", var[rnd.randrange(4)], "bosque", loc=(x, y, altura(x, y) - 0.15 if z is None else z))
    o.scale = (e * rnd.uniform(.85, 1.1),) * 2 + (e,); o.rotation_euler = (rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), rnd.uniform(0, 6.3))
for _ in range(95):
    x, y = rnd.uniform(-34, -2.5), rnd.uniform(13, 42)
    planta(x, y, rnd.uniform(.65, 1.35))
for x, y, e in ((0.2, 28.5, .55), (6.0, 27.6, .50), (7.0, 28.2, .38), (16.6, 31, .75), (17.4, 33, .62), (18.3, 32, .7), (19.4, 33, .5), (20.6, 34, .42),
                (8.1, 11.5, .42), (9.4, 13.5, .50), (12.5, 15.0, .48), (14.5, 17.5, .4), (10.8, 17.5, .36), (-1.8, 12.2, .5), (17.0, 18.0, .35)): planta(x, y, e)

# pino del choque: tronco con corteza en relieve
TX, TY, TR = -3.62, 0.10, 0.50
v, n, m = [], 240, 300
for j in range(m + 1):
    z = -0.15 + 6.2 * j / m; base = TR * (1 - 0.035 * z) + 0.30 * math.exp(-max(0, z) * 2.6)
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a)
        raiz = 0.20 * math.exp(-max(0, z) * 3.2) * max(0, math.sin(5 * a + .6))
        r1 = noise.voronoi(Vector((c * 5.2, s * 5.2, z * 1.9)) + 0.25 * noise.noise_vector(Vector((c * 3, s * 3, z * 2))))[0]
        surco = min(1, (r1[1] - r1[0]) * 2.6); fino = noise.fractal(Vector((c * 9, s * 9, z * 5)), .8, 2.1, 4)
        r = base + raiz + 0.060 * surco + 0.022 * fino - 0.05
        v.append((TX + r * c + 0.03 * z, TY + r * s, z))
q = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i) for j in range(m) for i in range(n)]
malla("Pino del choque", v, q, "bosque", CORTEZA, True)
# ramas colgantes con penachos de agujas
ramas, B = [], Bolsa()
def penacho(p, d, L=0.34, n=120):
    d = d.normalized(); q = d.to_track_quat("Z", "Y")
    for _ in range(n):
        a = rnd.uniform(0, 6.3); ab = rnd.uniform(.12, 1.15); w = q @ Vector((math.sin(ab)*math.cos(a), math.sin(ab)*math.sin(a), math.cos(ab)))
        w = (w + Vector((0, 0, -.22))).normalized(); l = L * rnd.uniform(.65, 1.1); s = w.cross(Vector((.3, 1, .2))).normalized() * .0042
        o = p - d * rnd.uniform(0, .20); B.add([o - s, o + s, o + w * l], [(0, 1, 2)])
for x1, y1, z0, z1 in ((-2.35, -.55, 4.3, 3.42), (-1.45, -.1, 4.5, 3.55), (-.55, .5, 4.6, 3.75), (-4.9, -.9, 4.2, 3.35), (-.1, 1.4, 4.9, 3.95), (-1.9, .9, 4.6, 3.62), (-3.0, -1.0, 4.35, 3.55)):
    a, b = Vector((TX, TY, z0)), Vector((x1, y1, z1)); l = []
    for i in range(9):
        t = i / 8; l.append(a.lerp(b, t) + Vector((rnd.uniform(-.04, .04), rnd.uniform(-.04, .04), .38 * math.sin(math.pi * t) * .6)))
    ramas.append(l)
    for i in range(3, 9):
        for _ in range(3):
            d = (l[i] - l[i-1]).normalized() + Vector((rnd.uniform(-.9, .9), rnd.uniform(-.9, .9), rnd.uniform(-.8, .15)))
            e = l[i] + d.normalized() * rnd.uniform(.10, .36); ramas.append([l[i], e]); penacho(e, d)
tubo("Ramas del pino", ramas, 0.017, "bosque", CORTEZA, 1)
malla("Agujas colgantes", B.v, B.f, "bosque", simple("Aguja mojada", (0.020, 0.030, 0.016), 0.35))

# hierba
B = Bolsa()
def mata(x, y, n, alto, rad):
    for _ in range(n):
        a, d = rnd.uniform(0, 6.3), rad * math.sqrt(rnd.random()); px, py = x + d*math.cos(a), y + d*math.sin(a)
        b = Vector((px, py, altura(px, py) - .02)); a = rnd.uniform(0, 6.3); h = alto * rnd.uniform(.4, 1.1); s = Vector((math.cos(a), math.sin(a), 0))
        c = b + Vector((0, 0, h * .6)) + s * h * .18; e = b + Vector((0, 0, h * .85)) + s * h * .55; w = Vector((-s.y, s.x, 0)) * .005
        B.add([b - w, b + w, c + w * .7, c - w * .7, e], [(0, 1, 2, 3), (3, 2, 4)])
for _ in range(330):
    y = rnd.uniform(-5.8, 8); x = borde_i(y) - abs(rnd.gauss(0, 1.5)) - .05
    mata(x, y, 34, rnd.uniform(.10, .30), .22)
for _ in range(230):
    y = rnd.uniform(-4, 13); mata(borde_d(y) + .3 + abs(rnd.gauss(0, 1.8)), y, 26, rnd.uniform(.10, .34), .25)
malla("Hierba", B.v, B.f, "bosque", simple("Hierba mojada", (0.030, 0.034, 0.016), 0.4))

# ------------------------------------------------------------------ camara
cd = bpy.data.cameras.new("Camara"); cam = objeto("Camara principal", cd, "luces")
cam.location = (0, -8.5, 1.5); cam.rotation_euler = (R(90), 0, 0)
cd.lens = 30; cd.sensor_width = 36; cd.clip_end = 1500; esc.camera = cam
def encara(o, giro=0): o.rotation_euler = (cam.location - o.matrix_basis.translation).to_track_quat("Z", "Y").to_euler()

# ------------------------------------------------------------------ clima
gota = Mat("Lluvia", False)
LLUVIA = gota.fin(gota.n("MixShader", {0: gota.mate("MULTIPLY", gota.n("LightPath").outputs["Is Camera Ray"], 0.13), 1: gota.n("BsdfTransparent").outputs[0],
                  2: gota.n("Emission", {"Color": (0.52, 0.60, 0.72, 1), "Strength": 0.34}).outputs[0]}).outputs[0])
B = Bolsa(); viento = Vector((-0.16, 0, -1)).normalized()
for _ in range(3600):
    d = 3.2 + 23 * rnd.random() ** 1.4; x = rnd.uniform(-.66, .66) * d; z = 1.5 + rnd.uniform(-.30, .32) * d
    if z < 0.03: continue
    p = Vector((x, -8.5 + d, z)); l = rnd.uniform(.10, .30) * (0.5 + d / 14); w = Vector((0.0006 + 0.00026 * d, 0, 0))
    B.add([p - w, p + w, p + w + viento * l, p - w + viento * l], [(0, 1, 2, 3)])
malla("Lluvia", B.v, B.f, "clima", LLUVIA)
# salpicaduras sobre coche y asfalto
B = Bolsa()
for _ in range(1500):
    if rnd.random() < .45:
        t = arco(rnd.uniform(.4, 5.6)); p = auto.matrix_basis @ Vector((t.x, t.y * rnd.uniform(-1, 1), t.z + .05))
    else: y = rnd.uniform(-5.5, 7); p = Vector((rnd.uniform(borde_i(y), borde_d(y)), y, .02))
    for _ in range(3):
        a = rnd.uniform(0, 6.3); e = p + Vector((math.cos(a) * .022, math.sin(a) * .022, rnd.uniform(.015, .05))); w = Vector((.0016, 0, 0)); B.add([p - w, p + w, e], [(0, 1, 2)])
malla("Salpicaduras", B.v, B.f, "clima", LLUVIA)

# humo del capo: volumen con ruido
M = Mat("Humo del motor", False); co = M.n("TexCoord").outputs["Object"]; sx = M.n("SeparateXYZ", {0: co}); zz = sx.outputs[2]
des = M.mate("MULTIPLY", M.n("Math", {0: M.mate("MULTIPLY", zz, 2.4)}, operation="SINE").outputs[0], 0.13)
rx = M.mate("ADD", M.mate("ADD", sx.outputs[0], des), M.mate("MULTIPLY", zz, 0.10))
rad = M.n("VectorMath", {0: M.n("CombineXYZ", {0: rx, 1: sx.outputs[1], 2: 0.0}).outputs[0]}, operation="LENGTH").outputs["Value"]
anc = M.mate("ADD", 0.13, M.mate("MULTIPLY", zz, 0.17))
nuc = M.mate("MAXIMUM", M.mate("SUBTRACT", 1.0, M.mate("DIVIDE", rad, anc)), 0.0)
rui = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": co, "Scale": (1, 1, .55)}).outputs[0], "Scale": 4.2, "Detail": 5.0, "Distortion": 1.6}).outputs[0]
den = M.mate("MULTIPLY", nuc, M.mate("MAXIMUM", M.mate("MULTIPLY", M.mate("SUBTRACT", rui, 0.40), 5.0), 0.0))
den = M.mate("MULTIPLY", den, M.mate("MAXIMUM", M.mate("SUBTRACT", 1.0, M.mate("DIVIDE", zz, 2.5)), 0.0))
den = M.mate("MULTIPLY", den, 3.4)
vol = M.n("VolumePrincipled", {"Color": (0.82, 0.80, 0.78, 1), "Density": den, "Anisotropy": 0.25, "Emission Color": (0.50, 0.44, 0.40, 1), "Emission Strength": M.mate("MULTIPLY", den, 0.012)}).outputs[0]
M.t.links.new(vol, M.sal.inputs["Volume"])
o = malla("Humo del motor", *caja_vf(-.85, .75, -.55, .55, 0, 2.5), "clima", M.m); o.location = auto.matrix_basis @ Vector((1.52, .10, .98))

# rayo ramificado y su resplandor
def quebrado(a, b, n, amp):
    l = [a]
    for i in range(1, n): l.append(a.lerp(b, i / n) + Vector((rnd.uniform(-amp, amp), 0, rnd.uniform(-amp, amp) * .4)))
    return l + [b]
YR = 78
pr = quebrado(Vector((46.5, YR, 25)), Vector((39.8, YR, 7.0)), 20, .75)
lin, rr = [pr], [[1.0 - .45 * i / 20 for i in range(21)]]
for i, dx, dz, n in ((8, 5.8, -6.5, 10), (10, -4.0, -4.6, 8), (13, 3.6, -3.8, 7), (5, -3.2, -3.0, 6)):
    l = quebrado(pr[i], pr[i] + Vector((dx, 0, dz)), n, .5); lin.append(l); rr.append([.42 * (1 - .85 * j / n) for j in range(n + 1)])
tubo("Rayo", lin, 0.078, "clima", RAYO, 1, radios=rr)

def halo(nombre, loc, r, color, fuerza, pot=2.6, adelanto=0.35):
    loc = Vector(loc); loc += (cam.location - loc).normalized() * adelanto; n = 48
    v = [(0, 0, 0)] + [(math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n), 0) for i in range(n)]
    o = malla("Halo " + nombre, v, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], "clima", m_halo("Halo " + nombre, color, fuerza, pot), loc=loc)
    o.scale = (r,) * 3; encara(o); return o
for x in (X0 - .5, X1 + .5): halo("lampara", (x, YG - .6, 2.3), 1.7, (1, .55, .20), .20, 3.2)
halo("rayo", (42.5, YR, 15), 17, (.42, .55, .95), .16, 2.2, 1)
halo("ventanal", (2.9, Y, 7.0), 4.2, (1, .55, .18), .040, 2.4, 2); halo("ventana roja", (11.1, Y - 1, 7.5), 3.4, (1, .02, .02), .055, 2.4, 2)
FP = auto.matrix_basis @ Vector((2.02, .74, .655)); halo("faro", FP, .75, (1, .66, .30), .55, 3.4, .30)
# haz del faro visible en la lluvia
fd = (auto.matrix_basis.to_3x3() @ Vector((1, .10, -.045))).normalized()
M = Mat("Haz del faro", False); co = M.n("TexCoord").outputs["Object"]; sx = M.n("SeparateXYZ", {0: co}); zz = sx.outputs[2]
rad = M.n("VectorMath", {0: M.n("CombineXYZ", {0: sx.outputs[0], 1: sx.outputs[1], 2: 0.0}).outputs[0]}, operation="LENGTH").outputs["Value"]
cara = M.n("LayerWeight", {"Blend": .5}).outputs["Facing"]
f = M.mate("POWER", M.mate("MAXIMUM", M.mate("SUBTRACT", 1.0, cara), 0.0), 1.7)
r = M.n("TexNoise", {"Vector": M.n("Mapping", {"Vector": co, "Scale": (1, 1, .5)}).outputs[0], "Scale": 2.6, "Detail": 4.0}).outputs[0]
f = M.mate("MULTIPLY", M.mate("MULTIPLY", f, r), M.mate("DIVIDE", .40, M.mate("ADD", 1.0, M.mate("MULTIPLY", zz, 1.1))))
f = M.mate("MULTIPLY", f, M.n("LightPath").outputs["Is Camera Ray"])
M.fin(M.n("AddShader", {0: M.n("BsdfTransparent").outputs[0], 1: M.n("Emission", {"Color": (1, .62, .30, 1), "Strength": f}).outputs[0]}).outputs[0])
n = 64; v = [(r * math.cos(2*math.pi*i/n), r * math.sin(2*math.pi*i/n), z) for r, z in ((.09, 0), (.55, 2.0), (1.35, 5.5)) for i in range(n)]
o = malla("Haz del faro", v, [(k*n+i, k*n+(i+1)%n, (k+1)*n+(i+1)%n, (k+1)*n+i) for k in range(2) for i in range(n)], "clima", M.m, True, loc=FP)
o.rotation_euler = fd.to_track_quat("Z", "Y").to_euler()

# ------------------------------------------------------------------ luces
def luz(nombre, tipo, loc, energia, color, apunta=None, padre=None, **k):
    l = bpy.data.lights.new(nombre, tipo); l.energy = energia; l.color = color
    for a, b in k.items(): setattr(l, a, b)
    o = objeto(nombre, l, "luces", loc=loc, padre=padre)
    if apunta is not None: o.rotation_euler = (Vector(apunta) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
luz("Foco del faro", "SPOT", FP + fd * .25, 900, (1, .70, .40), FP + fd * 5, spot_size=R(62), spot_blend=.75, shadow_soft_size=.07)
luz("Faro contra el tronco", "POINT", FP + Vector((-.42, -.20, .02)), 16, (1, .66, .34), shadow_soft_size=.10)
luz("Perfil del tronco", "AREA", (-7.5, -4.5, 3.2), 120, (.50, .62, 1), (TX, TY, 1.8), size=2.0)
luz("Luz interior", "POINT", (-.10, .10, 1.27), 15, (1, .64, .32), padre=auto, shadow_soft_size=.07)
for x in (X0 - .5, X1 + .5): luz("Lampara de pilar", "POINT", (x, YG - .95, 2.28), 75, (1, .60, .26), shadow_soft_size=.12)
elipsoide("Farol tras la reja", (.9, 15.5, 1.6), (.10, .10, .12), LAMPARA, col="reja"); B = Bolsa(); B.cilindro((.9, 15.5, -.1), (.9, 15.5, 1.5), .035); malla("Poste del farol", B.v, B.f, "reja", HIERRO); luz("Farol tras la reja", "POINT", (.9, 15.3, 1.6), 420, (1, .60, .28), shadow_soft_size=.15)
luz("Resplandor del rayo", "AREA", (30, 26, 22), 5500, (.55, .68, 1), (2, 14, 2), size=9)
luz("Contraluz de tormenta", "AREA", (4.5, 6.5, 7.5), 620, (.50, .63, 1), (-1.2, 1.0, .8), size=4.5)
luz("Bruma tras la reja", "AREA", (3.2, 10.5, 5.5), 900, (.50, .62, .95), (2.8, 18.5, 2.0), size=4.0)
luz("Relleno frio", "AREA", (3.5, -9, 6), 170, (.45, .56, .85), (-1, 1.5, .6), size=7)
luz("Banado de fachada", "AREA", (-12, 12, 17), 5200, (.52, .60, .78), (7, 31, 8), size=10)

# ------------------------------------------------------------------ cielo
w = bpy.data.worlds.new("MN Tormenta"); esc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear()
def N(tipo, _in=None, **k):
    nd = t.nodes.new("ShaderNode" + tipo)
    for a, b in k.items(): setattr(nd, a, b)
    for a, b in (_in or {}).items():
        if isinstance(b, bpy.types.NodeSocket): t.links.new(b, nd.inputs[a])
        else: nd.inputs[a].default_value = b
    return nd
co = N("TexCoord").outputs["Generated"]
nu = N("TexNoise", {"Vector": N("Mapping", {"Vector": co, "Scale": (1, 1, 2.4)}).outputs[0], "Scale": 3.0, "Detail": 9.0, "Roughness": .62, "Distortion": .7}).outputs[0]
ra = N("ValToRGB", {0: nu}); e = ra.color_ramp.elements
e[0].position, e[0].color = .36, (.0040, .0052, .0080, 1); e[1].position, e[1].color = .72, (.040, .049, .066, 1)
dirr = Vector((.42, 1, .16)).normalized()
dp = N("VectorMath", {0: co, 1: dirr}, operation="DOT_PRODUCT").outputs["Value"]
gl = N("Math", {0: N("Math", {0: dp, 1: 0.0}, operation="MAXIMUM").outputs[0], 1: 26.0}, operation="POWER").outputs[0]
gc = N("MixRGB", {0: 1.0, 1: ra.outputs[0], 2: N("MixRGB", {0: gl, 1: (1, 1, 1, 1), 2: (3.4, 3.9, 5.2, 1)}).outputs[0]}, blend_type="MULTIPLY").outputs[0]
t.links.new(N("Background", {"Color": gc, "Strength": 1.0}).outputs[0], N("OutputWorld").inputs[0])

# ------------------------------------------------------------------ render
r = esc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = 2520, 1080; r.film_transparent = False
c = esc.cycles; c.samples = 192; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True
c.max_bounces = 7; c.transparent_max_bounces = 24; c.volume_bounces = 1; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
for a, b in (("view_transform", "AgX"), ("look", "AgX - Medium High Contrast"), ("exposure", .75)):
    try: setattr(esc.view_settings, a, b)
    except Exception as ex: print("Aviso:", a, ex)
for o in C["util"].objects: o.hide_viewport = False
if bpy.context.window: bpy.context.window.scene = esc
print("Escena creada:", NOMBRE, "| objetos:", len(esc.objects))

if "--" in sys.argv:                       # uso por consola
    arg = sys.argv[sys.argv.index("--") + 1:]
    if arg: bpy.ops.wm.save_as_mainfile(filepath=arg[0], compress=True)
