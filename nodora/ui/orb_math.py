"""Matemática pura (sin Qt) de la «Red viva»: nube de partículas en toro y escala de actividad."""
from __future__ import annotations

import math
import random


def activity(bps: float) -> float:
    """Convierte bytes/s reales en 0..1 (escala logarítmica: 1 KiB/s ≈ 0.07, 1 MiB/s ≈ 0.67, 10 MiB/s ≈ 0.9)."""
    if bps is None or bps <= 0:
        return 0.0
    return max(0.0, min(1.0, math.log10(1 + bps / 1024.0) / 4.5))


def torus_seeds(n: int, seed: int = 7) -> list[tuple[float, float, float]]:
    """(u, v, jitter) por partícula: u recorre el anillo mayor, v la sección; jitter rompe la regularidad."""
    rnd = random.Random(seed)
    return [(rnd.random() * math.tau, rnd.random() * math.tau, rnd.random()) for _ in range(n)]


def torus_point(u: float, v: float, jitter: float, spin: float, tilt: float, wob: float, phase: float):
    """Devuelve (x, y, z) ya rotadas. `wob` (0..1) deforma la sección según la actividad real."""
    big_r = 1.0
    small_r = 0.34 * (1 + wob * 0.55 * math.sin(3 * u + phase * 2.0 + v) + (jitter - 0.5) * 0.22)
    x = (big_r + small_r * math.cos(v)) * math.cos(u)
    y = (big_r + small_r * math.cos(v)) * math.sin(u)
    z = small_r * math.sin(v) * 1.15
    cs, sn = math.cos(spin), math.sin(spin)               # giro alrededor del eje vertical de la pantalla
    x, y = x * cs - y * sn, x * sn + y * cs
    ct, st = math.cos(tilt), math.sin(tilt)               # inclinación hacia el observador
    y, z = y * ct - z * st, y * st + z * ct
    return x, y, z


def project(x: float, y: float, z: float, scale: float, cx: float, cy: float, focal: float = 3.2):
    """Proyección en perspectiva; devuelve (px, py, factor_de_profundidad 0..1 donde 1 = más cerca)."""
    k = focal / (focal + y * 0.0 + z + 1.6)
    depth = max(0.0, min(1.0, (z + 1.4) / 2.8))
    return cx + x * scale * k, cy + y * scale * k * 0.55, depth


def short_label(remote: str, process: str) -> str:
    return f"{process or 'proceso'} · {remote}" if remote else (process or "—")


# ---------------------------------------------------------------- «Red viva» interactiva (sin Qt)
KINDS = [("web", "Web (80/443)"), ("ssh", "SSH (22)"), ("dns", "DNS (53)"), ("remoto", "Escritorio remoto"), ("otros", "Otros")]
_PORTS = {80: "web", 443: "web", 8080: "web", 8443: "web", 22: "ssh", 53: "dns", 853: "dns", 3389: "remoto", 5900: "remoto"}


def split_endpoint(s: str) -> tuple[str, str]:
    """'1.2.3.4:443' o '[::1]:22' -> (host, puerto). Sin puerto devuelve (s, '')."""
    s = (s or "").strip()
    if s.startswith("[") and "]" in s:
        host, _, rest = s[1:].partition("]")
        return host, rest.lstrip(":")
    if s.count(":") == 1:
        host, _, port = s.partition(":")
        return host, port
    host, _, port = s.rpartition(":")
    return (host, port) if host and port.isdigit() else (s, "")


def classify(remote: str) -> str:
    """Tipo de tráfico según el puerto remoto (web, ssh, dns, remoto u otros)."""
    port = split_endpoint(remote)[1]
    return _PORTS.get(int(port), "otros") if port.isdigit() else "otros"


def build_nodes(rows: list[dict], kind: str = "", text: str = "", limit: int = 10) -> list[dict]:
    """Une conexiones repetidas (mismo remoto y proceso), les pone tipo y aplica los filtros."""
    t = (text or "").strip().lower()
    seen, out = set(), []
    for c in rows or []:
        remote = c.get("remote", "")
        key = (remote, c.get("process", ""))
        if not remote or key in seen:
            continue
        seen.add(key)
        node = {"key": key, "remote": remote, "process": c.get("process", ""), "local": c.get("local", ""),
                "pid": c.get("pid", 0), "kind": classify(remote)}
        if kind and node["kind"] != kind:
            continue
        if t and t not in f"{node['process']} {remote} {node['local']} {node['pid']}".lower():
            continue
        out.append(node)
    return out[:limit]


def new_keys(known: set | None, rows: list[dict]) -> tuple[set, set]:
    """(claves actuales, claves nuevas). La primera lectura (known=None) no cuenta como «nueva»."""
    cur = {(c.get("remote", ""), c.get("process", "")) for c in rows or [] if c.get("remote")}
    return cur, (set() if known is None else cur - known)


class SpikeDetector:
    """Marca un pico cuando el valor supera `ratio` veces su media móvil y un mínimo absoluto (evita falsas alarmas)."""

    def __init__(self, ratio: float = 3.0, floor: float = 50 * 1024.0, warmup: int = 5):
        self.ratio, self.floor, self.warmup = ratio, floor, warmup
        self.ema: float | None = None
        self.n = 0

    def reset(self) -> None:
        self.ema, self.n = None, 0

    def update(self, v: float) -> bool:
        spike = False
        if self.ema is not None and self.n >= self.warmup:
            spike = v > self.floor and v > self.ratio * max(self.ema, 1.0)
        self.ema = v if self.ema is None else self.ema * 0.8 + v * 0.2
        self.n += 1
        return spike
