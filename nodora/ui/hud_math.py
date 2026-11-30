"""Matemática pura (sin Qt) del «núcleo 3D» del Panel principal: rotación, perspectiva, caras con luz y arcos orbitales."""
from __future__ import annotations

import math

Vec = tuple[float, float, float]


def rot_y(v: Vec, a: float) -> Vec:
    c, s = math.cos(a), math.sin(a)
    return v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c


def rot_x(v: Vec, a: float) -> Vec:
    c, s = math.cos(a), math.sin(a)
    return v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c


def project(v: Vec, cx: float, cy: float, size: float, dist: float = 4.0) -> tuple[float, float, float]:
    """Perspectiva simple: devuelve (x, y, escala). `size` son píxeles por unidad."""
    k = dist / (dist - v[2])
    return cx + v[0] * size * k, cy - v[1] * size * k, k


def crystal() -> tuple[list[Vec], list[tuple[int, ...]]]:
    """Prisma triangular tipo cristal: 6 vértices y 5 caras (2 triángulos + 3 rectángulos)."""
    vs: list[Vec] = []
    for y in (0.42, -0.42):
        for i in range(3):
            a = math.tau * i / 3 + math.pi / 2
            vs.append((math.cos(a), y, math.sin(a)))
    faces = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    return vs, faces


def normal(a: Vec, b: Vec, c: Vec) -> Vec:
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    w = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    ln = math.sqrt(sum(x * x for x in n)) or 1.0
    return n[0] / ln, n[1] / ln, n[2] / ln


def light(n: Vec, l: Vec = (-0.5, 0.8, 0.6)) -> float:
    """Luz difusa 0.2..1 (siempre algo de luz ambiental para que ninguna cara quede negra)."""
    ln = math.sqrt(sum(x * x for x in l)) or 1.0
    d = (n[0] * l[0] + n[1] * l[1] + n[2] * l[2]) / ln
    return max(0.2, min(1.0, 0.2 + 0.8 * max(0.0, d)))


def transformed_faces(yaw: float, pitch: float):
    """Caras ya rotadas, ordenadas de atrás hacia delante: [(vértices3D, luz, profundidad)]."""
    vs, faces = crystal()
    rv = [rot_x(rot_y(v, yaw), pitch) for v in vs]
    out = []
    for f in faces:
        pts = [rv[i] for i in f]
        n = normal(pts[0], pts[1], pts[2])
        if n[2] < 0:
            n = (-n[0], -n[1], -n[2])         # el modelo es convexo: normal siempre hacia fuera del centro
        c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts), sum(p[2] for p in pts) / len(pts))
        if c[0] * n[0] + c[1] * n[1] + c[2] * n[2] < 0:
            n = (-n[0], -n[1], -n[2])
        out.append((pts, light(n), sum(p[2] for p in pts) / len(pts)))
    return sorted(out, key=lambda t: t[2])


def ring_arcs(t: float, idx: int, count: int = 3) -> list[tuple[float, float]]:
    """(inicio°, extensión°) de los arcos luminosos de un anillo; cada anillo gira a su ritmo y sentido."""
    direction = 1 if idx % 2 == 0 else -1
    base = direction * t * (35 + 22 * idx)
    span = 38 + 14 * ((idx * 7) % 4)
    return [((base + k * 360.0 / count) % 360.0, span) for k in range(count)]


def history_bars(data: list[float], n: int = 8, maxv: float = 100.0) -> list[float]:
    """Últimos `n` valores como fracciones 0..1 (rellena con None→0 por la izquierda si faltan)."""
    d = [max(0.0, min(1.0, v / maxv)) for v in data[-n:]]
    return [0.0] * (n - len(d)) + d
