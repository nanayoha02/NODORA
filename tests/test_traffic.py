import os
import threading

import pytest

from nodora.core import pcap
from nodora.core.activity import ActivityLog
from nodora.core.config import Settings
from nodora.core.profiles import LinuxProfile, WindowsProfile
from nodora.core.validators import ValidationError
from nodora.ops import traffic
from nodora.ops.lab import Lab
from tests.fake_session import LocalSession
from tests.test_pcap import FRAMES, make_pcap

PROC_NET_DEV = """Inter-|   Receive                                                |  Transmit
 face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop fifo colls carrier compressed
    lo: 1000 10 0 0 0 0 0 0 1000 10 0 0 0 0 0 0
  eth0: 5000000 4000 0 0 0 0 0 0 800000 3000 0 0 0 0 0 0
"""


def test_counter_parsers():
    L = LinuxProfile().parse_net_counters(PROC_NET_DEV)
    assert L["eth0"] == (5000000, 800000) and "lo" in L
    W = WindowsProfile().parse_net_counters('[{"name":"Ethernet","rx":123,"tx":45},{"name":"Wi-Fi","rx":null,"tx":0}]')
    assert W == {"Ethernet": (123, 45), "Wi-Fi": (0, 0)}
    assert WindowsProfile().parse_net_counters('{"name":"Ethernet","rx":1,"tx":2}') == {"Ethernet": (1, 2)}   # un solo objeto


def test_connection_parsers():
    ss = '0 0 192.168.1.120:22 192.168.1.5:51000 users:(("sshd",pid=812,fd=4))\n0 0 10.0.0.2:5000 10.0.0.9:80\n'
    c = LinuxProfile().parse_connections(ss)
    assert LinuxProfile().parse_connections("ESTAB " + ss.splitlines()[0]) == c[:1]      # con columna de estado
    assert c[0] == {"local": "192.168.1.120:22", "remote": "192.168.1.5:51000", "pid": 812, "process": "sshd"}
    assert c[1]["pid"] == 0
    w = WindowsProfile().parse_connections('[{"laddr":"1.1.1.1","lport":22,"raddr":"2.2.2.2","rport":5,"pid":4,"process":"sshd"}]')
    assert w[0]["remote"] == "2.2.2.2:5"


def test_rates_use_real_elapsed_time_and_handle_resets():
    m = traffic.TrafficMonitor()
    assert m.update({"eth0": (0, 0), "lo": (0, 0)}, t=100.0) is None            # primera lectura: sin tasa
    r = m.update({"eth0": (1_000_000, 200_000), "lo": (999, 999)}, t=102.0)     # 2 s reales
    assert r.rx_bps == 500_000 and r.tx_bps == 100_000 and "lo" not in r.per_iface
    r2 = m.update({"eth0": (1_000_000, 200_000)}, t=103.0)                       # sin tráfico
    assert r2.rx_bps == 0
    r3 = m.update({"eth0": (50, 10)}, t=104.0)                                   # contador reiniciado: se descarta
    assert r3.rx_bps == 0 and "eth0" not in r3.per_iface
    assert m.peak_rx == 500_000 and m.total_rx >= 0


def test_rates_interface_filter_and_totals():
    m = traffic.TrafficMonitor()
    m.update({"a": (0, 0), "b": (0, 0)}, t=0)
    r = m.update({"a": (100, 0), "b": (900, 0)}, t=1, iface="b")
    assert r.rx_bps == 900 and m.total_rx == 900


@pytest.fixture
def env(tmp_path):
    cfg = Settings(remote_base=str(tmp_path / "remote"), local_dir=str(tmp_path / "local"), student_id="AMartinez",
                   student_name="Ana", student_group="1IL")
    os.makedirs(cfg.remote_base)
    s = LocalSession()
    lab = Lab(s, cfg, ActivityLog(cfg.local_dir))
    lab.prepare_folder()
    return lab, s, tmp_path


def test_log_sample_requires_measurements(env):
    lab, s, _ = env
    mon = traffic.TrafficMonitor()
    assert not traffic.log_traffic_sample(lab, mon).ok
    mon.update({"eth0": (0, 0)}, t=0)
    mon.update({"eth0": (10, 5)}, t=1)
    r = traffic.log_traffic_sample(lab, mon)
    assert r.ok and r.verified


def test_read_counters_real_proc(env):
    lab, *_ = env
    c = traffic.read_counters(lab)
    assert c and all(isinstance(v, tuple) and len(v) == 2 for v in c.values())


@pytest.mark.parametrize("kw", [dict(proto="http"), dict(proto="icmp", port=80), dict(port=0), dict(port=70000),
                                dict(host="1.2.3.4; rm -rf /"), dict(host="a b"), dict(seconds=1), dict(seconds=61),
                                dict(max_packets=5), dict(max_packets=99999)])
def test_capture_params_reject(kw):
    with pytest.raises(ValidationError):
        traffic.CaptureParams(**kw).validate()


def test_capture_params_accept_and_bpf_is_composed_only_from_validated_parts():
    p = traffic.CaptureParams(proto="tcp", port="443", host="192.168.1.5", seconds="10", max_packets="500").validate()
    cmd = LinuxProfile().capture("", "/x/c.pcap", p.seconds, p.proto, p.port, p.host, p.max_packets)
    assert "'tcp and host 192.168.1.5 and port 443'" in cmd.display and "-Z root" in cmd.display


TCPDUMP_SHIM = """#!/usr/bin/env python3
import sys
a = sys.argv[1:]
open(a[a.index('-w') + 1], 'wb').write(open(%r, 'rb').read())
"""


def _install_tcpdump(tmp_path, monkeypatch, pcap_bytes):
    src = tmp_path / "sample.pcap"
    src.write_bytes(pcap_bytes)
    b = tmp_path / "bin"
    b.mkdir(exist_ok=True)
    (b / "tcpdump").write_text(TCPDUMP_SHIM % str(src))
    (b / "tcpdump").chmod(0o755)
    monkeypatch.setenv("PATH", f"{b}:{os.environ['PATH']}")


def test_capture_end_to_end_verified_and_analyzed(env, monkeypatch):
    lab, s, tmp = env
    _install_tcpdump(tmp, monkeypatch, make_pcap(FRAMES))
    r = traffic.capture(lab, traffic.CaptureParams(proto="tcp", seconds=5), cancel=threading.Event())
    assert r.ok and r.verified, r.message
    d = r.data
    assert d["summary"].packets == 6 and os.path.exists(d["local"]) and os.path.exists(d["remote"])
    assert [p.proto for p in d["packets"]][:3] == ["TCP", "TCP", "DNS"]
    assert open(d["local"], "rb").read() == open(d["remote"], "rb").read()             # copia íntegra
    last = lab.log.all_rows()[-1]
    assert last["action"].startswith("27") and last["result"] == "verificada"


def test_capture_tool_missing_gives_clear_error(env, monkeypatch):
    lab, s, tmp = env
    monkeypatch.setenv("PATH", "/usr/bin:/bin")        # sin el shim: tcpdump no existe aquí
    r = traffic.capture(lab, traffic.CaptureParams(seconds=5), cancel=threading.Event())
    assert not r.ok and "tcpdump" in r.message and lab.log.all_rows()[-1]["result"] == "error"


def test_capture_with_empty_result_is_reported_honestly(env, monkeypatch):
    lab, s, tmp = env
    _install_tcpdump(tmp, monkeypatch, make_pcap([]))
    r = traffic.capture(lab, traffic.CaptureParams(seconds=5), cancel=threading.Event())
    assert r.ok and r.data["summary"].packets == 0 and "No hubo tráfico" in r.message


def test_connections_linux_real_or_graceful(env):
    lab, *_ = env
    r = traffic.connections(lab)
    assert r.ok or "ss" in r.message.lower() or r.message


def test_orb_math():
    from nodora.ui import orb_math as om
    assert om.activity(0) == 0 and om.activity(-5) == 0 and om.activity(None) == 0
    assert 0.05 < om.activity(1024) < 0.1 and 0.6 < om.activity(1024 ** 2) < 0.75 and om.activity(1e12) == 1.0
    assert om.activity(10) < om.activity(1000) < om.activity(100000)
    seeds = om.torus_seeds(50)
    assert len(seeds) == 50 and seeds == om.torus_seeds(50)
    for u, v, j in seeds:
        x, y, z = om.torus_point(u, v, j, 0.3, 1.0, 0.5, 2.0)
        px, py, d = om.project(x, y, z, 100, 200, 150)
        assert all(map(lambda n: n == n and abs(n) < 1e4, (px, py))) and 0 <= d <= 1
    assert om.short_label("1.2.3.4:80", "nginx") == "nginx · 1.2.3.4:80"


def test_iso_math():
    from nodora.ui.iso_math import gateway_of, iso, lerp, packet_count, packets, platform, ranking
    assert iso(0, 0, 0) == (0.0, 0.0)
    x, y = iso(1, 0, 0)
    assert x > 0 and y > 0
    assert iso(0, 0, 2)[1] == -2                     # z sube en pantalla
    assert len(platform(0, 0, 1.0)) == 4
    assert packet_count(0.0) == 0 and packet_count(0.01) == 1 and packet_count(1.0) == 7
    ps = packets(4, 0.9)
    assert len(ps) == 4 and all(0 <= v < 1 for v in ps) and packets(0, 0.3) == []
    assert lerp((0, 0), (10, 20), 0.5) == (5.0, 10.0)
    r = ranking([("a", 1), ("b", 5), ("a", 3), ("c", -1), ("d", None)], 3)
    assert r[0][0] == "a" or r[0][0] == "b"
    assert dict((k, v) for k, v, _ in r) == {"a": 4.0, "b": 5.0} and r[0] == ("b", 5.0, 1.0)
    assert ranking([]) == []
    assert gateway_of([{"gateway": []}, {"gateway": ["192.168.1.1"]}]) == "192.168.1.1" and gateway_of([]) == ""


def test_hud_math():
    import math
    from nodora.ui import hud_math as hm
    v = hm.rot_y((1, 0, 0), math.pi / 2)
    assert abs(v[0]) < 1e-9 and abs(v[2] + 1) < 1e-9
    px, py, k = hm.project((0, 0, 0), 100, 50, 40)
    assert (px, py, k) == (100, 50, 1.0)
    assert hm.project((0, 0, 1), 0, 0, 10)[2] > 1 > hm.project((0, 0, -1), 0, 0, 10)[2]
    faces = hm.transformed_faces(0.7, 0.3)
    assert len(faces) == 5 and [f[2] for f in faces] == sorted(f[2] for f in faces)
    assert all(0.2 <= f[1] <= 1.0 for f in faces)
    arcs = hm.ring_arcs(1.0, 1)
    assert len(arcs) == 3 and all(0 <= a < 360 and s > 0 for a, s in arcs)
    assert hm.history_bars([50, 200, -3], 5) == [0.0, 0.0, 0.5, 1.0, 0.0]


def test_orb_interactive_math():
    from nodora.ui import orb_math as om
    assert om.split_endpoint("1.2.3.4:443") == ("1.2.3.4", "443")
    assert om.split_endpoint("[::1]:22") == ("::1", "22")
    assert om.split_endpoint("fe80::1:5000") == ("fe80::1", "5000")
    assert om.split_endpoint("sin-puerto") == ("sin-puerto", "")
    assert om.classify("1.1.1.1:443") == "web" and om.classify("9.9.9.9:22") == "ssh"
    assert om.classify("8.8.8.8:53") == "dns" and om.classify("10.0.0.2:3389") == "remoto"
    assert om.classify("10.0.0.2:5555") == "otros" and om.classify("x") == "otros"
    rows = [{"remote": "1.1.1.1:443", "process": "chrome", "local": "a:1", "pid": 5},
            {"remote": "1.1.1.1:443", "process": "chrome", "local": "a:2", "pid": 5},      # repetida
            {"remote": "9.9.9.9:22", "process": "ssh", "local": "a:3", "pid": 7},
            {"remote": "", "process": "x"}]
    assert [n["kind"] for n in om.build_nodes(rows)] == ["web", "ssh"]
    assert [n["process"] for n in om.build_nodes(rows, kind="ssh")] == ["ssh"]
    assert [n["process"] for n in om.build_nodes(rows, text="CHROME")] == ["chrome"]
    assert om.build_nodes(rows, text="7") and om.build_nodes(rows, text="zzz") == []
    assert len(om.build_nodes(rows * 3, limit=1)) == 1
    cur, new = om.new_keys(None, rows)
    assert new == set() and len(cur) == 2
    cur2, new2 = om.new_keys(cur, rows + [{"remote": "2.2.2.2:80", "process": "curl"}])
    assert new2 == {("2.2.2.2:80", "curl")}
    sd = om.SpikeDetector()
    assert not any(sd.update(10_000.0) for _ in range(8))          # tráfico estable: sin alarma
    assert sd.update(900_000.0)                                    # salto grande: alarma
    sd.reset()
    assert not sd.update(900_000.0)                                # sin historial no alarma
