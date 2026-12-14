> **IMPORTANTE:** el laboratorio usa **PowerShell Remoting (WinRM 5985) + SMB (445)**, no SSH. Para el semestral siga `docs/laboratorio_psrp.md`; lo que este documento diga de SSH aplica solo al modo opcional.

# Manual de usuario · NODORA

## 1. Qué es
NODORA es una aplicación de Windows que se conecta por SSH a otro equipo (el BOSGAME) y realiza en él 25 operaciones de
monitoreo, administración y mantenimiento, más dos de tráfico de red. Cada operación se **comprueba** en el equipo remoto y
queda registrada.

> **Capturas:** este manual indica con **[Captura: …]** dónde insertar una imagen. Tómalas con la aplicación abierta y
> guárdalas en la carpeta `docs/capturas`.

## 2. Requisitos
| Lado | Requisito |
|---|---|
| Tu computadora | Windows 10/11 de 64 bits. Para desarrollo: Python 3.10 o superior. |
| BOSGAME (Windows) | OpenSSH Server activo, PowerShell 5.1 o superior y una cuenta administradora. |
| BOSGAME (Linux) | OpenSSH, `systemd`, `sudo` sin contraseña para la cuenta y `tcpdump`. |
| Red | Las dos computadoras en la misma red local. |

## 3. Instalación

### 3.1 Preparar el BOSGAME (Windows), una sola vez
En PowerShell **como administrador**:
```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
New-NetFirewallRule -Name sshd -DisplayName "OpenSSH Server" -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22
ipconfig
```
Anota la dirección IPv4.

### 3.2 Instalar NODORA en tu computadora
1. Abre PowerShell en la carpeta del proyecto.
2. Genera el ejecutable: `.\build_exe.bat` (necesita internet una vez). Queda en `dist\NODORA\NODORA.exe`.
3. Instálala como aplicación: `.\instalar_nodora.bat`. Crea un acceso directo en el Escritorio y en el menú Inicio, y la registra en
   *Configuración › Aplicaciones*.
4. Para desinstalar, usa *Aplicaciones instaladas*. Tus datos quedan en `%APPDATA%\NODORA`.

Para desarrollo, `.\run_dev.bat` abre la aplicación sin instalarla.

Al abrir NODORA verás una pantalla de carga con el logo.

**[Captura: pantalla de carga]**

## 4. Primeros pasos
1. Abre **Conexión SSH**.
2. En *Configuración de conexión* escribe la IP del BOSGAME, el puerto `22`, el usuario y el método (contraseña o clave).
   Pulsa **Guardar configuración**. La contraseña no se guarda.
3. Pulsa **Conectar**. La primera vez aparece la **huella** del equipo: compárala con la real y acepta. Si cambia después, la
   conexión se cancela.
4. En *Identificación del estudiante* escribe nombre, grupo e identificador y pulsa **Guardar identidad**.
5. Pulsa **Preparar carpeta personal**. Se crean las carpetas Archivos, Respaldos, Restaurados, Evidencias, Informes y Temporales.
6. En **Configuración › Parámetros del laboratorio** escribe lo que indique el docente: carpeta base, rango TCP, servicios,
   servicio de práctica y ruta revelada.

**[Captura: Conexión SSH conectada]**

## 5. Funciones por sección

### 5.1 Panel principal
Muestra el estado de un vistazo: estudiante, equipo, IP y conexión, y una cabina con un núcleo 3D que gira más rápido cuanto
más trabaja la CPU del equipo remoto. A los lados: las últimas mediciones de CPU, el uso de los discos, la memoria RAM y un resumen.
Todo sale de lecturas reales; sin conexión, la cabina queda en reposo con «—».

**[Captura: Panel principal conectado]**

### 5.2 Centro de control
Escena isométrica con tu PC, el router, el BOSGAME e Internet. Los puntos de luz que recorren los enlaces representan el
tráfico real de bajada y de subida. Incluye rankings de procesos y conexiones, y gráficas de CPU, tráfico y discos.

**[Captura: Centro de control]**

### 5.3 Monitoreo (acciones 5 a 9)
- **Sistema** (5): nombre del equipo, versión, arquitectura, procesador y memoria.
- **Procesador** (6): % de CPU con la hora y el intervalo de medición.
- **Memoria RAM** (7): total, usada y disponible.
- **Almacenamiento** (8): capacidad, usado y libre por unidad.
- **Procesos** (9): nombre, PID y consumo. Escribe un nombre para resaltar un proceso de prueba.

### 5.4 Red y servicios (acciones 10 a 15)
- **Comprobar conectividad** (11): indica método, respuesta y tiempo. Sin respuesta no significa equipo apagado.
- **Interfaz de red** (10): interfaces, IP, MAC, prefijo, puerta de enlace y DNS.
- **Puertos TCP autorizados** (12): examina solo el rango autorizado.
- **Servicios y procesos** (13): estado real de los servicios definidos.
- **Servicio de práctica** (14): iniciar, detener y reiniciar, con el estado consultado después.
- **Diagnóstico del puerto de práctica** (15): asistente con menú controlado. Muestra la instrucción real antes de
  ejecutarla, verifica el cierre, guarda la evidencia y restaura el servicio.

### 5.5 Tráfico de red (acciones 26 y 27)
- **Red viva:** anillo de partículas que se acelera con los bytes por segundo reales. Cada cajita es una conexión TCP real.
  Pasa el mouse para ver proceso, IP, puerto y PID. Haz clic para ver el detalle y capturar solo su tráfico. Se pueden filtrar
  por tipo (web, SSH, DNS, escritorio remoto, otros) o por texto. Las alertas avisan de conexiones nuevas y de picos de tráfico.
- **Tráfico en vivo** (26): gráfica de bytes por segundo recibidos y enviados.
- **Conexiones TCP establecidas:** quién habla con el equipo ahora mismo.
- **Captura de paquetes** (27): captura en el equipo remoto (requiere administrador), descarga con verificación SHA-256 y abre
  el `.pcap` en Wireshark.

### 5.6 Archivos y mantenimiento (acciones 16 a 25)
- **Carpeta personal** (16, 17): explora y crea subcarpetas sin poder salir de tu carpeta.
- **Transferencias** (18, 19, 25): enviar, descargar y recuperar desde la ruta revelada, con avance, velocidad, tiempos y
  comprobación de integridad.
- **Respaldos y mantenimiento** (20 a 23): copiar, crear respaldo con manifiesto, restaurar y limpiar temporales con confirmación.

### 5.7 Historial e informes (acción 24)
Muestra la actividad de los últimos 7 días y el registro de operaciones, que distingue *ejecutada* de *verificada*. El botón
**Generar informe y sincronizar** crea el informe local y remoto y sincroniza lo pendiente sin duplicar.

### 5.8 Configuración
- **Apariencia:** nueve temas (Smart, Ciruela, Lima, Noche, iPhone, Salvia, Peluche, Claro y Oscuro) más «Sistema».
  Cambiar de tema reinicia la aplicación para aplicarlo por completo.
- **Personalizar estilo:** color de acento, color y tipo de letra, tamaño y redondeo. «Restablecer colores» vuelve a lo original.
- **Preferencias generales:** iniciar con Windows, minimizar al área de notificación y alertas.
- **Conexión y actualización:** tiempo de espera, intervalo de actualización y unidad de velocidad (MiB/s o MB/s).
- **Parámetros del laboratorio** y **Registros**.
- **Acerca de NODORA:** autor, versión, propósito, compatibilidad y créditos.

## 6. Cómo leer los resultados
- **Ejecutada:** el comando terminó. **Verificada:** además se comprobó el estado real (suma SHA-256, estado del servicio,
  puerto cerrado).
- Los estados combinan texto y color. Un mensaje rojo con ✖ es un error; léelo, indica qué hacer.
- Una transferencia solo se declara completa y verificada cuando las sumas coinciden. Una incompleta queda como `.part`.

## 7. Solución de problemas
| Síntoma | Causa probable y solución |
|---|---|
| «Sin respuesta de IP:22» | Equipo apagado, IP incorrecta o firewall. Prueba *Probar conexión* y `Test-NetConnection IP -Port 22`. |
| «Rechazó la conexión» | `sshd` no está activo: `Start-Service sshd`. |
| «Autenticación rechazada» | Usuario o contraseña. Prueba antes `ssh usuario@IP` desde PowerShell. En dominios usa `usuario@dominio`. |
| Valores vacíos o ceros en Windows | La cuenta no tiene permisos suficientes. Usa una cuenta administradora. |
| Acciones 14, 15 o 27 «permisos insuficientes» | Cuenta administradora (Windows) o `sudo` sin contraseña (Linux). |
| «No se pudo crear /srv/laboratorio/…: permiso denegado» (Linux) | Crea la carpeta base y dásela a tu usuario: `sudo mkdir -p /srv/laboratorio && sudo chown TU_USUARIO /srv/laboratorio`. |
| Acción 27 «herramienta no instalada» | Linux: `sudo apt install tcpdump`. Windows: usa Windows 10 1809 o superior (`pktmon`). |
| Windows muestra «protegió su PC» al abrir | La aplicación no está firmada. Pulsa *Más información › Ejecutar de todas formas*. |
| Error al dibujar un gráfico | El error se muestra en rojo dentro del recuadro y queda en `%APPDATA%\NODORA\ui_error.log`. |
| La gráfica o el panel quedan en blanco sin conexión | Es lo esperado: sin datos reales no se inventa nada. Conecta primero. |

## 8. Seguridad
- Las contraseñas no se guardan ni se registran.
- La huella del servidor se confirma y se fija; si cambia, la conexión se cancela.
- Las rutas se validan para no salir de la carpeta personal; la acción 25 es la única excepción, limitada a la ruta autorizada.
- Los comandos remotos son plantillas controladas con parámetros validados.
- No dejes SSH abierto con contraseñas débiles después de una práctica.
