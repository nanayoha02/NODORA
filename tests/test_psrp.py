"""PSRP (WinRM) + SMB: sesión con cliente simulado (sin red) y parámetros del manual del semestral."""
import json
import threading

import pytest

from nodora.core import config as cfgmod
from nodora.core.config import Settings
from nodora.core.profiles import profile_for
from nodora.core.session import CmdResult, PSRPSession, RemoteError, ps_encode, ps_script_of
from nodora.core.validators import ValidationError, parse_ports


class FakeStreams:
    def __init__(self, errors=()):
        self.error = list(errors)


class FakeClient:
    def __init__(self, fail=None, errors=()):
        self.scripts, self.fail, self.errors = [], fail, errors

    def execute_ps(self, script):
        self.scripts.append(script)
        if self.fail:
            raise self.fail
        if "COMPUTERNAME" in script:
            return "BOSGAME-SRV\n", FakeStreams(), False
        return "ok\n", FakeStreams(self.errors), bool(self.errors)


class FakeFS:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        def f(*a, **k):
            self.calls.append((name, a))
            return {"exists": True, "listdir": [], "stat_size": 7, "read_text": "x"}.get(name)
        return f


def make(client=None):
    fs = FakeFS()
    s = PSRPSession("192.168.10.223", 5985, "BOSGAME-SRV\\Semestral", "pw", "Laboratorio", "C:\\Laboratorio",
                    client=client or FakeClient(), fs=fs)
    return s, fs


def test_script_roundtrip():
    assert ps_script_of(ps_encode("Get-Date; 'á'")) == "Get-Date; 'á'"
    assert ps_script_of("echo ok") == "echo ok"


def test_connect_checks_hostname_and_runs_scripts():
    c = FakeClient()
    s, _ = make(c)
    assert s.remote_name == "BOSGAME-SRV" and not s.files_only and s.os_kind == "windows"
    r = s.run(profile_for("windows").cpu().exec)
    assert r.ok and r.out == "ok\n" and "Get-" in c.scripts[-1] or "Counter" in c.scripts[-1]
    c.errors = ["Acceso denegado"]
    c.scripts.clear()
    r = s.run(ps_encode("x"))
    assert not r.ok and "Acceso denegado" in r.err


@pytest.mark.parametrize("exc,expect", [
    (Exception("the server did not respond: 401 Unauthorized - authentication failed"), "Autenticación rechazada"),
    (Exception("Connection timed out"), "Sin respuesta"),
    (Exception("Max retries exceeded: connection refused"), "WinRM no acepta"),
])
def test_errors_are_explained(exc, expect):
    with pytest.raises(RemoteError) as e:
        make(FakeClient(fail=exc))
    assert expect in str(e.value)


def test_file_paths_map_to_unc_and_stay_inside():
    s, fs = make()
    base = "C:\\Laboratorio\\FRANCESCHI_YOHANA"
    s.listdir(base)
    s.write_text(base + "\\identificacion.txt", "a")
    s.put("local.bin", base + "\\Archivos\\x.bin", lambda a, b: None, threading.Event())
    assert fs.calls[0] == ("listdir", ("\\\\192.168.10.223\\Laboratorio\\FRANCESCHI_YOHANA",))
    assert fs.calls[1][1][0] == "\\\\192.168.10.223\\Laboratorio\\FRANCESCHI_YOHANA\\identificacion.txt"
    assert fs.calls[2][1][1] == "\\\\192.168.10.223\\Laboratorio\\FRANCESCHI_YOHANA\\Archivos\\x.bin"
    for bad in ("C:\\Windows\\System32", "D:\\otra", "C:\\LaboratorioX\\a"):
        with pytest.raises(RemoteError):
            s.exists(bad)


def test_parse_ports():
    assert parse_ports("445,5985,18080") == [445, 5985, 18080]
    assert parse_ports("8000-8002, 445") == [445, 8000, 8001, 8002]
    for bad in ("", "abc", "70000", "5-1"):
        with pytest.raises(ValidationError):
            parse_ports(bad)


def test_defaults_follow_manual(tmp_path, monkeypatch):
    monkeypatch.setattr(cfgmod, "app_dir", lambda: tmp_path)
    s = Settings.load()
    assert (s.conn_mode, s.host, s.port) == ("psrp", "192.168.10.223", 5985)
    assert s.username == "BOSGAME-SRV\\Semestral" and s.remote_base == "C:\\Laboratorio" and s.smb_share == "Laboratorio"
    assert s.lab_port_range == "445,5985,18080" and s.practice_service == "SemestralTCP"
    s.save()
    saved = (tmp_path / "settings.json").read_text("utf-8")
    assert '"password":' not in saved and "PruebaClave" not in saved      # la contraseña nunca se guarda


def test_old_config_is_migrated(tmp_path, monkeypatch):
    monkeypatch.setattr(cfgmod, "app_dir", lambda: tmp_path)
    (tmp_path / "settings.json").write_text(json.dumps(
        {"host": "10.0.0.1", "port": 22, "username": "yo", "conn_mode": "ssh", "student_id": "ABC", "theme": "night"}))
    s = Settings.load()
    assert (s.conn_mode, s.port, s.host) == ("psrp", 5985, "192.168.10.223")
    assert s.student_id == "ABC" and s.theme == "night"      # identidad y estilo se conservan
