"""Procedural mesh builders.

Walls, floors and furniture panels are generated as real-sized meshes whose
UV coordinates are measured in *metres* (times a density factor).  That keeps
texture detail the same size everywhere, no matter how long a wall is, and
lets us combine/flatten static geometry without per-object texture scales.
"""
import math
from functools import lru_cache

from ursina import Mesh, Vec3


# Face definitions: normal, and the 4 corners (as -1/1 sign triples)
_FACES = [
    ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], (2, 1)),     # +X  uv=(z,y)
    ((-1, 0, 0), [(-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)], (2, 1)),  # -X
    ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)], (0, 2)),     # +Y  uv=(x,z)
    ((0, -1, 0), [(-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)], (0, 2)),  # -Y
    ((0, 0, 1), [(1, -1, 1), (1, 1, 1), (-1, 1, 1), (-1, -1, 1)], (0, 1)),     # +Z  uv=(x,y)
    ((0, 0, -1), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)], (0, 1)),  # -Z
]


def box_mesh(sx, sy, sz, uv_density=1.0, faces=None, fit=False):
    """Axis-aligned box centred on the origin, size (sx, sy, sz) in metres.

    ``faces``: optional iterable of face indices to keep (0..5 = +X,-X,+Y,-Y,+Z,-Z).
    ``fit``:   map the whole texture (0..1) onto every face instead of metre-based
               tiling – used for documents and screens whose image must fit exactly.
    """
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    half = (hx, hy, hz)
    verts, tris, uvs, norms = [], [], [], []
    for fi, (n, corners, (ua, va)) in enumerate(_FACES):
        if faces is not None and fi not in faces:
            continue
        base = len(verts)
        for c in corners:
            p = (c[0] * hx, c[1] * hy, c[2] * hz)
            verts.append(Vec3(*p))
            # world-space planar UV
            if fit:
                u = p[ua] / (2 * half[ua]) + 0.5 if half[ua] else 0.5
                v = p[va] / (2 * half[va]) + 0.5 if half[va] else 0.5
                if n[0] < 0 or n[2] > 0:
                    u = 1 - u
            else:
                u = p[ua] * uv_density
                v = p[va] * uv_density
                if n[0] < 0 or n[2] > 0:   # keep textures un-mirrored on opposite faces
                    u = -u
            uvs.append((u, v))
            norms.append(Vec3(*n))
        # winding: Ursina/Panda use counter-clockwise front faces
        tris += [base, base + 2, base + 1, base, base + 3, base + 2]
    return Mesh(vertices=verts, triangles=tris, uvs=uvs, normals=norms)


def quad_mesh(sx, sz, uv_density=1.0, facing_down=False):
    """Horizontal quad on the XZ plane (floor / ceiling)."""
    hx, hz = sx / 2, sz / 2
    if not facing_down:
        verts = [Vec3(-hx, 0, -hz), Vec3(-hx, 0, hz), Vec3(hx, 0, hz), Vec3(hx, 0, -hz)]
        n = Vec3(0, 1, 0)
    else:
        verts = [Vec3(-hx, 0, -hz), Vec3(hx, 0, -hz), Vec3(hx, 0, hz), Vec3(-hx, 0, hz)]
        n = Vec3(0, -1, 0)
    uvs = [(v.x * uv_density, v.z * uv_density) for v in verts]
    tris = [0, 2, 1, 0, 3, 2]
    return Mesh(vertices=verts, triangles=tris, uvs=uvs, normals=[n] * 4)


def vertical_quad(sx, sy):
    """Quad on the XY plane whose visible front faces -Z (towards a viewer at -Z). UV 0..1."""
    hx, hy = sx / 2, sy / 2
    verts = [Vec3(-hx, -hy, 0), Vec3(-hx, hy, 0), Vec3(hx, hy, 0), Vec3(hx, -hy, 0)]
    uvs = [(0, 0), (0, 1), (1, 1), (1, 0)]
    return _oriented(verts, [0, 1, 2, 0, 2, 3], [Vec3(0, 0, -1)] * 4, uvs)


def _oriented(verts, tris, norms, uvs=None):
    """Build a Mesh, fixing each triangle's winding so its front face matches its normal.

    Ursina runs Panda3D in a y-up *left-handed* system, where a front-facing
    triangle (a, b, c) has cross(b - a, c - a) pointing *against* the normal.
    """
    fixed = []
    for i in range(0, len(tris), 3):
        a, b, c = tris[i:i + 3]
        va, vb, vc = verts[a], verts[b], verts[c]
        n = (vb - va).cross(vc - va)
        avg = norms[a] + norms[b] + norms[c]
        if n.dot(avg) > 0:
            b, c = c, b
        fixed += [a, b, c]
    return Mesh(vertices=verts, triangles=fixed, normals=norms, uvs=uvs)


def _lathe(profile, segments=16):
    """Revolve a profile [(radius, y, normal_r, normal_y), ...] around the Y axis."""
    verts, norms, uvs, tris = [], [], [], []
    rows = len(profile)
    for r_i, (r, y, nr, ny) in enumerate(profile):
        for s in range(segments + 1):
            a = s / segments * math.tau
            ca, sa = math.cos(a), math.sin(a)
            verts.append(Vec3(r * ca, y, r * sa))
            n = Vec3(nr * ca, ny, nr * sa)
            norms.append(n.normalized() if n.length() > 1e-9 else Vec3(0, 1 if ny >= 0 else -1, 0))
            uvs.append((s / segments, r_i / (rows - 1)))
    for r_i in range(rows - 1):
        for s in range(segments):
            i0 = r_i * (segments + 1) + s
            i1 = i0 + segments + 1
            tris += [i0, i1, i0 + 1, i0 + 1, i1, i1 + 1]
    return _oriented(verts, tris, norms, uvs)


def ellipsoid_mesh(rings=10, segments=16):
    """Unit sphere of diameter 1 (like Ursina's 'sphere'); scale for ellipsoids."""
    profile = []
    for i in range(rings + 1):
        phi = math.pi * i / rings - math.pi / 2       # -90..90 degrees
        r, y = math.cos(phi) * 0.5, math.sin(phi) * 0.5
        profile.append((r, y, math.cos(phi), math.sin(phi)))
    return _lathe(profile, segments)


def capsule_mesh(height=1.0, radius=0.2, rings=4, segments=12):
    """Capsule along Y centred on the origin; total height includes the caps."""
    half = max(height / 2 - radius, 0.0)
    profile = []
    for i in range(rings + 1):                         # bottom cap
        phi = -math.pi / 2 + (math.pi / 2) * i / rings
        profile.append((math.cos(phi) * radius, -half + math.sin(phi) * radius, math.cos(phi), math.sin(phi)))
    for i in range(rings + 1):                         # top cap
        phi = (math.pi / 2) * i / rings
        profile.append((math.cos(phi) * radius, half + math.sin(phi) * radius, math.cos(phi), math.sin(phi)))
    return _lathe(profile, segments)


def cylinder_mesh(radius=0.5, height=1.0, segments=16, caps=True):
    """Cylinder along Y from y=0 to y=height."""
    profile = []
    if caps:
        profile.append((0.0, 0.0, 0.0, -1.0))
        profile.append((radius, 0.0, 0.0, -1.0))
    profile.append((radius, 0.0, 1.0, 0.0))
    profile.append((radius, height, 1.0, 0.0))
    if caps:
        profile.append((radius, height, 0.0, 1.0))
        profile.append((0.0, height, 0.0, 1.0))
    return _lathe(profile, segments)


def cone_mesh(r_bottom=0.5, r_top=0.0, height=1.0, segments=16):
    slope = (r_bottom - r_top) / height
    return _lathe([(r_bottom, 0, 1, slope), (max(r_top, 1e-4), height, 1, slope)], segments)


def rounded_box_mesh(sx, sy, sz, bevel=0.03, uv_density=1.0):
    """Box with chamfered vertical edges: reads as more 'manufactured' than a raw cube."""
    b = min(bevel, sx / 2 - 1e-3, sz / 2 - 1e-3)
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    # octagon outline in XZ
    ring = [(-hx + b, -hz), (hx - b, -hz), (hx, -hz + b), (hx, hz - b),
            (hx - b, hz), (-hx + b, hz), (-hx, hz - b), (-hx, -hz + b)]
    verts, tris, uvs, norms = [], [], [], []
    # sides
    perim = 0.0
    for i in range(8):
        x0, z0 = ring[i]
        x1, z1 = ring[(i + 1) % 8]
        ex, ez = x1 - x0, z1 - z0
        length = math.hypot(ex, ez)
        n = Vec3(ez / length, 0, -ex / length)
        base = len(verts)
        for (x, z, y, u) in ((x0, z0, -hy, perim), (x0, z0, hy, perim),
                             (x1, z1, hy, perim + length), (x1, z1, -hy, perim + length)):
            verts.append(Vec3(x, y, z))
            uvs.append((u * uv_density, y * uv_density))
            norms.append(n)
        tris += [base, base + 2, base + 1, base, base + 3, base + 2]
        perim += length
    # caps (fan)
    for y, n, flip in ((hy, Vec3(0, 1, 0), False), (-hy, Vec3(0, -1, 0), True)):
        base = len(verts)
        verts.append(Vec3(0, y, 0)); uvs.append((0, 0)); norms.append(n)
        for (x, z) in ring:
            verts.append(Vec3(x, y, z)); uvs.append((x * uv_density, z * uv_density)); norms.append(n)
        for i in range(8):
            a, c = base + 1 + i, base + 1 + (i + 1) % 8
            tris += [base, a, c]
    return _oriented(verts, tris, norms, uvs)
