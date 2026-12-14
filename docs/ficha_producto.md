# Ficha del producto · NODORA

| | |
|---|---|
| **Nombre** | NODORA · Remote System Management |
| **Significado del nombre** | «nodo» (el equipo remoto) + «ora» (hora, guardia): vigilancia continua de un nodo. |
| **Lema** | Your System. Our Control. |
| **Versión** | La que muestra *Configuración › Acerca de NODORA* |
| **Autor** | Yohana Franceschi (nombre e identificador en *Conexión › Identificación*) |
| **Tipo** | Aplicación de escritorio para Windows (Python 3.12, PySide6, pypsrp) |
| **Propósito** | Monitorear, administrar y mantener de forma remota el mini PC BOSGAME-SRV desde una computadora Windows, en una red local sin Internet, con operaciones reales y evidencias verificables. |

## Público objetivo
- Estudiantes de Organización y Arquitectura de Computadoras que practican administración remota en un laboratorio.
- Técnicos que cuidan un equipo Windows remoto en una red local aislada.

## Cómo se conecta
- **Comandos:** PowerShell Remoting (PSRP sobre WinRM, TCP 5985, NTLM/Negotiate con cifrado de mensajes) mediante `pypsrp`.
- **Archivos:** SMB (TCP 445) con rutas UNC; las transferencias se comprueban con SHA-256.
- Modos opcionales: SSH/SFTP (equipos con OpenSSH) y solo carpeta compartida (SMB).

## Beneficios
- **Una sola interfaz** para monitoreo, red y servicios, archivos, respaldos, tráfico e informes.
- **Operación comprobada, no solo ejecutada:** cada acción verifica el estado real (sumas SHA-256, estado del servicio, puerto accesible o no) y el historial distingue *ejecutada* de *verificada*.
- **Evidencias automáticas:** `actividad.csv` y el informe se guardan en la computadora y en BOSGAME-SRV; los pendientes se sincronizan sin duplicar.
- **Seguridad:** nunca guarda la contraseña, valida las rutas para no salir de la carpeta personal, usa plantillas de comandos controladas y no eleva privilegios.
- **Estado en vivo:** cabina con CPU, RAM y discos reales, Centro de control y «Red viva» con el tráfico real.
- **Personalizable:** nueve temas, colores, tipo y tamaño de letra.

## Limitaciones reales
- Administra **un solo equipo** a la vez.
- Con la cuenta `Semestral` (no administradora) solo se pueden consultar servicios y recursos que Windows permita a esa cuenta; las acciones que requieren privilegios (por ejemplo, la captura de paquetes) pueden fallar y se informa el motivo.
- La acción 14 está limitada al servicio `SemestralTCP`; los servicios de infraestructura (WinRM, LanmanServer) nunca se detienen.
- El respaldo usa `Compress-Archive` (límite de 2 GB por archivo en PowerShell 5.1).
- La CPU y la RAM se muestrean cada pocos segundos; no es un monitor continuo.
- La velocidad de transferencia depende de discos, protocolo y carga; no equivale a la capacidad del enlace (Ethernet de 100 Mbps en las pruebas).
- La aplicación no está firmada digitalmente: en equipos con Control de aplicaciones, el `.exe` puede bloquearse y se usa la instalación con Python (`iniciar_nodora.bat`).
- Los modos SSH y SMB son complementarios y no se usaron en la evaluación.

## Compatibilidad
- **Cliente:** Windows 10/11 de 64 bits. Versión probada: `Windows ____ build ____` (`winver`). Python `____`.
- **Servidor:** BOSGAME-SRV, Windows 11 Pro, PowerShell 5.1, WinRM activo en el puerto 5985 y SMB en el 445.
- **Red:** LAN aislada 192.168.10.0/24, sin Internet durante la evaluación.

## Créditos y licencias
- Qt for Python / PySide6 (LGPL-3.0)
- pypsrp (MIT) y pyspnego (MIT)
- paramiko (LGPL-2.1), solo en el modo SSH opcional
- Logo e icono: diseño original de la autora.
- Desarrollo asistido por IA (Claude, de Anthropic); el detalle se documenta en el informe.
