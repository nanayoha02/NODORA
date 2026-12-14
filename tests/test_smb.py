"""Modo carpeta compartida (SMB): solo archivos. Se prueba sobre una carpeta local que hace de recurso."""
import os
import threading

import pytest

from nodora.core.activity import ActivityLog
from nodora.core.config import Settings
from nodora.core.session import CmdResult, RemoteError, SMBSession, smb_unc, SMB_ONLY_MSG
from nodora.ops.lab import Lab


def test_smb_unc_variants():
    assert smb_unc("Bosgame-srv", "pilotosmb") == "\\\\Bosgame-srv\\pilotosmb"
    assert smb_unc("\\\\Bosgame-srv\\", "\\pilotosmb\\") == "\\\\Bosgame-srv\\pilotosmb"
    for h, s in (("", "x"), ("h", ""), ("h", "a/b"), ("h", "a?b"), ("h:1", "x")):
        with pytest.raises(RemoteError):
            smb_unc(h, s)


def test_smb_files_and_no_run(tmp_path):
    s = SMBSession("srv", "share", root=str(tmp_path))
    assert s.files_only and s.os_kind == "windows"
    with pytest.raises(RemoteError) as e:
        s.run("hostname")
    assert str(e.value) == SMB_ONLY_MSG
    d = str(tmp_path / "ab")
    s.mkdir(d)
    assert s.exists(d) is True and s.exists(d + "x") is False
    f = os.path.join(d, "t.txt")
    s.write_text(f, "hola")
    s.write_text(f, "!", append=True)
    assert s.read_text(f) == "hola!" and s.stat_size(f) == 5
    assert [(x.name, x.is_dir) for x in s.listdir(d)] == [("t.txt", False)]
    s.rename(f, os.path.join(d, "u.txt"))
    assert s.exists(f) is False
    src = tmp_path / "src.bin"
    src.write_bytes(b"x" * 3_000_000)
    seen = []
    s.put(str(src), os.path.join(d, "big.bin"), lambda a, b: seen.append((a, b)), threading.Event())
    assert seen[-1] == (3_000_000, 3_000_000)
    out = tmp_path / "back.bin"
    s.get(os.path.join(d, "big.bin"), str(out), lambda a, b: None, threading.Event())
    assert out.read_bytes() == src.read_bytes()
    ev = threading.Event()
    ev.set()
    with pytest.raises(RemoteError):
        s.put(str(src), os.path.join(d, "c.bin"), lambda a, b: None, ev)
    s.remove(os.path.join(d, "u.txt"))
    with pytest.raises(RemoteError):
        s.remove(os.path.join(d, "u.txt"))
    with pytest.raises(RemoteError):
        s.listdir(str(tmp_path / "no"))


def test_smb_open_fails_clearly(tmp_path):
    with pytest.raises(RemoteError) as e:
        SMBSession("srv", "share", root=str(tmp_path / "no-existe"))
    assert "No se encontró" in str(e.value)


def test_lab_in_smb_mode(tmp_path, monkeypatch):
    s = SMBSession("srv", "share", root=str(tmp_path))
    cfg = Settings()
    cfg.student_id = "A1"
    cfg.local_dir = str(tmp_path / "local")
    lab = Lab(s, cfg, ActivityLog(cfg.local_dir))
    lab.sync_enabled = False
    assert lab.files_only and lab.base == os.path.join(str(tmp_path), "A1")
    # sin SSH: las acciones de sistema fallan con mensaje claro y sin tocar el equipo local
    for r in (lab.cpu(), lab.ram(), lab.processes(), lab.services()):
        assert not r.ok and "SSH" in r.message
    # las órdenes de archivos se ejecutan localmente (aquí simuladas)
    calls = []

    def fake_local(cmd, timeout=60):
        calls.append(cmd)
        os.makedirs(lab.base, exist_ok=True)
        return CmdResult(0, "")
    monkeypatch.setattr(s, "run_local", fake_local)
    r = lab.prepare_folder()
    assert r.ok and calls, r.message
    assert os.path.isdir(os.path.join(lab.base, "Respaldos"))
    r = lab.identify("Ana Perez", "1IL", "A1")
    assert r.ok and os.path.isfile(os.path.join(lab.base, "identificacion.txt"))
