# Informe de visualización · mapa web de rentabilidad de CPD

> Borrador de entrega (F4 · M4RA4). Describe las decisiones del mapa en `frontend/`.
> Capturas hechas el 30/11/2026 con Chromium headless contra el servidor de desarrollo (`http://localhost:5173`).
> Las recomendaciones que no vienen de clase se marcan «recomendación (no viene de clase)».

## 1. Para quién es y para qué sirve

El mapa responde a una pregunta: **¿dónde y con qué rentabilidad sería viable construir un centro de datos en
España?** Lo leen dos públicos (`frontend/PRODUCT.md`, «Users»):

- **Tribunal del Màster FP IA i Big Data (Stucom).** Evalúa la metodología, qué datos son reales y cuáles son
  sintéticos, y la claridad del razonamiento.
- **Una empresa o inversor** que decide dónde construir. Lee cifras, rentabilidad y riesgos.

Se usa en proyector, en portátil y en móvil. El éxito, según el propio producto: que el lector entienda en segundos
qué provincias son prometedoras y por qué, y sepa qué números son reales (`PRODUCT.md`, «Product Purpose»).

## 2. Sistema visual

Fuentes: `frontend/DESIGN.md` (sistema de diseño, tokens en el frontmatter) y `frontend/PRODUCT.md`. Los tokens
normativos están en `frontend/src/styles.css` (`:root`).

- **Fondo casi negro en dos escalones.** `--suelo: #111214` y `--superficie: #17181b`. Las superficies se separan por
  tono o por hairline de 1 px, no por sombra.
- **Tinta cálida para todo lo que no es rentabilidad.** `--texto: #f1ecdf`, `--texto-2: #b6b0a3`, `--texto-3: #8f8a80`.
- **Tipografía.** Martian Mono para cifras y códigos; Archivo para prosa y nombres (`DESIGN.md`, «Typography»).
  Escala de raíz fluida: `clamp(15px, 0.42vw + 10.5px, 19px)`.
- **Radios pequeños** (3 a 10 px) y píldoras para acciones.

## 3. El color solo codifica la clase

Regla del sistema: **«The Class Color Is Profitability Rule»** (`DESIGN.md`). Los cuatro colores de clase aparecen
solo en el mapa, la leyenda, la insignia de la ficha, la barra de reparto del ranking, los puntos de municipios y el
icono de clase:

| Clase | Token | Color | Icono (forma) |
|---|---|---|---|
| Alta | `--alta` | `#40b97a` | tres barras encendidas |
| Media | `--media` | `#dcbc55` | dos barras |
| Baja | `--baja` | `#e47b2f` | una barra |
| No rentable («descartada») | `--no-rentable` | `#b8383f` | barras vacías con una cruz |

Ningún botón, enlace ni cabecera toma un color de clase. La cabecera, el precio en directo y el sello de
demostración usan tinta neutra.

**La forma repite la clase.** El icono de tres barras (como la cobertura de un móvil) dice la clase aunque no se
distinga el color. Esto responde al principio «state never encoded by colour alone» de `PRODUCT.md`.

**Patrón de sin datos.** El rayado a 45° indica ausencia de dato y no se usa para nada más (`DESIGN.md`, «The
Hatching Means No Data Rule»). Las provincias sin modelo y Canarias en el mapa lo usan.

**Modo daltónico.** Un botón «Daltónico» (`frontend/src/components/Franja.tsx`) cambia la paleta del mapa a un solo
tono azul que solo varía en claridad. La preferencia se guarda en `localStorage` con la clave `cpd-paleta`
(`frontend/src/App.tsx`). Las pruebas de la paleta están en `frontend/src/data/tipos.test.ts`.

**Validación de la paleta.** `DESIGN.md` indica que se validó con `validate_palette.js` (ΔE de daltonismo ≥ 11,
ΔE de visión normal ≥ 15,2, contraste ≥ 3:1 sobre `suelo`). Esa validación se hizo al escribir el documento y no
se ha vuelto a ejecutar para este informe. La banda de luminosidad queda fuera de alcance; el icono y el nombre
de clase lo compensan (`DESIGN.md`, «Colors»).

Las capturas de este informe se hicieron con la paleta normal. El botón «Daltónico» aparece en la cabecera de
todas ellas, pero la vista en modo daltónico no se ha capturado.

## 4. Tipos de gráfico y por qué

| Elemento | Tipo | Motivo |
|---|---|---|
| Mapa de España por provincias | Coropleta por clase | La pregunta es geográfica («dónde»). Un color por clase lee una provincia de un vistazo. |
| Ranking por clase | Lista agrupada con icono y cifra | Permite comparar VAN en cifras exactas; el icono repite la clase. |
| Barra de reparto | Barra apilada de 6 px | Muestra cuántas provincias hay en cada clase de un vistazo. |
| Cifras grandes (VAN, ROI, recuperación) | Cifra en mono | Son los tres números que decide un inversor. |
| Previsiones a 1 año | Línea con banda 10-90 % (`GraficoPrevision.tsx`) | Muestra la historia, la previsión y la incertidumbre a la vez. Un punto no basta: el rango es la información. |
| Precio de la luz en el VAN | Línea con lo observado (`GraficoPrevision.tsx`) y recta del VAN con precios que ya han ocurrido | A un año el precio no se puede prever: el VAN usa el real. |
| Un modelo bueno y otro flojo | Dos líneas iguales lado a lado, real y previsto, con la misma escala (`PrecioLuz.tsx`) | Lo único que cambia es la antelación: la diferencia se ve sin leer las cifras. |
| Acierto según los días vista | Línea del modelo y de la mejor regla, con la marca del 85 % (`PrecioLuz.tsx`) | Enseña hasta dónde sirve el modelo (7 días). |
| Zonas con terremotos | Rejilla de un solo tono, de apagado a claro, con un círculo por terremoto posterior (`ZonasSismicas.tsx`) | Es una probabilidad ordenada, así que un tono basta; los círculos dejan comprobar el examen a ojo. |
| Ranking de modelos | Tabla de acierto por modelo | Muestra el criterio del 85 % sin ocultar los que fallan. |

Un mapa de burbujas o un gráfico de dispersión no se usan porque la respuesta es por provincia y el mapa ya ocupa
el espacio.

## 5. Interacción

- **Tipo de CPD.** Cuatro píldoras (Edge 5 MW, Colocation 50 MW, Hiperescala 150 MW, Campus de IA 300 MW). Cambian
  la clase de cada provincia. El tipo por defecto es Colocation (`provincias_simuladas.json`, `tipo_cpd_por_defecto`).
- **Ficha de provincia.** Al elegir una provincia, el mapa hace zoom y el panel muestra la ficha: clase, motivos
  («Pendiente de verificar»), VAN, ROI, recuperación y modelos. Enlace directo `#/provincia/42` (Soria).
- **Panel «Modelos» (`#/modelos`).** Explica con qué datos trabaja cada modelo, cómo se decide el color del mapa y
  el acierto de cada uno.
- **Panel «Datos» (`#/datos`).** Muestra de dónde sale cada cifra: fuentes, capas Bronze, Silver y Gold, el almacén
  DuckDB y la frescura de cada tabla. El panel solo lee `datos.json` (R-21).
- **Navegación por URL.** Todo el estado está en el hash (`App.tsx`, función `hashRuta`), así que se puede compartir
  cualquier vista.
- **Móvil.** En pantallas de 900 px o menos, elegir una provincia sube la vista al mapa («The Phone Goes To The Map
  Rule», `DESIGN.md`).

## 6. Accesibilidad

- **Teclado.** El mapa tiene `role="region"` y una etiqueta que indica usar la lista para elegir con el teclado
  (`frontend/src/components/MapaEspana.tsx`, línea 467). La selección se hace con el buscador de provincia y la tecla
  Esc vuelve a «Toda España». El ranking tiene una etiqueta por fila con clase, VAN y estado (`Ranking.tsx`, línea 55).
- **Contraste.** `DESIGN.md` indica que los colores de clase tienen contraste ≥ 3:1 sobre `#111214`. El contraste de
  la tinta (`#f1ecdf`) es alto por construcción, pero no se ha medido con herramienta. Los textos de etiqueta usan
  `texto-2` o `texto-3`, cuyo contraste tampoco se ha medido aquí.
  **Pendiente:** medir el contraste de `texto-3` (`#8f8a80`) sobre `superficie` con una herramienta.
- **Movimiento reducido.** `styles.css` tiene una regla `prefers-reduced-motion: reduce` (línea 1247) y existe el hook
  `frontend/src/components/useMovimientoReducido.ts`, que `App.tsx` usa para el desplazamiento de la vista. El giro de
  las cifras (estilo panel de salidas) es el único movimiento que acompaña al dato, según `DESIGN.md`. No se ha
  comprobado con el modo de movimiento reducido activado.
- **Sin color como único código.** Icono y texto acompañan siempre al color (ver sección 3).
- **Honestidad.** Los avisos y sellos son texto, no color (ver sección 8).

Recomendación (no viene de clase): una prueba con lector de pantalla no se ha hecho. Antes de la entrega conviene
probar el mapa con NVDA o VoiceOver.

## 7. Diseño responsive

Puntos de corte en `frontend/src/styles.css`:

- **Más de 1100 px.** Escena de dos columnas: mapa 1,75 fr y panel 1 fr (≈ 64 / 36 %).
- **1100 px.** La escena pasa a 1,4 fr y el panel reduce su padding (líneas 1168 y siguientes).
- **900 px.** Escena en bloque. El mapa mide `clamp(20rem, 96vw, 62svh)`, la cabecera se parte y el panel pierde su
  scroll propio (línea 1180).
- **560 px.** La leyenda del mapa desaparece (la barra de reparto ya lleva iconos), las cifras grandes bajan y las
  filas de comparación pasan a dos columnas (línea 1209).

**Capturas.** Escritorio a 1440 × 900 y móvil a 375 × 812 (con emulación de dispositivo táctil). En móvil el mapa
queda arriba y el panel (cabecera de tipo de CPD y títulos) debajo, en una sola columna. No se ha medido el
desplazamiento horizontal con herramienta.

## 8. Honestidad del dato

Principio del producto: **«every number says whether it is live, modelled or synthetic»** (`PRODUCT.md`). En la
práctica:

- **En directo.** El precio de la luz de la cabecera («Luz nacional ahora 280,4 €/MWh · en directo 18:45») viene de
  REData y lleva su hora. Es nacional (peninsular), no de la provincia.
- **Modelado.** La idoneidad y el VAN son una simulación con datos reales, con su fecha («Simulación con datos reales
  · actualizados el 13/11 21:15»). El precio que usa el VAN es la media real de 12 meses (80,46 €/MWh), no la
  previsión.
- **Aviso de cobertura.** La cabecera del panel muestra «Datos del panel 2026-10» y un aviso de que la cobertura
  de la demanda por comunidad es insuficiente («73,7 % en 12 meses, 21,1 % en el último mes, mínimo 75 %»). La
  captura de escritorio lo muestra arriba a la derecha.
- **Pendiente de verificar.** La ficha de Soria dice «Pendiente de verificar. Falta comprobar zona inundable, Red
  Natura 2000, distancia a subestación». Un tercio de los filtros se evalúa por provincia; el resto queda pendiente.
- **Sin sellos de demo en esta versión.** La captura no muestra el sello de «datos de demostración» porque el mapa
  usa datos reales de provincia. Los municipios de la demo sí se marcan (`data/demo/municipios_demo.csv`, «DEMO sintético»).
- **Lo que el mapa no dice.** La media prevista del precio (136,9 €/MWh) cambia la clase de 49 de 52 provincias
  (`provincias_simuladas.json`, campo `importancia`). El mapa muestra el escenario en el panel de modelos, no en el
  color principal. Esta decisión debe explicarse en la defensa.

## 9. Capturas

**Escritorio (1440 × 900)** · mapa, cabecera, leyenda, panel de tipo de CPD y ranking:

![Mapa de escritorio](../figuras/mapa/mapa_escritorio_1440x900.png)

**Móvil (375 × 812)** · mapa y primera parte del panel:

![Mapa en móvil](../figuras/mapa/mapa_movil_375x812.png)

**Ficha de provincia (Soria, 1440 × 900)** · zoom, motivos, clase, VAN, ROI y modelos de la provincia:

![Ficha de Soria](../figuras/mapa/ficha_provincia_soria_escritorio.png)

**Panel «Modelos» (`#/modelos`, 1440 × 900)** · cómo se decide el color del mapa:

![Panel Modelos](../figuras/mapa/panel_modelos_escritorio.png)

**Panel «Datos» (`#/datos`, 1440 × 900)** · fuentes, capas y frescura:

![Panel Datos](../figuras/mapa/panel_datos_escritorio.png)

Capturas hechas con `chrome-headless-shell` (sin ventana visible) mediante `playwright-core`, con espera de carga
y 6 s de margen para el WebGL. Sin errores de JavaScript en las cinco vistas.

## 10. Limitaciones y pendientes

- El contraste de `texto-3` y de los textos pequeños no está medido en este informe.
- No se ha hecho prueba con lector de pantalla.
- La validación de la paleta de `DESIGN.md` no se ha repetido.
- Las capturas son de un solo momento (30/11/2026). El precio en directo cambia.
- El mapa no muestra la sensibilidad al precio en la vista principal; se explica en el panel de modelos.
