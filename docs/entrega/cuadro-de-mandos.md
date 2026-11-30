# Cuadro de mandos, visualización y casos de prueba · F2 / F4 / F7

## Lectura del mapa

El mapa enseña la clase de rentabilidad del escenario provincial. El ranking presenta los mismos resultados con texto e iconos para que la lectura también funcione con teclado y sin depender del color. La ficha distingue la rentabilidad de las comprobaciones técnicas auditablemente pendientes.

La escala territorial se declara con cada indicador. El precio eléctrico es nacional, varias medidas de energía se publican por CCAA, las reservas son por ámbito hidrográfico y el score visible se calcula por provincia. Los municipios del mapa sirven como contexto territorial.

Las series se muestran al abrir una provincia. El histórico observado y la previsión tienen estilos distintos. Las bandas muestran los cuantiles estimados. Para temperatura a diez años hay diagnóstico por horizonte en el informe generado, con error en °C, sesgo y cobertura observada.

## Guion del vídeo: casos de uso

**Preparación.** Grabar con el lote activo `20261130T173050Z-84e03f9fb23f` (`frontend/public/data/publicacion.json`) y mostrar sus avisos: cobertura de `demanda_ccaa_mwh` de 73,7 % en 12 meses (mínimo 75 %) y previsiones importadas de una instantánea. El tipo de CPD por defecto es Colocation (50 MW, CAPEX 435 M€; `frontend/public/data/provincias_simuladas.json`, `tipo_cpd_por_defecto`). Todas las cifras de este guion se leen de `provincias_simuladas.json` (campos de cada provincia y de `perfiles`) y de `previsiones.json`. Los filtros de todas las provincias están «Pendiente de verificar».

### Caso 1. Un inversor compara Madrid y Zaragoza para un colocation

- **Objetivo:** decidir entre dos provincias con clase «alta» para un CPD de colocation de 50 MW.
- **Pasos en el mapa:**
  1. En la vista de Toda España, con el selector «Tipo de CPD» en Colocation, mostrar el ranking «Idoneidad de un CPD por provincia».
  2. Abrir Madrid. En «Inversión, red y mercado» se ve un VAN de 6,08 M€ con el precio base de 80,46 €/MWh y un precio de equilibrio de 86,09 €/MWh. En «Verificación territorial y motivos» aparece «Capacidad libre 0 MW < potencia total 72,6 MW» y 2.245 MW ya otorgados a otros consumos. También aparecen el estrés hídrico alto (0,94) y los 31 centros de datos existentes.
  3. Abrir Zaragoza. Se ve un VAN de 5,03 M€ y un precio de equilibrio de 85,06 €/MWh. La capacidad libre es de 89 MW y la cobertura renovable prevista es del 159,9 %.
  4. En la ficha, bajar en el bloque «Precio de la luz» a la línea «VAN con el precio previsto a 1 año (137 €/MWh)». Con el precio previsto de 136,9 €/MWh el VAN es negativo: −54,7 M€ en Madrid y −56,5 M€ en Zaragoza.
- **Conclusión que demuestra:** el VAN por sí solo no decide. Madrid tiene el VAN base más alto, pero el motivo de red y el de agua lo ponen en duda. El precio de la luz cambia el signo del VAN en ambas provincias. La ficha separa la rentabilidad de las comprobaciones técnicas pendientes.
- **Qué explicar al grabar:** Madrid no tiene capacidad libre (0 MW), pero sí 2.245 MW ya otorgados a nuevos consumos en la provincia. Por la regla M1 del filtro de red, eso es una **condición** (comprar o compartir capacidad otorgada), no un descarte; por eso sigue en «alta» y el motivo aparece en la ficha.

### Caso 2. Un campus de IA y la red eléctrica (Badajoz y Aragón)

- **Objetivo:** comprobar si una provincia puede alojar un campus de 300 MW, cuyo CAPEX es de 2.830 M€ y que necesita 3.000 trabajadores en el pico de obra.
- **Pasos en el mapa:**
  1. Cambiar el selector «Tipo de CPD» a «Campus de IA». El ranking se reordena.
  2. Abrir Badajoz. Su perfil de campus de IA tiene un VAN de 149,4 M€ con un precio de equilibrio de 103,15 €/MWh. Los datos de la provincia muestran 4.462 MW de capacidad de acceso libre y 950 MW ya otorgados. No hay motivo de red en el dictamen. La mano de obra cubre la obra (4.209 parados de construcción e industria frente a 3.000 trabajadores en el pico; cobertura 1,4). Los tres filtros pendientes son zona inundable, Red Natura 2000 y distancia a subestación.
  3. Abrir Zaragoza con el mismo tipo. Tiene un VAN de 152,3 M€ con un precio de equilibrio de 103,72 €/MWh. El motivo dice «Capacidad libre 89 MW < potencia total 441 MW… hay que comprar o compartir capacidad otorgada» (3.938 MW ya otorgados).
  4. Bajar en el bloque «Precio de la luz» a la línea «VAN con el precio previsto a 1 año». Con el precio previsto, el VAN de Badajoz es de −222 M€ y el de Zaragoza de −217 M€.
- **Conclusión que demuestra:** el VAN más alto de Zaragoza no compensa su déficit de red para 441 MW. Badajoz no tiene ese problema en el dato provincial. Ambas provincias son sensibles al precio de la luz, así que el escenario de precio se debe contar junto al VAN base.

### Caso 3. Un tribunal revisa la fiabilidad de un modelo y su peso en el panel «Modelos»

- **Objetivo:** saber qué modelos deciden el color del mapa, cuánto decide cada uno y con qué acierto se evalúan.
- **Pasos en el mapa:**
  1. Abrir cualquier provincia y desplegar «Modelos de {provincia}». Pulsar «Todas las evaluaciones», que abre «Modelos y cálculos» en el mismo panel.
  2. En «Cómo se decide el color del mapa» se ve qué modelos entran en la clase publicada. En «Cuánto decide cada modelo», con CPD Colocation, se ven las provincias que cambian de clase al quitar cada modelo.
  3. En «Modelos y cálculos», la tabla de acierto muestra la demanda por comunidad a 1 año con 95,6 % en test. Las reservas de agua a 1 año tienen 85,3 %. La temperatura por provincia se muestra como diagnóstico en °C (92,8 % en test). Las renovables mes a mes tienen 84,8 % en validación y 88,6 % en test.
- **Cifras de «Cuánto decide cada modelo» (Colocation, sobre 52 provincias):** sin la cobertura renovable prevista cambian 6 provincias de clase; sin el PUE según el clima cambian 6; sin la demanda de clientes cambian 34. Si el VAN usara el precio previsto, cambian 49, pero ese es un escenario y no la clase publicada.
- **Conclusión que demuestra:** el tribunal ve qué modelo decide, cuánto decide y dónde el modelo se queda por debajo del objetivo. Las renovables mes a mes no alcanzan el 85 % en validación, así que se presentan como orientativas. El modelo de probabilidad de CPD tiene un ROC-AUC de 0,842 (`modelos.prob_cpd`).
- **Punto a explicar:** la demanda de clientes figura como variable de decisión y su Spearman es de −0,474. Conviene explicarlo con antelación.

Al final del vídeo, volver a mostrar el panel con la fecha del lote y los avisos de la publicación.
