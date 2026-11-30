"""«Red viva»: anillo de partículas animado cuya intensidad sale del tráfico REAL de BOSGAME y cuyos nodos son sus
conexiones TCP reales. El anillo resume el tráfico agregado (bytes/s medidos); no es una simulación aleatoria."""
from __future__ import annotations

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from . import theme
from .orb_math import KINDS, activity, build_nodes, new_keys, project, short_label, torus_point, torus_seeds

N_PARTICLES = 900
MAX_NODES = 10


def kind_color(kind: str, c: dict) -> str:
    return {"web": c["accent"], "ssh": c["chart2"], "dns": c["info"], "remoto": c["err"]}.get(kind, c["muted"])


class NetworkOrb(QWidget):
    node_clicked = Signal(dict)       # el usuario hizo clic en un nodo (conexión real)
    alert = Signal(str)               # conexión nueva detectada

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.all_rows: list[dict] = []
        self.kind_filter, self.text_filter = "", ""
        self.alerts_on = True
        self._known = None
        self.flash: dict = {}                    # clave de nodo -> instante en que apareció
        self.spike_t = 0.0
        self.hover = None
        self.selected_key = None
        self._hit: list = []
        self.setMinimumHeight(360)
        self.seeds = torus_seeds(N_PARTICLES)
        self.rx_act = self.tx_act = 0.0          # suavizadas (para que no «salte» entre lecturas)
        self._rx_t = self._tx_t = 0.0            # objetivo según la última lectura real
        self.rx_bps = self.tx_bps = 0.0
        self.nodes: list[dict] = []              # conexiones reales (remoto, proceso, local, pid, tipo)
        self.live = False
        self.spin = 0.0
        self.phase = 0.0
        self._last = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)

    # ---- datos reales
    def set_rates(self, rx_bps: float, tx_bps: float) -> None:
        self.live = True
        self.rx_bps, self.tx_bps = rx_bps, tx_bps
        self._rx_t, self._tx_t = activity(rx_bps), activity(tx_bps)

    def set_connections(self, rows) -> None:
        rows = list(rows or [])
        cur, fresh = new_keys(self._known, rows)
        self._known = cur
        if fresh and self.alerts_on:
            now = time.monotonic()
            for key in fresh:
                self.flash[key] = now
                self.alert.emit(f"Conexión nueva: {key[1] or 'proceso desconocido'} → {key[0]}")
        self.all_rows = rows
        self._apply()

    def set_filter(self, kind: str = "", text: str = "") -> None:
        self.kind_filter, self.text_filter = kind, text
        self._apply()

    def _apply(self) -> None:
        self.nodes = build_nodes(self.all_rows, self.kind_filter, self.text_filter, MAX_NODES)
        self.update()

    def spike(self) -> None:
        """Pico de tráfico detectado: destello rojo en el borde."""
        self.spike_t = time.monotonic()

    # ---- ratón: tarjeta al pasar y clic para ver detalle
    def _node_at(self, pos):
        for rect, node in self._hit:
            if rect.contains(pos):
                return node
        return None

    def mouseMoveEvent(self, e):
        n = self._node_at(e.position())
        if (n and n["key"]) != (self.hover and self.hover["key"]):
            self.hover = n
            self.setCursor(Qt.PointingHandCursor if n else Qt.ArrowCursor)
            self.update()
        super().mouseMoveEvent(e)

    def leaveEvent(self, e):
        self.hover = None
        self.update()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        n = self._node_at(e.position())
        if n and e.button() == Qt.LeftButton:
            self.selected_key = n["key"]
            self.node_clicked.emit(dict(n))
            self.update()
        super().mousePressEvent(e)

    def clear_selection(self) -> None:
        self.selected_key = None
        self.update()

    def set_idle(self) -> None:
        self.live = False
        self._rx_t = self._tx_t = 0.0

    # ---- animación (solo corre mientras el widget es visible)
    def showEvent(self, e):
        self._last = time.monotonic()
        self.timer.start(33)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def _step(self):
        now = time.monotonic()
        dt = min(0.2, now - self._last)
        self._last = now
        k = min(1.0, dt * 3.0)                                 # suavizado exponencial hacia el valor medido
        self.rx_act += (self._rx_t - self.rx_act) * k
        self.tx_act += (self._tx_t - self.tx_act) * k
        act = max(self.rx_act, self.tx_act)
        self.spin += dt * (0.12 + 0.9 * act)                   # más tráfico = gira más rápido
        self.phase += dt * (0.6 + 2.5 * act)
        self.update()

    # ---- dibujo
    def paintEvent(self, _):
        c = theme.palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bg = QPainterPath()
        bg.addRoundedRect(QRectF(0, 0, w, h), c["radius"], c["radius"])
        p.fillPath(bg, QBrush(QColor(c["surface"])))
        cx, cy = w / 2, h / 2
        scale = min(w * 0.28, h * 0.62)
        act = max(self.rx_act, self.tx_act)
        col_rx, col_tx = QColor(c["accent"]), QColor(c["chart2"])

        # nodos reales (conexiones) a ambos lados y sus flujos
        node_pos = []
        self._hit = []
        for i, node in enumerate(self.nodes):
            remote, proc = node["remote"], node["process"]
            left = i % 2 == 0
            row = i // 2
            rows_n = max(1, (len(self.nodes) + 1) // 2)
            y = 34 + (h - 68) * (row + 0.5) / rows_n
            x = 118 if left else w - 118
            node_pos.append((x, y, left, node))
        t = time.monotonic()
        for i, (x, y, left, node) in enumerate(node_pos):
            remote, proc = node["remote"], node["process"]
            kcol = QColor(kind_color(node["kind"], c))
            edge = QPointF(cx + (-1 if left else 1) * scale * 1.12, cy + (y - cy) * 0.35)
            path = QPainterPath(QPointF(x + (62 if left else -62), y))
            mid = (x + edge.x()) / 2
            path.cubicTo(QPointF(mid, y), QPointF(mid, edge.y()), edge)
            p.setPen(QPen(QColor(c["border"]), 1))
            p.drawPath(path)
            if self.live:
                for col, val, back in ((col_rx, self.rx_act, False), (col_tx, self.tx_act, True)):
                    for j in range(2):
                        ph = (t * (0.10 + 0.55 * val) + i * 0.173 + j * 0.5) % 1.0
                        pt = path.pointAtPercent(1 - ph if back else ph)
                        cc = QColor(col)
                        cc.setAlphaF(0.25 + 0.75 * val)
                        p.setPen(Qt.NoPen)
                        p.setBrush(QBrush(cc))
                        p.drawEllipse(pt, 2.4 + 1.6 * val, 2.4 + 1.6 * val)
            box = QRectF(x - 62, y - 17, 124, 34)
            self._hit.append((box.adjusted(-4, -4, 4, 4), node))
            hot = self.hover is not None and self.hover["key"] == node["key"]
            sel = self.selected_key == node["key"]
            r = QPainterPath()
            r.addRoundedRect(box, 10, 10)
            p.fillPath(r, QBrush(QColor(c["row_alt"])))
            p.setPen(QPen(kcol, 2.2 if (hot or sel) else 1.2))
            p.drawPath(r)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(kcol))
            p.drawEllipse(QPointF(box.x() + 9, y), 3.2, 3.2)
            t0 = self.flash.get(node["key"])
            if t0 is not None:                                   # onda roja al aparecer una conexión nueva
                age = t - t0
                if age < 2.0:
                    ring = QColor(c["err"])
                    ring.setAlphaF(max(0.0, 1.0 - age / 2.0))
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(ring, 2))
                    grow = 4 + age * 12
                    rr = QPainterPath()
                    rr.addRoundedRect(box.adjusted(-grow, -grow, grow, grow), 10 + grow, 10 + grow)
                    p.drawPath(rr)
                else:
                    self.flash.pop(node["key"], None)
            p.setPen(QColor(c["text"]))
            f = p.font()
            f.setPointSizeF(8.0)
            p.setFont(f)
            lab = short_label(remote, proc)
            p.drawText(box.adjusted(18, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft,
                       p.fontMetrics().elidedText(lab, Qt.ElideRight, int(box.width() - 26)))

        # anillo de partículas (3 capas de profundidad: lejos/medio/cerca)
        buckets = ([], [], [])
        wob = min(1.0, act * 1.2)
        tilt = 1.05 + 0.05 * math.sin(self.phase * 0.3)
        for u, v, jit in self.seeds:
            x, y, z = torus_point(u, v, jit, self.spin, tilt, wob, self.phase)
            px, py, d = project(x, y, z, scale, cx, cy)
            buckets[0 if d < 0.38 else (1 if d < 0.68 else 2)].append(QPointF(px, py))
        base_a = 0.55 + 0.45 * (0.35 + 0.65 * act if self.live else 0.4)
        for idx, pts in enumerate(buckets):
            col = QColor(col_rx if idx != 1 else col_tx)
            col.setAlphaF(min(1.0, base_a * (0.62 + 0.22 * idx)))
            pen = QPen(col)
            pen.setWidthF(1.2 + idx * 0.9)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawPoints(QPolygonF(pts))

        # destello de pico de tráfico
        age = t - self.spike_t
        if self.spike_t and age < 1.5:
            gl = QColor(c["err"])
            gl.setAlphaF(max(0.0, 0.9 * (1 - age / 1.5)))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(gl, 5))
            p.drawRoundedRect(QRectF(2.5, 2.5, w - 5, h - 5), c["radius"], c["radius"])

        # leyenda de colores por tipo
        f = p.font()
        f.setPointSizeF(8.0)
        p.setFont(f)
        lx = 16.0
        for kind, label in KINDS:
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(kind_color(kind, c))))
            p.drawEllipse(QPointF(lx + 4, h - 16), 3.5, 3.5)
            p.setPen(QColor(c["muted"]))
            wd = p.fontMetrics().horizontalAdvance(label)
            p.drawText(QPointF(lx + 13, h - 12.5), label)
            lx += wd + 30

        # tarjeta al pasar el mouse
        if self.hover:
            n = self.hover
            lines = [n["process"] or "proceso desconocido", f"Remoto: {n['remote']}", f"Local: {n['local']}",
                     f"PID: {n['pid'] or '—'}", f"Tipo: {dict(KINDS).get(n['kind'], n['kind'])}", "Clic para ver el detalle"]
            fm = p.fontMetrics()
            bw = max(fm.horizontalAdvance(l) for l in lines) + 24
            bh = len(lines) * (fm.height() + 2) + 14
            tx, ty = 8.0, 8.0
            for rect, nn in self._hit:
                if nn["key"] == n["key"]:
                    tx = rect.right() + 8 if rect.right() + 8 + bw < w else rect.left() - 8 - bw
                    ty = min(max(6.0, rect.center().y() - bh / 2), h - bh - 6)
                    break
            tr = QRectF(tx, ty, bw, bh)
            p.setBrush(QBrush(QColor(c["surface"])))
            p.setPen(QPen(QColor(kind_color(n["kind"], c)), 1.4))
            p.drawRoundedRect(tr, 10, 10)
            for k, l in enumerate(lines):
                p.setPen(QColor(c["text"] if k < 2 else c["muted"]))
                p.drawText(QPointF(tr.x() + 12, tr.y() + 8 + (k + 1) * (fm.height() + 2) - 4), l)

        # textos con datos reales
        p.setPen(QColor(c["muted"]))
        f = p.font()
        f.setPointSizeF(9.0)
        p.setFont(f)
        if self.live:
            from .widgets import fmt_rate
            p.drawText(QRectF(16, 10, w - 32, 18), Qt.AlignLeft,
                       f"↓ {fmt_rate(self.rx_bps)}   ↑ {fmt_rate(self.tx_bps)}   ·   {len(self.nodes)} de {len(self.all_rows)} conexión(es) mostradas")
        else:
            p.drawText(QRectF(0, h - 52, w, 20), Qt.AlignCenter, "Pulsa «Iniciar» para animar la red con el tráfico real de BOSGAME")
