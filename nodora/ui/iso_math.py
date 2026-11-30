"""Matemática pura (sin Qt) del «Centro de control»: proyección isométrica, paquetes sobre un enlace y ranking."""
from __future__ import annotations

import math

COS30 = math.cos(math.radians(30))
SIN30 = 0.5


def iso(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
    """Proyección isométrica clásica (ejes a 30°). x crece hacia abajo-derecha, y hacia abajo-izquierda, z hacia arriba."""
    return (x - y) * COS30, (x + y) * SIN30 - z


def platform(cx: float, cy: float, w: float, d: float = 0.0, h: float = 0.0):
    """Rombo (4 vértices, en 2D) de una plataforma centrada en (cx, cy) del plano; `h` es su altura sobre el suelo."""
    d = d or w
    pts = [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2), (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)]
    return [iso(x, y, h) for x, y in pts]


def packets(n: int, phase: float) -> list[float]:
    """Posiciones 0..1 de `n` paquetes equiespaciados sobre un enlace; `phase` avanza con el tiempo."""
    if n <= 0:
        return []
    return [((i / n) + phase) % 1.0 for i in range(n)]


def packet_count(act: float, max_n: int = 7) -> int:
    """Cuántos paquetes dibujar según la actividad real (0..1): 0 si no hay tráfico, hasta `max_n`."""
    if act <= 0.0:
        return 0
    return max(1, min(max_n, round(act * max_n)))


def lerp(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def ranking(items: list[tuple[str, float]], n: int = 6) -> list[tuple[str, float, float]]:
    """Ordena de mayor a menor, agrupa nombres repetidos (suma) y devuelve (nombre, valor, fracción respecto al máximo)."""
    acc: dict[str, float] = {}
    for name, v in items:
        if v is None or v < 0:
            continue
        acc[name] = acc.get(name, 0.0) + v
    top = sorted(acc.items(), key=lambda kv: kv[1], reverse=True)[:n]
    mx = top[0][1] if top and top[0][1] > 0 else 1.0
    return [(k, v, v / mx) for k, v in top]


def gateway_of(ifaces: list[dict]) -> str:
    """Primera puerta de enlace (router) declarada por las interfaces, o cadena vacía."""
    for i in ifaces or []:
        for g in i.get("gateway") or []:
            if g:
                return str(g)
    return ""
