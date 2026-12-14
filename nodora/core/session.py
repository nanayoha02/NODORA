"""Sesión remota. `RemoteSession` es la interfaz que usan las operaciones;
`SSHSession` la implementa con paramiko (SSH + SFTP). Las pruebas usan una sesión simulada."""
from __future__ import annotations

import base64
import os
import re
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Protocol

from .config import app_dir


class RemoteError(Exception):
    """Fallo de conexión, autenticación o ejecución remota, con mensaje para el usuario."""


@dataclass
class CmdResult:
    rc: int
    out: str
    err: str = ""

    @property
    def ok(self) -> bool:
        return self.rc == 0


@dataclass
class FileEntry:
    name: str
    is_dir: bool
    size: int
    mtime: float


class RemoteSession(Protocol):
    os_kind: str  # "windows" | "linux"
    host: str

    def run(self, command: str, timeout: float = 30) -> CmdResult: ...
    def listdir(self, path: str) -> list[FileEntry]: ...
    def exists(self, path: str) -> Optional[bool]: ...      # None = indeterminado
    def mkdir(self, path: str) -> None: ...
    def remove(self, path: str) -> None: ...
    def read_text(self, path: str) -> str: ...
    def write_text(self, path: str, text: str, append: bool = False) -> None: ...
    def put(self, local: str, remote: str, progress: Callable[[int, int], None],
            cancel: threading.Event) -> None: ...
    def get(self, remote: str, local: str, progress: Callable[[int, int], None],
            cancel: threading.Event) -> None: ...
    def rename(self, old: str, new: str) -> None: ...
    def stat_size(self, path: str) -> int: ...
    def close(self) -> None: ...


def ps_encode(script: str) -> str:
    """Comando PowerShell codificado (inmune a comillas de cmd/PowerShell/bash)."""
    b64 = base64.b64encode(script.encode("utf-16-le")).decode()
    return f"powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand {b64}"


class SSHSession:
    """Implementación real con paramiko."""

    def __init__(self, host: str, port: int, username: str, password: str | None = None,
                 key_path: str | None = None, timeout: int = 10,
                 confirm_host_key: Optional[Callable[[str, str, str], bool]] = None):
        try:
            import paramiko  # noqa: WPS433 (importación diferida)
        except ImportError as e:  # pragma: no cover
            raise RemoteError("Falta la biblioteca 'paramiko'. Ejecute: pip install -r requirements.txt") from e
        self._pm = paramiko
        self.host = host
        self.port = port
        self.username = username
        self.timeout = timeout
        self._lock = threading.RLock()
        self.client = paramiko.SSHClient()
        kh = app_dir() / "known_hosts"
        kh.touch(exist_ok=True)
        self.client.load_host_keys(str(kh))
        self.client.set_missing_host_key_policy(_TofuPolicy(kh, confirm_host_key))
        try:
            self.client.connect(
                host, port=port, username=username,
                password=password if not key_path else None,
                key_filename=key_path or None, passphrase=password if key_path and password else None,
                timeout=timeout, auth_timeout=timeout, banner_timeout=timeout,
                look_for_keys=False, allow_agent=False)
        except paramiko.AuthenticationException as e:
            raise RemoteError("Autenticación rechazada: revise usuario, contraseña o clave.") from e
        except paramiko.BadHostKeyException as e:
            raise RemoteError("La huella del equipo cambió: posible suplantación. Conexión cancelada.") from e
        except (socket.timeout, TimeoutError) as e:
            raise RemoteError(f"Sin respuesta de {host}:{port} (tiempo agotado).") from e
        except ConnectionRefusedError as e:
            raise RemoteError(f"{host}:{port} rechazó la conexión: ¿está activo el servidor SSH?") from e
        except (OSError, paramiko.SSHException) as e:
            raise RemoteError(f"No se pudo conectar: {e}") from e
        self.client.get_transport().set_keepalive(15)
        self._sftp = self.client.open_sftp()
        self.os_kind = self._detect_os()

    # ---- detección del sistema remoto
    def _detect_os(self) -> str:
        r = self._exec("uname -s", 10)
        if r.ok and r.out.strip().lower() in {"linux", "darwin"}:
            return "linux"
        return "windows"

    def _exec(self, command: str, timeout: float) -> CmdResult:
        with self._lock:
            try:
                _, so, se = self.client.exec_command(command, timeout=timeout)
                out = so.read().decode("utf-8", "replace")
                err = se.read().decode("utf-8", "replace")
                return CmdResult(so.channel.recv_exit_status(), out, err)
            except (socket.timeout, TimeoutError) as e:
                raise RemoteError("El comando remoto superó el tiempo de espera.") from e
            except (OSError, self._pm.SSHException) as e:
                raise RemoteError(f"Se perdió la sesión remota: {e}") from e

    def run(self, command: str, timeout: float = 30) -> CmdResult:
        return self._exec(command, timeout)

    # ---- SFTP
    def _p(self, path: str) -> str:
        from .validators import to_sftp_path
        return to_sftp_path(path) if self.os_kind == "windows" else path

    def listdir(self, path: str) -> list[FileEntry]:
        import stat as st
        try:
            return [FileEntry(a.filename, st.S_ISDIR(a.st_mode or 0), a.st_size or 0, a.st_mtime or 0)
                    for a in self._sftp.listdir_attr(self._p(path))]
        except PermissionError as e:
            raise RemoteError("Permiso insuficiente para leer esa ruta.") from e
        except FileNotFoundError as e:
            raise RemoteError("La ruta no existe en el equipo remoto.") from e
        except OSError as e:
            raise RemoteError(f"No se pudo listar la ruta: {e}") from e

    def exists(self, path: str) -> Optional[bool]:
        try:
            self._sftp.stat(self._p(path))
            return True
        except FileNotFoundError:
            return False
        except OSError:
            return None

    def mkdir(self, path: str) -> None:
        try:
            self._sftp.mkdir(self._p(path))
        except PermissionError as e:
            raise RemoteError("Permiso insuficiente para crear la carpeta.") from e
        except OSError as e:
            raise RemoteError(f"No se pudo crear la carpeta: {e}") from e

    def remove(self, path: str) -> None:
        try:
            self._sftp.remove(self._p(path))
        except OSError as e:
            raise RemoteError(f"No se pudo eliminar: {e}") from e

    def rename(self, old: str, new: str) -> None:
        try:
            try:
                self._sftp.posix_rename(self._p(old), self._p(new))
            except (IOError, AttributeError):
                self._sftp.rename(self._p(old), self._p(new))
        except OSError as e:
            raise RemoteError(f"No se pudo renombrar: {e}") from e

    def stat_size(self, path: str) -> int:
        return int(self._sftp.stat(self._p(path)).st_size or 0)

    def read_text(self, path: str) -> str:
        with self._sftp.open(self._p(path), "rb") as f:
            return f.read().decode("utf-8", "replace")

    def write_text(self, path: str, text: str, append: bool = False) -> None:
        try:
            with self._sftp.open(self._p(path), "ab" if append else "wb") as f:
                f.write(text.encode("utf-8"))
        except OSError as e:
            raise RemoteError(f"No se pudo escribir en el equipo remoto: {e}") from e

    def put(self, local, remote, progress, cancel):
        total = os.path.getsize(local)
        done = 0
        try:
            with open(local, "rb") as src, self._sftp.open(self._p(remote), "wb") as dst:
                dst.set_pipelined(True)
                while True:
                    if cancel.is_set():
                        raise RemoteError("Transferencia cancelada.")
                    chunk = src.read(256 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
                    done += len(chunk)
                    progress(done, total)
            progress(total, total)
        except OSError as e:
            raise RemoteError(f"Transferencia interrumpida: {e}") from e

    def get(self, remote, local, progress, cancel):
        try:
            total = int(self._sftp.stat(self._p(remote)).st_size or 0)
            done = 0
            with self._sftp.open(self._p(remote), "rb") as src, open(local, "wb") as dst:
                src.prefetch()
                while True:
                    if cancel.is_set():
                        raise RemoteError("Transferencia cancelada.")
                    chunk = src.read(256 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
                    done += len(chunk)
                    progress(done, total)
            progress(total, total)
        except PermissionError as e:
            raise RemoteError("Permiso insuficiente para leer el archivo remoto.") from e
        except FileNotFoundError as e:
            raise RemoteError("El archivo remoto no existe.") from e
        except OSError as e:
            raise RemoteError(f"Transferencia interrumpida: {e}") from e

    def close(self) -> None:
        for obj in (getattr(self, "_sftp", None), self.client):
            try:
                if obj:
                    obj.close()
            except Exception:  # noqa: BLE001 — cierre best-effort
                pass


SMB_ONLY_MSG = ("Esta acción necesita una conexión SSH: el modo carpeta compartida (SMB) "
                "solo permite operaciones de archivos.")


def smb_unc(host: str, share: str) -> str:
    """\\\\servidor\\recurso a partir de lo que escribe el usuario (acepta con o sin barras)."""
    h = (host or "").strip().strip("\\/")
    sh = (share or "").strip().strip("\\/")
    if not h or not sh:
        raise RemoteError("Indique el nombre del equipo y el recurso compartido (por ejemplo: pilotosmb).")
    if any(c in h + sh for c in '<>:"|?*\x00') or "/" in sh or "\\" in sh or "/" in h or "\\" in h:
        raise RemoteError("Nombre de equipo o de recurso compartido no válido.")
    return "\\\\" + h + "\\" + sh


class SMBSession:
    """Sesión de SOLO ARCHIVOS sobre una carpeta compartida de Windows (SMB, puerto 445).

    No ejecuta comandos en el equipo remoto: `run` siempre falla con un mensaje claro, para que
    nunca se muestren datos del equipo local como si fueran del remoto. `run_local` ejecuta en ESTE
    equipo las órdenes de archivos (suma SHA-256, zip) sobre la ruta de red."""

    files_only = True
    os_kind = "windows"

    def __init__(self, host: str, share: str, username: str = "", password: str | None = None,
                 root: str | None = None):
        self.host = host
        self.username = username
        self.root = root if root is not None else smb_unc(host, share)
        self._mounted = False
        if root is None and username and password:
            self._mount(username, password)
        try:
            os.listdir(self.root)
        except OSError as e:
            self.close()
            raise RemoteError(self._explain(e)) from e

    # ---- conexión con credenciales (Windows)
    def _mount(self, username: str, password: str) -> None:
        if os.name != "nt":
            raise RemoteError("El modo carpeta compartida con usuario y contraseña solo funciona en Windows.")
        import ctypes
        from ctypes import wintypes

        class NETRESOURCE(ctypes.Structure):
            _fields_ = [("dwScope", wintypes.DWORD), ("dwType", wintypes.DWORD),
                        ("dwDisplayType", wintypes.DWORD), ("dwUsage", wintypes.DWORD),
                        ("lpLocalName", wintypes.LPWSTR), ("lpRemoteName", wintypes.LPWSTR),
                        ("lpComment", wintypes.LPWSTR), ("lpProvider", wintypes.LPWSTR)]

        nr = NETRESOURCE(0, 1, 0, 0, None, self.root, None, None)   # RESOURCETYPE_DISK
        rc = ctypes.windll.mpr.WNetAddConnection2W(ctypes.byref(nr), password, username, 0)
        if rc == 0:
            self._mounted = True
        elif rc == 1219:       # ya hay una conexión con otras credenciales: se reutiliza la existente
            self._mounted = False
        else:
            raise RemoteError(self._explain_code(rc))

    @staticmethod
    def _explain_code(rc: int) -> str:
        return {5: "Acceso denegado al recurso compartido.",
                86: "Usuario o contraseña incorrectos.",
                1326: "Usuario o contraseña incorrectos.",
                53: "No se encontró el equipo o el recurso compartido en la red.",
                67: "No existe ese recurso compartido en el equipo.",
                1203: "No se encontró el equipo o el recurso compartido en la red.",
                1231: "No se puede alcanzar el equipo en la red."}.get(
            rc, f"No se pudo abrir la carpeta compartida (código de Windows {rc}).")

    def _explain(self, e: OSError) -> str:
        code = getattr(e, "winerror", None) or getattr(e, "errno", None)
        if isinstance(e, PermissionError):
            return "Acceso denegado al recurso compartido: revise usuario y contraseña."
        if isinstance(e, FileNotFoundError):
            return "No se encontró el equipo o el recurso compartido en la red."
        return self._explain_code(code) if isinstance(code, int) else f"No se pudo abrir la carpeta compartida: {e}"

    # ---- comandos
    def run(self, command: str, timeout: float = 30) -> CmdResult:
        raise RemoteError(SMB_ONLY_MSG)

    def run_local(self, command: str, timeout: float = 60) -> CmdResult:
        import subprocess
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            r = subprocess.run(command, shell=True, capture_output=True, timeout=timeout, creationflags=flags)
        except subprocess.TimeoutExpired as e:
            raise RemoteError("La operación de archivos superó el tiempo de espera.") from e
        except OSError as e:
            raise RemoteError(f"No se pudo ejecutar la operación: {e}") from e
        return CmdResult(r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"))

    # ---- archivos (el sistema de archivos de Windows ya habla SMB)
    def listdir(self, path: str) -> list[FileEntry]:
        try:
            out = []
            with os.scandir(path) as it:
                for e in it:
                    st = e.stat()
                    out.append(FileEntry(e.name, e.is_dir(), 0 if e.is_dir() else st.st_size, st.st_mtime))
            return out
        except PermissionError as e:
            raise RemoteError("Permiso insuficiente para leer esa ruta.") from e
        except FileNotFoundError as e:
            raise RemoteError("La ruta no existe en el equipo remoto.") from e
        except OSError as e:
            raise RemoteError(f"No se pudo listar la ruta: {e}") from e

    def exists(self, path: str) -> Optional[bool]:
        try:
            os.stat(path)
            return True
        except FileNotFoundError:
            return False
        except OSError:
            return None

    def mkdir(self, path: str) -> None:
        try:
            os.makedirs(path, exist_ok=False)
        except FileExistsError:
            return
        except PermissionError as e:
            raise RemoteError("Permiso insuficiente para crear la carpeta.") from e
        except OSError as e:
            raise RemoteError(f"No se pudo crear la carpeta: {e}") from e

    def remove(self, path: str) -> None:
        try:
            os.remove(path)
        except OSError as e:
            raise RemoteError(f"No se pudo eliminar: {e}") from e

    def rename(self, old: str, new: str) -> None:
        try:
            os.replace(old, new)
        except OSError as e:
            raise RemoteError(f"No se pudo renombrar: {e}") from e

    def stat_size(self, path: str) -> int:
        return int(os.stat(path).st_size)

    def read_text(self, path: str) -> str:
        with open(path, "rb") as f:
            return f.read().decode("utf-8", "replace")

    def write_text(self, path: str, text: str, append: bool = False) -> None:
        try:
            with open(path, "ab" if append else "wb") as f:
                f.write(text.encode("utf-8"))
        except OSError as e:
            raise RemoteError(f"No se pudo escribir en el equipo remoto: {e}") from e

    def _copy(self, src: str, dst: str, progress, cancel) -> None:
        try:
            total = os.path.getsize(src)
            done = 0
            with open(src, "rb") as a, open(dst, "wb") as b:
                while True:
                    if cancel.is_set():
                        raise RemoteError("Transferencia cancelada.")
                    chunk = a.read(1024 * 1024)
                    if not chunk:
                        break
                    b.write(chunk)
                    done += len(chunk)
                    progress(done, total)
            progress(total, total)
        except PermissionError as e:
            raise RemoteError("Permiso insuficiente para esa operación.") from e
        except FileNotFoundError as e:
            raise RemoteError("El archivo no existe.") from e
        except OSError as e:
            raise RemoteError(f"Transferencia interrumpida: {e}") from e

    def put(self, local, remote, progress, cancel):
        self._copy(local, remote, progress, cancel)

    def get(self, remote, local, progress, cancel):
        self._copy(remote, local, progress, cancel)

    def close(self) -> None:
        if self._mounted and os.name == "nt":
            try:
                import ctypes
                ctypes.windll.mpr.WNetCancelConnection2W(self.root, 0, True)
            except Exception:  # noqa: BLE001 — cierre best-effort
                pass
        self._mounted = False


_ENC_RE = re.compile(r"-EncodedCommand\s+([A-Za-z0-9+/=]+)", re.I)


def ps_script_of(command: str) -> str:
    """Recupera el guion PowerShell de una orden `powershell … -EncodedCommand <base64>`.
    Si no está codificada, se ejecuta tal cual como guion."""
    m = _ENC_RE.search(command)
    if not m:
        return command
    try:
        return base64.b64decode(m.group(1)).decode("utf-16-le")
    except (ValueError, UnicodeDecodeError):
        return command


class PSRPSession:
    """PowerShell Remoting (PSRP sobre WinRM, TCP 5985, NTLM/Negotiate con cifrado de mensajes)
    para ejecutar órdenes, y SMB (rutas UNC) para los archivos. Es el método del laboratorio:
    no usa SSH ni WinRS (pywinrm no está autorizado)."""

    files_only = False
    os_kind = "windows"

    def __init__(self, host: str, port: int, username: str, password: str, share: str,
                 remote_base: str, timeout: int = 10, client=None, fs: "SMBSession | None" = None):
        self.host, self.port, self.username = host, port, username
        self.remote_base = remote_base.rstrip("\\/")
        self.unc_root = smb_unc(host, share)
        self._lock = threading.RLock()
        self.client = client
        if self.client is None:
            try:
                from pypsrp.client import Client  # noqa: WPS433 (importación diferida)
            except ImportError as e:
                raise RemoteError("Falta la biblioteca 'pypsrp'. Ejecute: python -m pip install pypsrp") from e
            self.client = Client(host, username=username, password=password, ssl=False, port=port,
                                 auth="negotiate", encryption="always",
                                 connection_timeout=timeout, read_timeout=max(timeout, 30) + 30)
        # 1) autenticación y destino reales (hostname)
        r = self._ps("$env:COMPUTERNAME", check_auth=True)
        self.remote_name = r.out.strip()
        # 2) archivos por SMB con la misma cuenta
        try:
            self.fs = fs if fs is not None else SMBSession(host, share, username, password)
        except RemoteError:
            self.close()
            raise

    # ---- PSRP
    def _ps(self, script: str, check_auth: bool = False) -> CmdResult:
        with self._lock:
            try:
                out, streams, had_errors = self.client.execute_ps(script)
            except Exception as e:  # noqa: BLE001 — pypsrp/requests/spnego lanzan tipos variados
                raise RemoteError(self._explain(e, check_auth)) from e
        err = "\n".join(str(x) for x in getattr(streams, "error", []) or [])
        return CmdResult(1 if had_errors else 0, str(out or ""), err)

    def _explain(self, e: Exception, check_auth: bool) -> str:
        name, txt = type(e).__name__, str(e)
        low = (name + " " + txt).lower()
        if "authentication" in low or "401" in low or "credentials" in low or "logon failure" in low:
            return "Autenticación rechazada: revise el usuario (BOSGAME-SRV\\Semestral) y la contraseña."
        if "timed out" in low or "timeout" in low or "connecttimeout" in low:
            return f"Sin respuesta de {self.host}:{self.port} (tiempo agotado). ¿Está WinRM activo y el cable conectado?"
        if "refused" in low or "max retries" in low or "failed to establish" in low or "connection" in low:
            return f"No se pudo conectar con {self.host}:{self.port}: WinRM no acepta la conexión."
        if "access is denied" in low or "access denied" in low:
            return "Permiso insuficiente para esta operación remota."
        return f"Fallo de PowerShell Remoting ({name}): {txt[:200]}" if check_auth else \
               f"Se perdió la sesión remota o falló la operación: {txt[:200]}"

    def run(self, command: str, timeout: float = 30) -> CmdResult:
        return self._ps(ps_script_of(command))

    # ---- archivos: C:\Laboratorio\… (visto desde BOSGAME) -> \\IP\Laboratorio\… (visto desde aquí)
    def _u(self, path: str) -> str:
        if path.startswith("\\\\"):
            return path
        base = self.remote_base
        if path.lower().replace("/", "\\") .startswith(base.lower() + "\\") or path.lower() == base.lower():
            return self.unc_root + path[len(base):].replace("/", "\\")
        raise RemoteError("La ruta queda fuera de la carpeta de trabajo compartida.")

    def listdir(self, path): return self.fs.listdir(self._u(path))
    def exists(self, path): return self.fs.exists(self._u(path))
    def mkdir(self, path): self.fs.mkdir(self._u(path))
    def remove(self, path): self.fs.remove(self._u(path))
    def rename(self, old, new): self.fs.rename(self._u(old), self._u(new))
    def stat_size(self, path): return self.fs.stat_size(self._u(path))
    def read_text(self, path): return self.fs.read_text(self._u(path))
    def write_text(self, path, text, append=False): self.fs.write_text(self._u(path), text, append)
    def put(self, local, remote, progress, cancel): self.fs.put(local, self._u(remote), progress, cancel)
    def get(self, remote, local, progress, cancel): self.fs.get(self._u(remote), local, progress, cancel)

    def close(self) -> None:
        fs = getattr(self, "fs", None)
        if fs is not None:
            fs.close()
        self.client = None


class _TofuPolicy:
    """Confía en la primera huella solo si el usuario la confirma; luego la fija."""

    def __init__(self, path: Path, confirm):
        self.path, self.confirm = path, confirm

    def missing_host_key(self, client, hostname, key):
        import paramiko
        fp = ":".join(f"{b:02x}" for b in key.get_fingerprint())
        if self.confirm is None or not self.confirm(hostname, key.get_name(), fp):
            raise paramiko.SSHException(f"Huella de {hostname} no confirmada ({fp}).")
        client.get_host_keys().add(hostname, key.get_name(), key)
        client.save_host_keys(str(self.path))


def tcp_probe(host: str, port: int, timeout: float = 1.0) -> str:
    """'abierto' | 'rechazado' | 'sin respuesta'. Un timeout NO prueba que esté cerrado."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    t0 = time.perf_counter()
    try:
        s.connect((host, port))
        return "abierto"
    except ConnectionRefusedError:
        return "rechazado"
    except (socket.timeout, TimeoutError):
        return "sin respuesta"
    except OSError:
        return "sin respuesta"
    finally:
        s.close()
        _ = time.perf_counter() - t0
