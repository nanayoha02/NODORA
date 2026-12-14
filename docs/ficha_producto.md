> **IMPORTANTE:** el laboratorio usa **PowerShell Remoting (WinRM 5985) + SMB (445)**, no SSH. Para el semestral siga `docs/laboratorio_psrp.md`; lo que este documento diga de SSH aplica solo al modo opcional.

# Ficha del producto · NODORA

| | |
|---|---|
| **Nombre** | NODORA · Remote System Management |
| **Significado del nombre** | «nodo» (el equipo remoto) + «ora» (hora, guardia): vigilancia continua de un nodo. |
| **Lema** | Your System. Our Control. |
| **Versión** | La que muestra *Configuración › Acerca de NODORA* |
| **Autor** | El estudiante (nombre y cédula en *Conexión SSH › Identificación*) |
| **Tipo** | Aplicación de escritorio para Windows (Python 3.12, PySide6, paramiko) |
| **Propósito** | Monitorear, administrar y mantener de forma remota el mini PC BOSGAME por SSH/SFTP en una red local, dejando evidencias verificables de cada operación. |

## Público objetivo
- Estudiantes de redes, sistemas operativos y administración remota que practican en un laboratorio.
- Técnicos que cuidan un equipo remoto en una red local o doméstica.

## Beneficios
- **Una sola interfaz** para monitoreo, red y servicios, archivos, respaldos, tráfico e informes.
- **Operación comprobada, no solo ejecutada:** cada acción verifica el estado real del equipo remoto (sumas SHA-256, estado del servicio, puerto cerrado de verdad) y el historial distingue una de otra.
- **Evidencias automáticas:** `actividad.csv` e informe se guardan en tu computadora y en el BOSGAME, y los pendientes se sincronizan sin duplicar.
- **Seguridad:** nunca guarda contraseñas, confirma la huella del servidor, valida rutas para no salir de la carpeta personal y usa solo plantillas de comandos controladas.
- **Vista del estado en vivo:** cabina con CPU, RAM y discos reales; Centro de control con tu PC, el router, el BOSGAME e Internet; y una «Red viva» que se mueve con el tráfico y las conexiones reales.
- **Personalizable:** nueve temas, colores de acento y de letra, tipo y tamaño de letra y esquinas.
- **Funciona con Windows y con Linux** como equipo remoto.

## Limitaciones reales
- Administra **un solo equipo** a la vez.
- Requiere **OpenSSH Server** en el BOSGAME y una **cuenta administradora** para las acciones 14, 15 y 27; sin ella, algunas lecturas de Windows pueden quedar limitadas.
- El respaldo en Windows usa `Compress-Archive` (límite de 2 GB por archivo en PowerShell 5.1).
- El panel muestrea la CPU y la RAM cada pocos segundos; no es un monitor continuo.
- La captura de paquetes limita la duración (5 a 60 s). En Windows, `pktmon` captura solo cabeceras y su sintaxis puede cambiar entre versiones.
- La velocidad de transferencia depende de discos, protocolo y carga; no equivale a la capacidad del enlace.
- La aplicación no está firmada digitalmente, por lo que Windows puede avisar la primera vez que se abre.

## Compatibilidad
- **Cliente:** Windows 10/11 de 64 bits. Anotar aquí la versión probada: `Windows ____ build ____`.
- **Equipo remoto:** Windows con OpenSSH Server y PowerShell 5.1 o superior, o Linux con OpenSSH, `systemd`, `ss` y `tcpdump`.
- **Red:** red local; no necesita internet durante la evaluación.

## Créditos y licencias
- Qt for Python / PySide6 (LGPL-3.0)
- paramiko (LGPL-2.1)
- Inter (SIL OFL 1.1), opcional
- Logo e icono: diseño original del autor.
- Desarrollo asistido por IA (Claude, de Anthropic); el detalle se documenta en el informe.
