# NODORA en el laboratorio del semestral (PSRP + SMB)

> **Esta guía manda sobre el resto de documentos.** El manual del docente define el método del laboratorio:
> **PowerShell Remoting (PSRP sobre WinRM, TCP 5985)** para los comandos y **SMB (TCP 445)** para los archivos.
> El modo SSH de NODORA queda solo como opción extra (p. ej. pruebas con un Linux propio). El manual
> **no autoriza** pywinrm/WinRS ni modificar el BOSGAME: NODORA usa `pypsrp`.

## 1. Datos del laboratorio (ya vienen cargados en NODORA)

| Parámetro | Valor |
|---|---|
| Servidor | BOSGAME-SRV · `192.168.10.223` · Windows 11 Pro |
| Usuario | `BOSGAME-SRV\Semestral` (no administrador) |
| Contraseña | la del manual: **se escribe al conectar, nunca en el código, historial, informe ni capturas** |
| WinRM / PSRP | TCP 5985 · HTTP con cifrado de mensajes NTLM/Negotiate |
| SMB | TCP 445 · recurso `\\192.168.10.223\Laboratorio` (trabajo) y `EvaluacionSemestral` (lectura) |
| Servicio de práctica | `SemestralTCP` · TCP 18080 (iniciar/detener/reiniciar; dejarlo **Running** al terminar) |
| Carpeta personal | `C:\Laboratorio\APELLIDO_NOMBRE` (ej.: `FRANCESCHI_YOHANA`) |
| Red | 192.168.10.0/24 · máscara 255.255.255.0 · **sin puerta de enlace ni DNS** |
| Tu IP fija | `192.168.10.112` (Yohana Franceschi, registro 12) |

## 2. Preparación en casa (con internet: en el examen no habrá)

1. Instalar dependencias: `python -m pip install -r requirements.txt` (incluye `pypsrp`).
2. `python -m pytest -q` → todas las pruebas pasan.
3. Generar el ejecutable: `.\build_exe.bat`. **Si Windows lo bloquea** («Una directiva de Control de aplicaciones bloqueó este archivo», como en la computadora de la universidad), no use el `.exe`: inicie la app con `iniciar_nodora.bat` (doble clic) o `python -m nodora`. Es una instalación reproducible: Python + `requirements.txt`.
4. Anotar la versión de Windows (`winver`) y de Python (`python --version`) para el manual y la ficha.
5. Imprimir la **rúbrica** (última página del manual del docente): es obligatoria.

## 3. Configuración de la computadora el día del examen

1. Solo el adaptador **Ethernet** del switch del laboratorio habilitado; los demás, deshabilitados.
2. IP manual: `192.168.10.112` · prefijo 24 · puerta de enlace y DNS **vacíos**
   (Configuración → Red e Internet → Ethernet → Asignación de IP → Editar → Manual → IPv4).
3. Comprobaciones previas (PowerShell):
   ```
   ipconfig
   Test-Connection 192.168.10.223 -Count 2
   445,5985,18080 | ForEach-Object { Test-NetConnection 192.168.10.223 -Port $_ -InformationLevel Quiet }
   ```
   Los tres puertos deben dar `True`.
4. Si WinRM no confía en la IP (una sola vez, PowerShell como administrador **del cliente**):
   ```
   Set-Item WSMan:\localhost\Client\TrustedHosts -Value 192.168.10.223 -Concatenate -Force
   ```
   Nunca `TrustedHosts = *` ni desactivar el firewall.
5. Prueba de credenciales (opcional, comprueba que la cuenta funciona):
   ```
   $cred = Get-Credential -UserName "BOSGAME-SRV\Semestral" -Message "Acceso de practica"
   Enter-PSSession -ComputerName 192.168.10.223 -Credential $cred
   hostname ; whoami ; Exit-PSSession
   ```
   Esperado: `BOSGAME-SRV` y `bosgame-srv\semestral`.

**No iniciar operaciones hasta que el docente autorice el turno.**

## 4. Usar NODORA

1. Abrir NODORA → **Conexión** → modo *PowerShell Remoting + SMB · laboratorio*.
2. Verificar: IP `192.168.10.223`, puerto `5985`, usuario `BOSGAME-SRV\Semestral`, carpeta compartida `Laboratorio`.
3. Escribir la contraseña → **Conectar**. Debe verse «Conectado por PSRP + SMB».
4. **Identificación del estudiante**: nombre completo, grupo e identificador `FRANCESCHI_YOHANA` (sin espacios,
   separadores ni rutas) → *Guardar identidad* → *Preparar carpeta personal*.
5. Trabajar solo dentro de la carpeta personal. No abrir carpetas de otros estudiantes.

## 5. Qué se evalúa y dónde está en NODORA

| Acciones | Dónde |
|---|---|
| 1–3 configurar, identificar, conectar/desconectar | Conexión |
| 4, 16, 17, 18–24 carpeta, archivos, copias, respaldos, temporales | Archivos y mantenimiento |
| 5–9 sistema, CPU, RAM, discos, procesos | Monitoreo |
| 10–14 red, conectividad, puertos, servicios, `SemestralTCP` | Red y servicios |
| 12 puertos | solo **445, 5985 y 18080** (ya configurados) |
| 24 historial e informe | Historial e informes |
| 25 ruta revelada | Archivos y mantenimiento (la ruta la da el docente; no está en el código) |
| **15** | **Eliminada** por el docente. NODORA la conserva como extra; no se usa en la evaluación. |

Las acciones 18, 19 y 25 muestran archivo, origen, destino, tamaño, bytes, porcentaje, velocidad actual y promedio,
tiempo, estimación, estado y SHA-256. El servicio `SemestralTCP` no debe quedar detenido; WinRM y LanmanServer
**nunca** se detienen.

## 5.1 Comprobaciones del manual para cada acción

| Acción | Cómo contrastar en el BOSGAME o en el cliente |
|---|---|
| 4, 16, 17 | `Get-ChildItem \\192.168.10.223\Laboratorio\FRANCESCHI_YOHANA` |
| 5, 7 | `Get-ComputerInfo` / `systeminfo` en una sesión `Enter-PSSession` |
| 8 | `Get-PSDrive -PSProvider FileSystem` en la sesión remota |
| 9 | `Get-Process` en la sesión remota |
| 12 | `Test-NetConnection 192.168.10.223 -Port 445` (5985, 18080) |
| 13, 14 | `Get-Service SemestralTCP` y luego `Test-NetConnection 192.168.10.223 -Port 18080` |
| 18, 19, 20, 22, 25 | `Get-FileHash -Algorithm SHA256 -Path "RUTA"` en origen y destino |

## 6. Pruebas de aceptación que pide el manual

Credenciales incorrectas · permisos insuficientes · equipo sin respuesta (cable desconectado) · ruta inexistente ·
interrupción de una transferencia · archivo vacío · falta de espacio · nombre existente · fallo de restauración.
Capture cada caso (mensaje claro, sin datos sensibles) y regístrelo en `matriz_acciones.csv`.

## 7. Cierre del turno

1. Guardar y verificar evidencias, historial e informe (local y en BOSGAME).
2. **Desconectar** en NODORA (cierra WinRM y SMB).
3. Dejar `SemestralTCP` en **Running** y confirmar `Test-NetConnection 192.168.10.223 -Port 18080` → `True`.
4. Avisar al docente. No borrar originales ni reconectarse después de terminar.

## 8. Si algo falla

| Mensaje | Causa probable |
|---|---|
| «Falta la biblioteca pypsrp» | `python -m pip install pypsrp` |
| «Autenticación rechazada» | usuario sin `BOSGAME-SRV\` o contraseña incorrecta; avisar al docente |
| «Sin respuesta … (tiempo agotado)» | cable, IP propia (debe ser 192.168.10.x /24) o WinRM apagado |
| «WinRM no acepta la conexión» | puerto 5985 cerrado: avisar al docente |
| «No se encontró el equipo o el recurso compartido» | SMB (445) o nombre `Laboratorio` incorrecto |
| `Test-NetConnection … False` en 445/5985 | cable, IP o switch; no desactivar firewalls |
| Una consulta falla con error de PowerShell | el entorno de `Semestral` puede estar restringido: capturar el mensaje y avisar |

## 9. Seguridad (lo que se defiende)

- La contraseña vive solo en memoria; nunca en `settings.json`, historial, informe, capturas ni código.
- Todo viaja por la LAN aislada; WinRM con cifrado de mensajes NTLM/Negotiate.
- Las rutas se validan para no salir de la carpeta personal (`..`, separadores y rutas absolutas se rechazan).
- No se eleva privilegios, no se tocan servicios de infraestructura, no se desactiva el firewall.
