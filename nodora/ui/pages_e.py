"""Página: Centro de control. Escena isométrica con el flujo REAL de tráfico, ranking de procesos y gráficas en vivo.
Todas las lecturas son silenciosas (no ensucian el historial) y solo ocurren mientras la página está a la vista."""
from __future__ import annotations

import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout

from ..ops import traffic
from .iso import IsoScene, MiniBars, MiniCurve, RankBars, top_rows
from .iso_math import gateway_of
from .pages_a import Page
from .widgets import fmt_bytes, fmt_rate, muted, run_async


class ControlPage(Page):
    title, subtitle = "Centro de control", "Tu red y tu BOSGAME en una sola vista, con datos reales."

    def __init__(self, state, nav=None):
        super().__init__(state, nav)
        self.mon = traffic.TrafficMonitor()
        self._busy = False
        self._ticks = 0
        self._gw_done = False
        self.status = muted("Conecta con BOSGAME para ver datos reales.")
        self.col.addWidget(self.status)

        self.scene = IsoScene()
        self.col.addWidget(self.scene)

        mid = QHBoxLayout()
        mid.setSpacing(16)
        self.rank = RankBars("Procesos con más memoria")
        self.conns = RankBars("Conexiones por proceso")
        mid.addWidget(self.rank, 1)
        mid.addWidget(self.conns, 1)
        self.col.addLayout(mid)

        row = QHBoxLayout()
        row.setSpacing(16)
        self.cpu = MiniCurve("Procesador (%)", fixed_max=100)
        self.net = MiniCurve("Tráfico ↓ recibido · ↑ enviado", two=True)
        self.disk = MiniBars("Uso de discos")
        row.addWidget(self.cpu, 1)
        row.addWidget(self.net, 1)
        row.addWidget(self.disk, 1)
        self.col.addLayout(row)
        self.col.addStretch()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    # ---- ciclo de vida
    def showEvent(self, e):
        super().showEvent(e)
        if self.state.lab and not self.state.files_only and not self.timer.isActive():
            self.mon.reset()
            self._ticks = 0
            self.timer.start(1000)
            self._tick()

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def on_connection(self, up: bool) -> None:
        if up:
            self.status.setText("Datos en vivo de tu BOSGAME (lecturas silenciosas, sin tocar el historial).")
            self._gw_done = False
            if self.isVisible() and not self.timer.isActive():
                self.showEvent(None)
        else:
            self.timer.stop()
            self.scene.set_idle()
            self.cpu.clear()
            self.net.clear()
            self.status.setText("Conecta con BOSGAME para ver datos reales.")

    # ---- datos que ya mide la ventana principal
    def on_sample(self, s: dict) -> None:
        if "cpu" in s:
            self.cpu.push(s["cpu"], text=f"{s['cpu']:.0f}%")
        if "ram" in s and s["ram"].get("total"):
            r = s["ram"]
            self.scene.set_info(bos2=f"CPU {s.get('cpu', 0):.0f}% · RAM {100 * r['used'] / r['total']:.0f}%" if "cpu" in s else "")
        if s.get("disks"):
            self.disk.set_items([(d["name"], 100 * d["used"] / d["size"]) for d in s["disks"] if d.get("size")])

    # ---- sondeo propio (red, procesos, conexiones)
    def _tick(self):
        lab = self.state.lab
        if not lab or self._busy or self.state.files_only:
            return
        self._busy = True
        self._ticks += 1
        full = self._ticks % 8 == 1
        need_gw = not self._gw_done

        def job():
            out = {"counters": traffic.read_counters(lab), "t": time.monotonic()}
            with lab.quiet():
                if full:
                    r = lab.processes()
                    if r.ok:
                        out["procs"] = r.data["processes"]
                    c = traffic.connections(lab)
                    if c.ok:
                        out["conns"] = c.data
                if need_gw:
                    n = lab.network()
                    if n.ok:
                        out["gw"] = gateway_of(n.data)
            return out

        def done(d):
            self._busy = False
            r = self.mon.update(d["counters"], d["t"], "")
            if r:
                self.scene.set_rates(r.rx_bps, r.tx_bps)
                self.net.push(r.rx_bps, r.tx_bps, f"↓ {fmt_rate(r.rx_bps)}  ↑ {fmt_rate(r.tx_bps)}")
                self.scene.set_info(net2=f"↓ {fmt_rate(r.rx_bps)} · ↑ {fmt_rate(r.tx_bps)}")
            if "gw" in d:
                self._gw_done = True
                self.scene.set_info(router=d["gw"] or "Puerta de enlace no disponible")
            if "procs" in d:
                self.rank.set_rows(top_rows([(p["name"], float(p["mem"])) for p in d["procs"]], fmt_bytes))
            if "conns" in d:
                items = [(c.get("process") or "(sin proceso)", 1.0) for c in d["conns"]]
                self.conns.set_rows(top_rows(items, lambda v: f"{int(v)}"))
            sysi = getattr(self.state, "sysinfo", {}) or {}
            self.scene.set_info(bos=sysi.get("hostname") or "BOSGAME", pc="Tu PC")

        def err(m):
            self._busy = False
            self.timer.stop()
            self.status.setText("✖ " + m)

        run_async(job, done, err)
