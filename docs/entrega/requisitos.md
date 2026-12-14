# Requisitos del prototipo · G1

Entregable de documentación (rúbrica, nivel 6: «descripción exhaustiva, detallada y profesional de todos los requisitos funcionales y no funcionales y del prototipo»). Ver [[06_Checklist_entrega]] (G1) y [[01_Objetivo_y_alcance]].

Estado verificado el 30/11/2026 sobre la rama `feature/explicacion-modelos`, con cambios sin commit de otro autor. Las rutas son relativas a la raíz `p3-cpd/`.

**Leyenda de estado:** *Cumplido* = hay evidencia verificable en el repositorio. *Parcial* = existe algo, pero falta una parte del requisito o no está validada. *Pendiente* = no hay evidencia en el repositorio.

**Fuentes de los requisitos:**
- Enunciado: `C:\Users\marcm\Downloads\P3 Enunciado.pdf` (12 páginas). Se cita como «p. N» según la paginación del PDF.
- Las preguntas P1 a P8 no van numeradas en el enunciado. La numeración sigue el orden de aparición en la página 3, igual que en [[01_Objetivo_y_alcance]].

---

## 1. Requisitos funcionales

### 1.1 Objetivo general (enunciado, p. 2)

| ID | Requisito | Estado | Evidencia | Pendiente |
|---|---|---|---|---|
| RF-G1 | Plataforma Big Data que analice y prediga la viabilidad de instalar un CPD en cualquier municipio español (A1) | Parcial | `src/cpd/`, `app/streamlit_app.py`, `frontend/`. El panel real está a nivel provincial (52 provincias). El nivel municipal solo tiene datos demo sintéticos (`data/demo/municipios_demo.csv`). | Decisión D1 de [[01_Objetivo_y_alcance]] (granularidad). |
| RF-G2 | Puntuación global de viabilidad (A2) | Parcial | `src/cpd/scoring.py` (`calcular_score_global`), pesos en `config/settings.yaml`. | Calibrar pesos y umbrales (checklist A2). |
| RF-G3 | Previsiones a corto y medio plazo sobre la sostenibilidad operativa del CPD (A3) | Parcial | Corto plazo: `src/cpd/modelos/operacion.py` (PUE, consumo, emisiones, agua a 1 año por provincia; `docs/analisis/previsiones_1_anio.md`). Medio plazo: escenarios de demanda a 10 años (`src/cpd/modelos/escenarios.py`), sin acierto medido. | Los modelos a 10 años se quitaron el 12/12/2026: no superaban a «no cambia» ([selección de modelos](../analisis/seleccion_modelos.md)). |

### 1.2 Objetivos específicos (enunciado, p. 2-3)

| ID | Objetivo del enunciado | Estado | Evidencia | Pendiente |
|---|---|---|---|---|
| RF-OE1 | Identificar y recopilar fuentes de datos relevantes (obj. 1) | Parcial | `docs/datos/README.md`, `docs/datos/tablas_api.md`, `docs/datos/fuentes_tiempo_real.md`, `src/cpd/fuentes/`. Integradas: INE, REE, MITECO, WRI, NASA POWER, Open-Meteo, OMIE, SEPE, OSM, PeeringDB, EMSC, Natura 2000. | AEMET, Confederaciones Hidrográficas y CNMC no integradas (D2 de [[01_Objetivo_y_alcance]]). |
| RF-OE2 | Diseñar procesos ETL para integrar datos heterogéneos (obj. 2) | Parcial | `src/ingesta/` (scripts 01 a 04), `src/cpd/fuentes/actualizar.py`, `src/cpd/etl/ree.py`. | Publicación versionada: `src/cpd/publicar.py` y `tests/test_publicar.py`. Ver RNF-R2. |
| RF-OE3 | Limpiar, transformar y validar los datos (obj. 3) | Parcial | `src/cpd/fuentes/curado.py`, `src/cpd/fuentes/calidad.py`, `src/cpd/fuentes/validacion.py`, `tests/test_datos_nuevos.py`, `tests/test_fuentes.py`. | Informe de calidad por fuente (checklist B3). |
| RF-OE4 | Diseñar un Data Lake y un Data Warehouse (obj. 4) | Parcial | Capa raw en `data/raw/` (no versionada). DuckDB en `data/almacen/p3_cpd.duckdb`, código en `src/cpd/almacen.py`, documento en `docs/datos/almacenamiento.md`. | Completar el esquema en estrella y su documentación (checklist B4 y D5). |
| RF-OE5 | Análisis exploratorio de datos (obj. 5) | Parcial | `src/cpd/modelos/eda.py`, informe `docs/analisis/eda_panel.md`. | Notebook `notebooks/01_eda_panel.ipynb` que llame a `cpd.modelos.eda` (D4). El directorio no existe todavía. |
| RF-OE6 | Detectar correlaciones entre variables territoriales y la viabilidad (obj. 6) | Cumplido | `docs/analisis/eda_panel.md` §5 y `src/cpd/modelos/eda.py`: Pearson y Spearman frente al número de CPD, al score y al VAN simulados. | — |
| RF-OE7 | Modelos predictivos con Machine Learning (obj. 7) | Cumplido | `src/cpd/modelos/anual.py`, `src/cpd/modelos/cpd_municipal.py`, `docs/analisis/metricas.md`, `docs/modelos/demanda_ccaa.md`, `docs/modelos/cpd_municipal.md`, `docs/modelos/precio_luz.md`, `docs/modelos/sismico.md`. Evaluación frente a baselines y, en el municipal, con 33 CPD reales. | Ocho modelos y uno más que se enseña solo para comparar; por qué estos y no otros, en [selección de modelos](../analisis/seleccion_modelos.md). |
| RF-OE8 | Simulador que evalúe distintos escenarios (obj. 8) | Parcial | `src/cpd/simulator.py`, `src/cpd/scoring.py` (`preparar_escenario`), simulador en `app/streamlit_app.py`, escenarios de precio en `frontend/scripts/simular_provincias.py`. Tipos de CPD en `config/settings.yaml`. | Auditoría de filtros, punto de equilibrio y más escenarios (checklist B8). |
| RF-OE9 | Dashboards interactivos para la toma de decisiones (obj. 9) | Parcial | Streamlit con 6 pestañas (`app/streamlit_app.py`). Mapa web en `frontend/` (`frontend/src/components/Ranking.tsx`, `Ficha.tsx`, `TipoCpd.tsx`, `FichasModelos.tsx`). | Decidir el cuadro de mandos oficial (D6) y validar con un usuario (checklist B9). |
| RF-OE10 | Predicciones de evolución futura con series temporales (obj. 10) | Cumplido | `src/cpd/modelos/anual.py` (previsión a 1 año con backtesting de 48 orígenes), `docs/analisis/previsiones_1_anio.md`. Serie en `frontend/public/data/previsiones.json`. | Limitaciones por serie en el informe (checklist B10). |

### 1.3 Preguntas que debe responder el simulador (enunciado, p. 3)

| ID | Pregunta | Estado | Evidencia | Limitación o pendiente |
|---|---|---|---|---|
| RF-P1 | ¿Qué municipios son los más adecuados? | Parcial | `src/cpd/scoring.py` (`evaluar`, ranking). El ranking del mapa es por provincia (`frontend/src/components/Ranking.tsx`). `src/cpd/modelos/cpd_municipal.py` ordena los 8.132 municipios por los CPD que se esperan. | La viabilidad (red, suelo y agua) sigue siendo provincial. |
| RF-P2 | ¿Qué impacto tendrá el CPD sobre los recursos locales? | Cumplido | `src/cpd/impacto_local.py`: consumo del CPD sobre la demanda real de su comunidad en los últimos 12 meses, potencia sobre la capacidad de acceso libre de REE, agua sobre el agua distribuida de su comunidad (INE, tabla 53447). Ficha en el mapa. Test: `tests/test_modelos.py`. | Escala de comunidad autónoma: no hay consumo eléctrico ni de agua municipal abierto. |
| RF-P3 | ¿Existe suficiente disponibilidad energética? | Parcial | `src/cpd/fuentes/red_provincia.py` (nudos de REE asignados a provincias, `tests/test_red_provincia.py`), campos `capacidad_acceso_disponible_mw`, `capacidad_demanda_otorgada_mw`, `capacidad_demanda_pendiente_mw` en `frontend/public/data/provincias_simuladas.json`. | Sin modelo de disponibilidad municipal. 12 % de los nudos sin provincia (checklist E9). |
| RF-P4 | ¿Existe riesgo hídrico? | Cumplido | Campos `estres_hidrico`, `reserva_hidrica_pct` y `indice_sequia_12m` (panel); `src/cpd/modelos/anual.py` (reserva a 1 año por ámbito, acierto 83,7 % en test); `docs/analisis/previsiones_1_anio.md`. | El índice de sequía es una suma de 12 meses, no el SPI oficial (E17). |
| RF-P5 | ¿Cómo evolucionará la demanda eléctrica en 10 años? | Cumplido | `src/cpd/modelos/escenarios.py`: demanda del último año completo (256,3 TWh) más la red otorgada (18.535 MW) y pendiente (23.500 MW) en `escenarios_demanda`. | Es un cálculo de escenarios, no una previsión: el modelo a 10 años no superaba a «no cambia» ([selección de modelos](../analisis/seleccion_modelos.md)). |
| RF-P6 | ¿Cuál será el coste operativo esperado? | Cumplido | `src/cpd/simulator.py` (`opex_eur`, `desglose_opex`), `tests/test_simulator.py`. Campo `opex_eur_anual` en `provincias_simuladas.json`. | Parámetros a calibrar y documentar (checklist P6). |
| RF-P7 | ¿Cuál será el retorno de inversión estimado? | Cumplido | `src/cpd/simulator.py` (`van`, `roi`, `payback_anos`), `tests/test_simulator.py`. Sensibilidad al precio de la luz en `frontend/src/components/Ficha.tsx` (`SensibilidadPrecio`). | Supuestos comerciales a documentar (checklist P7). |
| RF-P8 | ¿Qué zonas presentan menor riesgo regulatorio o ambiental? | Parcial | `src/cpd/scoring.py` (`aplicar_filtros`: Natura 2000, inundación, sísmico). Peligrosidad sísmica NCSE-02 en `src/cpd/fuentes/norma_sismica.py`. | Fuente y verificación de las zonas inundables (E37). Filtros en estado «Pendiente de verificar» en todas las provincias del panel. |

### 1.4 Variables del CPD (enunciado, p. 2-4)

Recuento según la sección D de [[06_Checklist_entrega]] (26 variables): 14 cumplidas, 3 parciales y 9 pendientes.

| Estado | Variables |
|---|---|
| Cumplido | Potencia TI (D5), consumo anual (D9), potencia máxima (D10), PUE (D11), % renovable (D12), agua por día (D15), tipo de refrigeración (D16), WUE (D17), latencia (D21), inversión (D22), OPEX (D23), vida útil (D24), personal (D25), tipo de CPD (D26). Ficheros: `src/cpd/simulator.py` (`CPDParams`). |
| Parcial | Tier I-IV (D8, solo informativo), producción fotovoltaica (D13) y eólica (D14), que son una sola cifra (`autoproduccion_mwh`). |
| Pendiente | Superficie construida (D1), salas técnicas (D2), racks (D3), servidores (D4), almacenamiento en PB (D6), TFLOPS (D7), tráfico medio y pico en Gbps (D18, D19), número de operadores (D20). |

### 1.5 Variables del entorno territorial (enunciado, p. 4-8)

Recuento según la sección E de [[06_Checklist_entrega]] (48 variables): 17 cumplidas, 20 parciales y 11 pendientes. Las pendientes son: calidad del agua (E18), fibra óptica (E25), troncales (E26), 5G (E29), distancias a autopistas, puertos y aeropuertos (E30 a E32), accesibilidad logística (E33), disponibilidad de parcelas (E35), calificación urbanística (E36) y ocupación del suelo (E47).

Las cumplidas incluyen, entre otras, población (E1), nivel educativo (E6), mano de obra (E48, `src/cpd/fuentes/mano_obra.py`), % renovables (E12), temperatura media (E19), humedad (E21), días de calor extremo (E22), viento (E23), horas de free cooling (E24, que cubre la justificación del enunciado de p. 6), estrés hídrico WRI (E16), riesgo sísmico NCSE-02 (E38), empleo y inversión inducida por input-output (E39, E40), atracción empresarial (E42) e impacto local (E43 a E45).

---

## 2. Requisitos no funcionales

Para cada requisito se indica cómo se ha medido o comprobado. Las mediciones son de esta revisión (30/11/2026, Windows 11, `.venv` del proyecto). Los umbrales marcados como «recomendación (no viene de clase)» no proceden del enunciado ni de las clases: los propone este documento para poder juzgar el resultado.

### 2.1 Rendimiento

| ID | Requisito | Medición o evidencia | Estado |
|---|---|---|---|
| RNF-P1 | El frontend debe compilarse con `npm --prefix frontend run build` sin errores. | Medido: compilación con código de salida 0 y 4 s de tiempo de pared (el paso de Vite indica 506 ms). Registro en `frontend/` (salida de `npm run build`). | Cumplido |
| RNF-P2 | Tamaño del build de producción. | Medido en `frontend/dist`: 99 ficheros, 14,66 MB en total. De ellos, `data/` (JSON y GeoJSON) ocupa 12,30 MB; los assets JS 1,45 MB sin comprimir; el CSS 0,10 MB. El chunk más grande es `MapaEspana-*.js`, de 1.088,83 kB (298,01 kB con gzip). `index-*.js` pesa 327,99 kB (100,83 kB con gzip). | Medido. Sin umbral definido. Recomendación (no viene de clase): que el JS inicial de la app sea menor de 500 kB con gzip. Hoy el chunk del mapa supera ese valor (298 kB con gzip, dentro de lo razonable), pero conviene vigilarlo. |
| RNF-P3 | Tiempo de la batería de tests. | Medido: `python -m pytest -q` da **221 pasados en 22,25 s** (24 s de pared). `npm test` (Vitest) da **41 pasados en 8 ficheros**, con 358 ms de duración de la ejecución (2 s de pared). Todos los tests pasan. | Cumplido |
| RNF-P4 | Tiempo de carga de la página y rendimiento en navegador (LCP, INP). | No medido en esta revisión. El panel carga 12,3 MB de datos estáticos (`frontend/dist/data/`), por lo que es el punto a vigilar. | Pendiente |

**Nota sobre el recuento de tests.** La sección G2 de [[06_Checklist_entrega]] cita «105 tests pytest y 7 vitest (según el encargo)». La medición de hoy da 221 y 41. El documento de la checklist debe actualizarse; no se ha modificado en esta revisión.

### 2.2 Seguridad

| ID | Requisito | Medición o evidencia | Estado |
|---|---|---|---|
| RNF-S1 | No hay claves, tokens ni contraseñas en el repositorio. | Comprobado con una búsqueda por patrones (clave, token, secreto, contraseña con valor de 12 o más caracteres) en `.py`, `.ts`, `.tsx`, `.yaml`, `.json` y `.md`: sin coincidencias. `git ls-files` lista solo `.env.example` entre los ficheros de entorno. | Cumplido (la búsqueda por patrones no sustituye a un escáner de secretos) |
| RNF-S2 | Ficheros de secretos fuera de git. | `.gitignore` incluye `.env` y `.streamlit/secrets.toml`. `.env.example` tiene `AEMET_API_KEY=` y `ESIOS_TOKEN=` vacíos. | Cumplido |
| RNF-S3 | Pautas de uso de datos y publicación. | `CLAUDE.md` prohíbe subir `.env`, datos raw grandes ni `.venv/`. `docs/metodologia/04_Reglas_de_datos.md`. | Cumplido |
| RNF-S4 | Revisión de la carpeta `.claude/` antes de cualquier commit. | `git status` muestra `.claude/` como no rastreada, y contiene worktrees con su propio `.git`. | Pendiente (decidir qué se versiona) |
| RNF-S5 | Seguridad del código de la aplicación web (XSS, inyección). | No hay prueba de seguridad ni revisión de código de este tipo en el repositorio. El frontend no usa servidor propio (es estático). | Pendiente |

### 2.3 Usabilidad

| ID | Requisito | Evidencia | Estado |
|---|---|---|---|
| RNF-U1 | El usuario entiende qué mide cada indicador y a qué escala. | `docs/entrega/cuadro-de-mandos.md` (sección «Lectura del mapa»): cada indicador declara su escala (nacional, CCAA, ámbito o provincia). Ficha con las unidades y el periodo de cada serie. Glosario en `Manual/2_Manual_de_uso.md`. | Cumplido |
| RNF-U2 | Flujo de uso documentado paso a paso. | `Manual/2_Manual_de_uso.md`: recorrido en seis pasos, pantallas numeradas y un ejemplo completo; `Manual/3_Guia_rapida.md` (una página). | Cumplido |
| RNF-U3 | Validación con un usuario real. | Checklist B9 y F9: «queda validar con un usuario» / «queda revisar con un usuario». | Pendiente |
| RNF-U4 | Mapa legible en móvil. | `frontend/DESIGN.md`, `frontend/PRODUCT.md`, capturas en `frontend/.impeccable/review/` (`mobile.png`, `mobile-ficha.png`, `mobile-provincia.png`). Checklist F4: «revisar en móvil y adjuntar capturas». | Parcial |

### 2.4 Accesibilidad

| ID | Requisito | Evidencia | Estado |
|---|---|---|---|
| RNF-A1 | Los controles tienen nombre accesible. | Atributos ARIA en el frontend: 25 `aria-labelledby`, 18 `aria-label`, 2 `aria-pressed` y los `aria-value*` de las barras (recuento con `rg` en `frontend/src`). Por ejemplo, el selector de tipo de CPD es un `role="radiogroup"` con `aria-label="Tipo de CPD"` en `frontend/src/components/TipoCpd.tsx`. | Parcial (falta probarlo con lector de pantalla) |
| RNF-A2 | El color no es el único medio para leer el mapa. | El ranking muestra la clase con texto e iconos (`frontend/src/components/Ranking.tsx`, `IconoClase.tsx`). La barra de reparto lleva `role="img"` y un `aria-label` con el recuento por clase. | Cumplido |
| RNF-A3 | Modo para daltonismo. | Opción en `frontend/src/App.tsx`, `frontend/src/components/Franja.tsx`, `frontend/src/components/MapaEspana.tsx` y `frontend/src/model/colores.ts` (checklist B9). | Parcial (no hay prueba de contraste) |
| RNF-A4 | Teclado. | Tecla `Esc` para volver a la vista nacional (`frontend/src/components/Ficha.tsx`, `<kbd>Esc</kbd>`). | Parcial (no hay auditoría de teclado) |
| RNF-A5 | Auditoría de accesibilidad con herramienta (axe, WAVE o Lighthouse) y prueba con lector de pantalla. | No hay informe en el repositorio. | Pendiente |

### 2.5 Mantenibilidad

| ID | Requisito | Evidencia | Estado |
|---|---|---|---|
| RNF-M1 | Tests automáticos de los módulos principales. | 221 tests pytest (`tests/`) y 41 Vitest (`frontend/src/**/*.test.ts`). Los pasos de CI están en `.github/workflows/validacion.yml`. | Cumplido |
| RNF-M2 | Código comentado en las funciones principales (entregable de código fuente). | La sección F6 de [[06_Checklist_entrega]] lo marca como parcial: «comentarios por función sin verificar». No se ha auditado en esta revisión. | Parcial |
| RNF-M3 | Organización del repositorio y convenciones. | `CLAUDE.md` y `AGENTS.md`, `docs/metodologia/05_Reglas_de_codigo_y_git.md`, estructura `src/cpd/` por dominios (`fuentes/`, `modelos/`, `etl/`, `features/`). | Cumplido |
| RNF-M4 | Análisis estático (lint y tipos) sin errores. | La checklist G2 indica «lint, tipos, enum, docstrings» como pendientes. No hay configuración de linter verificada en esta revisión. | Pendiente |
| RNF-M5 | Tipos cerrados para los valores de configuración (tipo de refrigeración, tier). | `CPDParams.tipo_refrigeracion` y `tier` son cadenas libres (checklist D16 e I9). | Pendiente |

### 2.6 Portabilidad

| ID | Requisito | Evidencia | Estado |
|---|---|---|---|
| RNF-PO1 | Se ejecuta en Windows y en Linux. | CI en `.github/workflows/validacion.yml`: Python 3.13 en `windows-latest` (pytest) y Node 24 en `ubuntu-latest` (npm test y build). El resultado de la CI no se ha comprobado en esta revisión. | Parcial |
| RNF-PO2 | Versiones de entorno declaradas. | `pyproject.toml` exige Python `>=3.12`. `Manual/1_Manual_de_instalacion_y_despliegue.md` declara Python 3.13, Node 24 y Git 2.55 como versiones probadas. `requirements.txt` fija versiones. | Parcial (las dos versiones de Python no coinciden) |
| RNF-PO3 | Instalación en un equipo limpio. | `Manual/1_Manual_de_instalacion_y_despliegue.md`. Probado el 14/12/2026 en un clon nuevo, y en cada cambio en equipos limpios de GitHub (Windows con Python 3.13 y Ubuntu con Node 24). El camino completo desde la copia de datos también está probado en un clon nuevo del mismo equipo. Falta instalarlo en otro ordenador. | Parcial |

### 2.7 Reproducibilidad

| ID | Requisito | Evidencia | Estado |
|---|---|---|---|
| RNF-R1 | Los modelos se regeneran con un solo comando. | `python -m cpd.modelos` (`src/cpd/modelos/__main__.py`). `Manual/1_Manual_de_instalacion_y_despliegue.md` (parte 6) indica `--reentrenar` para recalcular previsiones e informes. | Cumplido (no se ha ejecutado en esta revisión, porque escribe en `data/`) |
| RNF-R2 | Publicación versionada, con rechazo si faltan datos. | `src/cpd/publicar.py`, `tests/test_publicar.py`. Versiones en `frontend/public/data/versiones/` (9 carpetas con marca de tiempo). `frontend/public/data/publicacion.json` registra `schema_version`, la versión activa, `origen_modelos`, `fecha_panel` y los avisos. | Cumplido |
| RNF-R3 | Datos de origen con manifiesto y hash. | Release `datos-2026-12-14` con el ZIP y el manifiesto de sus 662 ficheros, `scripts/crear_copia_datos.py` y `tests/test_copia_datos.py`. `scripts/descargar_datos_raw.ps1` comprueba la huella antes de descomprimir. | Cumplido (PeeringDB, EMSC y las descargas de Red Eléctrica se bajan de su origen: no se pueden redistribuir) |
| RNF-R4 | Publicación sin avisos de calidad. | La versión activa (`20261130T173050Z-84e03f9fb23f`) tiene dos avisos en `publicacion.json`: cobertura de `demanda_ccaa_mwh` de 73,7 % en 12 meses y 21,1 % en el último mes (mínimo 75 %), y previsiones importadas de una instantánea. | Parcial (aviso visible en la publicación y en el manual) |

---

## 3. Resumen

- **Funcionales (1.1 a 1.5):** de las 8 preguntas, 5 figuran como cumplidas en la checklist (P2, P4, P5, P6 y P7) y 3 como parciales (P1, P3 y P8). P4 y P5 figuran como parciales en [[01_Objetivo_y_alcance]] (ver incoherencia 1 más abajo). 
- **No funcionales (2):** el build (4 s, 14,66 MB) y los tests (221 pytest y 41 Vitest) están medidos y pasan. Siguen pendientes la prueba de carga en navegador, la auditoría de accesibilidad, la validación con usuarios y la instalación en equipo limpio.

### Incoherencias detectadas entre documentos (no corregidas aquí)

1. **Estado de P2, P4 y P5.** [[01_Objetivo_y_alcance]] los marca como 🟡 y [[06_Checklist_entrega]] (sección C) como ✅ en P2, P4 y P5. Hay que alinear las dos tablas.
2. **Recuento de tests.** La checklist (G2) cita 105 pytest y 7 vitest. La medición de hoy da 221 y 41.
3. **Versión de Python.** El manual dice 3.13 y `pyproject.toml` exige 3.12 o superior.
4. **`red_suficiente` frente a los motivos.** En `frontend/public/data/provincias_simuladas.json`, Madrid tiene `red_suficiente: true` y, en los motivos del mismo registro, «capacidad libre 0 MW < potencia total 72,6 MW». Zaragoza, en su perfil de campus de IA, tiene `red_suficiente: true` con «capacidad libre 89 MW < potencia total 441 MW». Conviene aclarar qué significa el indicador antes de presentarlo al tribunal.
5. **Estado de la evidencia F5 frente a H3.** F5 (almacenamiento, M4RA3) figura como ✅ y H3 (M4RA3) como 🟡 en la checklist.
