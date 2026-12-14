# Guía de pruebas de NODORA (24 acciones + 2 extras)

Sirve para probar cada acción contra BOSGAME-SRV y rellenar `docs/matriz_acciones.csv`. En cada paso: **haz**, **espera** y
**verifica en el equipo remoto** (no basta con el mensaje de la aplicación).

## 0. Preparación (una sola vez)

Método del laboratorio: **PowerShell Remoting (WinRM 5985)** para los comandos y **SMB (445)** para los archivos, con la cuenta
`BOSGAME-SRV\Semestral` (no administradora). Todos los pasos de preparación están en `docs/laboratorio_psrp.md`.

### En tu computadora
1. Dependencias (con Internet, antes del turno): `python -m pip install -r requirements.txt`.
2. Abre NODORA con `iniciar_nodora.bat` (o `python -m nodora`).
3. IP fija de tu computadora (máscara 255.255.255.0, sin puerta de enlace ni DNS) y solo Ethernet activo.
4. Comprueba los puertos:
   ```powershell
   445,5985,18080 | ForEach-Object { Test-NetConnection 192.168.10.223 -Port $_ -InformationLevel Quiet }
   ```
   Los tres deben dar `True`.
5. Anota las versiones probadas (las necesitas para el informe): `winver` y `python --version`.

### Cómo guardar la evidencia
- Una captura de cada acción, con la hora visible, en tu carpeta `Evidencias` local.
- La comprobación independiente (comando y resultado). Pega el texto en la columna *Evidencia* de la matriz.
- La aplicación ya guarda su propio rastro en `actividad.csv` y en `Evidencias` de BOSGAME-SRV.
- **Para comprobar desde otra sesión:** `Enter-PSSession -ComputerName 192.168.10.223 -Credential BOSGAME-SRV\Semestral` y ejecutar
  allí los comandos de la columna «Verifica». Para ver archivos: `Get-ChildItem \\192.168.10.223\Laboratorio\TU_ID`.

---

## 1. Conexión e identidad (acciones 1 a 4)

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 1 | **Conexión** › modo *PowerShell Remoting + SMB* › IP, puerto 5985, usuario, carpeta compartida › **Guardar configuración**. Prueba con un puerto `99999` o una IP vacía. | Se guarda sin contraseña; las entradas inválidas se rechazan con mensaje. | En tu PC: abre `%APPDATA%\NODORA\settings.json` y comprueba que **no** aparece la contraseña. |
| 2 | **Identificación del estudiante** › nombre, grupo, identificador › **Guardar identidad**. Prueba el identificador `..\x` y `a/b`. | `identificacion.txt` se crea; el identificador con `..` o `/` se rechaza. | `Get-Content \\192.168.10.223\Laboratorio\TU_ID\identificacion.txt` |
| 3 | **Conectar** (la contraseña se escribe ahí). Luego **Desconectar**. | Estado "Conectado por PSRP + SMB"; al desconectar vuelve a "Desconectado". Con contraseña mala: "Autenticación rechazada". | En el servidor: `Get-NetTCPConnection -LocalPort 5985 -State Established` (si la cuenta lo permite) o `Get-SmbSession`; desaparece al desconectar. |
| 4 | **Preparar carpeta personal**. Repite una segunda vez. | Se crean Archivos, Respaldos, Restaurados, Evidencias, Informes, Temporales; lo existente se conserva. | `Get-ChildItem C:\Laboratorio\TU_ID` (en la sesión remota) |

## 2. Monitoreo (acciones 5 a 9)

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 5 | **Monitoreo › Sistema › Consultar y registrar** | Equipo, SO, arquitectura, procesador y memoria; lo no disponible se marca. | `hostname` y `systeminfo` (compara nombre del SO, tipo de sistema, procesador y memoria). |
| 6 | **Medir CPU y registrar** dos veces: una en reposo y otra mientras el BOSGAME trabaja (por ejemplo, comprime una carpeta grande en el BOSGAME). | Porcentaje con hora e intervalo de 1 s; el valor cambia al cambiar la carga. | Administrador de tareas del BOSGAME, pestaña Rendimiento. |
| 7 | **Consultar RAM y registrar** | Total, usada y disponible, en unidades coherentes. | Administrador de tareas › Memoria. |
| 8 | **Almacenamiento › Consultar y registrar** | Capacidad, usado y libre por unidad. | `Get-PSDrive -PSProvider FileSystem` |
| 9 | **Procesos › Listar procesos**; busca `notepad` (abre Bloc de notas en el BOSGAME antes). | Lista con PID, nombre y consumo; el proceso de prueba queda resaltado. | `Get-Process notepad` (el PID debe coincidir). |

## 3. Red y servicios (acciones 10 a 14)

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 10 | **Consultar configuración de red** | Interfaces, IP, MAC, prefijo, puerta de enlace y DNS; campos vacíos como "—". | `ipconfig /all` |
| 11 | **Comprobar conectividad** con el BOSGAME encendido. Luego apágalo o desconecta el cable y repite. | Con el equipo encendido: respuesta y tiempo. Sin respuesta: "Sin respuesta" **sin afirmar que está apagado**. | — |
| 12 | **Examinar puertos** (solo 445, 5985 y 18080, ya configurados). | Cada puerto sale como aceptada, rechazada o sin respuesta. | `netstat -ano \| findstr LISTENING` |
| 13 | **Consultar servicios** | Nombre y estado real: Activo, Detenido o No encontrado. | `Get-Service NOMBRE` |
| 14 | Con el servicio `SemestralTCP`: **Iniciar**, **Detener**, **Reiniciar**. Haz las tres y déjalo en *Running*. | Después de cada orden, la app consulta el estado y lo muestra. | `Get-Service SemestralTCP` y `Test-NetConnection 192.168.10.223 -Port 18080` tras cada orden. |
| 15 | **Eliminada por el docente.** No se exige. | — | — |

## 4. Archivos y mantenimiento (acciones 16 a 25)

Prepara un archivo local de prueba (`prueba.txt` de unos MB) y uno de 0 bytes.

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 16 | **Archivos › Carpeta personal**: explora y pulsa **Subir nivel** en la raíz. | Nombres, tipos y tamaños; no se sale de tu carpeta. | `Get-ChildItem C:\Laboratorio\TU_ID` (en la sesión remota) |
| 17 | **Crear subcarpeta** `prueba`; repite el mismo nombre. | Se crea y se comprueba; si existe, se informa sin borrar. | `dir` |
| 18 | **Enviar archivo a BOSGAME**. Envíalo otra vez (nombre existente). | Avance, velocidad (MiB/s o MB/s), tiempos y SHA-256 igual; antes de sobrescribir pide decisión. | `Get-FileHash C:\Laboratorio\TU_ID\Archivos\prueba.txt` (compáralo con `Get-FileHash` local). |
| 19 | **Descargar seleccionado** | Se guarda en tu carpeta local de trabajo; SHA-256 igual; si se corta, queda como `.part` incompleto. | `Get-FileHash` del archivo local. |
| 20 | **Copiar en BOSGAME** | Copia con nombre libre; el original queda intacto; SHA-256 igual. | `dir` y `Get-FileHash` de ambos. |
| 21 | **Crear respaldo de la carpeta personal** | Archivo de respaldo y manifiesto con fecha y SHA-256; el respaldo no se incluye dentro de sí mismo. | `dir C:\Laboratorio\TU_ID\Respaldos` |
| 22 | **Restaurar seleccionado** (elige un respaldo) | Se crea `Restaurados\restaurado_<fecha>`; archivos y sumas iguales al manifiesto. | `dir` y `Get-FileHash`. |
| 23 | Copia varios archivos a `Temporales` › **Analizar y limpiar temporales** › marca algunos › confirma. | Candidatos con tamaño; solo se borra lo marcado; se mide el espacio liberado. | `dir Temporales` |
| 24 | **Historial e informes › Generar informe y sincronizar**. | `actividad.csv` e informe, local y en el BOSGAME; los pendientes se sincronizan sin duplicar. | `Get-Content C:\Laboratorio\TU_ID\actividad.csv` (en la sesión remota) |
| 25 | **Recuperar desde ruta revelada**: escribe la ruta que te dé el docente (prueba una con espacios, una inexistente y una sin permiso). | Lista los archivos y descarga a Recuperados local; el original no cambia; SHA-256 igual. | `Get-FileHash` del original antes y después. |

## 5. Tráfico (extras)

| # | Haz | Resultado esperado |
|---|---|---|
| 26 | **Tráfico de red › Iniciar**; genera tráfico en el BOSGAME (descarga algo). **Registrar medición**. | Gráfica de bytes/s recibidos y enviados; conexiones TCP con proceso y PID; la Red viva se mueve con el tráfico. |
| 27 | **Capturar** con protocolo, puerto, IP y segundos. Luego **Abrir en Wireshark**. | Archivo `.pcap` en Evidencias, con SHA-256 verificado; sin tráfico: "No hubo tráfico", sin error falso. Requiere cuenta administradora. |

## 6. Pruebas de aceptación (casos de falla)

| Caso | Cómo provocarlo | Resultado esperado |
|---|---|---|
| Credenciales incorrectas | Conectar con una contraseña errónea | "Autenticación rechazada"; sin sesión |
| Permisos insuficientes | Intentar una operación no autorizada para `Semestral` | Mensaje con pista de permisos; el estado no cambia |
| BOSGAME sin respuesta | Apagar el equipo o desconectar el cable | Tiempo agotado informado; la ventana no se congela |
| Ruta inexistente / sin permiso | Acción 25 con una ruta inválida | "La ruta no existe" / "Permiso insuficiente" |
| Interrupción de transferencia | Cortar la red durante la acción 18 o 19 | Estado Incompleto; no se declara verificado |
| Archivo vacío | Enviar un archivo de 0 bytes | Sin división entre cero; "Calculando…"; verificado |
| Falta de espacio | Enviar un archivo mayor que el espacio libre | Error informado; ningún archivo parcial se declara completo |
| Nombre existente | Acciones 17, 18 y 20 | Aviso, confirmación o nombre alternativo |
| Fallo de restauración | Dañar un respaldo y restaurar | "Respaldo dañado": suma distinta al manifiesto |
| Captura sin privilegios | Acción 27 con cuenta sin administrador | Mensaje de privilegios; no se declara capturada |
| Captura sin tráfico | Acción 27 con un filtro que no coincide | "No hubo tráfico"; 0 paquetes |

## 7. Al terminar
1. Rellena en la matriz las columnas *Resultado obtenido*, *Evidencia* y *Estado* (Aprobada, Fallida o Parcial).
2. Si una acción falla, anota el mensaje exacto y la hora; sirve para corregirla y para la defensa.
3. Genera el informe (acción 24) y guarda una copia de `Evidencias`.
