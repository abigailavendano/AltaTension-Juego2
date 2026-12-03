"""Formas básicas para construir edificios y objetos propios con scripts (Blender).

Cada Pieza es un objeto con un solo material, construido en coordenadas locales:
x = profundidad, y = ancho, z = altura (metros).
"""
import math

import bmesh
import bpy


class Pieza:
    def __init__(self, material):
        self.material = material
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def caja(self, x0, x1, y0, y1, z0, z1):
        v = [self.bm.verts.new(p) for p in (
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for cara in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.bm.faces.new([v[i] for i in cara])

    def cilindro(self, x, y, z0, z1, r, lados=16, r_arriba=None):
        r_arriba = r if r_arriba is None else r_arriba
        abajo = [self.bm.verts.new((x + r * math.cos(2 * math.pi * i / lados),
                                    y + r * math.sin(2 * math.pi * i / lados), z0)) for i in range(lados)]
        arriba = [self.bm.verts.new((x + r_arriba * math.cos(2 * math.pi * i / lados),
                                     y + r_arriba * math.sin(2 * math.pi * i / lados), z1)) for i in range(lados)]
        for i in range(lados):
            j = (i + 1) % lados
            self.bm.faces.new((abajo[i], abajo[j], arriba[j], arriba[i]))
        self.bm.faces.new(list(reversed(abajo)))
        self.bm.faces.new(arriba)

    def esfera(self, x, y, z, r, alto=1.0, anillos=8, lados=12):
        """Esfera (o farol, si alto > 1 la estira hacia arriba)."""
        filas = []
        for k in range(1, anillos):
            fi = math.pi * k / anillos - math.pi / 2
            rr, zz = r * math.cos(fi), z + r * alto * math.sin(fi)
            filas.append([self.bm.verts.new((x + rr * math.cos(2 * math.pi * i / lados),
                                             y + rr * math.sin(2 * math.pi * i / lados), zz)) for i in range(lados)])
        abajo = self.bm.verts.new((x, y, z - r * alto))
        arriba = self.bm.verts.new((x, y, z + r * alto))
        for k in range(len(filas) - 1):
            for i in range(lados):
                j = (i + 1) % lados
                self.bm.faces.new((filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]))
        for i in range(lados):
            j = (i + 1) % lados
            self.bm.faces.new((filas[0][j], filas[0][i], abajo))
            self.bm.faces.new((filas[-1][i], filas[-1][j], arriba))

    def perfil_x(self, puntos_xz, y0, y1):
        """Extruye a lo ANCHO (y) un contorno dibujado de lado (x, z). Sirve para techos."""
        a = [self.bm.verts.new((x, y0, z)) for x, z in puntos_xz]
        b = [self.bm.verts.new((x, y1, z)) for x, z in puntos_xz]
        n = len(puntos_xz)
        for i in range(n):
            j = (i + 1) % n
            self.bm.faces.new((a[i], a[j], b[j], b[i]))
        for cara in (list(reversed(a)), b):
            f = self.bm.faces.new(cara)
            bmesh.ops.triangulate(self.bm, faces=[f], quad_method="BEAUTY", ngon_method="BEAUTY")

    def cuadro(self, x, y0, y1, z0, z1, mirando=-1):
        """Cuadro plano vertical en x con la imagen completa (UV 0-1), mirando hacia -x o +x."""
        # El orden de las esquinas decide hacia dónde mira la cara y que el texto no salga al revés.
        if mirando < 0:
            esquinas = ((x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1))
        else:
            esquinas = ((x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1))
        f = self.bm.faces.new([self.bm.verts.new(p) for p in esquinas])
        for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[self.uv].uv = uv
        return f

    def objeto(self, nombre, coleccion, mat, ubicacion=(0, 0, 0), angulo=0.0, uvs_caja=True, normales=True):
        if normales:  # para piezas cerradas; los cuadros sueltos (letreros) se pasan con normales=False
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        if uvs_caja:
            for cara in self.bm.faces:
                cara.normal_update()
                n = cara.normal
                for loop in cara.loops:
                    co = loop.vert.co
                    if abs(n.z) > 0.7:
                        loop[self.uv].uv = (co.x / 2, co.y / 2)
                    elif abs(n.x) > abs(n.y):
                        loop[self.uv].uv = (co.y / 2, co.z / 2)
                    else:
                        loop[self.uv].uv = (co.x / 2, co.z / 2)
        malla = bpy.data.meshes.new(nombre)
        self.bm.to_mesh(malla)
        self.bm.free()
        malla.materials.append(mat)
        obj = bpy.data.objects.new(nombre, malla)
        obj.location = ubicacion
        obj.rotation_euler = (0.0, 0.0, angulo)
        coleccion.objects.link(obj)
        return obj


def material(nombre, color, rugosidad=0.7):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    c = tuple(color) + (1.0,)
    m.diffuse_color = c
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = c
        bsdf.inputs["Roughness"].default_value = rugosidad
    return m


def techo_chino(pieza, x0, x1, y0, y1, z0, alto, vuelo=0.6, curva=0.35):
    """Techo chino: cae en curva desde la cumbrera y las puntas del alero suben.
    x0..x1 = fondo, y0..y1 = ancho (sin contar el vuelo), z0 = altura del alero."""
    xm = (x0 + x1) / 2
    medio = (x1 - x0) / 2 + vuelo
    puntos = [(xm - medio, z0 + curva)]           # punta del alero, levantada
    for k in range(1, 6):                           # curva cóncava hacia la cumbrera
        t = k / 6
        puntos.append((xm - medio * (1 - t), z0 + alto * (t ** 1.6) + curva * (1 - t) ** 3))
    puntos.append((xm, z0 + alto))
    for k in range(5, 0, -1):
        t = k / 6
        puntos.append((xm + medio * (1 - t), z0 + alto * (t ** 1.6) + curva * (1 - t) ** 3))
    puntos.append((xm + medio, z0 + curva))
    puntos.append((xm + medio * 0.8, z0 - 0.12))   # grosor del alero por debajo
    puntos.append((xm - medio * 0.8, z0 - 0.12))
    pieza.perfil_x(puntos, y0 - vuelo, y1 + vuelo)

    # Puntas de las esquinas que se levantan (lo más típico del techo chino)
    za = z0 + curva
    for frente in (-1, 1):
        xa = xm + frente * medio
        gancho = [(xa - frente * 0.35, za - 0.05), (xa + frente * 0.25, za + 0.15),
                  (xa + frente * 0.45, za + 0.75), (xa + frente * 0.05, za + 0.30)]
        if frente > 0:
            gancho.reverse()
        for ya, yb in ((y0 - vuelo - 0.1, y0 - vuelo + 0.35), (y1 + vuelo - 0.35, y1 + vuelo + 0.1)):
            pieza.perfil_x(gancho, ya, yb)
    return puntos
