# Manual de instalación y despliegue

Sistema de Predicción de Viabilidad para la Instalación de un CPD · Proyecto 3 · F8 (M4RA1, M4RA3) · 14/12/2026

Este manual lleva desde «no tengo nada» hasta «la web funciona en mi equipo» y «he publicado una versión nueva». Las órdenes son para **Windows y PowerShell**, y se pueden copiar tal cual.

| Si quieres… | Ve a |
|---|---|
| Saber qué necesitas instalar | [1. Elige tu nivel](#1-elige-tu-nivel) |
| Ver la web con datos reales en tu equipo | [3. La web en tu equipo](#3-la-web-en-tu-equipo) |
| Trabajar con los datos, los modelos y la base de datos | [4. El sistema completo](#4-el-sistema-completo) |
| Comprobar que ha quedado bien | [5. Prueba de humo](#5-prueba-de-humo) |
| Publicar datos nuevos o volver a los anteriores | [6. Publicar datos y volver atrás](#6-publicar-datos-y-volver-atrás) |
| Subir la web pública | [7. Desplegar la web pública](#7-desplegar-la-web-pública) |
| Arreglar un error | [9. Problemas frecuentes](#9-problemas-frecuentes) |

## 1. Elige tu nivel

![Tres niveles: solo mirar, la web en tu equipo y el sistema completo](diagramas/niveles.svg)

- **Nivel 1. Solo mirar.** Abre <https://marcmunta.github.io/Proyecto-3/>. No hay nada que instalar: pasa al [manual de uso](2_Manual_de_uso.md).
- **Nivel 2. La web en tu equipo.** Sigue las partes 2, 3 y 5.
- **Nivel 3. El sistema completo.** Sigue las partes 2, 3, 4 y 5.

## 2. Antes de empezar

### Programas

| Programa | Versión | Para qué | Nivel |
|---|---|---|---|
| Git | 2.55 o posterior | Descargar el proyecto | 2 y 3 |
| Node.js | 24 | Compilar y servir la web (incluye npm) | 2 y 3 |
| Python | 3.13 | Datos, modelos, base de datos y simulador | 3 |
| Navegador | Chrome o Edge al día | Ver la web | Todos |

Las versiones son las probadas. Con otras puede funcionar, pero no se ha comprobado.

Si te falta alguno, instálalo con `winget`, que viene con Windows 11:

```powershell
winget install --id Git.Git -e
```

```powershell
winget install --id OpenJS.NodeJS.24 -e
```

```powershell
winget install --id Python.Python.3.13 -e
```

Cierra PowerShell y vuelve a abrirlo. Comprueba que responden:

```powershell
git --version; node --version; py -3.13 --version
```

**Tienes que ver** tres líneas con un número de versión, por ejemplo `git version 2.56.1`, `v24.22.3` y `Python 3.13.17`.

### Tres cosas que evitan la mayoría de los errores

1. **Usa una carpeta con la ruta corta**, como `C:\p3-cpd`. Con una ruta muy larga, la instalación de Python falla.
2. **Escribe `npm.cmd` en vez de `npm`.** Windows bloquea por defecto el `npm` de PowerShell; `npm.cmd` hace lo mismo y no está bloqueado.
3. **No hace falta abrir PowerShell como administrador** para ningún paso de este manual. Solo los instaladores de `winget` pueden pedir permiso.

## 3. La web en tu equipo

Es la misma web pública, con los mismos datos, servida desde tu ordenador. Son cinco pasos y cerca de un minuto de órdenes, según tu conexión.

**Paso 1. Descarga el proyecto.**

```powershell
git clone https://github.com/MarcMunta/Proyecto-3.git C:\p3-cpd
```

```powershell
cd C:\p3-cpd
```

*Tienes que ver* la carpeta `C:\p3-cpd` con `frontend`, `src` y `Manual`. No uses «Download ZIP» de GitHub: no trae la rama de la que salen los datos del paso 2.

**Paso 2. Añade los datos publicados.** Salen de la misma rama que alimenta la web pública.

```powershell
git archive --format=zip -o datos-web.zip origin/gh-pages data/publicacion.json data/versiones
Expand-Archive -LiteralPath datos-web.zip -DestinationPath frontend\public -Force
Remove-Item -LiteralPath datos-web.zip
```

*Tienes que ver* el fichero `frontend\public\data\publicacion.json`. Si te saltas este paso, la web funciona, pero con el sello naranja «Datos de respaldo».

**Paso 3. Instala las dependencias de la web.**

```powershell
cd frontend
npm.cmd ci
```

*Tienes que ver* `found 0 vulnerabilities`. Los avisos sobre `better-sqlite3` y `msgpackr-extract` son normales y no afectan.

**Paso 4. Arranca la web.**

```powershell
npm.cmd run dev
```

*Tienes que ver* una línea como `Local: http://localhost:5173/`.

**Paso 5. Abre la dirección que aparece en pantalla.** Si el puerto 5173 está ocupado, será otro (5174, 5175…). En la cabecera tiene que poner **«Panel 2026-10 · 2 avisos»** o un mes posterior.

Para parar la web, pulsa `Ctrl + C` en la ventana de PowerShell. Para volver a abrirla otro día bastan los pasos 4 y 5, desde la carpeta `C:\p3-cpd\frontend`.

**¿Sin internet?** El mapa, las fichas, los modelos y los datos funcionan, porque están en tu equipo. Solo dejan de llegar los datos en directo (luz, demanda y tiempo).

## 4. El sistema completo

Añade a lo anterior los datos originales, los modelos, la base de datos y el simulador.

![De las fuentes oficiales al mapa, en seis pasos](diagramas/arquitectura.svg)

### 4.1. Instala la parte de Python

Desde la raíz del proyecto (`C:\p3-cpd`, no `frontend`):

```powershell
py -3.13 -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -e .
```

*Tienes que ver* `Successfully installed …` al final. Tarda entre uno y dos minutos. El entorno `.venv` ocupa unos 810 MB.

No hace falta activar el entorno: todas las órdenes del manual llaman a `.\.venv\Scripts\python.exe`. Tampoco hace falta ninguna clave ni contraseña; `.env.example` está por si en el futuro se usan las API de AEMET o ESIOS.

### 4.2. Recupera los datos originales

Los datos originales ocupan unos 925 MB y no están en Git. Hay una copia en GitHub, en la versión [`datos-2026-12-14`](https://github.com/MarcMunta/Proyecto-3/releases/tag/datos-2026-12-14) (235 MB comprimidos). Esta orden la descarga, comprueba que ha llegado entera y la descomprime:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\descargar_datos_raw.ps1
```

*Tienes que ver* `Huella correcta` y, al final, `Listo: datos en C:\p3-cpd\data`. Si dice que la huella no coincide, repite la orden.

Si ya tienes el ZIP, por ejemplo en un USB, añade `-Zip D:\P3_datos_2026-12-14.zip` y no necesitas internet.

> **Qué no lleva la copia.** Los registros de PeeringDB, el catálogo de terremotos de EMSC y las descargas originales de Red Eléctrica: sus condiciones no dejan volver a publicarlos. No hacen falta para ver el mapa, porque sus resultados sí van. Si quieres reentrenar los modelos, tu equipo los baja de su origen ([parte 6](#6-publicar-datos-y-volver-atrás)).

### 4.3. Genera tu primera publicación

```powershell
.\.venv\Scripts\python.exe -m cpd.publicar --permitir-demanda-incompleta
```

*Tienes que ver* `Versión activa …` y dos avisos. Tarda alrededor de un minuto. Si sale «Publicación rechazada», mira la [parte 9](#al-publicar-datos).

El permiso hace falta porque la demanda eléctrica por comunidad llega con retraso y los últimos meses están incompletos; el mapa lo avisa en la cabecera. Desde febrero de 2027, añade también `--permitir-historico`: el último mes de la copia es octubre de 2026 y ya se considera antiguo.

### 4.4. Abre la base de datos

Todos los datos están en una base DuckDB que se consulta con SQL desde el navegador:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\abrir_datos.ps1
```

*Tienes que ver* la interfaz de DuckDB en el navegador. Pulsa `Intro` en PowerShell para cerrarla. La abre en solo lectura, así que no puedes estropear nada.

Si prefieres un catálogo para leer y filtrar las tablas sin SQL:

```powershell
.\.venv\Scripts\python.exe -m cpd.catalogo --abrir
```

### 4.5. Abre el simulador

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_app.ps1
```

*Tienes que ver* el simulador en <http://localhost:8501>. Para usar otro puerto añade `-Puerto 8765`. Funciona sin los datos del paso 4.2, porque usa 28 municipios **de demostración, con indicadores inventados**: sirve para probar supuestos, no para comparar sitios reales.

## 5. Prueba de humo

Diez comprobaciones rápidas. Si todas las de tu nivel pasan, la instalación está bien.

| N.º | Haz esto | Tiene que pasar | Nivel |
|---|---|---|---|
| 1 | Abre la web | El mapa de España aparece coloreado | 2 |
| 2 | Mira la cabecera | Pone «Panel» y un mes; no hay sello naranja | 2 |
| 3 | Pulsa «Panel …» | Se despliegan los avisos de la publicación | 2 |
| 4 | Cambia a «Campus de IA» | Cambian los colores y «Construirlo» pasa a 2.830 M€ | 2 |
| 5 | Vuelve a «Colocation», busca «Madrid» y ábrela | Sale «Idoneidad alta» y un VAN de 6,1 M€ * | 2 |
| 6 | Pulsa «Modelos» y después «Datos» | Las dos páginas cargan con gráficos | 2 |
| 7 | En `frontend`: `npm.cmd test` | Todos los tests pasan (86) * | 2 |
| 8 | En `frontend`: `npm.cmd run build` | Termina con `built in …` y crea `frontend\dist` | 2 |
| 9 | En la raíz: `.\.venv\Scripts\python.exe -m pytest -q` | Ningún fallo. Sin la copia de datos se omiten 3 tests * | 3 |
| 10 | En la raíz: `.\.venv\Scripts\python.exe -m cpd.almacen --publicado` | Escribe `Almacén publicado:` y una ruta | 3 |

\* Cifras de la publicación del 13/12/2026. Con datos o tests nuevos pueden cambiar.

## 6. Publicar datos y volver atrás

Publicar es crear una versión nueva de los datos que lee la web. Se hace en tu equipo (nivel 3) y **no cambia la web pública** hasta que la despliegas en la [parte 7](#7-desplegar-la-web-pública).

![Al publicar, la web cambia entera o no cambia](diagramas/publicacion.svg)

### Elige la orden

Todas empiezan por `.\.venv\Scripts\python.exe -m cpd.publicar` y se ejecutan desde la raíz.

| Qué quieres hacer | Añade | Tarda |
|---|---|---|
| Publicar los datos que ya tienes | nada | ≈ 1 min |
| Volver a entrenar los modelos con los datos que ya tienes | `--reentrenar` | ≈ 17 min |
| Descargar datos nuevos, entrenar y publicar | `--actualizar` | ≈ 30 min |

Dos cosas que conviene saber si instalaste los datos con la copia de GitHub ([parte 4.2](#42-recupera-los-datos-originales)):

- Para volver a entrenar, usa `--actualizar`. `--reentrenar` a secas no tiene los datos de PeeringDB y EMSC, que la copia no lleva.
- `--actualizar` publica los datos nuevos, pero no cambia los de `data\curated`. Si después publicas sin añadir nada, la web vuelve al mes de la copia.

Si una fuente no responde, `--actualizar` usa lo último que tienes guardado y lo dice al final.

Si los datos están incompletos, la orden los rechaza. Puedes aceptarlos a conciencia, y la web lo avisará:

- `--permitir-demanda-incompleta`: acepta que falten meses de demanda eléctrica. Hoy hace falta.
- `--permitir-historico`: acepta un panel antiguo.

### Publica paso a paso

1. **Guarda la versión activa**, por si quieres volver. La carpeta `data\publicaciones` ya existe si has publicado alguna vez.

   ```powershell
   Copy-Item frontend\public\data\publicacion.json data\publicaciones\publicacion.anterior.json
   ```

2. **Publica.**

   ```powershell
   .\.venv\Scripts\python.exe -m cpd.publicar --permitir-demanda-incompleta
   ```

3. **Recarga la web.** «Panel» dice el mes de los datos y sus avisos. La fecha y la hora de lo que acabas de publicar están en la pantalla «Datos», en «Almacén construido el…».

### Vuelve a la versión anterior

```powershell
Copy-Item data\publicaciones\publicacion.anterior.json frontend\public\data\publicacion.json -Force
```

Recarga la web. Las versiones anteriores no se borran al publicar, así que volver es inmediato. Si la publicación se rechaza no tienes que hacer nada: sigue activa la de antes.

## 7. Desplegar la web pública

La web pública está en GitHub Pages y sale de la rama `gh-pages`. **Fusionar un cambio en `main` no la actualiza**: hay que publicarla aparte.

![Del cambio en tu equipo a la web pública, en siete pasos](diagramas/despliegue.svg)

**Antes de empezar** necesitas permiso de escritura en el repositorio, la sesión de GitHub iniciada en Git y los datos que quieras publicar en `frontend\public\data` (partes 3 o 6). Git también necesita saber quién firma los cambios. Se configura una vez:

```powershell
git config user.name "Tu nombre"
git config user.email "tu-correo@ejemplo.com"
```

El repositorio es público y el correo queda a la vista en cada cambio. Si no quieres enseñarlo, usa la dirección `noreply` que da GitHub en *Settings → Emails*.

**Paso 1. Trae el código aprobado.** Todo cambio entra por una rama y una *pull request*; las pruebas se ejecutan solas.

```powershell
git switch main
git pull
```

**Paso 2. Cierra `npm run dev` si lo tienes abierto** (`Ctrl + C`). Si no, falla la instalación de dependencias.

**Paso 3. Prepara la web sin subir nada.**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\publicar_web.ps1
```

Instala, pasa los tests, compila, deja solo la versión activa de los datos y comprueba que no haya ficheros vacíos ni rutas personales. *Tienes que ver* que termina sin errores. Para verla antes de subirla, entra en `frontend` y ejecuta `npm.cmd run preview`.

**Paso 4. Súbela.** Desde la raíz. A partir de aquí la ve todo el mundo.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\publicar_web.ps1 -Subir
```

**Paso 5. Espera unos minutos y comprueba que ha llegado entera.**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\publicar_web.ps1 -Comprobar
```

Compara el tamaño de cada fichero de la web pública con el de la rama. *Tienes que ver* que todos coinciden. Si alguno falla, espera diez minutos y repite; si sigue igual, mira la [parte 9](#la-web-pública-se-ve-en-blanco-o-sin-estilos).

### Vuelve a la web pública anterior

El despliegue anterior sigue en el historial de `gh-pages`. Estas órdenes deshacen el último sin borrar nada:

```powershell
git fetch origin gh-pages
git worktree add --detach ..\web-anterior origin/gh-pages
git -C ..\web-anterior revert --no-edit HEAD
git -C ..\web-anterior push origin HEAD:gh-pages
git worktree remove ..\web-anterior
```

### Usa otro servidor

`frontend\dist` es una web estática: se puede copiar a cualquier servidor web, también a una subcarpeta. Copia la carpeta entera. No funciona abriendo `index.html` con doble clic.

## 8. Mantenimiento

| Cada cuánto | Qué | Cómo |
|---|---|---|
| Cada mes | Actualizar datos y modelos | [Parte 6](#6-publicar-datos-y-volver-atrás) con `--actualizar`, y [parte 7](#7-desplegar-la-web-pública) |
| Después de cada despliegue | Comprobar la web pública | `publicar_web.ps1 -Comprobar` |
| Después de un `git pull` | Poner al día las dependencias | `npm.cmd ci` en `frontend` y la orden `pip install` de la [parte 4.1](#41-instala-la-parte-de-python) |
| Antes de cambiar de equipo | Guardar lo que no está en Git | Copia `data\raw`, `data\curated` y `data\publicaciones` |

El plazo de un mes es una recomendación (no viene de clase). La web avisa si la publicación tiene más de siete días.

**Qué no se toca nunca:** `data\raw`. Son los datos tal como llegaron de la fuente y no se editan a mano.

**Cuidado con `npm run data`.** Reescribe `frontend\public\data\viabilidad.json`, que está en Git, con datos de demostración. Solo hace falta para regenerar esa demostración.

**Desinstalar.** Borra la carpeta `C:\p3-cpd`. El proyecto no instala servicios ni cambia la configuración de Windows. Git, Node y Python se quitan desde *Configuración → Aplicaciones*.

## 9. Problemas frecuentes

![Cuatro síntomas, su significado y qué hacer](diagramas/problemas.svg)

### Al instalar

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| `npm.ps1 … la ejecución de scripts está deshabilitada` | Política por defecto de PowerShell | Usa `npm.cmd`. Los `.ps1` del proyecto se lanzan con `powershell -ExecutionPolicy Bypass -File …` |
| `git`, `node` o `py` «no se reconoce» | PowerShell estaba abierto al instalarlos | Cierra PowerShell y ábrelo de nuevo |
| `OSError … No such file or directory` en `statsmodels` | La ruta de la carpeta es demasiado larga | Clona en `C:\p3-cpd` |
| `EPERM … rolldown-binding` en `npm ci` | La web está abierta en otra ventana | Ciérrala con `Ctrl + C` y repite |
| `not a valid object name: origin/gh-pages` | Copia con una sola rama | `git fetch origin gh-pages:refs/remotes/origin/gh-pages` |
| `not a git repository` | Copia descargada como ZIP | Clona como en el paso 1 |
| Aviso sobre `better-sqlite3` o `msgpackr-extract` | npm informa de que no ejecuta sus instaladores | Ninguna: no afecta |

### Al abrir la web

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| Página en blanco al abrir `index.html` | Se ha abierto con doble clic | Usa `npm.cmd run dev` o `npm.cmd run preview` |
| La dirección 5173 no responde | El puerto estaba ocupado | Abre la dirección que escribe Vite en pantalla |
| Sello naranja «Datos de respaldo» | Falta `publicacion.json` | Repite el [paso 2 de la parte 3](#3-la-web-en-tu-equipo) |
| «Luz nacional: sin conexión» | Red Eléctrica no responde o no hay internet | Espera: se reintenta cada cinco minutos. La clase y el VAN no dependen de ese dato |

### Al publicar datos

| Mensaje | Causa | Solución |
|---|---|---|
| `Publicación rechazada: … panel_provincia_mes.parquet` | Faltan los datos | [Parte 4.2](#42-recupera-los-datos-originales) |
| `Publicación rechazada` con la copia de datos, desde febrero de 2027 | El último mes de la copia es octubre de 2026 | Añade `--permitir-historico`, o `--actualizar` para bajar datos nuevos |
| `Cobertura insuficiente en demanda_ccaa_mwh` | Faltan meses de demanda | Añade `--permitir-demanda-incompleta` si aceptas ese límite |
| `FileNotFoundError … publicacion.json` en `cpd.almacen --publicado` | Aún no has publicado nada | [Parte 4.3](#43-genera-tu-primera-publicación) |

### Al desplegar

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| `git … ha terminado con el código 128` | Git no sabe quién firma | Configura `user.name` y `user.email` ([parte 7](#7-desplegar-la-web-pública)) |
| `Permission denied` o error 403 al subir | La cuenta no tiene permiso de escritura | Inicia sesión con una cuenta que lo tenga |
| La web pública no cambia tras fusionar en `main` | `main` no alimenta la web | Ejecuta `publicar_web.ps1 -Subir` |

### La web pública se ve en blanco o sin estilos

GitHub guarda varias copias de la web. A veces una queda incompleta: responde, pero entrega ficheros vacíos, y la página sale en blanco, sin estilos o con «Datos de respaldo» según la copia que te toque. Pasó con el despliegue del 13/12/2026.

1. Confírmalo con `publicar_web.ps1 -Comprobar`: te dice qué ficheros llegan con un tamaño distinto.
2. Pide a GitHub que vuelva a construir la web, sin cambiar nada. Necesitas el programa [GitHub CLI](https://cli.github.com/) y permiso de escritura:

   ```powershell
   gh api -X POST repos/MarcMunta/Proyecto-3/pages/builds
   ```

3. Espera unos minutos y repite el paso 1.

Mientras tanto, la web en tu equipo ([parte 3](#3-la-web-en-tu-equipo)) funciona igual.

## 10. Cómo se ha comprobado

Pruebas del 14/12/2026 en Windows 11 Pro, con un clon nuevo en una carpeta vacía (código `6cc9b8c`), Node 24 y Git 2.55.

| Prueba | Resultado |
|---|---|
| Clonar el proyecto | Correcto, 6 s |
| `npm.cmd ci` | Correcto, 9 s, 0 vulnerabilidades |
| `npm.cmd test` | 86 tests correctos |
| `npm.cmd run build` | Correcto, 5 s; la web compilada ocupa 10,6 MB |
| Datos publicados desde `gh-pages` | La web muestra «Panel 2026-10 · 2 avisos», sin errores en la consola |
| `pip install` y `pytest` | En la integración continua, con Windows limpio y Python 3.13: instalación en 72 s, 278 tests correctos y 16 omitidos por falta de datos (incluye los del script del mapa). En nuestro equipo, con datos: los 294 correctos |
| Descargar la copia de datos (parte 4.2) | Correcto: 15 s con una conexión rápida, y los 662 ficheros coinciden con su huella. Un ZIP dañado se rechaza |
| Instalar y publicar desde la copia (partes 4.1 y 4.3) | Correcto, en un clon nuevo: instalación en 2 min y publicación en 41 s. Las 52 provincias tienen la misma clase y el mismo VAN que en la web pública |
| `pytest` con la copia de datos | 287 tests correctos, ninguno omitido |
| `--actualizar` desde la copia | Correcto, 34 min: baja PeeringDB y EMSC, entrena y publica el panel de noviembre de 2026. Cuatro tablas de Red Eléctrica, su capacidad de acceso y el precio del suelo usaron lo guardado, porque sus webs no respondían o habían cambiado |
| Publicar sin datos, sin permiso y con permiso | Rechaza, rechaza y publica (57 s), como describe la parte 6 |
| Volver a la versión anterior de los datos | Correcto |
| `publicar_web.ps1` | Preparar y `-Subir`, correctos contra un repositorio de prueba. `-Comprobar`, contra la web pública |
| Volver a la web pública anterior | Correcto contra un repositorio de prueba |
| Volver a construir la web pública (parte 9) | Arregla las copias vacías: de 47 a 79 ficheros correctos de 79 |

**Lo que no se ha probado:**

- Un equipo sin Git, Node ni Python: los instaladores de `winget` se han localizado, pero no ejecutado.
- La instalación en otro ordenador. El clon nuevo está en nuestro equipo, con Git, Node y Python ya instalados.
- macOS y Linux. La web se compila y pasa los tests en Ubuntu, pero las órdenes del manual son para PowerShell.

La prueba anterior, del 30/11/2026, está en la [versión antigua de este manual](https://github.com/MarcMunta/Proyecto-3/blob/6cc9b8c/docs/entrega/manual.md).
