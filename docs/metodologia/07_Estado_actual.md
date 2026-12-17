---
tags: [metodologia, estado, auditoria, plan, p3]
estado: borrador
actualizado: 2026-12-16
---

# 07 · Estado actual (auditoría y plan)

Volver a [[00_Indice]]. Filas detalladas en [[06_Checklist_entrega]]. Fecha de auditoría: **14/11/2026**, commit `90b91e4` de `main` (árbol de trabajo limpio).

> **Ramas desde el 16/12/2026:** `main` es la versión entregada y no se toca. Todo el trabajo nuevo, y el que estaba sin commit (tablas .html y documento de A Coruña), está en la rama `post-presentacion`.

## Diapositivas «Bronze, Silver y Gold» (17/12/2026, rama `post-presentacion`)

- **Qué hay:** `python docs/presentacion/capas-y-limpieza/resumen.py` escribe dos HTML Full HD como el de A Coruña: `diapositiva_1_capas.html` (las tres capas, lo que se hace y lo que no en cada una, un dato real capa a capa y las reglas) y `diapositiva_2_limpieza.html` (la limpieza de la demanda por comunidad y del precio de mañana, y por qué baja la luz a mediodía) (I106).
- **Cómo se presenta:** doble clic en la primera, F11 y → para ir mostrando bloques; al acabar, → abre la segunda (los dos ficheros tienen que estar en la misma carpeta). A enseña la diapositiva entera. Hay copia en Descargas.
- **Límites:** usa las mismas cifras que el PDF (`generar.reunir()`); si se vuelve a publicar el almacén, hay que regenerar los dos y volver a copiarlos a Descargas.

## Documento «Bronze, Silver y Gold» (17/12/2026, rama `post-presentacion`, commit `965267f`)

- **Qué hay:** `python docs/presentacion/capas-y-limpieza/generar.py` escribe `Capas_y_limpieza.pdf` (10 páginas) y su HTML: qué es cada capa y qué limpieza se hizo en Bronze, Silver y Gold para la demanda eléctrica por comunidad y para el precio de la luz de mañana, con ejemplos reales y gráficos (I105).
- **Mensaje:** el precio de mañana es ML (Ridge); la demanda la gana el ETS, estadístico, porque valida mejor que Ridge y que la combinación.
- **Límites:** lee el almacén publicado; si se vuelve a publicar, hay que regenerarlo.

## Documento «Por qué A Coruña» para la presentación (16/12/2026, rama `post-presentacion`, commit `644cc89`)

- **Qué hay:** `python docs/presentacion/a-coruna/generar.py` escribe `Por_que_A_Coruna.pdf` (18 páginas) y su HTML en la misma carpeta, con todas las cifras leídas de la publicación `20261213T173224Z` y recalculadas con el código del proyecto (I102).
- **Mensaje correcto:** A Coruña es la 1.ª de la lista de la web en colocation y en campus de IA porque está en la clase alta y, dentro de ella, tiene el mayor VAN y la mejor técnica. No es la de mayor idoneidad (7.ª en colocation; Madrid y Barcelona tienen más demanda).
- **Límites:** si se vuelve a publicar el mapa hay que regenerar el documento; el script se para si alguna frase deja de ser cierta.
- **Diapositiva:** `python docs/presentacion/a-coruna/resumen.py` escribe `resumen_a_coruna.html`, una sola página de 1920 × 1080 con 5 gráficos (idoneidad partida en demanda y técnica, VAN de la clase alta, temperatura y VAN, VAN según el precio de la luz y campus de IA). Se presenta por partes: → o clic muestra el bloque siguiente, ← vuelve, A lo enseña todo. Funciona sin internet (las letras van dentro) y se escala a cualquier pantalla (I103).

## Todas las tablas en páginas .html para la presentación (14/12/2026, rama `post-presentacion`, commit `550960a`)

- **Qué hay:** `python -m cpd.tablas_html --abrir` escribe `data/almacen/tablas_html/`: una portada y una página por cada tabla de Bronze (53), Silver (39) y Gold (65), 16,2 millones de filas en total. Se abren con doble clic y cargan las filas al bajar.
- **Comprobado:** las 157 páginas y sus hojas abiertas en Chrome desde el disco, sin errores; 113 tablas comparadas valor a valor con DuckDB (68,7 millones de celdas) y los Excel y JSON principales con sus ficheros; los 1.784 ficheros de `data/raw`, `clean`, `curated` y `publicaciones` tienen la misma huella antes y después.
- **Página por capa (16/12/2026):** en la portada, «Bronze», «Silver» y «Gold» abren su página: qué se hizo (pasos, cifras y dos gráficos de barras sacados de `meta.catalogo`, `meta.linaje` y `meta.columnas`) y debajo todas sus tablas, cada una con sus columnas y un enlace a sus filas. La portada se abre en la vista «Por modelo»: qué tablas usa y escribe cada modelo en cada capa (I104).
- **Límites:** no se ha probado en Firefox; las páginas no se publican en internet y se regeneran a mano.

## Copia de datos de diciembre en GitHub (14/12/2026, rama `data/copia-datos-diciembre`)

- **Motivo (F8, RNF-R3):** la copia del 20/11 no tenía los datos de los modelos de diciembre y obligaba a descargar y reentrenar.
- **Qué hay:** Release `datos-2026-12-14` (235 MB, 662 ficheros, con manifiesto). `scripts/crear_copia_datos.py` la crea y `scripts/descargar_datos_raw.ps1` la instala con una orden.
- **Probado en un clon nuevo:** descarga en 15 s, publicación en 41 s con el mismo mapa que la web pública (52 provincias con igual clase y VAN), 287 tests sin omitir ninguno y `--actualizar` completo en 34 min.
- **Licencias y datos personales:** la copia del 20/11 llevaba 53 correos y 27 teléfonos de contacto de PeeringDB, que no deja redistribuirlos. Se ha retirado de GitHub. La nueva no lleva los registros de PeeringDB, el catálogo de EMSC ni las descargas originales de Red Eléctrica.
- **Fichas de los modelos:** si falta una tabla, la ficha usa el periodo medido al entrenar (`cpd.modelos.fichas`).
- **Web pública:** reconstruida el 14/12; los 79 ficheros llegan completos.
- **Pendiente:** la autorización por escrito de Red Eléctrica (la copia lleva tablas calculadas con sus datos y su fichero de capacidad, como la web) e instalar el proyecto en otro ordenador.

## Manuales de instalación, despliegue y uso (14/12/2026, rama `docs/manual-instalacion-uso`)

- **Motivo (F8, F9):** el equipo pide un manual de instalación y despliegue y un manual de uso, con plan y diagramas, en una carpeta `Manual/`.
- **Qué hay:** plan, manual de instalación y despliegue (12 páginas), manual de uso (20 páginas), guía rápida, 9 diagramas y 19 capturas. Los dos manuales también en PDF, con `Manual/generar_pdf.py`. Sustituyen a `docs/entrega/manual.md`, que ahora solo enlaza.
- **Script nuevo:** `scripts/publicar_web.ps1` prepara la web, la sube a `gh-pages` (`-Subir`) y comprueba que llega entera (`-Comprobar`).
- **Probado:** instalación en un clon nuevo, publicación rechazada y aceptada, vuelta atrás de los datos y de la web (contra un repositorio de prueba) y enlaces del manual (`tests/test_manual.py`).
- **Fallo encontrado en la web pública:** el despliegue del 13/12 quedó incompleto en una de las copias de GitHub: 34 de 79 ficheros llegan vacíos y la página sale a veces en blanco o con «Datos de respaldo». Arreglado el 14/12 al pedir a GitHub que reconstruyera la web.
- **Hallazgo para el vídeo:** en Zaragoza, los 89 MW libres son de todo Aragón; su nudo más libre tiene 0 MW, igual que Madrid.
- **Pendiente:** que alguien de fuera siga la guía rápida.

## Un modelo que acierta y otro que no: luz y terremotos (13/12/2026, rama `feature/modelo-municipal-cpd`, PR #20 fusionada en `main` el 13/12)

- **Motivo (I100):** el equipo pregunta si los terremotos, la luz, el gas y el tiempo se pueden usar con machine learning, y pide enseñar un modelo muy bueno al lado de uno que no funcione tan bien.
- **Precio de la luz de mañana:** 86,6 % de acierto en validación y 88,4 % en la prueba; repetir el precio de hoy, 82,2 y 81,1 % (p < 0,001). Usa el precio, el gas, el viento, el sol y la temperatura de cada día. Gana hasta 7 días vista, justo hasta donde llega la previsión del tiempo.
- **Precio de la luz a un año:** 30,4 % y 45,0 % con el mismo método y los mismos datos. No gana a una media reciente (p = 0,416). Se enseña solo para comparar.
- **Para qué sirve el bueno:** mover trabajo que puede esperar a los días baratos ahorra 35,4 € por MWh movido en la prueba, el 82 % de lo posible.
- **Zonas con terremotos:** 967 zonas de 25 km en vez de 52 provincias. Un 8,0 % menos de error que la mejor regla (p = 0,001) y un 11,4 % en la prueba. En señalar las 100 primeras zonas empata con la regla «igual que el último año» (19 de 38).
- **Efecto en el mapa:** ninguno. No cambia la clase, la idoneidad ni el VAN de ninguna provincia; la norma NCSE-02 y el precio real de 12 meses siguen mandando.
- **Límites que se publican:** el precio se examina con el tiempo que hizo de verdad (con el tiempo mal previsto a propósito, 85,5 y 86,5 %); el 10 % de carga movible es un supuesto; el modelo sísmico exagera un poco la probabilidad y no predice terremotos grandes.
- **Web pública:** https://marcmunta.github.io/Proyecto-3/ actualizada el 13/12 con `main` (`71b65a2`) y esta publicación (rama `gh-pages`, `8b91791`).
- **Publicación local:** `20261213T173224Z-4dac7bd76ec5`, con todos los modelos reentrenados. Tests: 278 de Python y 86 del frontend, build correcto.

## Solo los modelos que sirven (12/12/2026, rama `feature/modelo-municipal-cpd`, PR #20 fusionada en `main` el 13/12)

- **Motivo (I99):** el equipo pide quitar los modelos a 10 años y los que no son útiles ni significativos, y explicar por qué sirven los demás. Análisis completo en `docs/analisis/seleccion_modelos.md`.
- **Criterio:** un modelo se queda si acierta más que su referencia y, además, cambia la clase de alguna provincia o responde a una pregunta que nadie más responde.
- **Se quedan seis:** demanda (21,4 % menos de error que la referencia), generación renovable (23,8 %), temperatura (22,0 %) y reservas (27,4 %) a 1 año, operación (PUE según el clima) y CPD nuevos por municipio (8,6 %).
- **Se quitan:** demanda, temperatura y agua a 10 años; precio de la luz, con el gas y la eólica, solar e hidráulica que lo alimentaban; % renovable; sociedades creadas; probabilidad de CPD por provincia y riesgo sísmico. El impacto local queda como cálculo con datos reales (`cpd.impacto_local`).
- **Efecto en el mapa:** ninguno. Comparados el mapa anterior y el nuevo, las 52 provincias tienen la misma clase, idoneidad y VAN en los cuatro tipos de CPD.
- **Precio de la luz:** en lugar de una previsión, el VAN se calcula con la media real de 12 meses (80,5 €/MWh) y se enseña con los 12 meses más baratos (33,3) y más caros (193,3) que ya han ocurrido.
- **Consecuencia en el enunciado:** P5 (demanda a 10 años) se responde con escenarios y A3 (medio plazo) baja a 🟡, porque ningún modelo a 10 años superaba a «no cambia».
- **Límites que se publican:** con la cobertura renovable real en vez de la prevista solo cambian de clase 3 casos (2 en hiperescala y 1 en IA); la demanda y la temperatura ganan a su referencia en los 48 orígenes de validación, pero no en el único año de prueba.
- **Publicación local:** `20261212T214019Z-3d99d4368fd1`, con los modelos reentrenados. Tests: 274 de Python y 80 del frontend, build correcto.

## Los modelos frente a los CPD reales (12/12/2026, rama `feature/modelo-municipal-cpd`, PR #20 fusionada en `main` el 13/12)

- **Motivo (I98):** el profesor pide más modelos que aprendan de los datos y compararlos con CPD reales.
- **Modelo municipal:** aprende con los CPD de PeeringDB en 62.260 municipios de Europa y se examina en España, que no ha visto. De los 33 CPD registrados en 2020-2026, 19 caen en sus 50 primeros municipios (57,6 %), frente al 42,4 % de la población. **Empata con la regla «donde ya hay CPD»** y no sirve para hiperescala, que no está en PeeringDB. No cambia la clase del mapa.
- **PUE corregido:** hiperescala e IA parten de 1,11 (AWS Europa, 2025) y suben 0,003 por °C (32 centros de Google), en vez de 1,45 y 0,01. El alquiler se recalibra con la regla de siempre: 120 y 130 €/kW·mes (antes, 125 y 135). VAN de Madrid: hiperescala de 46,8 a 27,0 M€; IA de 158,6 a 119,0 M€. Cambian de clase Albacete (hiperescala) y Cádiz (IA), de baja a media. Edge y colocation no cambian.
- **Web:** sección «Los modelos frente a los CPD reales» en Modelos, con aciertos, fallos y su porqué, en español e inglés.
- **Publicación local:** `20261212T191848Z-d78896f3021d` (sin reentrenar el resto). Tests: 306 de Python y 80 del frontend, build correcto.
- **Pendiente de decidir:** PUE del sector (1,38) en colocation; no cambia ninguna clase y el VAN de Madrid pasaría de 6,1 a 10,3 M€.

## Bronze, Silver y Gold de todos los datos (11/12/2026, rama `feature/gold-demanda-provincia`, PR #19 fusionada en `main` el 13/12)

- **I97:** el almacén DuckDB (también el de cada publicación) tiene los esquemas `bronze` (52 objetos de `data/raw`, 7,4 millones de filas crudas en 41 vistas; Excel, ZIP y PDF con sus columnas leídas con Python), `silver` (36 tablas) y `gold` (96 tablas, con las salidas de todos los modelos), y `meta.catalogo`, `meta.columnas` y `meta.linaje` con todas las columnas y lo que usa y produce cada modelo en cada capa.
- **Catálogo para abrir a mano:** `python -m cpd.catalogo --abrir` escribe `data/almacen/catalogo/` (índice por modelo y por capa, visor de filas de cada tabla y CSV para Excel). El Access de embalses y el PDF del BOE, que aquí no tienen columnas, se abren con `cpd.tablas_html` (I101).
- **Arreglo:** `scripts/abrir_datos.ps1` pasaba `--publicado` a `cpd.almacen`, que no existía; ahora abre la publicación activa sin reconstruirla.
- **Publicación local:** `20261211T190937Z-2c6ee00a40cf` (sin reentrenar ni descargar). Tests: 284 de Python.

## Demanda eléctrica por provincia en Gold (11/12/2026, rama `feature/gold-demanda-provincia`, PR #19 fusionada en `main` el 13/12)

- **I96:** nueva tabla `gold.demanda_provincia_mes` en DuckDB. REData solo da la demanda por comunidad: las 9 provincias que son su propia comunidad llevan el dato real y las otras 43 una estimación por cuota de población (marcada en `es_estimacion` y `metodo`). Las provincias suman la demanda de la comunidad. Los modelos no cambian.
- **Publicación local:** `20261211T183713Z-20dbd2b00860` (sin reentrenar ni descargar). Tests: 276 de Python.

## Ficha de la demanda corregida (11/12/2026, rama `fix/ficha-demanda`, PR #18 fusionada en `main`, `ee0fcef`)

- **Cálculo (I95):** la ficha de la demanda decía «Previsión = media de las previsiones de los modelos combinados», pero se publica ETS solo (ganó a la combinación por más de un 5 % en validación). Ahora el texto sale del modelo elegido de cada ficha (`fichas.texto_prevision`).
- **Rentabilidad y clima (I95):** «0,33 M€ menos de VAN por cada 10.000 GWh, relación significativa» era una asociación a través de la temperatura: las comunidades con más demanda son algo más cálidas y el VAN de cada provincia depende solo de su temperatura (PUE). La ficha añade la misma regresión con la temperatura fija; con ella el VAN no cambia, y la ficha lo dice. Afecta igual a los demás modelos que no son clima.
- **Publicación local:** datos regenerados y versión local `20261211T174527Z-cd5655e86aab` activa (sin reentrenar ni descargar).
- **Tests:** 260 de Python y 74 del frontend, build correcto.

## Idioma, daltonismo y presentación en inglés (09/12/2026, PR #16 fusionada en `main`)

- **Git:** cuatro commits en `feature/web-explicativa` (modelos `ab34375`, web `b7de59f`, documentación `7357d33` y controles `bec0eaf`), PR #16 con la CI en verde (frontend y python) y fusionada en `main` el 09/12/2026 (`1e6d8ef`).

- **Selector de idioma (I92):** botones ES | EN en la cabecera. Toda la web (mapa, ficha, Modelos, Datos, glosario y avisos) cambia al inglés sin recargar; los textos que vienen de los JSON se traducen con diccionarios (`frontend/src/i18n/datos-*.ts`); los números y los meses siguen el idioma. Los nombres propios (provincias, fuentes) no se traducen.
- **Selector de colores (I90):** cuatro opciones en lugar del botón: normal, rojo-verde, azul-amarillo y un solo tono. Las dos nuevas se buscaron y validaron con el validador de paletas para daltonismo.
- **Presentación (I93):** deck sencillo de 11 diapositivas en inglés (artefacto privado: https://claude.ai/artifact/VzfCsBWfPQGXiSGkXfvHBU; falta poner los nombres del equipo en la portada), sin capturas del mapa (la web se enseña en directo). Cuatro figuras isométricas hechas con la skill anatomy, todas con cifras de los datos publicados: idoneidad (viga), VAN (balanza), entrenamiento y elección de un modelo (banco con tramos de entrenamiento, validación y prueba sellada) y el banco de backtesting.
- **Controles (I94):** listas desplegables propias en lugar del `<select>` nativo (colores con la muestra de cada paleta; provincia de Modelos con filtro sin tildes), buscadores con lupa y botón de borrar, y flechas de teclado en el tipo de CPD (`components/Controles.tsx`).
- **Tests:** 73 del frontend (6 de idioma y paletas, 10 de teclado y filtro de las listas), build correcto.

## Web explicativa: Modelos y Datos a pantalla completa y cálculos dibujados (01/12/2026, rama `feature/web-explicativa`)

- **Qué pesa más, primero** (`frontend/src/components/Importancia.tsx`): Modelos abre con el ranking de las piezas de la clase del tipo elegido. Para cada una da el peso, los puntos de idoneidad que separan a la mejor y la peor provincia (peso × rango), el porqué con cifras del mapa, y sus indicadores con la fuente de cada uno. Datos abre con el peso de cada fuente (suma de sus indicadores; en colocation, INE 71 %, Red Eléctrica 6,8 %, NASA POWER 5,0 %) y con las fuentes sin peso directo y su papel. La fuente de cada indicador está en `FUENTE_INDICADOR`, tomada de `simular_provincias.py`.
- **Cada modelo, por dentro** (`GraficosModelo.tsx`, `FichasModelos.tsx`): la ficha enseña lo que se ha hecho como una cadena (datos → candidatos → elegido → acierto → uso), la serie real y prevista o un punto por provincia, y el acierto de cada candidato en validación y prueba. El texto largo queda plegado en «Cómo funciona».
- **Cada fuente, por dentro** (`CatalogoDatos.tsx`): las APIs agrupadas por organismo, con lo que aportan, una serie real (precio, temperatura, embalses) o sus descargas, y los datos técnicos.
- **Significancia y regresión de la rentabilidad de cada modelo** (petición del equipo; método en [[03_Flujo_de_trabajo]], fase 8, pasos 10 a 12): cada modelo se contrasta frente a su referencia ingenua (Diebold-Mariano HLN con varianza HAC en las series, Mann-Whitney en los clasificadores, la cadena entera en operación e impacto) y se publica la regresión lineal del VAN de las provincias sobre su salida, por tipo de CPD (pendiente, R², p-valor, IC 95 %). La ficha de cada modelo lo enseña con el veredicto, el p-valor sobre su escala y la nube de provincias con su recta y su tabla. Resultado con los modelos reentrenados el 01/12/2026 (publicación local `20261201T174108Z-27545034aa12`): significativos al 5 % la generación renovable, las reservas, la temperatura, las renovables, la eólica, la solar, las empresas, la probabilidad de CPD y el sísmico; no significativos el precio (p = 0,14), la demanda (p = 0,065), el gas, la hidráulica, la demanda a 10 años, la temperatura a 10 años, la operación y el impacto local; las reservas a 10 años no se pueden contrastar (pocos orígenes). En la regresión del VAN (colocation) mandan el PUE y la temperatura (R² 0,99) y el precio de la luz (−10,9 M€ por cada 10 €/MWh).
- **Regla «o significativo, o la referencia» y 48 orígenes de validación** (reentrenado el 01/12/2026, publicación local `20261201T213054Z-136c71b2193f`): significativos al 5 % y en uso la demanda por comunidad (p = 0,001; un 21 % menos de error que repetir el año anterior), la temperatura, las reservas, el % renovable y la generación renovable a 1 año, la eólica, la solar, las empresas, la probabilidad de CPD y el sísmico. Pasan a la referencia: la hidráulica (p = 0,11), la demanda a 10 años (p = 0,16; 14 orígenes), la temperatura y las reservas a 10 años («sin cambio»; pocos orígenes) y las cadenas de operación e impacto local (se publica la cifra del último año). En el precio de la luz y el gas el mejor candidato ya es la referencia «último valor»: con cuatro años de validación, que incluyen la crisis de 2021-2022, ningún modelo lo mejora. Ejecución completa de `python -m cpd.modelos` el 01/12/2026 (35 min, mismos resultados que por etapas): `docs/analisis/previsiones_1_anio.md` y `metricas.md` rehechos con 48 orígenes; `metricas.md` trae la tabla «o significativo, o la referencia» con el candidato, la prueba, el p-valor y la decisión de cada modelo.
- **Todos los modelos en «Qué importa en cada fase»:** el clima a 10 años alimenta el PUE de cada año de operación (año k = obra + k años vista) y separa a las provincias desde el arranque; los demás modelos salen con su motivo (cambian la clase, se enseñan en la ficha o son nacionales).
- **Qué importa en cada fase del CPD** (`src/cpd/fases.py`, `FasesCpd.tsx`, página Modelos): flujo de caja de cada año con obra (2 años), arranque (2) y operación, y cada año una regresión múltiple entre provincias con el aporte único de cada factor (contraste F). En colocation, el suelo separa a las provincias en el año 1 de obra y los obreros que faltan en el pico (año 2, 100 %, en 4 provincias); desde el arranque solo la temperatura (100 %). En hiperescala y campus de IA la falta de obreros llega a 12 y 22 provincias. Con obra y arranque el VAN medio de colocation baja a −39 M€ (frente a +5,5 M€ operando desde el primer día): el alquiler calibrado no paga los años de obra. Supuestos a calibrar en `fases_cpd`; la dieta (49,48 €/día) es la del convenio de la construcción de Cáceres de 2025. Publicación local `20261201T180654Z-673f4a84731a`.
- **Coste del suelo fuera del VAN del mapa:** `cpd.scoring` busca el precio del suelo industrial, que no existe a escala de provincia, así que el suelo cuenta 0 € en el VAN del mapa. Solo la vista por fases usa el precio del suelo urbano (cota alta).
- **Un gráfico por modelo:** las fichas que no tenían serie ahora la tienen (generación renovable por comunidad, gas, eólica, solar e hidráulica, sociedades creadas por provincia, temperatura y reservas a 10 años), con la tabla «Ver los datos»; los que no son series (probabilidad de CPD, sísmico) se ven en la nube de la regresión.
- **Inversión, gasto y recuperación en el panel:** sobre la lista, cuatro pasos (construirlo 435 M€ → operarlo 54-56 M€ al año → se recupera en 10,4-10,5 años → en 20 años deja 391-402 M€ netos, en colocation) y, en cada provincia, años de recuperación, lo que deja en 20 años y el VAN. La ficha lo cuenta en una frase.
- **VAN frente a coste:** la lista del panel tiene cabecera «Provincia · VAN a 20 años» y una línea con la inversión del tipo elegido (435 M€ = 50 MW × 8,7 M€/MW en colocation); la ficha repite esa línea bajo VAN, ROI y recuperación. Así no se confunde el VAN (unos millones) con el coste del CPD (cientos de millones).
- **Full HD (1920 px):** las clases nuevas del ranking (`.ranking-cab`) pisaban las del ranking del panel del mapa y descolocaban su cabecera en escritorio (y la ocultaban en móvil). Pasan a `.importa*`. La curva VAN-precio se limita a 30 rem para que su texto no crezca. Comprobado a 1920, 1600, 1280 y 375 px.
- **Menos texto:** la página de modelos baja de unas 2.900 a unas 2.400 palabras visibles; los párrafos se cambian por frases cortas o se pliegan. «Qué mide cada bloque» se integra en el ranking. Tests del frontend: 51 (6 nuevos en `Importancia.test.ts`).

- **Modelos y Datos sin mapa** (`frontend/src/App.tsx`): `#/modelos` y `#/datos` ocupan toda la pantalla (`main.pagina`, máximo 90 rem, rejilla a dos columnas que pasa a una en 1.100 px). La ficha de provincia sigue junto al mapa.
- **Cálculos dibujados** (`frontend/src/components/Calculos.tsx`, compartido por la ficha y la página de modelos):
  - «Cómo sale su clase»: idoneidad como barra apilada con sus piezas y las marcas mínimas de alta y media, y viabilidad técnica bloque a bloque (nota, peso y puntos que suma);
  - «Cómo sale el VAN»: cascada de un año (ingresos y costes), balanza del valor hoy de 20 años frente a la inversión y fórmulas con cifras;
  - «VAN según el precio de la luz»: recta del VAN con el precio del mapa, el de equilibrio, la previsión, el último mes y el rango probable;
  - página de modelos: diagrama de siete pasos de la decisión, pesos por tipo de CPD, indicadores de cada bloque, acierto de cada modelo en un eje común y ficha técnica como lista y detalle, con el periodo de cada dato en una línea de tiempo;
  - página de datos: diagrama del recorrido API → Bronze → Silver → Gold → DuckDB, frescura con un punto por tabla y comparación CSV/Parquet.
- **Datos nuevos de la simulación** (`frontend/scripts/simular_provincias.py`), sin cambiar el modelo: por provincia y tipo, `score_demanda`, `score_red_otorgada`, `sub_scores` (8 bloques) y `finanzas` (desglose anual); en la cabecera, `supuestos_financieros` (tasa 7 %, 20 años, ocupación 85 %, repercusión 80 %) y `bloques` (indicadores y si tienen dato provincial). El alquiler de cada tipo sale ya resuelto (`precio_venta_eur_kw_mes`: 155, 125, 125 y 135 €/kW/mes). Madrid cuadra: 0,25×33,6 + … = 56,3; 0,7×100 + 0,3×56,3 = 86,9; flujo 41,6 M€ × 10,59 − 435 M€ = +6,1 M€ (`tipos.test.ts`).
- **Textos corregidos:** el método y el pie de la ficha decían «tercios del score de viabilidad» o «tercios del VAN»; la clase son tercios de la idoneidad.
- **Lo que enseña sobre el realismo:** el VAN del colocation es pequeño frente a la inversión (Madrid +6,1 M€ sobre 435 M€) y depende del precio de la luz: el equilibrio de Madrid es 86,1 €/MWh frente a los 80,5 €/MWh del mapa y los 136,9 €/MWh previstos. El alquiler (125 €/kW/mes) y la repercusión de la energía (80 %) son supuestos a calibrar con el precio que se ha pedido a JLL.
- **Tests:** 237 de Python, 14 del script del mapa y 42 del frontend; build correcto. Comprobado en el navegador en escritorio (1.440 px) y móvil (375 px), sin desbordamiento horizontal.

## Explicación de los modelos en el mapa e importancia real de cada uno (30/11/2026, rama `feature/explicacion-modelos`)

- **Modelos regenerados** con el código actual (`python -m cpd.modelos`, 936 s) y el CAPEX nuevo (435 M€). Impacto socioeconómico (E39-E40): obra 3.700 empleos-año y 236 M€ de VAB (321 M€ de los 435 se quedan en España); operación 60 empleos directos + 224 indirectos y 80,5 M€ de VAB al año. Las demás cifras de acierto no cambian, salvo una: **presencia actual de CPD (`prob_cpd`)** baja a 84,6 % (ROC-AUC 0,842; elegido: logística con población y población²) porque desde el 24/11 se valida dejando fuera comunidades enteras; el 92,3 % / 0,925 del 18/11 se medía sin ese corte. No cambia la clase del mapa (solo es contexto).
- **Fichas técnicas** (`src/cpd/modelos/fichas.py` → `fichas_modelos` en `previsiones.json`): 14 modelos con su pregunta, para qué se usan (cambia la clase, escenario del VAN, entrada de otro modelo, contexto o no se usa), datos con fuente, periodo, valores y series **medidos sobre las tablas curadas**, método, elegido y miembros de la combinación, cálculo, evaluación, candidatos probados con su acierto de validación y prueba (o log-loss y ROC-AUC en los clasificadores) y limitaciones. `python -m cpd.modelos` las escribe al final; la publicación las regenera. Test: cada fila de la tabla de acierto tiene su ficha.
- **Importancia de cada modelo (ablación)**, en `frontend/scripts/simular_provincias.py` (`importancia_tipo`, `comparar_clases`): para cada tipo de CPD se repite el cálculo completo del mapa quitando o cambiando una sola entrada y se cuentan las provincias que cambian de clase, el mayor salto de puesto y la correlación de orden. Colocation: sin la cobertura renovable prevista cambian 6 de 52; con la real en vez de la prevista, 0; sin el PUE según el clima, 6; sin la demanda de clientes, 34. **Precio de la luz:** si el VAN usara la media prevista (136,9 €/MWh) o incluso el límite bajo de la banda (90,7 €/MWh) en vez de la media real de 12 meses (80,5 €/MWh), 49 de 52 provincias pasarían a «descartada» (también Madrid): el margen del colocation es estrecho y el precio de la luz es el riesgo principal. Edge: 0 con la media prevista y 35 con el límite alto; hiperescala e IA: 50 con la media prevista.
- **Panel «Modelos» del mapa** (`FichasModelos.tsx`): «Cómo se decide el color del mapa» (datos → modelos → viabilidad técnica → idoneidad → VAN → clase, con los pesos y el precio del tipo elegido), «Cuánto decide cada modelo» (barras de la ablación y qué provincias cambian, agrupadas por transición) y una fila desplegable por modelo con su ficha técnica. Comprobado en escritorio y móvil (375 px, sin desbordamiento).
- **E19** cerrado: la ficha ya muestra la temperatura media anual (la que usa el PUE).
- **Alquiler mayorista de Madrid:** buscado de nuevo; solo aparece en informes de pago (CBRE, Research and Markets), así que se mantiene la calibración del 29/11.
- **Cierre de pendientes (mismo día):**
  - **Entregables:** informe de origen y calidad de los datos (`docs/entrega/informe_origen_datos.md`, F1 y B1, con licencias y la justificación de AEMET, Confederaciones y CNMC; P8: la zona inundable oficial es el SNCZI de MITECO, sin integrar a escala provincial), informe de análisis final (`informe_analisis.md`, F3), informe de visualización con capturas de escritorio y móvil (`informe_visualizacion.md`, `docs/figuras/mapa/`, F4), requisitos funcionales y no funcionales (`requisitos.md`, G1), resultados de aprendizaje (`resultados_aprendizaje.md`: el enunciado no define el texto de ningún RA) y tres casos de uso para el vídeo (`cuadro-de-mandos.md`, G3).
  - **Manual (F8, F9):** probado en un clon limpio (Python 3.13, Node 24: instalación, 214 tests, 37 vitest, build y mapa por HTTP); hay que usar una ruta corta en Windows (statsmodels falla con rutas de más de 260 caracteres) y `npm run data` reescribe el `viabilidad.json` versionado.
  - **Territorio (E2, E3, E4, E10, E20)**, `cpd.fuentes.indicadores_provincia`, con datos ya descargados: densidad (población INE ÷ superficie GISCO; Madrid 889 hab/km², Soria 8,8), variación de la población en 1 y 10 años, % de 65 años o más y edad media (INE ADRH ponderado por municipio), subestación de 220-400 kV y de 400 kV más cercanas a la capital (895 subestaciones de OSM dentro de España; las islas, Ceuta y Melilla solo con las suyas) y máxima diaria más alta de NASA POWER (Sevilla 45,6 °C). Bloque «Población y territorio» en la ficha; no entra en el score.
  - **Dimensionado (D1, D3, D20):** racks = potencia TI ÷ kW por rack (7,5 kW, Uptime Institute 2025; IA 120 kW, NVIDIA DGX GB200) y sala = racks × 3 m² (supuesto): colocation 6.667 racks y 20.001 m² de sala. Servidores, almacenamiento, TFLOPS y tráfico dependen del cliente: no se estiman.
  - **Correcciones:** columnas del panel en `tablas_api.md` (58 y 73), estado de P2, P4 y P5 en `01_Objetivo_y_alcance.md` y la etiqueta del precio en las fichas («la clase usa el dato real»).
- **Licencias y datos que faltan:**
  - **Licencias:** confirmadas en las páginas oficiales (informe de origen, §1.4). SEPE, EEA y BOE permiten reutilizar citando la fuente. REE pide autorización escrita para reproducir sus contenidos, y PeeringDB prohíbe reproducir sus datos en bloque (el mapa solo publica recuentos por provincia). En Transportes no se encuentra una ficha propia: aplica la Ley 37/2007. El pie del mapa ya cita cada fuente con su licencia.
  - **Datos abiertos:** fibra y 5G solo tienen cifras nacionales (los Excel provinciales están caídos); el SIU tiene la descarga caída; el SINAC solo está en PDF por comunidad; no existe una estadística de suelo industrial (proxy posible: edificios industriales del Catastro INSPIRE, plan técnico); no hay un precio público del alquiler mayorista en Madrid.
  - Todo está en `docs/entrega/propuestas_datos.md`, con siete borradores de solicitud que el equipo debe enviar.
- **Catastro (E34, E35):** estadística por municipio de 2026 (`URBANA2026.xls` y `PARCELAS2026.xls`, en `data/raw/catastro/`) agregada por provincia: solares sin edificar (también los de 1 ha o más) y su superficie, e inmuebles de uso industrial con su valor catastral medio. Por ejemplo, Toledo tiene 2.369 solares de 1 ha o más y 42.322 inmuebles industriales. En la ficha; sin País Vasco ni Navarra (catastro foral).
- **Solicitudes de datos (30/11/2026):** enviadas por correo desde la cuenta de Marc, vía Gmail en el navegador (el conector falla): REE, PeeringDB y Sanidad (SINAC). Por el formulario de datos.gob.es: fibra y 5G, y SIU (peticiones creadas). JLL: enviada por su formulario el 01/12/2026. Transportes no se envía (sin canal verificado). Detalle en `docs/entrega/propuestas_datos.md` §7.
- **Estado de las masas de agua (E18, 01/12/2026):** `cpd.fuentes.masas_agua` descarga del WFS oficial del MITECO, sin el CAPTCHA de la página de descargas y con licencia CC BY 4.0, el estado global de 4.136 ríos, 1.334 lagos y aguas costeras y 804 masas subterráneas (planes 2022-2027). Cada masa cuenta en las provincias que toca; la ficha muestra el % en buen estado (Toledo: 32 % de 111 superficiales y 63 % de 16 subterráneas; Lugo 84 %; Valladolid 17 %). Es un dato y no entra en el score.
- **PR #12, #13 y #14:** fusionadas en `main` el 01/12/2026, en orden y con commit de merge (`7f54a4e`, `828dee8` y `afe1e6b`). Antes, la #13 y la #14 se cambiaron de base a `main`. Todas tenían el CI en verde.
- **Tests:** 237 de Python, 14 del script del mapa y 41 del frontend; build correcto. **Checklist:** 122 ✅, 52 🟡, 33 ❌ de 207.

## Red por provincia, costes del sector y más campus anunciados (29/11/2026, rama `feature/realismo-red-costes`)

- **Red por provincia (P3, E9):** `cpd.fuentes.red_provincia` asigna cada nudo de REE a su provincia dentro de su comunidad: comunidad uniprovincial, subestación de OpenStreetMap con el mismo nombre (exacto, contenido o parecido ≥ 0,85), municipio del INE o mismo código de subestación. Lo ambiguo no se adivina: queda sin provincia y esa provincia usa el dato de su comunidad (`red_nivel`). Cubre el 88 % de los nudos peninsulares y el 93 % de los MW otorgados; revisadas a mano 25 asignaciones dudosas, todas correctas. Red otorgada por provincia: Zaragoza 2.777 MW, Madrid 2.245, Tarragona 828, Bizkaia 742, Teruel 717, Ciudad Real 673, Toledo 649, Huesca 444, Guadalajara 442. La ficha lo muestra en «Inversión, red y mercado».
- **CAPEX con fuente (D26):** 8,7 M€/MW en todos los tipos (Turner & Townsend, *Data Centre Construction Cost Index 2025-26*: Madrid 10,0 US$/W, refrigerado por aire; 1 € ≈ 1,15 US$) y +8,5 % en el campus de IA (T&T: refrigeración líquida, +7-10 %). Contraste: EdgeMode en Mora (Toledo), 300 MW por 3.000 M€ (10 M€/MW).
- **Alquiler:** edge minorista a 155 €/kW·mes (CBRE: 180-215 US$/kW·mes para 250-500 kW en Londres; se toma el mínimo). Mayorista sin precio abierto de Madrid: con el CAPEX del sector y 120 €/kW todo salía con VAN < 0, así que se calibra con la realidad (decisión de Marc): el mínimo, a 5 €, con el que Madrid (≈46 % de los MW reales) tiene VAN > 0 → colocation 125, hiperescala 125 e IA 135 €/kW·mes (equilibrio 123,9, 122,1 y 130,1). Referencia pública: CBRE, Londres 20 MW+ hasta 145 £/kW·mes (≈168 €).
- **Edge:** deja de perder dinero: VAN ≈ 12 M€ en todas las provincias (12 «alta», 12 «media», 11 «baja», 17 descartes técnicos por latencia o filtros). Colocation: VAN de 2,8 a 8,4 M€ (antes 20-26): margen estrecho, clases sin cambios.
- **Contraste de hiperescala e IA fuera de muestra:** se suman Toledo (Meta en Talavera ~1.000 M€; EdgeMode Mora 300 MW; Box2bit de Capital Energy), Guadalajara (Nostrum GUA1, 29 MW de TI, >1.000 M€) y Ciudad Real (Solaria Puertollano, 40-200 MW). Sin tocar el peso (fijado con Aragón y Badajoz) quedan 16.º-20.º de 52 en hiperescala e IA. Test nuevo.
- **Pendiente:** regenerar las salidas de `python -m cpd.modelos` con el CAPEX nuevo (impacto socioeconómico E39-E40 usa aún 400 M€); precio mayorista de Madrid con fuente (informe de pago de CBRE o JLL) para sustituir la calibración.

## Contraste con la realidad y calibración (28/11/2026, rama `feature/calibracion-realidad`)

- **Hiperescala y campus de IA con la red otorgada (rama `feature/hiperescala-red-otorgada`):** idoneidad = 10 % red ya otorgada a grandes consumos en la comunidad (REE, log) + 90 % viabilidad técnica. Peso fijado con un criterio anunciado antes de ver el resultado: el más bajo que pone en la mitad alta las tres provincias con grandes campus anunciados y fuente pública (Zaragoza y Huesca: AWS, Blackstone, Microsoft; Badajoz: Nostrum Evergreen). Con 0,1: Zaragoza 23.º-25.º, Huesca 22.º, Badajoz 18.º de 52 (sin red otorgada, Zaragoza era 28.º-29.º). Subirlo favorece a Aragón pero hunde a Badajoz (0,6: Badajoz 27.º), así que no se fuerza. Huesca queda en «baja» por falta de parados para el pico de obra de un campus. El contraste se ve en «Qué tiene en cuenta».

- **Comparación:** España tiene 439 MW de TI en servicio (SpainDC, final de 2025); Madrid concentra unos 204 MW (≈46 %) y 31 de los 70 CPD de PeeringDB; Barcelona, 13. El score anterior salía **al revés**: correlación de Spearman con los CPD existentes de −0,48 (colocation) y −0,53 (hiperescala); las 13 provincias «alta» de colocation tenían 1 de los 70 CPD; Madrid salía descartada (0 MW de red libre).
- **Causas:** (1) los pesos premiaban frío, suelo barato y poca población; (2) el filtro de red solo miraba la capacidad libre, no la ya otorgada a proyectos en construcción; (3) los pesos no se habían contrastado nunca.
- **Calibración probada:** aprender los pesos de los 8 bloques con regresión no negativa empeoraba fuera de muestra (LOOCV −0,17; 52 provincias, mucho ruido). Lo que explica la presencia es la **demanda**: la población sola da 0,64 fuera de muestra. Mezcla validada: idoneidad = peso × demanda + (1 − peso) × viabilidad técnica; el acierto sube de 0,02 (peso 0) a 0,60 (0,7) y 0,635 (1,0); se fija **0,7** para edge y colocation (a partir de ahí mejora < 0,035 y se conservan red, agua, riesgos y costes). Hiperescala y campus de IA: peso 0 (lo deciden la red y la energía).
- **Red otorgada:** si la red libre no llega pero la comunidad tiene capacidad otorgada mayor que la potencia del CPD, es una **condición** (comprar, compartir o ampliar), no un descarte (`scoring.aplicar_filtros_detallados`, M1).
- **Resultado:** colocation **+0,56** (antes −0,48) y edge **+0,57** con los CPD existentes; colocation «alta»: Madrid, Barcelona, Valencia, Bizkaia, Sevilla, Málaga, Zaragoza…; campus de IA «alta»: A Coruña, **Badajoz** (Nostrum Evergreen, 1.900 M€) y Pontevedra, Zaragoza «media» (red otorgada); Soria «baja» en todos. En hiperescala e IA la correlación con los CPD de hoy sigue negativa (−0,53): es lo esperable, porque los CPD actuales son colocation urbanos; su referencia son los grandes proyectos anunciados. Todo se explica en la página del mapa («Qué tiene en cuenta»).

## Novedades del 28/11/2026 (rama `feature/escala-mano-obra-daltonismo`): escala, mano de obra y daltonismo

- **Revisión tras la crítica de Marc (el mapa salía verde en casi todo y Soria arriba):** el color pasaba a ser la clase financiera (tercios del VAN), pero el VAN apenas cambia entre provincias (20-25,7 M€, mismos ingresos), así que lo decidía el clima. Ahora el color es la **idoneidad**: tercios del score de viabilidad con los pesos del tipo; «Descartada» = no viable o VAN ≤ 0; y como mucho «baja» si **ningún nudo de la red de transporte de la comunidad** tiene la potencia que pide el CPD (REE, 937 nudos) o si la provincia **no tiene parados de construcción e industria** para el pico de la obra (SEPE). El VAN sigue a la vista.
- **Campus de IA (tipo Colossus, 300 MW, 2.400 M€ de infraestructura sin GPU):** referencia real de xAI (Memphis: 200.000 GPU, ~150 MW en la fase 1 y ~300 MW en la fase 2; la fase 1 costó hasta 4.000 M$ con las GPU). Más aptas: A Coruña, Pontevedra y Badajoz (nudos de más de 800 MW libres y mano de obra).
- **Aragón:** ya tiene **3.938 MW de red otorgados** a nuevos grandes consumos (la mayor cifra de España: los campus anunciados de AWS, Microsoft, Blackstone…; ~70.000 M€ anunciados según la Fundación Basilio Paraíso) y solo **87 MW libres** en su mejor nudo. Por eso se invierte allí y, a la vez, un proyecto **nuevo** de hiperescala o de IA no cabe hoy sin ampliar la red: el mapa lo descarta y la ficha lo explica. **Soria** queda en «baja»: 417 parados de construcción e industria frente a 600 (colocation) o 3.000 (IA) en el pico de la obra.

- **Tipos de CPD (escala, D26):** el mapa tiene un selector «Tipo de CPD» con **Edge** (5 MW), **Colocation** (50 MW, el CPD de referencia de siempre) e **Hiperescala** (150 MW). Cada tipo cambia la potencia, la inversión, el personal, la latencia exigida, los obreros de la obra, el peso de cada bloque y los **modelos activos** (bloque «Qué tiene en cuenta»). Mismo coste por MW (8 M€) y mismo alquiler (120 €/kW·mes) en los tres: no se inventan economías de escala (supuestos a calibrar, `config/settings.yaml`). Resultado con los datos actuales: hiperescala y colocation rentables en las 52 provincias (6 y 5 descartes técnicos por red); **edge no rentable en ninguna** (VAN ≈ −2 M€: su personal pesa mucho por MW; necesitaría alquilar más caro) y 19 descartes por la latencia de 5 ms.
- **Mano de obra (E6 ✅, E48):** fuente nueva `cpd.fuentes.mano_obra` con la capa Bronze: paro del SEPE por sector (construcción, industria, servicios; media de 12 meses, nov-2025 a oct-2026) y estudios superiores del Censo del INE (2024). El nivel educativo entra en el bloque de talento del score (cambia la viabilidad de 41 provincias; la clase de rentabilidad no cambia porque sale del VAN). La ficha dice si hay trabajadores para la obra: Madrid tiene 53,8 veces los que pide un colocation; Soria 0,7 (y 0,3 con hiperescala: 417 parados para 1.500 puestos), con aviso en los motivos.
- **Modo daltónico (I90):** botón en la cabecera. Cambia los colores del mapa, la lista y la ficha a una rampa de un solo tono azul (de claro = alta a oscuro = no rentable), validada para daltonismo; se recuerda en el navegador.
- **Aviso:** al regenerar `provincias_simuladas.json` con el código del 24/11, las provincias «No viable» ya no se pintan de rojo: la clase es solo financiera y el descarte técnico se muestra aparte (así lo diseñó la versión del 24/11; la copia anterior era del 18/11).
- **Checklist:** 104 ✅, 61 🟡, 41 ❌ de 206.

## Novedades del 27/11/2026 (rama `feature/ingenieria-datos`): clase de Data Engineering

Clase 27/11/2026 «Data Mining & Data Engineering with Python» ([[Clase_2026-11-27_Data_Engineering]], C5) añadida a la metodología y aplicada al proyecto. Filas I71-I89 de [[06_Checklist_entrega]] (16 ✅, 2 🟡, 1 ❌) y reglas R-17 a R-21 en [[04_Reglas_de_datos]].

- **Ingesta más robusta** (`src/cpd/fuentes/http.py`): reintentos con backoff exponencial y jitter (2, 4, 8… s, tope 60 s), respeto de `Retry-After` en los 429 y 503, pausa mínima segura entre hilos, una sesión HTTP por hilo, caché con TTL (`leer_cache_json(ruta, ttl_horas)`) y `en_paralelo` para peticiones independientes.
- **Aplicado a las fuentes:** NASA POWER pide las 52 provincias con 4 hilos (antes una a una); PeeringDB reutiliza su caché 7 días en vez de descargar en cada ejecución.
- **Capas Bronze / Silver / Gold** (`src/cpd/capas.py`): Bronze = `data/raw` (876 MB, 1.649 ficheros); Silver = `data/clean` y `data/curated/tablas`, ahora también en Parquet (32 tablas); Gold = `data/curated` y el almacén DuckDB. `python -m cpd.almacen` crea el esquema `gold` (capas, APIs, descargas por día, tablas, watermarks, inventario de Bronze, comparación de formatos e indicadores) y guarda el historial de watermarks en `data/almacen/historial_watermarks.csv`.
- **CSV frente a Parquet** (medido en `panel_provincia_mes`): Parquet ocupa 3,9 veces menos (0,87 MB frente a 3,38 MB) y DuckDB sobre Parquet es unas 57 veces más rápido que sobre CSV; los cuatro cálculos dan la misma media.
- **Panel «Datos» del mapa** (botón «Datos» de la cabecera, `#/datos`, junto a «Modelos»; `frontend/src/components/CatalogoDatos.tsx`): 21 fuentes y 1.303 descargas; de dónde sale cada API (dominio, endpoint, módulo, acceso y caché); descargas por fuente y por día; la base de datos DuckDB (5 esquemas, sus tablas, filas y columnas); capas; frescura por watermark; Bronze por carpeta; CSV frente a Parquet. Lee `datos.json`, que `publicar` añade a cada versión (y `python -m cpd.almacen` deja como respaldo); no calcula nada (R-21). Comprobado en escritorio y móvil.
- **Tests:** Python en verde (`tests/test_capas.py`, 7 nuevos en `tests/test_fuentes.py` y `datos.json` en `tests/test_publicar.py`) y frontend en verde (`frontend/src/data/datosApis.test.ts`).
- **Checklist:** el total del resumen estaba mal sumado (69 ✅ cuando sus filas daban 83); recalculado con un script: 100 ✅, 62 🟡, 41 ❌ de 203 (incluye los cambios de F del 24/11).
- **Pendiente:** usar el watermark para decidir qué pedir en `actualizar` (I87) e informe de calidad (I85 → I67-I69).

## Cambios de fiabilidad del 24/11/2026

- **Publicación (B2–B4, F5).** Una versión común para DuckDB, la simulación y las previsiones. La actualización crea una instantánea y verifica cobertura, claves y periodo antes de activar. Con la instantánea de octubre, el 73,7 % de la demanda CCAA–mes de los últimos 12 meses y 4 de 19 series del último mes tienen dato válido. La publicación estricta lo rechaza. La reproducción docente requiere el modo degradado.
- **Escala y simulación (A1, P1, P3, P7, P8).** El mapa indica filtros críticos pendientes y muestra el precio eléctrico de equilibrio del VAN. DuckDB incorpora contexto municipal de INE/GISCO y nudos REE con su propia granularidad. El enlace del nudo al emplazamiento queda pendiente.
- **Evaluación (B7, B10).** Presencia de CPD con CCAA completas fuera de pliegue. Para clima a diez años, diagnóstico de MAE, sesgo y cobertura por horizonte. La demanda nacional a diez años sigue siendo un backtesting histórico y el precio utiliza una evaluación retrospectiva.
- **Arranque web (B9).** Mapa y worker separados del JS inicial. Previsiones bajo demanda en la ficha. Aviso en caso de recurrir a datos de respaldo.
- **Ficha del mapa (B9, B10).** Dictamen y finanzas al inicio. Cifras de luz, red, demanda, renovables, clima, agua y operación con su ámbito real y detalle desplegable. El catálogo general se abre a la derecha con la selección del mapa activa. Comprobado con Madrid y Zaragoza en escritorio y ancho móvil.
- **Entrega (F2, F4, F5, F7–F9).** Documentación de almacenamiento, manual y guion de tres casos en las rutas enlazadas en el README. Siguen pendientes el vídeo y la restauración en un equipo limpio.

Los apartados siguientes conservan la cronología previa.

## Novedades del 17/11/2026 (rama `fix/mapa-revision`, sin commit)

- **EDA** con figuras e informe (`docs/analisis/eda_panel.md`), correlaciones de Pearson y Spearman con el score y el VAN (B5 🟡, B6 ✅).
- **Modelos entrenados y evaluados** (B7 ✅, B10 ✅): demanda eléctrica por comunidad a 1 mes (Ridge, MAPE de test 4,40 % frente a 4,88 % del mejor baseline) y a 12 meses (gana el baseline "mismo mes del año anterior"); `prob_cpd` por provincia (gana la logística con la población, ROC-AUC 0,88). Fichas en `docs/modelos/`, métricas en `docs/analisis/metricas.md`. Todo se regenera con `python -m cpd.modelos`.
- **Precio de la luz** (`docs/modelos/precio_luz.md`): ningún modelo de ML supera en validación a la media de los últimos 12 meses (MAE 23,5 €/MWh), que es lo que ya usaba el simulador; sin el precio del gas no se anticipan los cambios de régimen. Previsión para los 12 meses siguientes a octubre de 2026: 80 €/MWh (rango 45-282). **Hallazgo:** si la luz se queda como en octubre de 2026 (167 €/MWh), el VAN es negativo en las 52 provincias: el precio pesa más que la ubicación. Siguiente mejora: añadir el precio del gas (MIBGAS) o los futuros de OMIP (recomendación, no viene de clase).
- **Previsión a 1 año** (`docs/analisis/previsiones_1_anio.md`, `src/cpd/modelos/anual.py`): backtesting con 24 orígenes (48 desde el 01/12/2026), ETS, ML, **precio del gas de MIBGAS** (fuente nueva) y combinación de los 3 mejores modelos. Precio: error a 1 año de 29 €/MWh en validación frente a 42 de la media de 12 meses; previsión media de 153 €/MWh para nov-2026 a oct-2027. Demanda: 3,9 % de error en validación. Con el precio previsto, el VAN es negativo en todas las provincias. **Decisión D7 (17/11/2026):** el simulador mantiene como precio base la media de los últimos 12 meses; la previsión a 1 año se enseña como escenario (ver [[01_Objetivo_y_alcance]]).
- **Requisito de acierto (D8):** 85 % ≤ acierto < 99,9 %. Cumplen la demanda a 1 año (95,6-96,7 %), la demanda nacional a 10 años (97,3 %, P5 ✅), las reservas de agua a 1 año (85,3-86,7 %, P4 ✅) y `prob_cpd` (90,4 %). **No cumple el precio de la luz a 1 año (59-62 %)**. **Decidido (17/11/2026):** se queda como escenario orientativo, con aviso y fuera del VAN. Motivo, con cifras de la validación: ni a 1 mes vista ningún modelo pasa del 77 % (ETS), porque el precio real de esos meses va de 14 €/MWh (abril de 2024) a 133 €/MWh (febrero de 2023) (`docs/analisis/previsiones_1_anio.md`); forzar el 85 % exigiría elegir el periodo de evaluación o usar datos del futuro. Los futuros de OMIP no se usan (18/11/2026): no están en abierto y extraerlos de su web choca con sus condiciones de uso.
- **Temperatura media por provincia a 1 año** (nuevo, `anual.candidatos_temperatura`, NASA POWER desde 2015): es la variable del PUE estimado. Combinación de ETS y anomalía persistente; acierto 93,8 % en validación y 92,8 % en test (cumple D8), error de 1 °C al mes y de 0,5 °C en la media anual, que mueve el PUE unas milésimas. Intervalo en °C (aditivo). Figuras 09-10 y gráfico en la ficha del mapa. Las figuras 03-04 (error por horizonte y comparación) incluyen ahora las reservas y la temperatura, y `prob_cpd` tiene una figura nueva (matriz de confusión y probabilidad por provincia).
- **% de generación renovable por comunidad a 1 año** (nuevo, `anual.candidatos_renovables`, REData desde 2015; Ceuta fuera porque siempre es 0 %): combinación de tres ETS (dos con solo los últimos 5 años, por el auge solar). Mes a mes: 84,8 % en validación y 88,6 % en test (con el Ridge sobre anomalías y la reserva de los embalses, añadido el 18/11/2026), **no cumple D8 por 0,2 puntos** (el viento, la lluvia y el sol del mes no se pueden prever a 1 año; Cantabria, Navarra y Madrid concentran el error) y se enseña como orientativo. El % medio de 12 meses, la cifra útil para un CPD, sí cumple: 89,4 % y 92,2 %. Figuras 11-12, gráfico en la ficha (bloque Luz) y dos filas en el control de acierto.
- **Cobertura renovable y red otorgada (17/11/2026):** modelo de generación renovable por comunidad a 1 año (con la suma de tecnologías (solar, eólica, hidráulica y resto previstas por separado, 18/11/2026) el mes a mes cumple, y más con la hidráulica prevista desde los embalses: 86,2 % en validación y 88,2 % en test; total de 12 meses: 92,3 % y 93,5 %. Para el precio de la luz, el % renovable mes a mes y el riesgo sísmico se probaron mejoras con datos reales (embalses, tecnologías, horizonte de 3 años en el sísmico) sin llegar al 85 %: no se fuerzan; mes a mes orientativo) → cobertura renovable prevista = generación renovable / demanda (Extremadura 315 %, Castilla y León 241 %, Castilla-La Mancha 199 %, Aragón 170 %). Dato nuevo de REE en la ingesta: capacidad de red **otorgada** a nueva demanda y **pendiente** (Aragón es la primera de España: 3.938 MW otorgados y 3.244 MW en trámite; el nudo de Calatorao tiene 650 MW otorgados, los mismos que el campus anunciado por Blackstone). Regla fijada antes de ver el ranking: la cobertura entra en el bloque de energía y los CPD existentes y la red otorgada en el de mercado (sin cambiar pesos).
- **Suelo y conectividad (17/11/2026):** fuente nueva del Ministerio de Transportes (precio medio del suelo urbano por provincia, mediana de 4 trimestres; solo en el score, no en el CAPEX porque no es suelo industrial) y latencia al más lejano de los dos grandes nodos de internet (provincias con más IXP en PeeringDB: hoy Madrid y Barcelona). Reglas fijadas antes de ver el ranking.
- **Operación del CPD a 1 año (A3)** (`src/cpd/modelos/operacion.py`): encadena la temperatura prevista (→ PUE → consumo) y el % renovable previsto de la comunidad (→ emisiones con el mix de su comunidad), más el agua y la reserva mínima prevista del ámbito. Validación de punta a punta en 22 orígenes comunes: consumo 99,7 % (el PUE apenas cambia con la temperatura en la fórmula del simulador) y emisiones 90,6 %. Figura 14 y línea en la ficha.
- **Riesgo sísmico (P8)** (`src/cpd/modelos/sismico.py`): probabilidad de algún terremoto M ≥ 3 el año siguiente (EMSC 2015-2025, backtesting año a año). La logística mejora a los baselines (ROC-AUC 0,82); con la peligrosidad oficial de la NCSE-02 como variable acierta 74,2 % en validación y 73,1 % en test: **no cumple D8**, no se usa en el score (el año a año es aleatorio). Para P8 manda la aceleración oficial de la norma.
- **Peligrosidad sísmica oficial (17/11/2026):** norma sismorresistente NCSE-02 (BOE, anejo 1: aceleración sísmica básica de 2.615 municipios, del mapa del IGN), leída con `pypdf` (`src/cpd/fuentes/norma_sismica.py`). Por provincia, la de la capital (0,04 g si no aparece: máximo posible). Rellena el filtro sísmico (0,16 g o más → con condiciones: Granada, 0,23 g) y el bloque de riesgos del score. El modelo anual de terremotos la usa como variable, pero sigue sin llegar al 85 %.
- **Gas y tiempo para el precio de la luz (18/11/2026)** (`src/cpd/modelos/gas_tiempo.py`): el precio era el modelo más difícil (59-62 %). Se añadieron el **modelo del gas** (MIBGAS: último valor, ETS y futuros; 70,4 % / 52,3 %) y el **modelo del tiempo** a través de la generación de España por tecnología (eólica 86,6 % / 83,7 %, solar 90,9 % / 90,9 %, hidráulica 72,9 % / 85,5 %), marcados como **inestables** y solo como entradas del precio. Con ellos, un **precio estructural** (gas + cuotas de eólica, solar, hidráulica, nuclear, ciclo combinado y carbón) entra en la combinación: el precio pasa de 59,0 % a 59,7 % en validación (test 62,4 % → 61,4 %). Diagnóstico: ni con el gas y la generación reales de cada mes se pasa del 78,9 %; falta el precio del CO2 (EEX, de pago), la demanda horaria y las interconexiones. Tabla nueva `generacion_nacional_detalle` (REData) y figura 15.
- **Medio plazo: clima y agua a 10 años (A3, 18/11/2026)** (`src/cpd/modelos/medio_plazo.py`): temperatura media anual por provincia con NASA POWER mensual desde 1981 (dato nuevo: la tabla diaria empezaba en 2015), validación con orígenes 1995-2005 y test desde 2015 (2016-2025). Acierto 97,7 % / 94,8 % (error 0,34 / 0,79 °C); consumo del CPD de punta a punta 99,8 % / 99,5 %. Reserva de agua por ámbito: la **media de la década** cumple (91,1 % / 86,6 %); año a año 83,3 % / 81,9 %, orientativo. El test muestra que el modelo elegido se queda corto con el calentamiento de 2016-2025; se da un escenario de sensibilidad con la tendencia de 30 años (+0,48 °C por década → PUE 1,455 → 1,461, consumo +0,5 %). Emisiones a 10 años: no se prevén (mix desde 2015). Figura 16 y línea «A 10 años» en la ficha del mapa.
- **Impacto local (P2, 18/11/2026)** (`src/cpd/modelos/impacto_local.py`): peso previsto del CPD de referencia sobre los recursos de su comunidad (no hay consumo abierto por municipio): electricidad (consumo previsto / demanda prevista de la comunidad; validación de punta a punta 96,1 %, 20 orígenes), red (potencia máxima / capacidad de acceso libre de REE) y agua (agua del CPD / agua registrada y distribuida, INE tabla 53447, dato nuevo). Provincia mediana: 3,7 % de la electricidad (como 90.000 habitantes) y 0,10 % del agua (como 2.600): pesa la electricidad, no el agua. Ceuta y Melilla: más del 200 % (sistemas aislados). Red: Aragón usaría el 82 % de la capacidad libre (89 MW); Madrid, Navarra y Ceuta tienen 0 MW libres. Figura 17 y línea en la ficha del mapa. Cierra P2, E43 y E44.
- **Impacto socioeconómico (E39-E41, 18/11/2026)** (`src/cpd/modelos/socioeconomico.py`, `src/cpd/fuentes/ine_tio.py`): modelo input-output de Leontief tipo I con las Tablas Input-Output 2022 del INE (dato nuevo: inversa interior, producción, VAB, importaciones y empleo ETC de 65 productos) y el PIB provincial (INE, tabla 82284). Construcción: de 400 M€ de CAPEX quedan en España 295 M€ → 3.402 empleos-año, 562 M€ de producción y 217 M€ de VAB (reparto del CAPEX por productos = supuesto a calibrar en `settings.yaml`). Operación: 60 empleos directos + 217 en proveedores (×4,6) y 78 M€ de VAB al año. VAB directo / PIB provincial: de 0,01 % (Madrid) a 2,5 % (Melilla); Soria 1,5 %. Es un cálculo, no una previsión: no tiene backtesting. Figura 18 y línea en la ficha. E42 (atracción empresarial) sigue sin indicador.
- **Escenarios de demanda (P5, 18/11/2026)** (`src/cpd/modelos/escenarios.py`): la previsión a 10 años es tendencial (244 TWh en 2035) y no sabe que llegan grandes consumos. Red Eléctrica ya ha otorgado 18.535 MW de acceso a nuevos consumos y tiene 23.500 MW en trámite; usada al 80 %, la otorgada serían 130 TWh/año (la mitad de la demanda actual). Escenarios (supuestos a calibrar, sin dato abierto de realización): 25 % → 276 TWh, 50 % → 309 TWh, 100 % → 374 TWh, techo con lo pedido → 539 TWh. Aragón tiene otorgado el 243 % de su demanda. No es una previsión con acierto. Figura 19 y dato en la ficha.
- **Atracción empresarial (E42, 18/11/2026)** (`src/cpd/modelos/empresas.py`): sociedades mercantiles constituidas por provincia y mes (INE, tabla 6295, 2008-2025; dato nuevo) y su previsión a 1 año con el protocolo común (24 orígenes, 48 desde el 01/12/2026; test de un año). Elegido ETS (mejora a la combinación > 5 %). Total de 12 meses 93,4 % / 92,6 % (cumple); mes a mes 87,9 % / 84,6 % (orientativo, como las renovables). Indicador por 10.000 habitantes, figura 20 y línea en la ficha. Con esto, todas las variables del enunciado que piden un modelo lo tienen; lo pendiente de E es de datos (fibra, 5G, logística, parcelas, calidad del agua).
- **Afinado con los días hábiles (18/11/2026)** (`src/cpd/features/calendario.py`: lunes a viernes menos festivos nacionales, con Viernes Santo): versiones «por día hábil» de los candidatos (`anual.candidatos_por_dia_habil`). En la atracción empresarial todas mejoran a su base en validación y el mes a mes pasa de 87,9 % / 84,6 % a **88,3 % / 85,4 % (cumple)**; el total anual queda en 93,0 % / 92,1 % (antes 93,4 % / 92,6 %). En la demanda eléctrica se probó y se descartó: por día hábil empeora (la electricidad se consume todos los días) y por día natural no mejora.
- **Técnicas de clase en los modelos (I51, I52, I58; 18/11/2026):** estacionariedad de la demanda de las 19 comunidades con media y desviación por año y test ADF (`src/cpd/modelos/estacionariedad.py`, figura 21): en nivel y log ninguna es estacionaria, con la diferencia estacional 3 de 19 y con la doble diferencia 19 de 19. Modelo sobre diferencias (AR(1) sobre Δ₁₂ log): 96,1 % / 95,0 %, a la par del estacional, pero no mejora la combinación de la demanda y no se usa. Winsorizing dentro de cada pliegue en `prob_cpd` (candidato `logistica_winsor`): sin cambio apreciable (log-loss 0,394 → 0,393).
- **prob_cpd afinado con las codificaciones de clase (I59, I61, I62; 18/11/2026):** candidatos nuevos con la población al cuadrado (polinómica), la frecuencia de la comunidad (frequency encoding) y la comunidad con **target encoding** dentro de cada pliegue (sin fuga). Por la regla de siempre (menor log-loss) gana el target encoding: log-loss 0,377 → 0,316, ROC-AUC 0,882 → 0,925 y acierto con umbral 90,4 % → 92,3 %. Recoge el efecto regional (las tres provincias del País Vasco tienen CPD). La ficha del modelo y la curva ROC (elegido destacado) se han actualizado; al elegir entre más candidatos con los mismos pliegues el resultado es algo optimista.
- **Precio de la luz afinado (18/11/2026):** se volvió a buscar el precio del CO2: el ICAP exige permiso previo por escrito para reutilizar sus datos y el visor de Ember está archivado → no se usa (misma regla que OMIP). Con datos abiertos que ya había: el diagnóstico con valores reales sube con la demanda (78,9 % → 80,0 %) y con las emisiones de CO2 de REE (80,2 %), no con la reserva de los embalses. Candidato nuevo `estructural_demanda` (precio estructural + log de la demanda nacional prevista con ETS desde su último dato): por la regla de la validación entra en la combinación y el precio pasa a **61,7 % en validación** (antes 59,7 %) y **57,1 % en test** (antes 61,4 %; se dice tal cual). Se añade el acierto de la **media de 12 meses** (la que pesaría en el VAN): 70,5 % / 68,0 %. Sigue orientativo y fuera del VAN.
- **Afinado del 18/11/2026:** `prob_cpd` con datos nuevos (PIB provincial del INE; población + renta): mejora el log-loss (0,377 → 0,342) y el ROC (0,882 → 0,897) pero baja el acierto con umbral de 90,4 % a 84,6 %; con 52 provincias son 2-3 provincias de diferencia: no es mejora clara, se mantiene «solo población». Informe socioeconómico con los nombres de los productos en el reparto del CAPEX.
- **Comprobación externa: Aragón.** Aragón acumula unos 70.000 M€ de inversión anunciada en centros de datos (noticias, no es un dato del modelo). Con cada dato real nuevo Aragón sube en el score: Teruel 14.º → 13.º → 11.º, Huesca 39.º → 30.º → 22.º, Zaragoza 46.º → 35.º → 32.º. No llega arriba: Castilla y León le gana en clima (PUE), suelo (León 52 €/m², Zaragoza 140), cobertura renovable (241 % frente a 170 %) y red libre (10.299 MW frente a 89). No se fuerza. Datos reales que aún faltan: agua concedida, tramitación autonómica, suelo industrial y rutas reales de fibra.
- **Mapa:** muestra `prob_cpd`, la demanda de la comunidad y la nacional a 10 años, las reservas del ámbito, el VAN con distintos precios de la luz y gráficos de las previsiones con su acierto (interactivos: línea vertical y recuadro con el valor del mes al pasar el ratón, tocar o usar las flechas; tabla «Ver los datos»; real en azul y previsión en magenta, colores comprobados para daltonismo); las figuras del informe de previsiones usan el mismo estilo y ya no tienen doble eje (precio de la luz y gas en dos paneles); la clase roja se llama «No viable» y su icono es «sin cobertura» (barras vacías y un distintivo rojo con ×, se distingue sin color); la ficha tiene el gráfico de la temperatura prevista de la provincia; aviso de que el VAN de las viables solo varía entre 20,3 y 25,7 M€; recuadro de Canarias sin tapar Huelva ni Cádiz en pantallas estrechas.
- **Hallazgos:** (1) REData publica la demanda de jul-ago de 2026 sin el saldo de intercambios (su "demanda" es solo la generación: Madrid 123 GWh, Cantabria negativa). **Corregido en el curado:** `cpd.fuentes.calidad` la deja en NaN con registro en `data/curated/calidad_demanda_ccaa.csv`, y la demanda de un año se vuelve a pedir durante 12 meses, así que las correcciones de REData entrarán solas; (2) el VAN simulado depende casi solo de la temperatura (Spearman −0,99) y va en sentido contrario al número real de CPD: revisar el simulador.

## Resumen en una frase (auditoría del 14/11/2026)

El equipo tiene una **ingesta amplia y bien documentada, un almacén DuckDB, un simulador con tests y dos interfaces**,
pero **no tiene análisis exploratorio, ni correlaciones, ni modelos de Machine Learning evaluados, ni informes, ni vídeo ni manuales**,
y los pocos datos demo que siguen en la aplicación pueden confundirse con datos reales.

## Qué está hecho (✅)

| Área | Evidencia | Comentario |
|---|---|---|
| Ingesta de 12+ fuentes oficiales y abiertas | `src/ingesta/01…04`, `src/cpd/fuentes/*.py` (52 provincias por API) | Fallos de una fuente no paran el resto |
| Registro y hash de descargas | `data/raw/_registro_descargas.csv`, `docs/datos/manifiesto_raw_2026-11-09.csv` (472 ficheros) | Trazabilidad real |
| Tabla maestra provincia × mes | `data/curated/panel_provincia_mes.csv` (51 columnas), `.parquet` | Con diccionario `diccionario_panel_provincia_mes.csv` |
| Tabla de provincias actuales | `data/curated/provincias_actual.csv` (66 columnas) | Con tiempo real |
| Almacén DuckDB | `src/cpd/almacen.py`, `data/almacen/p3_cpd.duckdb` | Esquemas `fuentes`, `dw`, `meta` |
| Simulador de viabilidad | `src/cpd/simulator.py` (energía, agua, OPEX, CO2, latencia, VAN, ROI, payback) | Con tests |
| Filtros, sub-scores, score global y escenarios | `src/cpd/scoring.py` | Con tests |
| Tests automáticos | `tests/` (≈100 funciones `test_`; 105 casos según el encargo), frontend `vitest` (7) | Hay que volver a ejecutarlos antes de la entrega |
| Mapa web por provincias | `frontend/` (Vite + React + MapLibre) | Colores por rentabilidad |
| Aplicación Streamlit | `app/streamlit_app.py` (6 pestañas) | Usa datos demo |
| Configuración central | `config/settings.yaml` | Umbrales "a calibrar" |

## Qué está parcial (🟡)

| Área | Qué falta exactamente |
|---|---|
| Informe de origen de datos | `docs/datos/README.md` es borrador; falta la lista de todas las fuentes del enunciado y sus licencias |
| Limpieza y validación | Criterio de NaN en `curado.py`; falta informe de calidad, atípicos y política de imputación |
| Modelado de datos | Dimensiones y vista de hechos en DuckDB; falta documento, diagrama y granularidad declarada |
| Previsión | Validada a 1 año (48 orígenes; significancia frente a la referencia). A 10 años no hay modelo: ninguno superaba a «no cambia» y se quitaron el 12/12/2026; la demanda a 10 años son escenarios (A3) |
| Simulador | Faltan parámetros del CPD: superficie, salas, racks, servidores, almacenamiento PB, TFLOPS, tráfico Gbps, operadores; tier solo informativo |
| Escenarios y dashboards | Datos demo sintéticos en la app; sin manual de usuario |
| Variables territoriales | Muchas variables del brief no están en el panel (densidad, envejecimiento, nivel educativo, distancia a autopistas/puertos/aeropuertos, fibra, 5G…) |
| Escalado | Normalización min-max solo para sub-scores; falta escalado para modelos sin fuga |
| Código comentado | Hay docstrings; falta auditar que todas las funciones principales estén documentadas |
| Enumeraciones | Sin `enum` (ni en `src/`, `app/` ni `tests/`) |

## Qué falta (❌)

- ~~Análisis exploratorio, correlaciones, modelos ML, métricas y features~~: hechos el 17/11/2026 (ver novedades). Falta el notebook de EDA.
- **Informes:** análisis de datos, cuadro de mandos, visualización.
- **Manual de usuario**, **vídeo** con casos de uso.
- **Fuentes del enunciado no integradas:** AEMET (solo como variable de entorno), Confederaciones Hidrográficas, CNMC, Secretaría de Estado de Telecomunicaciones.
- **Roles y ramas** del equipo documentados; ninguna asignación de responsables.
- **`CLAUDE.md`, `AGENTS.md`, plantillas de PR e issue**: se crean con esta metodología (pendiente de revisión).

## Riesgos principales (ordenados por gravedad)

| # | Riesgo | Impacto | Mitigación propuesta |
|---|---|---|---|
| R1 | ~~No hay modelos ML evaluados~~ **Cerrado el 17/11/2026** | — | Mantener `python -m cpd.modelos` en verde y repetir tras cada actualización de datos |
| R2 | **Datos demo sintéticos** pueden confundirse con datos reales en la app o en el vídeo | Credibilidad y ética; R-1 | Etiqueta visible "DEMO sintético" en toda vista con datos demo; retirar demo de la entrega o usarlo solo como ejemplo |
| R3 | **Granularidad distinta a la del enunciado** (provincia frente a municipio) | Discrepancia con "cualquier municipio" | Decidir D1 en la semana 1 y redactar la justificación |
| R4 | **Fuentes sin integrar** (AEMET, CCHH, CNMC) | Pérdida de puntos en B1 y en variables | Integrar al menos una fuente de cada bloque o justificar la sustitución |
| R5 | **Sin informes escritos** (análisis, visualización, cuadro de mandos) | Tres entregables incompletos | Plantillas de [[08_Plantillas]] y calendario de escritura |
| R6 | **Vídeo y manuales al final** | Riesgo de falta de tiempo | Guion y grabación de prueba en la semana 3 |
| R7 | **Fuga de información** en previsión o en features | Resultados falsos, nota baja | Regla R-8 y auditoría de features |
| R8 | **Carga de trabajo concentrada** en una persona | Bloqueos | Reparto por roles en la semana 1 |
| R9 | **Repositorio público** con `.venv`, claves o datos grandes | Filtración o repo pesado | Revisar `.gitignore` y buscar claves antes de cada push |
| R10 | **Entorno de Windows** (rutas, PowerShell, encoding) | Scripts que fallan en otros equipos | Probar el manual de instalación en un equipo limpio |

## Las 8 faltas más importantes por prioridad

1. ~~Modelos frente al baseline, EDA, métricas y validación temporal~~ (hecho el 17/11/2026). La demanda a 10 años (P5) se responde con escenarios. Queda el **notebook de EDA** (B5).
2. **Revisar el simulador**, que hoy solo distingue provincias por el clima (la demanda errónea de REData ya se filtra en el curado).
3. **Informe de análisis final** que integre `eda_panel.md` y `metricas.md` (F3).
4. **Informe de origen y calidad** con todas las fuentes, licencias, nulos y atípicos (F1, B3; fases 1-2).
5. **Vídeo con al menos tres casos de uso** y **manual de usuario** (F7, F9, G3).
6. **Documento de almacenamiento y diagrama del esquema en estrella** (F5, B4; fase 5).
7. **Parámetros del CPD que faltan** en el simulador (D1-D4, D6, D7, D18-D20).
8. **Integrar AEMET, Confederaciones Hidrográficas y CNMC, o justificar su sustitución** (B1, E18, E25-E29).

## Plan semanal hasta el 15/12/2026

Recomendación (no viene de clase). Cada semana cierra con revisión de [[06_Checklist_entrega]].

### Semana 1 · 16 al 22 de noviembre · Organización y datos base

- Reunión de equipo: roles, decisiones D1 a D6 aceptadas, base de ramas `main` (decisión sobre `develop`).
- Crear `notebooks/`, plantillas en `.github/` y `docs/` (ya propuestas).
- Informe de origen de datos completo (F1) y diccionario de todas las columnas.
- Auditar la etiqueta de datos demo en la app (R2).
- Primer EDA: histogramas y box plots del panel (B5 inicio).

### Semana 2 · 23 al 29 de noviembre · Calidad, correlación y modelado de datos

- Informe de calidad: nulos, duplicados, atípicos y decisiones (B3).
- Matriz de correlación Pearson y Spearman; pair plot; frase de causalidad en cada conclusión (B6, I20-I24).
- Esquema en estrella documentado y diagrama (F5, B4).
- Enums para tipo de refrigeración y tier (I9).
- Integrar AEMET o documentar sustitución (B1, R4).

### Semana 3 · 30 de noviembre al 6 de diciembre · Modelos y métricas

- Features: lags, diferencias, logaritmos y ventanas (I49-I53).
- Validación temporal y tres baselines (I30, I29).
- Al menos un modelo ML frente al baseline; model card (B7, B10).
- Métricas MAE, RMSE y backtesting; tabla de resultados (I33, I32).
- Parámetros del CPD que faltan en el simulador (D1-D4, D6, D7, D18-D20).
- Guion del vídeo y primera grabación de prueba (F7).

### Semana 4 · 7 al 13 de diciembre · Informes, manuales y vídeo

- Informes de análisis, visualización y cuadro de mandos (F2-F4).
- Manual de instalación probado en un equipo limpio (F8).
- Manual de usuario con capturas (F9).
- Auditoría de comentarios en funciones principales (F6) y revisión de código (G2).
- Vídeo final con al menos tres casos de uso (F7, G3).

### Semana final · 14 y 15 de diciembre · Cierre

- Lunes 14: checklist completa, tests en verde, etiqueta de entrega. Sin funcionalidades nuevas.
- Martes 15: subir a Moodle antes de la hora límite (no esperar al último minuto).

## Cómo se actualiza este documento

Cada semana, el responsable de la checklist cambia la fecha de "actualizado", resume en tres líneas lo hecho y lo pendiente, y
marca los riesgos que se han cerrado o han aparecido.
