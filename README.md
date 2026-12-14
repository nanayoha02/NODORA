# NODORA · Remote System Management

Aplicación de escritorio para **Windows** que monitorea, administra y mantiene de forma remota el mini PC **BOSGAME-SRV**
(Windows 11 Pro) en una red local aislada. Usa **PowerShell Remoting (PSRP sobre WinRM, puerto 5985)** para los comandos y
**SMB (puerto 445)** para los archivos, tal como exige el laboratorio. Implementa las **24 acciones** del semestral (la 15 fue
eliminada) más funciones extra de tráfico de red; cada operación se ejecuta de verdad, se **comprueba** su estado real y queda
registrada en `actividad.csv`.

**Ficha del producto**
- **Público objetivo:** estudiantes y técnicos que administran un equipo Windows remoto en una red local.
- **Beneficios:** una sola interfaz para monitoreo, red y servicios, archivos con integridad SHA-256, respaldos y evidencias.
- **Limitaciones reales:** un solo equipo; con la cuenta `Semestral` (no administradora) solo se hace lo que Windows le permite;
  el respaldo usa `Compress-Archive` (2 GB por archivo en PowerShell 5.1); el panel muestrea CPU y RAM cada pocos segundos.

## 1. Requisitos
| Lado | Requisito |
|---|---|
| Cliente | Windows 10/11 de 64 bits, Python 3.10+, `requirements.txt` (PySide6, pypsrp; paramiko solo para el modo SSH opcional) |
| Servidor | BOSGAME-SRV · 192.168.10.223 · WinRM 5985 · SMB 445 · cuenta `BOSGAME-SRV\Semestral` (la prepara el docente) |
| Red | LAN 192.168.10.0/24 por switch, sin Internet durante la evaluación |

**Versión probada del cliente:** `Windows ____ build ____ · Python ____ · PySide6 ____ · pypsrp ____`.

## 2. Instalación
1. Instale las dependencias (con Internet, antes del turno): `python -m pip install -r requirements.txt`.
2. Inicie con doble clic en **`iniciar_nodora.bat`** o con `python -m nodora`. Es la instalación reproducible.
3. Opcional: `build_exe.bat` genera `dist\NODORA\NODORA.exe` y `instalar_nodora.bat` lo instala. Si una directiva de Control de
   aplicaciones lo bloquea, use el paso 2.

Las pruebas automáticas (105) se ejecutan con `python -m pytest tests -q`.

## 3. Primeros pasos
1. **Conexión** → modo *PowerShell Remoting + SMB* → IP `192.168.10.223`, puerto `5985`, usuario `BOSGAME-SRV\Semestral`,
   carpeta compartida `Laboratorio` → contraseña (solo en memoria) → *Conectar*.
2. **Identificación** → nombre, grupo e identificador (`APELLIDO_NOMBRE`) → *Preparar carpeta personal*.
3. **Configuración › Parámetros del laboratorio**: ya trae los datos del docente; la ruta revelada (acción 25) se escribe el día del turno.

Guía completa del laboratorio: `docs/laboratorio_psrp.md`.

## 4. Mapa de funciones
| Sección | Acciones |
|---|---|
| Panel principal | resumen en vivo: cabina 3D con CPU, RAM, discos y tiempo activo reales (sin datos, queda en reposo) |
| Centro de control | escena isométrica PC · router · BOSGAME · Internet con tráfico real, rankings y gráficas |
| Conexión | 1 configurar · 2 identificar · 3 conectar/desconectar · 4 carpeta personal |
| Monitoreo | 5 sistema · 6 CPU · 7 RAM · 8 almacenamiento · 9 procesos |
| Red y servicios | 10 red · 11 conectividad · 12 puertos (445, 5985, 18080) · 13 servicios · 14 servicio `SemestralTCP` |
| Archivos y mantenimiento | 16 explorar · 17 subcarpeta · 18 enviar · 19 descargar · 20 copiar · 21 respaldo · 22 restauración · 23 temporales · 25 ruta revelada |
| Historial e informes | 24 historial e informe (local + servidor, sincroniza pendientes sin duplicar) |
| Tráfico de red (extra) | «Red viva» interactiva, tráfico en vivo y captura de paquetes (esta última requiere privilegios) |

Estructura en el servidor: `C:\Laboratorio\<identificador>\{Archivos, Respaldos, Restaurados, Evidencias, Informes, Temporales}`
más `identificacion.txt` y `actividad.csv`.

## 5. «Ejecutada» frente a «verificada»
| Operación | Comprobación real |
|---|---|
| Crear carpeta / identidad | se lista o se relee el archivo desde el servidor (por SMB) |
| Enviar / descargar | SHA-256 local frente a SHA-256 calculado **en el servidor**; `.part` hasta verificar |
| Copiar | SHA-256 origen = destino y el original sigue existiendo |
| Servicio de práctica | se consulta el estado después de cada orden y se prueba el puerto 18080 |
| Respaldo / restauración | manifiesto con SHA-256 por archivo; la restauración se compara con el manifiesto |
| Limpieza de temporales | tamaño de `Temporales` medido antes y después |

## 6. Seguridad
- La contraseña nunca se guarda ni se registra, ni está en el código.
- WinRM con NTLM/Negotiate y cifrado de mensajes; no se usa pywinrm/WinRS.
- Rutas validadas: no se puede salir de la carpeta personal (`..`, rutas absolutas, prefijos engañosos); la acción 25 es la única excepción.
- Comandos remotos solo con plantillas controladas; PowerShell se envía codificado.
- No se elevan privilegios ni se detienen servicios de infraestructura (WinRM, LanmanServer).

## 7. Solución de problemas
Ver la tabla de `docs/laboratorio_psrp.md` (sección 8) y `docs/manual_usuario.md` (sección 7).

## 8. Uso de IA y defensa
Este proyecto se desarrolló con ayuda de Claude (IA). **Documente en su informe qué partes usó**, verifíquelas y prepárese para
explicar y modificar el código. Archivos clave: `nodora/core/session.py` (PSRP y SMB), `nodora/core/profiles.py` (comandos),
`nodora/ops/lab.py` (acciones), `nodora/ops/transfer.py` (integridad), `nodora/core/validators.py` (seguridad).

## 9. Entregables
| Entregable | Archivo |
|---|---|
| Matriz de las 24 acciones y pruebas de aceptación | `docs/matriz_acciones.csv` |
| Guía del laboratorio (PSRP + SMB) | `docs/laboratorio_psrp.md` |
| Guía de pruebas | `docs/guia_pruebas.md` |
| Manual de usuario | `docs/manual_usuario.md` |
| Ficha del producto | `docs/ficha_producto.md` |
| Esquema del informe y preguntas de defensa | `docs/esquema_informe.md` |

## 10. Estilo visual y créditos
Nueve temas (Smart, Ciruela, Lima, Noche, iPhone, Salvia, Peluche, Claro y Oscuro) más «Sistema»; el predeterminado es **Ciruela**.
Qt for Python / PySide6 (LGPL-3.0) · pypsrp y pyspnego (MIT) · paramiko (LGPL-2.1, modo SSH opcional) · Inter (SIL OFL 1.1, opcional).
Logo e icono: logo oficial de NODORA (`assets/nodora_logo_full.png`).
