> **IMPORTANTE:** el laboratorio usa **PowerShell Remoting (WinRM 5985) + SMB (445)**, no SSH. Para el semestral siga `docs/laboratorio_psrp.md`; lo que este documento diga de SSH aplica solo al modo opcional.

# Guía de pruebas de NODORA (25 acciones + 2 de tráfico)

Sirve para probar cada acción contra el BOSGAME y rellenar `docs/matriz_acciones.csv`. En cada paso: **haz**, **espera** y
**verifica en el equipo remoto** (no basta con el mensaje de la aplicación).

## 0. Preparación (una sola vez)

### En el BOSGAME (Windows), PowerShell como administrador
```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
New-NetFirewallRule -Name sshd -DisplayName "OpenSSH Server" -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22
ipconfig        # anota la dirección IPv4
```
Usa una **cuenta administradora** (las acciones 14, 15 y 27 la exigen y varias lecturas de Windows fallan sin ella).

### En tu computadora
1. Abre NODORA (`run_dev.bat` o el acceso directo si ya la instalaste).
2. **Configuración › Parámetros del laboratorio**: carpeta base (por ejemplo `C:\Laboratorio`), rango TCP, servicios a consultar,
   servicio de práctica y, el día de la evaluación, la ruta revelada. Pulsa **Guardar configuración**.
3. Comprueba que ves la IP del BOSGAME desde tu PC:
   ```powershell
   Test-NetConnection IP_DEL_BOSGAME -Port 22
   ```
   Debe decir `TcpTestSucceeded : True`.
4. Anota la versión probada (la necesitas para el informe): `winver` en las dos computadoras y `python --version`.

### Cómo guardar la evidencia
- Una captura de pantalla de cada acción, con la hora visible, guardada en tu carpeta `Evidencias` local.
- La comprobación en el BOSGAME (comando y resultado). Pega el texto en la columna *Evidencia* de la matriz.
- La aplicación ya guarda su propio rastro en `actividad.csv` y en `Evidencias` del BOSGAME.

---

## 1. Conexión e identidad (acciones 1 a 4)

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 1 | **Conexión SSH** › escribe IP, puerto, usuario, método › **Guardar configuración**. Prueba con un puerto `99999` o una IP vacía. | Se guarda sin contraseña; las entradas inválidas se rechazan con mensaje. | En tu PC: abre `%APPDATA%\NODORA\settings.json` y comprueba que **no** aparece la contraseña. |
| 2 | **Identificación del estudiante** › nombre, grupo, identificador › **Guardar identidad**. Prueba el identificador `..\x` y `a/b`. | `identificacion.txt` se crea; el identificador con `..` o `/` se rechaza. | `type C:\Laboratorio\TU_ID\identificacion.txt` |
| 3 | **Conectar**. La primera vez compara la huella que muestra la app con la del servidor y acéptala. Luego **Desconectar**. | Estado "Conectado por SSH"; al desconectar vuelve a "Desconectado". Con contraseña mala: "Autenticación rechazada". | En el BOSGAME: `Get-NetTCPConnection -LocalPort 22 -State Established` muestra la sesión conectada y desaparece al desconectar. |
| 4 | **Preparar carpeta personal**. Repite una segunda vez. | Se crean Archivos, Respaldos, Restaurados, Evidencias, Informes, Temporales; lo existente se conserva. | `dir C:\Laboratorio\TU_ID` |

Huella del servidor: en el BOSGAME, `ssh-keygen -lf C:\ProgramData\ssh\ssh_host_ed25519_key.pub`.

## 2. Monitoreo (acciones 5 a 9)

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 5 | **Monitoreo › Sistema › Consultar y registrar** | Equipo, SO, arquitectura, procesador y memoria; lo no disponible se marca. | `hostname` y `systeminfo` (compara nombre del SO, tipo de sistema, procesador y memoria). |
| 6 | **Medir CPU y registrar** dos veces: una en reposo y otra mientras el BOSGAME trabaja (por ejemplo, comprime una carpeta grande en el BOSGAME). | Porcentaje con hora e intervalo de 1 s; el valor cambia al cambiar la carga. | Administrador de tareas del BOSGAME, pestaña Rendimiento. |
| 7 | **Consultar RAM y registrar** | Total, usada y disponible, en unidades coherentes. | Administrador de tareas › Memoria. |
| 8 | **Almacenamiento › Consultar y registrar** | Capacidad, usado y libre por unidad. | `Get-PSDrive -PSProvider FileSystem` |
| 9 | **Procesos › Listar procesos**; busca `notepad` (abre Bloc de notas en el BOSGAME antes). | Lista con PID, nombre y consumo; el proceso de prueba queda resaltado. | `Get-Process notepad` (el PID debe coincidir). |

## 3. Red y servicios (acciones 10 a 15)

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 10 | **Consultar configuración de red** | Interfaces, IP, MAC, prefijo, puerta de enlace y DNS; campos vacíos como "—". | `ipconfig /all` |
| 11 | **Comprobar conectividad** con el BOSGAME encendido. Luego apágalo o desconecta el cable y repite. | Con el equipo encendido: respuesta y tiempo. Sin respuesta: "Sin respuesta" **sin afirmar que está apagado**. | — |
| 12 | **Examinar rango** (solo el rango autorizado). | Cada puerto sale como aceptada, rechazada o sin respuesta. | `netstat -ano \| findstr LISTENING` |
| 13 | **Consultar servicios** | Nombre y estado real: Activo, Detenido o No encontrado. | `Get-Service NOMBRE` |
| 14 | Con un servicio de práctica definido: **Iniciar**, **Detener**, **Reiniciar**. Haz las tres. | Después de cada orden, la app consulta el estado y lo muestra. | `Get-Service NOMBRE` tras cada orden. |
| 15 | **Abrir asistente de diagnóstico**: sigue el ciclo completo (ver más abajo). | Se muestra la instrucción real; el cierre se verifica; se guarda la evidencia; se restaura. | `netstat -ano \| findstr :PUERTO` antes y después. |

### Ciclo de la acción 15 (muéstralo en la defensa)
1. Estado inicial (la app lo guarda).
2. **1 Consultar puertos en escucha**: identifica el puerto del rango que acepta conexiones.
3. **2 Consultar proceso o servicio**: relaciona puerto → PID → servicio.
4. **3 Detener servicio** (o **4 Terminar proceso** con el PID validado). La app muestra la instrucción antes de ejecutarla y su salida después.
5. Verificación del cierre: el puerto ya no escucha **y** la conexión TCP es rechazada. Un tiempo agotado solo no demuestra el cierre.
6. Guarda la evidencia de la corrección.
7. **5 Restaurar servicio**: estado activo, puerto accesible, SSH disponible.
8. La app muestra "Laboratorio listo para el siguiente estudiante" solo si todas las comprobaciones pasaron. Si el proceso se reinicia solo, detén el servicio de práctica.

## 4. Archivos y mantenimiento (acciones 16 a 25)

Prepara un archivo local de prueba (`prueba.txt` de unos MB) y uno de 0 bytes.

| # | Haz | Resultado esperado | Verifica en el BOSGAME |
|---|---|---|---|
| 16 | **Archivos › Carpeta personal**: explora y pulsa **Subir nivel** en la raíz. | Nombres, tipos y tamaños; no se sale de tu carpeta. | `dir C:\Laboratorio\TU_ID` |
| 17 | **Crear subcarpeta** `prueba`; repite el mismo nombre. | Se crea y se comprueba; si existe, se informa sin borrar. | `dir` |
| 18 | **Enviar archivo a BOSGAME**. Envíalo otra vez (nombre existente). | Avance, velocidad (MiB/s o MB/s), tiempos y SHA-256 igual; antes de sobrescribir pide decisión. | `Get-FileHash C:\Laboratorio\TU_ID\Archivos\prueba.txt` (compáralo con `Get-FileHash` local). |
| 19 | **Descargar seleccionado** | Se guarda en tu carpeta local de trabajo; SHA-256 igual; si se corta, queda como `.part` incompleto. | `Get-FileHash` del archivo local. |
| 20 | **Copiar en BOSGAME** | Copia con nombre libre; el original queda intacto; SHA-256 igual. | `dir` y `Get-FileHash` de ambos. |
| 21 | **Crear respaldo de la carpeta personal** | Archivo de respaldo y manifiesto con fecha y SHA-256; el respaldo no se incluye dentro de sí mismo. | `dir C:\Laboratorio\TU_ID\Respaldos` |
| 22 | **Restaurar seleccionado** (elige un respaldo) | Se crea `Restaurados\restaurado_<fecha>`; archivos y sumas iguales al manifiesto. | `dir` y `Get-FileHash`. |
| 23 | Copia varios archivos a `Temporales` › **Analizar y limpiar temporales** › marca algunos › confirma. | Candidatos con tamaño; solo se borra lo marcado; se mide el espacio liberado. | `dir Temporales` |
| 24 | **Historial e informes › Generar informe y sincronizar**. | `actividad.csv` e informe, local y en el BOSGAME; los pendientes se sincronizan sin duplicar. | `type C:\Laboratorio\TU_ID\actividad.csv` |
| 25 | **Recuperar desde ruta revelada**: escribe la ruta que te dé el docente (prueba una con espacios, una inexistente y una sin permiso). | Lista los archivos y descarga a Recuperados local; el original no cambia; SHA-256 igual. | `Get-FileHash` del original antes y después. |

## 5. Tráfico (acciones 26 y 27, adicionales)

| # | Haz | Resultado esperado |
|---|---|---|
| 26 | **Tráfico de red › Iniciar**; genera tráfico en el BOSGAME (descarga algo). **Registrar medición**. | Gráfica de bytes/s recibidos y enviados; conexiones TCP con proceso y PID; la Red viva se mueve con el tráfico. |
| 27 | **Capturar** con protocolo, puerto, IP y segundos. Luego **Abrir en Wireshark**. | Archivo `.pcap` en Evidencias, con SHA-256 verificado; sin tráfico: "No hubo tráfico", sin error falso. Requiere cuenta administradora. |

## 6. Pruebas de aceptación (casos de falla)

| Caso | Cómo provocarlo | Resultado esperado |
|---|---|---|
| Credenciales incorrectas | Conectar con una contraseña errónea | "Autenticación rechazada"; sin sesión |
| Permisos insuficientes | Acción 14 con una cuenta sin privilegios | Mensaje con pista de permisos; el estado no cambia |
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
