# Esquema del informe final · NODORA

Plantilla para el informe del proyecto semestral. Cada sección indica qué escribir y de dónde sacar el material.

## Portada
Nombre del proyecto (NODORA · Remote System Management), tu nombre, grupo, cédula, curso, docente y fecha.

## 1. Introducción y objetivo
- Qué problema resuelve: administrar de forma remota y con evidencias el mini PC BOSGAME.
- Alcance: 24 acciones obligatorias (la 15 fue eliminada) y funciones extra de tráfico (26 y 27).
- Equipo administrado (BOSGAME-SRV, Windows 11 Pro, 192.168.10.223) y cliente (tu computadora con Windows).

## 2. Entorno de pruebas y compatibilidad
Tabla con las **versiones probadas**; es obligatorio.

| Elemento | Valor |
|---|---|
| Cliente: Windows y build | `winver` |
| Python, PySide6 y pypsrp | `python --version` y `pip list` |
| BOSGAME: Windows y build | `winver` en el BOSGAME |
| PowerShell y WinRM | `$PSVersionTable.PSVersion` y `Test-NetConnection 192.168.10.223 -Port 5985` |
| Red | LAN 192.168.10.0/24 por switch, sin Internet; tu IP fija |

Pruebas adicionales con Ubuntu 24.04 mediante el modo SSH opcional (el código admite Linux).

## 3. Decisiones técnicas y su justificación
| Decisión | Elección | Por qué |
|---|---|---|
| Lenguaje | Python 3.12 | Rapidez de desarrollo y buenas bibliotecas de red e interfaz. |
| Interfaz | PySide6 (Qt) | Interfaz nativa de escritorio, con hilos para que la ventana no se congele. |
| Mecanismo remoto | PowerShell Remoting (PSRP sobre WinRM) con pypsrp | Método exigido por el laboratorio; NTLM/Negotiate con cifrado de mensajes. No se usa pywinrm/WinRS (no autorizado). |
| Transferencia | SMB (rutas UNC) con SHA-256 | Integridad comprobable en origen y destino. |
| Comandos en Windows | PowerShell codificado (`-EncodedCommand`) | Evita problemas de comillas y de inyección. |
| Empaquetado | Python + `requirements.txt` + `iniciar_nodora.bat` (y PyInstaller opcional) | Instalación reproducible; el `.exe` puede bloquearlo una directiva de Control de aplicaciones. |

## 4. Arquitectura
Describe las capas y qué archivo corresponde a cada una:
- **Interfaz:** `nodora/ui/` (páginas, widgets, temas).
- **Conexión:** `nodora/core/session.py` (`PSRPSession` para WinRM y SMB; `SSHSession` y `SMBSession` opcionales).
- **Operaciones:** `nodora/ops/lab.py`, `transfer.py`, `portdrill.py`, `traffic.py`.
- **Comandos por sistema operativo:** `nodora/core/profiles.py` (Windows y Linux).
- **Seguridad y validación:** `nodora/core/validators.py`.
- **Registro:** `nodora/core/activity.py` (`actividad.csv`).

Puedes ilustrarlo con un diagrama de capas: *Interfaz → Operaciones → Sesión PSRP + SMB → BOSGAME-SRV*.

## 5. Cómo se obtienen los datos (por acción)
Para cada acción, indica qué comando se ejecuta en el BOSGAME y cómo se interpreta. La tabla de acciones del README y
`docs/matriz_acciones.csv` sirven de base. Ejemplos:
- **CPU (6):** dos lecturas separadas 1 s del contador de procesador.
- **RAM (7):** total y libre del sistema operativo.
- **Servicio de práctica (14):** el estado del servicio `SemestralTCP` y la prueba del puerto 18080 son comprobaciones distintas; se consultan ambas.

## 6. Resultados de las pruebas
- Incluye la **matriz de las 24 acciones** completa (`docs/matriz_acciones.csv`): precondición, entrada, resultado esperado,
  resultado obtenido, evidencia y estado.
- Una captura por acción y la comprobación hecha directamente en el BOSGAME.
- **Pruebas de aceptación:** credenciales incorrectas, permisos insuficientes, equipo sin respuesta, ruta inexistente,
  interrupción de transferencia, archivo vacío, falta de espacio, nombre existente y fallo de restauración.
- Pruebas automáticas del proyecto: 105 pruebas (`python -m pytest tests -q`), ejecutadas en Linux o WSL.

## 7. Seguridad
Contraseñas no guardadas ni en el código, WinRM con cifrado de mensajes, validación de rutas, plantillas de comandos controladas, enmascarado de datos sensibles
en el registro. Menciona los límites: la cuenta `Semestral` es compartida, por lo que la IP y el control presencial organizan los turnos, pero no aíslan los datos entre estudiantes.

## 8. Interfaz e identidad
Nombre y significado, logo e icono, paleta, tipografías, iconografía y temas. Capturas del Panel principal, el Centro de control
y la Red viva. Explica cómo se evita simular métricas: sin datos reales, los paneles quedan en reposo.

## 9. Limitaciones y trabajo futuro
Toma las limitaciones de `docs/ficha_producto.md`. Posibles mejoras: administrar varios equipos, firma digital del
ejecutable, captura continua, notificaciones por correo.

## 10. Uso de inteligencia artificial
Tabla que el docente espera ver. Rellénala con honestidad:

| Parte del proyecto | Qué aportó la IA (Claude) | Cómo lo verificaste |
|---|---|---|
| Estructura del proyecto y módulos | | |
| Comandos de PowerShell y de Linux | | |
| Validadores de seguridad | | |
| Interfaz, temas y animaciones | | |
| Pruebas automáticas | | |
| Documentación | | |

Escribe también qué cambiaste o corregiste tú (por ejemplo, los errores que aparecieron al probar en un Windows real).

## 11. Conclusiones
Qué aprendiste sobre redes, permisos, integridad, y la diferencia entre una operación solicitada y una comprobada.

## Anexos
Manual de usuario (`docs/manual_usuario.md`), ficha del producto (`docs/ficha_producto.md`), guía de pruebas
(`docs/guia_pruebas.md`), matriz de acciones y capturas.

---

# Preguntas probables en la defensa
Prepárate para explicar y modificar el código en vivo.

1. **¿Cuál es la diferencia entre conectividad y autenticación?** Responder con el caso «Sin respuesta» frente a «Autenticación rechazada».
2. **¿Cómo sabes que un archivo llegó íntegro?** SHA-256 calculado en el origen y en el BOSGAME, comparados.
3. **¿Por qué un tiempo agotado no demuestra que cerraste el puerto?** Puede ser el firewall o la red. Se verifica que el puerto ya no escuche y que la conexión sea rechazada.
4. **¿Qué diferencia hay entre puerto y servicio, y entre PID y proceso?** Un servicio puede abrir uno o varios puertos; el PID identifica una instancia concreta de un proceso.
5. **¿Qué pasa si la cuenta no es administradora?** `Semestral` no lo es: las operaciones no autorizadas fallan con un mensaje de permisos y la app no eleva privilegios.
6. **¿Cómo evitas que la ventana se congele?** Las operaciones se ejecutan en segundo plano y devuelven el resultado por señales.
7. **¿Cómo evitas salir de tu carpeta personal?** Validación de rutas que rechaza `..`, rutas absolutas y prefijos engañosos; la acción 25 es la única excepción.
8. **¿Qué cambiarías para aceptar otro equipo?** Solo los parámetros de conexión; no el código.
9. **Muestra cómo cambiar un parámetro del laboratorio** (por ejemplo, los puertos autorizados) sin tocar el código.
10. **¿Qué diferencia hay entre WinRM, PSRP y WinRS?** WinRM es el servicio y transporte; PSRP el protocolo de sesiones de PowerShell sobre él; WinRS ejecuta comandos de otra forma y no está autorizado.
11. **¿Por qué dos canales (PSRP y SMB)?** PSRP ejecuta consultas en el servidor; SMB mueve archivos; cada uno usa su puerto (5985 y 445).
