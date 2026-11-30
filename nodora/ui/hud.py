"""Cabina del Panel principal: núcleo 3D que gira sobre anillos orbitales, cifra grande y paneles laterales.
Todo se alimenta de lo que mide la app (CPU, RAM, discos, tiempo activo); sin datos queda en reposo con «—»."""
from __future__ import annotations

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QWidget

from ..core.style_math import mix
from . import iso as I
from .hud_math import history_bars, project, ring_arcs, transformed_faces

_a = I._a


class HudScene(I.SafePaint, QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(470)
        self.cpu: float | None = None
        self.cpu_hist: list[float] = []
        self.ram: tuple[int, int] | None = None
        self.disks: list[tuple[str, float]] = []
        self.host = "BOSGAME"
        self.uptime = "—"
        self.energy = 0.0          # suavizada 0..1 (según la CPU real)
        self._target = 0.0
        self.t = 0.0
        self.spin = 0.0
        self._last = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)

    # ---- datos reales
    def set_cpu(self, v: float) -> None:
        self.cpu = v
        self.cpu_hist = (self.cpu_hist + [v])[-8:]
        self._target = max(0.0, min(1.0, v / 100.0))

    def set_ram(self, used: int, total: int) -> None:
        self.ram = (used, total) if total else None

    def set_disks(self, items: list[tuple[str, float]]) -> None:
        self.disks = items[:5]

    def set_idle(self) -> None:
        self.cpu, self.ram, self.disks, self.cpu_hist = None, None, [], []
        self._target = 0.0
        self.uptime = "—"

    # ---- animación (solo con la página visible)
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
        self.energy += (self._target - self.energy) * (1 - math.exp(-dt * 2.5))
        self.t += dt
        self.spin += dt * (0.55 + 1.6 * self.energy)
        self.update()

    # ---- dibujo
    def _draw(self, p):
        I.refresh_colors()
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        I._panel(p, QRectF(0.5, 0.5, w - 1, h - 1), 20)
        cx, base = w / 2, h * 0.72
        R = min(w * 0.30, h * 0.60)
        g = QRadialGradient(QPointF(cx, base - R * 0.2), R * 1.5)
        g.setColorAt(0, _a(I.TEAL, 0.20 + 0.18 * self.energy))
        g.setColorAt(1, _a(I.TEAL, 0.0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, base - R * 0.2), R * 1.5, R * 1.0)

        self._rings(p, cx, base, R)
        self._beam(p, cx, base, R)
        self._core(p, cx, base, R)
        self._headline(p, cx, h)
        if w >= 820:
            self._sides(p, w, h)

    def _rings(self, p, cx, base, R):
        # disco base con grosor
        for dy, col in ((14, I.SIDE2), (7, I.SIDE1)):
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(QPointF(cx, base + dy), R * 0.98, R * 0.30)
        p.setPen(QPen(_a(I.TEAL, 0.55), 1.4))
        p.setBrush(I.PLAT2)
        p.drawEllipse(QPointF(cx, base), R * 0.98, R * 0.30)
        for i, f in enumerate((0.88, 0.70, 0.52, 0.34)):
            rx, ry = R * f, R * f * 0.30
            rect = QRectF(cx - rx, base - ry, rx * 2, ry * 2)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(_a(I.TEAL, 0.20), 1))
            p.drawEllipse(rect)
            col = I.AMBER if i % 2 else I.TEAL2
            for k, (st, sp) in enumerate(ring_arcs(self.t * (0.6 + 1.4 * self.energy), i)):
                p.setPen(QPen(_a(col, 0.95), 3.2 - i * 0.35, Qt.SolidLine, Qt.RoundCap))
                p.drawArc(rect, int(st * 16), int(sp * 16))
        # chispas orbitando
        for i in range(26):
            f = (0.34, 0.52, 0.70, 0.88)[i % 4]
            a = self.t * (0.7 + 0.9 * self.energy) * (1 if (i % 4) % 2 == 0 else -1) + i * 2.399
            x, y = cx + math.cos(a) * R * f, base + math.sin(a) * R * f * 0.30
            r = 1.4 + 1.4 * ((i * 37) % 10) / 10
            p.setPen(Qt.NoPen)
            p.setBrush(_a(I.TEAL2, 0.5 + 0.5 * math.sin(self.t * 3 + i)))
            p.drawEllipse(QPointF(x, y), r, r)

    def _beam(self, p, cx, base, R):
        top = base - R * 0.78
        g = QLinearGradient(cx, top, cx, base)
        g.setColorAt(0, _a(I.TEAL2, 0.0))
        g.setColorAt(1, _a(I.TEAL2, 0.22 + 0.2 * self.energy))
        poly = QPolygonF([QPointF(cx - R * 0.10, top), QPointF(cx + R * 0.10, top),
                          QPointF(cx + R * 0.34, base), QPointF(cx - R * 0.34, base)])
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawPolygon(poly)

    def _core(self, p, cx, base, R):
        bob = math.sin(self.t * 1.6) * R * 0.025
        cy = base - R * 0.74 + bob
        size = R * (0.34 + 0.05 * self.energy)
        g = QRadialGradient(QPointF(cx, cy), size * 2.2)
        g.setColorAt(0, _a(I.AMBER, 0.35 + 0.3 * self.energy))
        g.setColorAt(1, _a(I.AMBER, 0.0))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(cx, cy), size * 2.2, size * 2.2)
        for pts, lit, _z in transformed_faces(self.spin, 0.45):
            poly = QPolygonF([QPointF(*project(v, cx, cy, size)[:2]) for v in pts])
            t = max(0.0, min(1.0, (lit - 0.2) / 0.8))
            fill = QColor(mix(mix(I.TEAL.name(), "#000000", 0.62), mix(I.TEAL2.name(), "#FFFFFF", 0.15), t))
            p.setBrush(fill)
            p.setPen(QPen(_a(I.AMBER, 0.95), 1.6))
            p.drawPolygon(poly)

    def _headline(self, p, cx, h):
        f = QFont(self.font())
        f.setPointSizeF(10)
        p.setFont(f)
        p.setPen(I.MUTED)
        p.drawText(QRectF(0, 14, self.width(), 20), Qt.AlignHCenter | Qt.AlignVCenter, f"{self.host} · uso del procesador")
        f = QFont(self.font())
        f.setPointSizeF(30)
        f.setBold(True)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 3)
        p.setFont(f)
        p.setPen(I.INK)
        txt = "—" if self.cpu is None else f"{self.cpu:.0f} %"
        p.drawText(QRectF(0, 32, self.width(), 52), Qt.AlignHCenter | Qt.AlignVCenter, txt)
        f = QFont(self.font())
        f.setPointSizeF(9.5)
        p.setFont(f)
        p.setPen(I.MUTED)
        p.drawText(QRectF(0, self.height() - 30, self.width(), 20), Qt.AlignHCenter | Qt.AlignVCenter,
                   f"Tiempo activo: {self.uptime}")

    # ---- paneles laterales
    def _panel_box(self, p, r: QRectF, title: str):
        p.setPen(QPen(_a(I.TEAL, 0.35), 1))
        p.setBrush(I.CARD_BG)
        p.drawRoundedRect(r, 12, 12)
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(9.5)
        p.setFont(f)
        p.setPen(I.INK)
        p.drawText(QRectF(r.x() + 14, r.y() + 8, r.width() - 28, 20), Qt.AlignLeft | Qt.AlignVCenter, title)
        p.setPen(QPen(_a(I.TEAL, 0.6), 2))
        p.drawLine(QPointF(r.x() + 14, r.y() + 30), QPointF(r.x() + 40, r.y() + 30))
        return QRectF(r.x() + 14, r.y() + 40, r.width() - 28, r.height() - 52)

    def _sides(self, p, w, h):
        pw = min(270.0, w * 0.25)
        gap = 18.0
        hh = (h - 3 * gap - 24) / 2
        left, right = gap, w - gap - pw
        # izquierda arriba: historial de CPU
        r = self._panel_box(p, QRectF(left, 20, pw, hh), "CPU · últimas mediciones")
        bars = history_bars(self.cpu_hist, 8)
        slot = r.width() / len(bars)
        for i, v in enumerate(bars):
            x = r.x() + slot * i + slot * 0.25
            bw = slot * 0.5
            bot = r.bottom()
            p.setPen(Qt.NoPen)
            p.setBrush(_a(I.TEAL, 0.10))
            p.drawRoundedRect(QRectF(x, r.y(), bw, r.height()), 3, 3)
            hv = r.height() * v
            gr = QLinearGradient(x, bot - hv, x, bot)
            gr.setColorAt(0, I.TEAL2)
            gr.setColorAt(1, _a(I.TEAL, 0.35))
            p.setBrush(QBrush(gr))
            p.drawRoundedRect(QRectF(x, bot - hv, bw, hv), 3, 3)
            if v > 0:
                p.setBrush(I.AMBER)
                p.drawEllipse(QPointF(x + bw / 2, bot - hv), 3.2, 3.2)
        # izquierda abajo: discos
        r = self._panel_box(p, QRectF(left, 20 + hh + gap, pw, hh), "Almacenamiento")
        self._hbars(p, r, [(n, v, f"{v:.0f} %") for n, v in self.disks], "Sin discos todavía")
        # derecha arriba: anillo de RAM
        r = self._panel_box(p, QRectF(right, 20, pw, hh), "Memoria RAM")
        pct = 100 * self.ram[0] / self.ram[1] if self.ram else None
        d = min(r.width(), r.height()) - 6
        rc = QRectF(r.center().x() - d / 2, r.center().y() - d / 2, d, d)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_a(I.TEAL, 0.15), 9, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(rc, 0, 360 * 16)
        if pct is not None:
            p.setPen(QPen(I.AMBER if pct >= 85 else I.TEAL2, 9, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(rc, 90 * 16, -int(360 * 16 * pct / 100))
        f = QFont(self.font())
        f.setPointSizeF(15)
        f.setBold(True)
        p.setFont(f)
        p.setPen(I.INK)
        p.drawText(rc, Qt.AlignCenter, "—" if pct is None else f"{pct:.0f} %")
        # derecha abajo: resumen
        r = self._panel_box(p, QRectF(right, 20 + hh + gap, pw, hh), "Resumen")
        rows = []
        if self.cpu is not None:
            rows.append(("Procesador", self.cpu, f"{self.cpu:.0f} %"))
        if pct is not None:
            rows.append(("Memoria", pct, f"{pct:.0f} %"))
        if self.disks:
            rows.append((f"Disco {self.disks[0][0]}", self.disks[0][1], f"{self.disks[0][1]:.0f} %"))
        self._hbars(p, r, rows, "Sin datos todavía")

    def _hbars(self, p, r: QRectF, rows, empty: str):
        if not rows:
            p.setPen(I.MUTED)
            p.drawText(r, Qt.AlignCenter, empty)
            return
        rh = min(40.0, r.height() / len(rows))
        f = QFont(self.font())
        f.setPointSizeF(8.5)
        p.setFont(f)
        for i, (name, v, txt) in enumerate(rows):
            y = r.y() + i * rh
            p.setPen(I.INK)
            p.drawText(QRectF(r.x(), y, r.width() * 0.65, rh * 0.5), Qt.AlignLeft | Qt.AlignVCenter,
                       p.fontMetrics().elidedText(name, Qt.ElideRight, int(r.width() * 0.65)))
            p.setPen(I.MUTED)
            p.drawText(QRectF(r.x(), y, r.width(), rh * 0.5), Qt.AlignRight | Qt.AlignVCenter, txt)
            tr = QRectF(r.x(), y + rh * 0.55, r.width(), 5)
            p.setPen(Qt.NoPen)
            p.setBrush(_a(I.TEAL, 0.12))
            p.drawRoundedRect(tr, 2.5, 2.5)
            p.setBrush(I.AMBER if v >= 85 else I.TEAL2)
            p.drawRoundedRect(QRectF(tr.x(), tr.y(), max(4.0, tr.width() * max(0.0, min(1.0, v / 100))), 5), 2.5, 2.5)
