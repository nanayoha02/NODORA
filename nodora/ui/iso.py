"""«Centro de control»: escena isométrica (Tu PC → router → BOSGAME → Internet) con enlaces luminosos cuyo flujo sale del
tráfico REAL medido, más pequeños gráficos oscuros (ranking, curva, barras). Los datos llegan por set_*; nada se inventa:
sin datos, la escena queda en reposo y las tarjetas muestran «—»."""
from __future__ import annotations

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QWidget

from ..core.style_math import contrast_ratio, luminance, mix, shade
from . import theme
from .iso_math import iso, lerp, packet_count, packets, platform, ranking
from .orb_math import activity

BG1 = BG2 = TEAL = TEAL2 = AMBER = INK = MUTED = EDGE = QColor("#000000")
PLAT1 = PLAT2 = SIDE1 = SIDE2 = BOX_L = BOX_R = BOX_T = BOX_TG = CARD_BG = QColor("#000000")


def refresh_colors() -> None:
    """Toma los colores del tema activo (claro u oscuro) para que la escena combine con cualquier estilo."""
    global BG1, BG2, TEAL, TEAL2, AMBER, INK, MUTED, EDGE, PLAT1, PLAT2, SIDE1, SIDE2, BOX_L, BOX_R, BOX_T, BOX_TG, CARD_BG
    p = theme.palette()
    surf, bg = p["surface"], p["bg"]
    dark = luminance(surf) < 0.3

    def pick(*cands):
        for c in cands:
            if c and contrast_ratio(c, surf) >= 2.4:
                return c
        return p["text"]
    acc = pick(p["accent"], p.get("accent_text"), p.get("chart2"))
    sec = pick(p.get("chart2"), p.get("info"), p.get("accent_text"))
    if sec.lower() == acc.lower():
        sec = mix(acc, "#FF9A2E", 0.6)
    base = mix(surf, bg, 0.5)
    BG1, BG2 = QColor(shade(base, -0.10 if dark else 0.0)), QColor(shade(surf, 0.04 if dark else 0.0))
    TEAL, TEAL2, AMBER = QColor(acc), QColor(mix(acc, "#FFFFFF" if dark else p["text"], 0.35)), QColor(sec)
    INK, MUTED, EDGE = QColor(p["text"]), QColor(p["muted"]), QColor(p["border"])
    k = 1 if dark else -1
    PLAT1, PLAT2 = QColor(mix(surf, acc, 0.16)), QColor(mix(surf, acc, 0.06))
    SIDE1, SIDE2 = QColor(shade(surf, -0.25 * k if dark else -0.14)), QColor(shade(surf, -0.35 * k if dark else -0.22))
    BOX_L, BOX_R = QColor(mix(surf, acc, 0.22)), QColor(mix(surf, acc, 0.12))
    BOX_T, BOX_TG = QColor(mix(surf, acc, 0.34)), QColor(mix(surf, acc, 0.5))
    CARD_BG = QColor(mix(surf, bg, 0.2))
    CARD_BG.setAlphaF(0.94)


def _a(c: QColor, a: float) -> QColor:
    d = QColor(c)
    d.setAlphaF(max(0.0, min(1.0, a)))
    return d


def _panel(p: QPainter, r: QRectF, radius: float = 18) -> None:
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    g.setColorAt(0, BG2)
    g.setColorAt(1, BG1)
    p.setPen(QPen(EDGE, 1))
    p.setBrush(QBrush(g))
    p.drawRoundedRect(r, radius, radius)


# nodos del plano: clave -> (x, y). El ajuste a la ventana es automático.
NODES = {"pc": (0.0, 3.0), "router": (1.6, 1.6), "bos": (3.4, 1.6), "net": (5.0, 0.2)}
LINKS = [("pc", "router"), ("router", "bos"), ("bos", "net")]
SIZES = {"pc": 1.0, "router": 0.9, "bos": 1.6, "net": 1.0}


class SafePaint:
    """Si el dibujo falla, muestra el error en el propio widget y lo guarda en un registro (en vez de quedar en blanco)."""

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            self._draw(p)
        except Exception as e:                      # noqa: BLE001
            import os
            import traceback
            tb = traceback.format_exc()
            try:
                d = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "NODORA")
                os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, "ui_error.log"), "a", encoding="utf-8") as fh:
                    fh.write(tb + "\n")
            except OSError:
                pass
            p.setPen(QColor("#ff6b6b"))
            p.drawText(QRectF(10, 10, self.width() - 20, self.height() - 20), Qt.TextWordWrap,
                       "Error al dibujar: " + type(e).__name__ + ": " + str(e) + "\n" + "\n".join(tb.strip().splitlines()[-4:]))
        finally:
            p.end()


class IsoScene(SafePaint, QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(380)
        self.rx_bps = self.tx_bps = 0.0
        self.rx_act = self.tx_act = 0.0
        self._rx_t = self._tx_t = 0.0
        self.live = False
        self.info = {"pc": "Tu PC", "router": "—", "bos": "BOSGAME", "bos2": "—", "net": "Internet", "net2": "—"}
        self.phase = 0.0
        self._last = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)

    # ---- datos reales
    def set_rates(self, rx_bps: float, tx_bps: float) -> None:
        self.live = True
        self.rx_bps, self.tx_bps = rx_bps, tx_bps
        self._rx_t, self._tx_t = activity(rx_bps), activity(tx_bps)

    def set_idle(self) -> None:
        self.live = False
        self._rx_t = self._tx_t = 0.0
        self.rx_bps = self.tx_bps = 0.0

    def set_info(self, **kw) -> None:
        self.info.update({k: v for k, v in kw.items() if v})
        self.update()

    # ---- animación (solo con la página a la vista)
    def showEvent(self, e):
        self._last = time.monotonic()
        self.timer.start(33)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def _step(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        k = 1 - math.exp(-dt * 3.0)
        self.rx_act += (self._rx_t - self.rx_act) * k
        self.tx_act += (self._tx_t - self.tx_act) * k
        self.phase = (self.phase + dt * (0.18 + 0.5 * max(self.rx_act, self.tx_act))) % 1.0
        self.update()

    # ---- dibujo
    def _layout(self):
        pts = {k: iso(x, y) for k, (x, y) in NODES.items()}
        xs = [v[0] for v in pts.values()]
        ys = [v[1] for v in pts.values()]
        w, h = max(self.width() - 90, 100), max(self.height() - 170, 100)
        sc = min(w / (max(xs) - min(xs) + 1.6), h / (max(ys) - min(ys) + 1.4))
        ox = self.width() / 2 - (max(xs) + min(xs)) / 2 * sc
        oy = self.height() * 0.58 - (max(ys) + min(ys)) / 2 * sc
        return {k: QPointF(ox + v[0] * sc, oy + v[1] * sc) for k, v in pts.items()}, sc

    def _draw(self, p):
        refresh_colors()
        p.setRenderHint(QPainter.Antialiasing)
        _panel(p, QRectF(0.5, 0.5, self.width() - 1, self.height() - 1))
        pos, sc = self._layout()

        # rejilla isométrica tenue
        p.setPen(QPen(_a(TEAL, 0.05), 1))
        bx, by = iso(*NODES["bos"])
        o = QPointF(pos["bos"].x() - bx * sc, pos["bos"].y() - by * sc)

        def O(t):
            return QPointF(o.x() + t[0] * sc, o.y() + t[1] * sc)
        for i in range(-8, 9):
            p.drawLine(O(iso(i * 0.9, -7)), O(iso(i * 0.9, 9)))
            p.drawLine(O(iso(-7, i * 0.9)), O(iso(9, i * 0.9)))

        # enlaces
        for a, b in LINKS:
            self._link(p, pos[a], pos[b], sc)
        # plataformas (de atrás hacia delante) y equipos
        for k in sorted(NODES, key=lambda n: pos[n].y()):
            self._node(p, k, pos[k], sc)
        for k in NODES:
            self._card(p, k, pos[k], sc)

    def _link(self, p: QPainter, a: QPointF, b: QPointF, sc: float):
        act = max(self.rx_act, self.tx_act)
        glow = 0.12 + 0.35 * act
        for wdt, al in ((9, glow * 0.5), (5, glow), (2, 0.55 + 0.4 * act)):
            p.setPen(QPen(_a(TEAL, al), wdt, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(a, b)
        for act_v, color, fwd in ((self.tx_act, AMBER, True), (self.rx_act, TEAL2, False)):
            for t in packets(packet_count(act_v), self.phase if fwd else 1 - self.phase):
                q = lerp((a.x(), a.y()), (b.x(), b.y()), t)
                c = QPointF(*q)
                g = QRadialGradient(c, 9)
                g.setColorAt(0, _a(color, 0.95))
                g.setColorAt(1, _a(color, 0.0))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(g))
                p.drawEllipse(c, 9, 9)
                p.setBrush(QBrush(QColor("white")))
                p.drawEllipse(c, 2.2, 2.2)

    def _node(self, p: QPainter, k: str, c: QPointF, sc: float):
        s = SIZES[k] * sc * 0.9
        big = k == "bos"
        # sombra/halo
        if big:
            g = QRadialGradient(c, s * 1.7)
            g.setColorAt(0, _a(TEAL, 0.30 + 0.25 * max(self.rx_act, self.tx_act)))
            g.setColorAt(1, _a(TEAL, 0.0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(c, s * 1.7, s * 0.95)
        # plataforma (rombo) y cantos
        top = platform(0, 0, 1.0)
        poly = QPolygonF([QPointF(c.x() + x * s, c.y() + y * s) for x, y in top])
        thick = s * 0.14
        side = QPolygonF([poly[3], poly[2], QPointF(poly[2].x(), poly[2].y() + thick), QPointF(poly[3].x(), poly[3].y() + thick)])
        side2 = QPolygonF([poly[2], poly[1], QPointF(poly[1].x(), poly[1].y() + thick), QPointF(poly[2].x(), poly[2].y() + thick)])
        p.setPen(Qt.NoPen)
        p.setBrush(SIDE1)
        p.drawPolygon(side)
        p.setBrush(SIDE2)
        p.drawPolygon(side2)
        g = QLinearGradient(poly[0], poly[2])
        g.setColorAt(0, PLAT1)
        g.setColorAt(1, PLAT2)
        p.setBrush(QBrush(g))
        p.setPen(QPen(_a(TEAL, 0.9 if big else 0.45), 1.6 if big else 1.1))
        p.drawPolygon(poly)
        # equipo: caja isométrica
        bw = s * (0.34 if big else 0.26)
        bh = s * (0.55 if big else 0.34)
        self._box(p, c, bw, bh, big)

    def _box(self, p: QPainter, c: QPointF, w: float, h: float, glow: bool):
        l = iso(-w, -w, 0)
        r = iso(w, -w, 0)
        f = iso(w, w, 0)
        b = iso(-w, w, 0)
        up = QPointF(0, -h)

        def P(t):
            return QPointF(c.x() + t[0], c.y() + t[1])
        base = [P(b), P(f), P(r), P(l)]
        topf = [QPointF(q.x(), q.y() + up.y()) for q in base]
        p.setPen(QPen(_a(TEAL, 0.8), 1))
        p.setBrush(BOX_L)
        p.drawPolygon(QPolygonF([base[0], base[1], topf[1], topf[0]]))
        p.setBrush(BOX_R)
        p.drawPolygon(QPolygonF([base[1], base[2], topf[2], topf[1]]))
        p.setBrush(BOX_TG if glow else BOX_T)
        p.drawPolygon(QPolygonF([topf[3], topf[2], topf[1], topf[0]]))
        if glow:                                           # «ranuras» luminosas del equipo
            p.setPen(QPen(_a(TEAL2, 0.9), 1.4))
            for i in (0.3, 0.55, 0.8):
                a = QPointF(base[0].x() + (topf[0].x() - base[0].x()) * 0 + (base[1].x() - base[0].x()) * 0.12,
                            base[0].y() - h * i + (base[1].y() - base[0].y()) * 0.12)
                z = QPointF(base[1].x() - (base[1].x() - base[0].x()) * 0.12,
                            base[1].y() - h * i - (base[1].y() - base[0].y()) * 0.12)
                p.drawLine(a, z)

    def _card(self, p: QPainter, k: str, c: QPointF, sc: float):
        titles = {"pc": self.info["pc"], "router": "Router", "bos": self.info["bos"], "net": "Internet"}
        lines = {"pc": "Origen de la gestión", "router": self.info["router"], "bos": self.info["bos2"], "net": self.info["net2"]}
        title, sub = titles[k], lines[k]
        f1, f2 = QFont(self.font()), QFont(self.font())
        f1.setBold(True)
        f1.setPointSizeF(9.5)
        f2.setPointSizeF(8.5)
        wd = 118
        p.setFont(f1)
        wd = max(wd, p.fontMetrics().horizontalAdvance(title) + 24)
        p.setFont(f2)
        wd = max(wd, p.fontMetrics().horizontalAdvance(sub) + 24)
        h = 44
        x = c.x() - wd / 2
        y = c.y() - SIZES[k] * sc * 0.9 * (1.05 if k == "bos" else 0.8) - h - 10
        r = QRectF(x, y, wd, h)
        p.setPen(QPen(_a(TEAL, 0.7 if k == "bos" else 0.35), 1))
        p.setBrush(CARD_BG)
        p.drawRoundedRect(r, 10, 10)
        p.setPen(_a(TEAL, 0.5))
        p.drawLine(QPointF(c.x(), r.bottom()), QPointF(c.x(), r.bottom() + 8))
        p.setFont(f1)
        p.setPen(INK)
        p.drawText(QRectF(r.x(), r.y() + 5, r.width(), 18), Qt.AlignHCenter | Qt.AlignVCenter, title)
        p.setFont(f2)
        p.setPen(MUTED)
        p.drawText(QRectF(r.x(), r.y() + 23, r.width(), 16), Qt.AlignHCenter | Qt.AlignVCenter, sub)


class _Dark(SafePaint, QWidget):
    """Base de los gráficos oscuros: fondo con borde y título."""
    title = ""

    def __init__(self, title: str, parent=None, h: int = 170):
        super().__init__(parent)
        self.title = title
        self.setMinimumHeight(h)

    def _frame(self, p: QPainter) -> QRectF:
        refresh_colors()
        p.setRenderHint(QPainter.Antialiasing)
        _panel(p, QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 16)
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(9.5)
        p.setFont(f)
        p.setPen(INK)
        p.drawText(QRectF(16, 10, self.width() - 32, 20), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        return QRectF(16, 38, self.width() - 32, self.height() - 52)


class RankBars(_Dark):
    """Ranking de barras horizontales (p. ej. procesos con más memoria)."""

    def __init__(self, title: str, parent=None):
        super().__init__(title, parent, 300)
        self.rows: list[tuple[str, str, float]] = []        # (nombre, texto de valor, fracción)

    def set_rows(self, rows: list[tuple[str, str, float]]) -> None:
        self.rows = rows
        self.update()

    def _draw(self, p):
        r = self._frame(p)
        if not self.rows:
            p.setPen(MUTED)
            p.drawText(r, Qt.AlignCenter, "Sin datos todavía")
            return
        n = len(self.rows)
        rh = min(44.0, r.height() / n)
        f = QFont(self.font())
        f.setPointSizeF(9)
        p.setFont(f)
        for i, (name, val, frac) in enumerate(self.rows):
            y = r.y() + i * rh
            p.setPen(INK)
            p.drawText(QRectF(r.x(), y, r.width() * 0.62, rh * 0.5), Qt.AlignLeft | Qt.AlignVCenter,
                       p.fontMetrics().elidedText(f"{i + 1}. {name}", Qt.ElideRight, int(r.width() * 0.62)))
            p.setPen(MUTED)
            p.drawText(QRectF(r.x(), y, r.width(), rh * 0.5), Qt.AlignRight | Qt.AlignVCenter, val)
            tr = QRectF(r.x(), y + rh * 0.55, r.width(), 6)
            p.setPen(Qt.NoPen)
            p.setBrush(_a(TEAL, 0.10))
            p.drawRoundedRect(tr, 3, 3)
            fr = QRectF(tr.x(), tr.y(), max(4.0, tr.width() * max(0.0, min(1.0, frac))), tr.height())
            g = QLinearGradient(fr.topLeft(), fr.topRight())
            g.setColorAt(0, _a(TEAL, 0.5))
            g.setColorAt(1, TEAL2)
            p.setBrush(QBrush(g))
            p.drawRoundedRect(fr, 3, 3)


class MiniCurve(_Dark):
    """Curva suave con área; admite una o dos series (rx/tx) y escala automática."""

    def __init__(self, title: str, parent=None, two: bool = False, unit: str = "%", fixed_max: float | None = None):
        super().__init__(title, parent, 170)
        self.a: list[float] = []
        self.b: list[float] = []
        self.two, self.unit, self.fixed = two, unit, fixed_max
        self.last_text = ""

    def push(self, a: float, b: float | None = None, text: str = "") -> None:
        self.a = (self.a + [a])[-60:]
        if self.two:
            self.b = (self.b + [b or 0.0])[-60:]
        self.last_text = text
        self.update()

    def clear(self) -> None:
        self.a, self.b, self.last_text = [], [], ""
        self.update()

    def _path(self, data, r, mx):
        pts = [QPointF(r.x() + r.width() * i / max(1, len(data) - 1), r.bottom() - r.height() * min(1.0, v / mx)) for i, v in enumerate(data)]
        path = QPainterPath(pts[0])
        for i in range(1, len(pts)):
            m = (pts[i - 1].x() + pts[i].x()) / 2
            path.cubicTo(m, pts[i - 1].y(), m, pts[i].y(), pts[i].x(), pts[i].y())
        return path, pts

    def _draw(self, p):
        r = self._frame(p)
        if len(self.a) < 2:
            p.setPen(MUTED)
            p.drawText(r, Qt.AlignCenter, "Esperando mediciones…")
            return
        mx = self.fixed or max(1.0, max(self.a + (self.b if self.two else [0.0])) * 1.15)
        p.setPen(QPen(_a(TEAL, 0.07), 1))
        for i in range(1, 4):
            y = r.bottom() - r.height() * i / 4
            p.drawLine(QPointF(r.x(), y), QPointF(r.right(), y))
        for data, col in ((self.a, TEAL), (self.b, AMBER)) if self.two else ((self.a, TEAL),):
            if len(data) < 2:
                continue
            path, pts = self._path(data, r, mx)
            area = QPainterPath(path)
            area.lineTo(pts[-1].x(), r.bottom())
            area.lineTo(pts[0].x(), r.bottom())
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            g.setColorAt(0, _a(col, 0.32))
            g.setColorAt(1, _a(col, 0.0))
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawPath(area)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(col, 2.2))
            p.drawPath(path)
            p.setBrush(QColor("white"))
            p.setPen(Qt.NoPen)
            p.drawEllipse(pts[-1], 3.2, 3.2)
        if self.last_text:
            p.setPen(MUTED)
            p.drawText(QRectF(16, 10, self.width() - 32, 20), Qt.AlignRight | Qt.AlignVCenter, self.last_text)


class MiniBars(_Dark):
    """Columnas verticales (p. ej. uso de cada unidad de disco, 0-100 %)."""

    def __init__(self, title: str, parent=None):
        super().__init__(title, parent, 170)
        self.items: list[tuple[str, float]] = []

    def set_items(self, items: list[tuple[str, float]]) -> None:
        self.items = items[:8]
        self.update()

    def _draw(self, p):
        r = self._frame(p)
        if not self.items:
            p.setPen(MUTED)
            p.drawText(r, Qt.AlignCenter, "Sin datos todavía")
            return
        n = len(self.items)
        slot = r.width() / n
        bw = min(34.0, slot * 0.5)
        f = QFont(self.font())
        f.setPointSizeF(8.5)
        p.setFont(f)
        for i, (name, pct) in enumerate(self.items):
            x = r.x() + slot * i + (slot - bw) / 2
            top = r.y() + 4
            bot = r.bottom() - 18
            p.setPen(Qt.NoPen)
            p.setBrush(_a(TEAL, 0.10))
            p.drawRoundedRect(QRectF(x, top, bw, bot - top), 5, 5)
            hh = (bot - top) * max(0.0, min(1.0, pct / 100.0))
            g = QLinearGradient(x, bot - hh, x, bot)
            g.setColorAt(0, TEAL2 if pct < 85 else AMBER)
            g.setColorAt(1, _a(TEAL, 0.5))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(QRectF(x, bot - hh, bw, hh), 5, 5)
            p.setPen(INK)
            p.drawText(QRectF(x - 10, top, bw + 20, 14), Qt.AlignCenter, f"{pct:.0f}%")
            p.setPen(MUTED)
            p.drawText(QRectF(x - 14, bot + 2, bw + 28, 14), Qt.AlignCenter, p.fontMetrics().elidedText(name, Qt.ElideRight, int(bw + 28)))


def top_rows(items: list[tuple[str, float]], fmt, n: int = 6) -> list[tuple[str, str, float]]:
    """Adapta `ranking` al formato que pinta RankBars (valor ya formateado)."""
    return [(k, fmt(v), fr) for k, v, fr in ranking(items, n)]
