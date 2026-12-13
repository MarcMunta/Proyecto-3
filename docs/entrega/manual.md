# Manual de instalación y uso · F8 / F9

## Instalación local

Versiones probadas en un clon limpio el 30/11/2026 (Windows 11 Pro, PowerShell): Python 3.13.15, Node 24.20.0, npm 11.19.0 y Git 2.55.0. Resultados completos en [Prueba en un clon limpio (30/11/2026)](#prueba-en-un-clon-limpio-30112026).

**Clona el repositorio en una ruta corta**, por ejemplo `C:\p3-cpd`. Con una ruta larga, `pip install` falla con `OSError: No such file or directory` en los tests de `statsmodels` (en la prueba, la ruta del fichero que fallaba tenía 375 caracteres). La alternativa es activar las rutas largas de Windows (`LongPathsEnabled`), que exige permisos de administrador (recomendación, no viene de clase).

Ejecuta los comandos desde la raíz del proyecto en PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -e .
cd frontend
npm ci
cd ..
```

`npm ci` muestra avisos de los scripts de instalación de `better-sqlite3` y `msgpackr-extract` que npm no ha aprobado. En la prueba no impidieron ni los tests ni el build.

Restaura `data/raw`, `data/curated` y `data/clean` en la raíz a partir de la release de datos aprobada por el equipo. Comprueba los hashes de su manifiesto. El código y la demo territorial se pueden probar sin descargar esa copia: en la prueba, `pytest`, `npm test` y `npm run build` pasaron sin ella. Lo que sí necesita esa copia se indica en [Diagnóstico](#diagnóstico).

Tests (desde la raíz; el frontend en `frontend/`):

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm test
npm run build
cd ..
```

## Generar y abrir el mapa

```powershell
.\.venv\Scripts\python.exe -m cpd.publicar
cd frontend
npm run dev
```

Abre la URL que indique Vite. Si el puerto 5173 está ocupado, Vite usa el siguiente libre (en la prueba, 5174); no supongas el 5173.

`cpd.publicar` necesita la copia de `data/curated`. Sin ella termina con código 1 y el mensaje `Publicación rechazada: …\data\curated\panel_provincia_mes.parquet`. No modifica nada: el mapa sigue usando la versión que está en git.

Si el control rechaza cobertura insuficiente de demanda y se necesita reproducir la instantánea documentada de octubre de 2026, usa `--permitir-demanda-incompleta`. El mapa señalará esa carencia. `--reentrenar` recalcula las previsiones y los informes en un espacio temporal. El proceso completo puede tardar varios minutos.

`npm run build` genera `frontend/dist` después de activar el lote que se vaya a distribuir. Conserva la carpeta completa al copiar la compilación. En la prueba, el build funcionó también sin publicar ningún lote.

## Interpretar el resultado (manual de usuario, F9)

1. **Elige el tipo de CPD.** El selector «Tipo de CPD», en el ranking y en la ficha, cambia a la vez el mapa, la lista y la ficha. Cada botón indica la potencia de TI en MW. Debajo, «Qué tiene en cuenta un CPD» (con el nombre del tipo) resume los supuestos: potencia, inversión, personal, latencia máxima y cómo se ordenan las provincias. El tipo elegido se recuerda en este navegador.
2. **Selecciona una provincia** en el ranking o en el mapa. Los límites municipales te ayudan a orientarte. La ficha muestra la comunidad autónoma, el número de municipios y la superficie.
3. **Consulta el estado técnico y su cobertura.** **Pendiente de verificar** indica que uno o más filtros críticos carecen de datos. No es una aprobación.
4. **Compara el VAN, el coste y el precio eléctrico de equilibrio.** Encima de la lista, cuatro pasos dicen cuánto cuesta y cuánto deja el CPD del tipo elegido: construirlo (por ejemplo, 435 M€ para 50 MW, a 8,7 M€/MW), operarlo cada año, en cuántos años se recupera y cuánto deja en 20 años, de la peor a la mejor provincia. Cada provincia de la lista da sus años de recuperación, lo que deja en 20 años y su VAN (lo que queda tras recuperar la inversión y ganar un 7 % al año). La ficha lo cuenta en una frase bajo las cifras grandes. El precio de equilibrio, en €/MWh, es el precio de la luz al que el VAN del escenario llega a cero. Bajo las cifras grandes, **«Cómo sale su clase»** dibuja la idoneidad como suma de piezas (por ejemplo, 70 % demanda + 30 % viabilidad técnica), con las marcas a partir de las que una provincia es alta o media, y la viabilidad técnica bloque a bloque (nota de 0 a 100, peso y puntos que suma). En «Inversión, red y mercado», **«Cómo sale el VAN»** muestra un año del CPD en cascada (alquiler y electricidad que paga el cliente suben; electricidad, mantenimiento, personal, impuestos y agua bajan), el valor hoy de 20 años de flujo frente a la inversión y las fórmulas con sus cifras. En «Precio de la luz», **«VAN según el precio de la luz»** traza la recta del VAN con el precio del mapa, el de equilibrio y tres precios que ya han ocurrido: los 12 meses seguidos más baratos, los 12 más caros y el último mes.
5. **Revisa la fecha del panel y los avisos.** La cabecera tiene tres secciones siempre visibles («Mapa», «Modelos» y «Datos»; la activa va resaltada y la provincia elegida se conserva al cambiar), la «Luz nacional» (precio del mercado nacional en directo, o «sin conexión») y la píldora «Panel AAAA-MM»: si la publicación tiene avisos, indica cuántos y al pulsarla se despliegan. Aparece un sello de demostración cuando no hay predicción real: en ese caso los indicadores municipales son sintéticos, y los límites, la luz y el tiempo son reales. Si la publicación tiene más de siete días, aparece un aviso. Los ficheros de una publicación comparten versión, y las series se cargan al abrir la ficha.
6. **Página «Modelos y cálculos»** (pantalla completa, sin mapa). Se abre con «Modelos» en la cabecera o con «Todas las evaluaciones» en la ficha de la provincia. Arriba a la derecha se cambia el tipo de CPD.
   - **«Qué pesa más en la clase»** (lo primero de la página): ranking de las piezas de la idoneidad del tipo elegido, de la que más pesa a la que menos. Cada fila da el peso (barra y %), cuántos puntos de idoneidad separa entre la mejor y la peor provincia, y una frase de por qué cuenta, con cifras del mapa cuando las hay (por ejemplo, que con la demanda el orden se parece al de los 70 CPD existentes o que la luz es el 75 % del gasto anual). Al pulsar una fila se ven sus indicadores, el peso de cada uno y la fuente de la que sale. «Comparar los pesos con los otros tipos de CPD» despliega la tabla de los cuatro tipos.
   - **«Qué importa en cada fase del CPD»**: la vida del CPD del tipo elegido año a año (obra, arranque y operación) con su flujo de caja medio, y una rejilla que dice qué separa a las provincias cada año (obreros que faltan, suelo y clima, que da el PUE; debajo, el resto de modelos con el motivo por el que no separan a las provincias en el dinero). Cada celda rellena es significativa al 5 % y lleva el porcentaje de las diferencias de ese año que explica el factor. Por ejemplo, los obreros que faltan solo cuentan en la obra y la temperatura desde que el CPD funciona. Debajo, el VAN con obra y arranque frente al del mapa, cuándo se recupera, en cuántas provincias faltan obreros, los supuestos y la tabla «Ver los datos».
   - **«De los datos al color del mapa»**: diagrama de siete pasos (datos medidos, modelos, filtros, viabilidad técnica, idoneidad, rentabilidad y clase), cada uno con su cifra.
   - **«El cálculo completo de una provincia»** (con selector de provincia): «Cómo sale su clase», «Cómo sale el VAN» y «VAN según el precio de la luz», igual que en la ficha.
   - **«Cuánto decide cada modelo»**: barras con las provincias que cambian de clase si se quita o se cambia cada modelo (ablación) y, al desplegar «Qué provincias cambian», de qué clase a cuál.
   - **«Cuánto acierta cada modelo»**: un punto por evaluación en un eje común (hueco = validación, lleno = prueba) y una línea discontinua en el mínimo del 85 %.
   - **«Un modelo que acierta y otro que no: el precio de la luz»**: a la izquierda el precio previsto el día antes (88,4 % de acierto en el último año) y a la derecha el previsto un año antes (45,0 %), con el mismo método, los mismos datos y la misma escala. Debajo, el acierto según los días vista, cuánto empeora si falta el gas o el tiempo, por qué acierta uno y falla el otro, y cuánto ahorra mover trabajo a los días baratos. «Todas las cifras por días vista» despliega la tabla.
   - **«Dónde tiembla más el suelo»**: mapa de España en zonas de 25 km con la probabilidad de algún terremoto de magnitud 3 o más en 12 meses. El conmutador cambia entre «Examen: lo que pasó» (lo que dijo el modelo y, en círculos, los terremotos que llegaron después) y «Próximos 12 meses». Al lado, cuánto menos se equivoca que la mejor regla sencilla cada año. «Todas las provincias y el detalle del examen» despliega la tabla por provincia con la norma NCSE-02 al lado.
   - **«Cada modelo, por dentro»** (con buscador y selector de provincia): lista de modelos a la izquierda (con su uso y su peor acierto) y la ficha del elegido a la derecha. La ficha empieza con su pregunta y una cadena de lo que se ha hecho: datos (fuentes y años) → candidatos probados → elegido → acierto frente al 85 % → uso en el mapa (y cuántas provincias cambian de clase sin él). Debajo, sus gráficos: la serie real y prevista de la provincia elegida (o de España) o, si el modelo no tiene serie, un punto por provincia con la elegida resaltada; y el acierto de cada candidato en validación y prueba, con el elegido marcado. Todos los modelos tienen gráfico con su tabla «Ver los datos». El de CPD nuevos por municipio enseña su examen con CPD reales y su matriz de confusión. Debajo, **«¿Es significativo y cuánto mueve la rentabilidad?»**: si el modelo acierta más que una referencia ingenua por algo más que azar (veredicto, p-valor sobre una escala con el 0,05 marcado, contraste usado, cuánto menos se equivoca y el contraste a 1 mes vista). Regla del proyecto: si no es significativo, se usa la referencia, y la tarjeta lo dice («No lo supera: se usa ‹Mismo mes del año anterior›») y la regresión lineal del VAN de las provincias sobre lo que sale del modelo (nube de provincias con su recta, efecto en M€ por cada paso de la salida, R², p-valor, intervalo al 95 % y tabla). Después, el periodo de cada dato en una línea de tiempo. El texto largo (para qué se usa, método, cálculo, evaluación, tablas y límites) queda en «Cómo funciona». En el móvil la lista es una fila que se desplaza.
   - **«Otros cálculos por escenario»** (desplegable): demanda adicional por acceso a la red y empleo. En la ficha de la provincia, **«Evaluación general del modelo»** muestra los resultados de prueba.
   - **«Modelos que se han quitado»** (desplegable): los ocho modelos que siguen retirados, por qué sobraban y qué responde ahora a la misma pregunta.
   - En la ficha de la provincia, **«Población y territorio»** da la densidad, la población y su evolución, el envejecimiento y la subestación de 220-400 kV más cercana a la capital, y «Clima y agua» añade la máxima diaria más alta de la serie. «Qué tiene en cuenta un CPD» muestra también los racks y la superficie de la sala de TI del tipo elegido.
7. **«Todas las evaluaciones»** (enlace de la ficha) abre el panel de modelos y conserva la provincia seleccionada. Desde el panel, **«Ficha de [zona]»** vuelve a la ficha.
8. **Página «Datos, APIs y base de datos»** (enlace «Datos» de la cabecera, pantalla completa, sin mapa; arriba a la derecha se cambia el tipo de CPD). Empieza por **«Qué datos pesan más en la clase»**: las fuentes ordenadas por su peso en la idoneidad (INE, Red Eléctrica, NASA POWER…), con los indicadores que aporta cada una, y debajo las que no tienen peso directo y a qué modelo, filtro o ficha alimentan. **«Cada fuente, por dentro»** agrupa las APIs por organismo, con el peso del organismo; al desplegar una se ve qué aporta (indicadores y modelos), un gráfico de lo que trae (la serie real del precio de la luz, la temperatura o los embalses) o sus descargas, y los datos técnicos (endpoint, acceso, código, caché). Después vienen el recorrido APIs → Bronze → Silver → Gold → almacén DuckDB, la frescura de cada tabla, la base de datos por esquema, las descargas y el volumen, y CSV frente a Parquet. Es solo de lectura: no descarga ni calcula nada.
9. **Términos técnicos.** Las palabras subrayadas con puntos (WAPE, MAE, ETS, PUE, VAN, free cooling, Bronze…) muestran una explicación breve al pasar el ratón, al tocarlas en el móvil o al llegar con el tabulador. Bajo cada gráfico de previsión, **«Ver los datos»** abre la tabla de los 12 últimos meses reales y de la previsión, con el intervalo 10-90 %.
10. **Modo daltónico.** El botón «Modo daltónico» de la cabecera (pulsado = activo) pinta el mapa con un solo tono que cambia solo de claridad. Se recuerda en este navegador.
11. **Volver.** `Esc` o el botón «Toda España» de la ficha devuelve a la vista nacional. Desde el panel «Modelos» o «Datos», `Esc` vuelve a la ficha de la provincia. `Esc` no actúa mientras escribes en un buscador.

El simulador parametrizable en Streamlit se abre con `.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py`. Prueba allí potencia, CAPEX, refrigeración o una subida de luz. Sus indicadores municipales están marcados como demostración sintética.

## Diagnóstico

- **Ruta de DuckDB del lote publicado.** `python -m cpd.almacen --publicado` no existe: la CLI solo admite `--ui`. Para ver la ruta del mismo lote que el mapa usa:
  ```powershell
  .\.venv\Scripts\python.exe -c "from cpd.publicar import ruta_almacen_publicado as r; print(r())"
  ```
  Sin publicación previa falla con `FileNotFoundError` sobre `frontend\public\data\publicacion.json`.
- Una publicación rechazada mantiene activa la versión anterior. Revisa el mensaje de cobertura y el manifiesto.
- Si no hay `publicacion.json`, la app usa la fuente de respaldo y muestra un aviso (según el código de `frontend/src/data/useDatos.ts`). En la prueba, Vite respondió 200 con el HTML de la app en lugar de 404; no se ha comprobado en un navegador.
- Si el tiempo en directo o la geometría municipal fallan, la ficha conserva los indicadores provinciales y muestra el aviso.
- **`npm run geo`** necesita `data/raw/municipios/gisco_lau_2024_4326.shp.zip` (o `--lau <ruta>`). Sin él termina con código 1 y sugiere `scripts\descargar_datos_raw.ps1`.
- **`npm run data`** termina con código 0, pero reescribe `frontend/public/data/viabilidad.json`, que está versionado, con datos sintéticos, y avisa de que la capa provincial no se ha simulado. Revisa `git status` antes de hacer commit.
- **`python -m cpd.modelos --sin-eda`** necesita `data/curated/panel_provincia_mes.parquet`. Sin él falla con `FileNotFoundError` y código 1.
- Las previsiones son escenarios y cada ficha indica sus unidades y periodo. La elegibilidad por parcela requiere datos de emplazamiento.

## Prueba en un clon limpio (30/11/2026)

**Alcance y límites.** Se clonó `p3-cpd` en una carpeta temporal nueva con `git clone` (rama `feature/explicacion-modelos`, commit `b1abd74`). Es un clon de la misma máquina, así que la caché de pip y de npm sigue existiendo: no reproduce un equipo sin Python ni Node. El clon solo tiene lo versionado: no tiene `data/raw`, `data/curated` ni `data/clean`, y no tiene el trabajo sin commit (por ejemplo, `frontend/src/components/FichasModelos.tsx`, sin trackear). Por eso la parte de F9 de esos paneles no se probó en el clon. No se descargó nada: ni REData ni la release de datos.

**Entorno.**

| Elemento | Valor |
|---|---|
| Sistema | Windows 11 Pro 10.0.26300, PowerShell |
| Python | 3.13.15 (`py -3.13`) |
| Node / npm | 24.20.0 / 11.19.0 |
| Git | 2.55.0 |

**Resultado de cada paso** (salida resumida; tiempos aproximados).

| Paso | Comando | Resultado |
|---|---|---|
| Entorno virtual | `py -3.13 -m venv .venv` | OK |
| Dependencias Python (1.er intento, ruta de 375 caracteres) | `pip install -r requirements.txt -e .` | Falla: `OSError` en `statsmodels\tsa\vector_ar\tests\JMulTi_results\…`. Unos 2 min |
| Dependencias Python (ruta corta) | mismo comando | OK: `Successfully installed …` y `p3-cpd` editable. 118 s |
| Dependencias de frontend | `npm ci` | OK: 283 paquetes, 0 vulnerabilidades. 9 s |
| Tests Python | `python -m pytest -q` | 214 pasados, 1 omitido. 29 s |
| Tests frontend | `npm test` | 7 ficheros, 37 tests pasados |
| Build frontend | `npm run build` | OK (`tsc --noEmit` y `vite build`) |
| Publicación | `python -m cpd.publicar` | Rechazada, código 1: falta `data/curated/panel_provincia_mes.parquet`. Nada cambia |
| Ruta de DuckDB | `python -m cpd.almacen --publicado` | Falla, código 2: argumento no reconocido |
| Ruta de DuckDB (función) | `ruta_almacen_publicado()` | Falla: falta `frontend/public/data/publicacion.json` |
| Servidor de desarrollo | `npm run dev` | OK en 228 ms; 5173 ocupado, usa 5174 |
| Peticiones HTTP | `GET /`, `/src/main.tsx` y `/data/…` | `/`, `/src/main.tsx`, `datos.json`, `previsiones.json`, `viabilidad.json`, `provincias.geojson` y `municipios/01.geojson` responden 200. `publicacion.json` responde 200 pero es el HTML de la app (fallback) |
| Simulador Streamlit | `python -m streamlit run app/streamlit_app.py --server.headless true` | OK: `/_stcore/health` responde 200 |
| Datos del frontend | `npm run data` | Código 0. Reescribe `viabilidad.json` (demo) y avisa de que falta la capa provincial |
| Geometría | `npm run geo` | Falla, código 1: falta `data/raw/municipios/gisco_lau_2024_4326.shp.zip` |
| Modelos | `python -m cpd.modelos --sin-eda` | Falla, código 1: falta `data/curated/panel_provincia_mes.parquet` |

No se ejecutaron, por necesitar descargas o datos que no están en el clon: `cpd.etl.ree`, `scripts\descargar_datos_raw.ps1`, `cpd.fuentes.actualizar`, las ingestas `src\ingesta\0*.py`, y `cpd.publicar --actualizar` o `--reentrenar`.

**Problemas encontrados y solución.**

1. **`pip install` falla en rutas largas.** Solución: clonar en una ruta corta (`C:\p3-cpd`), o activar `LongPathsEnabled` (recomendación, no viene de clase).
2. **`cpd.almacen --publicado` no existe.** Corregido en [Diagnóstico](#diagnóstico) con `ruta_almacen_publicado()`.
3. **`cpd.publicar` rechaza la publicación sin `data/curated`.** Solución: restaurar la release de datos aprobada. Sin ella, el mapa se sirve con la versión de `frontend/public/data`.
4. **Puerto 5173 ocupado.** Vite usa el siguiente libre. Corregido en [Generar y abrir el mapa](#generar-y-abrir-el-mapa).
5. **`npm run data` reescribe un fichero versionado** (`frontend/public/data/viabilidad.json`) con datos sintéticos. Solución: no ejecutarlo salvo que se quiera regenerar la demo, y revisar `git status` después.
6. **`npm run geo` y `cpd.modelos` dependen de datos que no están en git.** Documentado en [Diagnóstico](#diagnóstico).
7. **Avisos de `npm ci` sobre scripts de instalación** de `better-sqlite3` y `msgpackr-extract`. No bloquean tests ni build.
8. **Parte de F9 sin commit en la prueba.** El panel «Cómo se decide», «Cuánto decide cada modelo» y las fichas técnicas se añadieron después del commit probado; se comprobaron en el navegador del repositorio de trabajo (escritorio y móvil) el 30/11/2026.

**Pendiente.** No se ha abierto el mapa en un navegador: la comprobación del servidor es por HTTP, y el comportamiento de respaldo se ha leído en el código, no observado en pantalla.
