# Resultados de aprendizaje · H1-H9

Documento de apoyo para la evaluación. Ver [[06_Checklist_entrega]] (sección H) y [[01_Objetivo_y_alcance]].

**Advertencia principal.** El enunciado (`C:\Users\marcm\Downloads\P3 Enunciado.pdf`, 12 páginas) **no define el texto de ningún resultado de aprendizaje (RA)**. Solo aparecen los códigos: en la tabla de entregables (p. 9) y en la rúbrica (p. 11). Ninguna página de `docs/metodologia/` ni de `docs/entrega/` contiene la descripción de los RA. Por eso, en este documento, la columna «Qué exige el RA» solo recoge lo que el enunciado asocia a cada código. Si hace falta el texto oficial, hay que pedirlo al profesorado o a la guía de la asignatura. No se ha inventado.

**Dónde aparecen los códigos en el enunciado:**

| Página | Contenido | Códigos |
|---|---|---|
| p. 9 | Tabla «Contenido de la entrega»: entregable → evidencia → RA | Ver filas abajo |
| p. 11 | Rúbrica: documentación (M4RA1-M4RA4), código fuente (M4RA1-M4RA4) y **vídeo** (M1RA5, M1RA6, M2RA3, M2RA4, M2RA5) | Ver filas abajo |

**Incoherencia del enunciado sobre el vídeo.** En la tabla de entregables (p. 9), el vídeo «de sistema funcional con diversos casos de prueba» se asocia a M4RA1-M4RA4. En la rúbrica (p. 11), la fila «Vídeo del prototipo de sistema IA desarrollado» se asocia a M1RA5, M1RA6, M2RA3, M2RA4 y M2RA5. Por eso, los cinco RA de M1 y M2 solo tienen una evidencia asignada en el enunciado: el vídeo. Conviene confirmarlo con el profesorado.

---

## Resumen

| RA | Qué dice el enunciado | Evidencia en el proyecto | Qué falta | Estado según checklist |
|---|---|---|---|---|
| M4RA1 | Solo el código. Asociado a: informe de origen de datos (p. 9), código (p. 9 y p. 11), vídeo (p. 9), manual de instalación (p. 9) | Ingesta y fuentes (`src/ingesta/`, `src/cpd/fuentes/`), documentación de datos (`docs/datos/`), manifiesto (`docs/datos/manifiesto_raw_2026-11-09.csv`) | Informe de origen de datos completo (F1), restaurar el manual en un equipo limpio (F8) | Parcial (H1) |
| M4RA2 | Solo el código. Asociado a: informe de cuadro de mandos, informe de análisis (p. 9), manual de usuario (p. 9), documentación y código | `docs/entrega/cuadro-de-mandos.md`, `docs/analisis/eda_panel.md`, `docs/analisis/metricas.md`, `docs/entrega/manual.md` | Informe de cuadro de mandos (F2) e informe de análisis integrado (F3) en su forma final; revisión del manual con un usuario (F9) | Pendiente (H2) |
| M4RA3 | Solo el código. Asociado a: documentación del sistema de gestión y almacenamiento (p. 9), manual de instalación (p. 9), documentación (p. 11) | `src/cpd/almacen.py`, `docs/datos/almacenamiento.md`, `data/almacen/p3_cpd.duckdb`, diccionarios en `data/curated/` | Completar el esquema en estrella y su documentación (B4, D5 de la checklist) | Parcial (H3). La checklist marca F5 como ✅ y H3 como 🟡: incoherente. |
| M4RA4 | Solo el código. Asociado a: informe de visualización (p. 9), manual de usuario (p. 9), código y documentación (p. 11) | `frontend/` (mapa, `Ranking.tsx`, `Ficha.tsx`, `FichasModelos.tsx`), `docs/entrega/cuadro-de-mandos.md`, `docs/entrega/manual.md` | Informe de visualización de datos (F4) como documento aparte, y capturas | Pendiente (H4) |
| M1RA5 | Solo el código. Asociado únicamente al vídeo (rúbrica p. 11) | Sin evidencia específica identificada | Confirmar el texto del RA. Preparar casos del vídeo que lo muestren (ver F7 y G3) | Pendiente (H5) |
| M1RA6 | Solo el código. Asociado únicamente al vídeo (rúbrica p. 11) | Sin evidencia específica identificada | Igual que M1RA5 | Pendiente (H6) |
| M2RA3 | Solo el código. Asociado únicamente al vídeo (rúbrica p. 11) | Sin evidencia específica identificada | Igual que M1RA5 | Pendiente (H7) |
| M2RA4 | Solo el código. Asociado únicamente al vídeo (rúbrica p. 11) | Sin evidencia específica identificada | Igual que M1RA5 | Pendiente (H8) |
| M2RA5 | Solo el código. Asociado únicamente al vídeo (rúbrica p. 11) | Sin evidencia específica identificada | Igual que M1RA5 | Pendiente (H9) |

---

## Detalle por resultado de aprendizaje

### M4RA1

- **Texto del RA:** no aparece en el enunciado.
- **Qué exige según el enunciado:** las evidencias que lo afectan son el informe de origen de datos, el código fuente, el vídeo y el manual de instalación y despliegue (enunciado, p. 9). La rúbrica lo evalúa en documentación, código fuente y vídeo (p. 11).
- **Evidencia en el proyecto:**
  - `src/ingesta/` (scripts 01 a 04), `src/cpd/fuentes/actualizar.py`, `src/cpd/etl/ree.py`, `src/cpd/fuentes/curado.py`, `src/cpd/fuentes/calidad.py`, `src/cpd/fuentes/validacion.py`.
  - `docs/datos/README.md` (informe de origen, borrador), `docs/datos/tablas_api.md`, `docs/datos/fuentes_tiempo_real.md`, `docs/datos/manifiesto_raw_2026-11-09.csv`.
  - `tests/test_datos_nuevos.py`, `tests/test_fuentes.py`, `tests/test_publicar.py`.
- **Qué falta:** informe de origen de datos completo, con todas las fuentes y licencias (F1). Manual de instalación probado en un equipo limpio (F8). Confirmar el texto oficial del RA.

### M4RA2

- **Texto del RA:** no aparece en el enunciado.
- **Qué exige según el enunciado:** informe de cuadro de mandos, informe de análisis de los datos (p. 9) y manual de usuario final (p. 9). La rúbrica lo evalúa en documentación, código y vídeo (p. 11).
- **Evidencia en el proyecto:**
  - `docs/entrega/cuadro-de-mandos.md`, `docs/entrega/manual.md`.
  - `docs/analisis/eda_panel.md`, `docs/analisis/metricas.md`, `docs/analisis/previsiones_1_anio.md`, `src/cpd/modelos/eda.py`.
  - Dashboards: `app/streamlit_app.py` (6 pestañas) y `frontend/` (mapa web).
- **Qué falta:** el informe de cuadro de mandos y el informe de análisis integrado en su forma final (F2, F3). Revisión del manual con un usuario (F9). La checklist marca H2 como pendiente porque los informes no están entregados.

### M4RA3

- **Texto del RA:** no aparece en el enunciado.
- **Qué exige según el enunciado:** documentación descriptiva del sistema de gestión y almacenamiento de datos (p. 9), que la rúbrica evalúa en la documentación (p. 11). El manual de instalación también lo afecta (p. 9).
- **Evidencia en el proyecto:**
  - `src/cpd/almacen.py`, `data/almacen/p3_cpd.duckdb` (DuckDB con esquemas `fuentes`, `dw` y `meta`), `docs/datos/almacenamiento.md`.
  - Diccionarios: `data/curated/modelos/diccionario_features.csv`, `data/curated/diccionario_provincias_actual.csv`.
- **Qué falta:** completar el esquema en estrella y su documentación (B4, D5). La checklist marca F5 (documento de almacenamiento) como ✅ y H3 como 🟡. Hay que alinear las dos filas.

### M4RA4

- **Texto del RA:** no aparece en el enunciado.
- **Qué exige según el enunciado:** informe de visualización de datos y manual de usuario final (p. 9). La rúbrica lo evalúa en documentación, código y vídeo (p. 11).
- **Evidencia en el proyecto:**
  - Mapa web: `frontend/src/components/Ranking.tsx`, `Ficha.tsx`, `TipoCpd.tsx`, `FichasModelos.tsx`, `CatalogoModelos.tsx`.
  - `docs/entrega/cuadro-de-mandos.md` (lectura del mapa y guion del vídeo), `docs/entrega/manual.md`.
  - Figuras de los informes en `docs/figuras/`.
- **Qué falta:** el informe de visualización de datos como documento propio (F4), las capturas del manual y la revisión en móvil (F4, F9). La checklist marca H4 como pendiente.

### M1RA5, M1RA6, M2RA3, M2RA4 y M2RA5

- **Texto de cada RA:** no aparece en el enunciado ni en `docs/metodologia/`. Solo consta el código.
- **Qué exige según el enunciado:** solo figuran en la rúbrica, en la fila del vídeo del prototipo de sistema IA (p. 11). La tabla de entregables (p. 9) no los menciona.
- **Evidencia en el proyecto:** no hay evidencia específica identificada. La checklist (H5 a H9) lo confirma.
- **Qué falta:** confirmar el texto oficial de cada RA. El vídeo (F7, G3) es el único entregable que el enunciado relaciona con ellos. El guion de casos de uso está en `docs/entrega/cuadro-de-mandos.md`, pero el vídeo no está grabado.

---

## Qué hace falta para cerrar los RA

1. Pedir al profesorado o a la guía de la asignatura el texto oficial de M4RA1-M4RA4, M1RA5, M1RA6, M2RA3, M2RA4 y M2RA5.
2. Confirmar si el vídeo debe cubrir solo M4 (como dice la tabla de la p. 9) o también M1 y M2 (como dice la rúbrica de la p. 11).
3. Entregar los informes de cuadro de mandos, análisis y visualización (F2, F3, F4), que son los que cierran M4RA2 y M4RA4.
4. Grabar el vídeo con los casos de uso del guion (F7).
