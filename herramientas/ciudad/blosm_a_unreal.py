"""Convierte una ciudad importada con Blosm al formato del proyecto, lista para Unreal.

Uso (con el .blend de Blosm GUARDADO):
    blender C:\\Juegos\\blosm\\barrio_chino_blosm.blend --background --python blosm_a_unreal.py

Qué hace:
  - Pasa todo a mallas (las calles de Blosm son curvas o nodos de geometría).
  - Pone los nombres de material del proyecto: edificios con M_Fachada_1..6 (uno por
    edificio) y techos con M_Techo; calles M_Calles; caminos M_Peatonal; terreno M_Suelo;
    zacate/árboles M_Zacate; agua M_Agua.
  - UV: las ventanas de las fachadas quedan una fila por piso.
  - Parte la ciudad en trozos de 200 m (Edificios_0_1, Calles_0_1...).
  - Exporta datos/sanjose_ciudad.fbx: el MISMO archivo que usa importar_en_unreal.py,
    así que en Unreal se corre igual que antes (colisión, materiales y pórtico).
  - Guarda datos/origen_blosm.json (el punto 0,0 de Blosm) y datos/alturas_blosm.json
    (alturas del terreno), para que el pórtico y otros objetos queden en su lugar exacto.
No modifica tu .blend de Blosm.
"""
import json
import math
import os
import sys
import zlib

import bpy
import bmesh

try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = r"C:\Juegos\AltaTension\herramientas\ciudad"
sys.path.insert(0, CARPETA)
import config_mapa as cfg  # noqa: E402

DATOS = os.path.join(CARPETA, "datos")
N_FACHADAS = len(cfg.COLORES_FACHADA)
PISO = cfg.METROS_POR_PISO
TROZO = cfg.TAMANO_TROZO
PASO_ALTURAS = 5.0  # metros entre muestras de altura del terreno


def capa_de(obj):
    """Qué es cada objeto de Blosm, según su nombre (o None para ignorarlo)."""
    n = obj.name.lower()
    if any(p in n for p in ("envelope", "profile")):
        return None
    if "building" in n:
        return "Edificios"
    if "path" in n or "footway" in n or "pedestrian" in n:
        return "Peatonal"
    if "road" in n or "street" in n:
        return "Calles"
    if "water" in n or "river" in n:
        return "Agua"
    if any(p in n for p in ("forest", "vegetation", "grass", "park", "tree")):
        return "Zacate"
    if "terrain" in n:
        return "Suelo"
    return None


def islas(me):
    """Número de edificio de cada cara: caras que se tocan (por posición) son el mismo edificio."""
    padre = list(range(len(me.polygons)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    duenio = {}
    for p in me.polygons:
        for vi in p.vertices:
            co = me.vertices[vi].co
            clave = (round(co.x, 2), round(co.y, 2), round(co.z, 2))
            if clave in duenio:
                a, b = raiz(duenio[clave]), raiz(p.index)
                if a != b:
                    padre[a] = b
            else:
                duenio[clave] = p.index
    return [raiz(i) for i in range(len(me.polygons))]


def recolectar():
    """Devuelve {(capa, fila, col): [(puntos, uvs, material), ...]} en coordenadas del mundo."""
    dg = bpy.context.evaluated_depsgraph_get()
    trozos = {}
    usados = 0
    for obj in bpy.context.scene.objects:
        capa = capa_de(obj)
        if capa is None or obj.type not in ("MESH", "CURVE") or not obj.visible_get():
            continue
        ev = obj.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            continue
        if me is None or not len(me.polygons):
            ev.to_mesh_clear()
            continue
        usados += 1
        mw = obj.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        isla = islas(me) if capa == "Edificios" else None
        piso_isla = {}
        if isla:
            for p in me.polygons:
                z = min(pts[i].z for i in p.vertices)
                piso_isla[isla[p.index]] = min(piso_isla.get(isla[p.index], z), z)

        for p in me.polygons:
            vs = [pts[i] for i in p.vertices]
            # normal en el mundo
            n = (vs[1] - vs[0]).cross(vs[-1] - vs[0])
            if n.length < 1e-9:
                continue
            n.normalize()
            cx = sum(v.x for v in vs) / len(vs)
            cy = sum(v.y for v in vs) / len(vs)
            if capa == "Edificios":
                if abs(n.z) > 0.7:
                    mat = "Techo"
                else:
                    mat = f"Fachada_{zlib.crc32(str(isla[p.index]).encode()) % N_FACHADAS + 1}"
                z0 = piso_isla[isla[p.index]]
            else:
                mat, z0 = capa, 0.0
            if abs(n.z) > 0.7:
                uvs = [(v.x / 3.0, v.y / 3.0) for v in vs]
            else:
                h = math.hypot(n.x, n.y) or 1.0
                tx, ty = -n.y / h, n.x / h
                uvs = [((v.x * tx + v.y * ty) / 3.0, (v.z - z0) / PISO) for v in vs]
            clave = (capa, math.floor(cy / TROZO), math.floor(cx / TROZO))
            trozos.setdefault(clave, []).append(([tuple(v) for v in vs], uvs, mat))
        ev.to_mesh_clear()
    print(f"Objetos de Blosm convertidos: {usados}")
    return trozos


def material(nombre):
    m = bpy.data.materials.get("M_" + nombre) or bpy.data.materials.new("M_" + nombre)
    return m


def exportar(trozos):
    escena = bpy.data.scenes.new("Exportar")
    col = bpy.data.collections.new("Ciudad")
    escena.collection.children.link(col)
    for (capa, fila, columna), caras in sorted(trozos.items()):
        nombres = sorted({c[2] for c in caras})
        indice = {n: i for i, n in enumerate(nombres)}
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        for puntos, uvs, mat in caras:
            try:
                f = bm.faces.new([bm.verts.new(p) for p in puntos])
            except ValueError:
                continue
            f.material_index = indice[mat]
            for loop, coord in zip(f.loops, uvs):
                loop[uv].uv = coord
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        nombre = f"{capa}_{fila}_{columna}"
        malla = bpy.data.meshes.new(nombre)
        bm.to_mesh(malla)
        bm.free()
        for n in nombres:
            malla.materials.append(material(n))
        col.objects.link(bpy.data.objects.new(nombre, malla))

    os.makedirs(DATOS, exist_ok=True)
    fbx = os.path.join(DATOS, "sanjose_ciudad.fbx")
    with bpy.context.temp_override(scene=escena):
        bpy.ops.export_scene.fbx(filepath=fbx, use_selection=False, object_types={"MESH"},
                                 apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                                 axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE",
                                 add_leaf_bones=False, bake_anim=False)
    print(f"Exportado: {fbx} ({len(col.objects)} piezas)")


def guardar_origen_y_alturas():
    escena = bpy.context.scene
    lat, lon = escena.get("lat"), escena.get("lon")
    if lat is None or lon is None:
        print("*** No encontré el punto de origen de Blosm (lat/lon de la escena).")
    else:
        with open(os.path.join(DATOS, "origen_blosm.json"), "w") as f:
            json.dump({"lat": float(lat), "lon": float(lon)}, f)
        print(f"Origen de Blosm guardado: lat {lat:.6f}, lon {lon:.6f}")

    terrenos = [o for o in escena.objects if o.type == "MESH" and "terrain" in o.name.lower()
                and "envelope" not in o.name.lower()]
    if not terrenos:
        print("Sin terreno: el suelo se toma plano (altura 0).")
        return
    t = terrenos[0]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = t.evaluated_get(dg)
    inv = t.matrix_world.inverted()
    esquinas = [t.matrix_world @ v.co for v in t.data.vertices]
    x0, x1 = min(c.x for c in esquinas), max(c.x for c in esquinas)
    y0, y1 = min(c.y for c in esquinas), max(c.y for c in esquinas)
    techo = max(c.z for c in esquinas) + 100
    nx, ny = int((x1 - x0) / PASO_ALTURAS) + 1, int((y1 - y0) / PASO_ALTURAS) + 1
    from mathutils import Vector
    alturas = []
    for j in range(ny):
        for i in range(nx):
            o = inv @ Vector((x0 + i * PASO_ALTURAS, y0 + j * PASO_ALTURAS, techo))
            d = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
            ok, loc, _, _ = ev.ray_cast(o, d)
            alturas.append(round((t.matrix_world @ loc).z, 3) if ok else None)
    with open(os.path.join(DATOS, "alturas_blosm.json"), "w") as f:
        json.dump({"x0": x0, "y0": y0, "paso": PASO_ALTURAS, "nx": nx, "ny": ny, "z": alturas}, f)
    print(f"Alturas del terreno guardadas ({nx} x {ny} puntos)")


def main():
    os.makedirs(DATOS, exist_ok=True)
    guardar_origen_y_alturas()
    trozos = recolectar()
    if not trozos:
        print("\n*** No encontré nada de Blosm. ¿Abriste el .blend correcto?\n")
        return
    exportar(trozos)
    print("\n¡Listo! Ahora en Unreal corre importar_en_unreal.py (como siempre).\n")


main()
