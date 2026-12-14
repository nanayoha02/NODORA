# Manual de usuario · NODORA

## 1. Qué es
NODORA es una aplicación de Windows que se conecta por PowerShell Remoting (WinRM) y SMB al equipo BOSGAME-SRV y realiza en él
las 24 operaciones del semestral de monitoreo, administración y mantenimiento (la acción 15 fue eliminada), más extras de tráfico de red. Cada operación se **comprueba** en el equipo remoto y
queda registrada.

> **Capturas:** este manual indica con **[Captura: …]** dónde insertar una imagen. Tómalas con la aplicación abierta y
> guárdalas en la carpeta `docs/capturas`.

## 2. Requisitos
| Lado | Requisito |
|---|---|
| Tu computadora | Windows 10/11 de 64 bits con puerto Ethernet o adaptador USB–Ethernet, Python 3.10 o superior y las dependencias de `requirements.txt` (incluye `pypsrp`). Instálelas **antes**: durante la evaluación no hay Internet. |
| BOSGAME-SRV | Windows 11 Pro con WinRM (TCP 5985) y SMB (TCP 445) activos y la cuenta `BOSGAME-SRV\Semestral`; lo prepara el docente. |
| Red | LAN 192.168.10.0/24 por switch, sin puerta de enlace ni Internet. IP fija propia (ver el registro del manual del docente). |

## 3. Instalación
1. Abra PowerShell en la carpeta del proyecto: `cd C:\Users\<usuario>\Downloads\nodora_app\nodora_app`.
2. Instale las dependencias: `python -m pip install -r requirements.txt` (con Internet, una sola vez).
3. Inicie la aplicación con doble clic en **`iniciar_nodora.bat`** o con `python -m nodora`.
4. Opcional: `.\build_exe.bat` genera `dist\NODORA\NODORA.exe` e `instalar_nodora.bat` lo instala. Si Windows lo bloquea
   («Una directiva de Control de aplicaciones bloqueó este archivo»), use el paso 3: es la instalación reproducible.

Al abrir NODORA verá una pantalla de carga con el logo.

**[Captura: pantalla de carga]**

### 3.1 Configurar su computadora para el laboratorio
Solo el adaptador Ethernet del switch debe estar activo. Configure IPv4 manual con su IP, máscara 255.255.255.0 y **sin puerta de
enlace ni DNS**. Después compruebe:
```powershell
ipconfig
Test-Connection 192.168.10.223 -Count 2
445,5985,18080 | ForEach-Object { Test-NetConnection 192.168.10.223 -Port $_ -InformationLevel Quiet }
```
Los tres puertos deben dar `True`. Si WinRM no confía en la IP (una sola vez, PowerShell como administrador del cliente):
`Set-Item WSMan:\localhost\Client\TrustedHosts -Value 192.168.10.223 -Concatenate -Force`.

## 4. Primeros pasos
1. Abra **Conexión**. El modo predeterminado es *PowerShell Remoting + SMB · laboratorio*.
2. Compruebe: IP `192.168.10.223`, puerto `5985`, usuario `BOSGAME-SRV\Semestral`, carpeta compartida `Laboratorio`.
   Pulse **Guardar configuración** (la contraseña no se guarda).
3. Escriba la contraseña de práctica y pulse **Conectar**. Debe aparecer *Conectado por PSRP + SMB*.
4. En *Identificación del estudiante* escriba nombre completo, grupo e identificador (`APELLIDO_NOMBRE`) y pulse **Guardar identidad**.
5. Pulse **Preparar carpeta personal**: se crean Archivos, Respaldos, Restaurados, Evidencias, Informes y Temporales en
   `C:\Laboratorio\<identificador>`.
6. En **Configuración › Parámetros del laboratorio** ya están los datos del docente (puertos 445, 5985 y 18080; servicios
   SemestralTCP, WinRM y LanmanServer; servicio de práctica SemestralTCP). La ruta revelada (acción 25) la indica el docente en el turno.

**[Captura: Conexión conectada]**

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

### 5.4 Red y servicios (acciones 10 a 14)
- **Comprobar conectividad** (11): indica método, respuesta y tiempo. Sin respuesta no significa equipo apagado.
- **Interfaz de red** (10): interfaces, IP, MAC, prefijo, puerta de enlace y DNS.
- **Puertos TCP autorizados** (12): examina solo 445, 5985 y 18080.
- **Servicios y procesos** (13): estado real de los servicios definidos.
- **Servicio de práctica** (14): iniciar, detener y reiniciar `SemestralTCP`, con el estado consultado después. Al terminar el turno debe quedar en *Running*.
- La acción 15 fue eliminada por el docente; el asistente del puerto de práctica queda como función extra y no se usa en la evaluación.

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
| «Falta la biblioteca pypsrp» | `python -m pip install -r requirements.txt` (con Internet, antes del turno). |
| «Autenticación rechazada» | Use el usuario calificado `BOSGAME-SRV\Semestral` y la contraseña correcta. Si persiste, avise al docente. |
| «Sin respuesta de IP:5985 (tiempo agotado)» | Cable, IP propia (debe ser 192.168.10.x / 24) o WinRM apagado. Compruebe con `Test-NetConnection 192.168.10.223 -Port 5985`. |
| «WinRM no acepta la conexión» | El puerto 5985 está cerrado: avise al docente. No desactive firewalls. |
| «No se encontró el equipo o el recurso compartido» | SMB (445) cerrado o nombre de la carpeta compartida incorrecto (`Laboratorio`). |
| «Permiso insuficiente» | La cuenta `Semestral` no puede hacer esa operación; es lo esperado en acciones no autorizadas. |
| Una consulta falla con un error de PowerShell | El entorno de la cuenta puede estar restringido. Capture el mensaje y avise al docente. |
| Windows bloquea el `.exe` | Política de Control de aplicaciones. Use `iniciar_nodora.bat` o `python -m nodora`. |
| Error al dibujar un gráfico | El error se muestra en el recuadro y queda en `%APPDATA%\NODORA\ui_error.log`. |
| La gráfica o el panel quedan en blanco sin conexión | Es lo esperado: sin datos reales no se inventa nada. Conecte primero. |

## 8. Seguridad
- La contraseña no se guarda ni se registra, y no está en el código.
- WinRM usa NTLM/Negotiate con cifrado de mensajes; todo viaja por la LAN aislada.
- Las rutas se validan para no salir de la carpeta personal; la acción 25 es la única excepción, limitada a la ruta que indica el docente.
- Los comandos remotos son plantillas controladas con parámetros validados.
- No se elevan privilegios, no se detienen servicios de infraestructura y no se desactiva el firewall.
