# Datos que faltan: qué se ha comprobado y qué proponemos

Proyecto 3 · 30/11/2026. Complementa a [informe_origen_datos.md](informe_origen_datos.md) (§1.4, licencias). Todo lo que
aquí se da como «comprobado» se abrió en la web oficial ese día; lo demás se marca como no verificado. Ningún dato se
ha inventado ni se ha sustituido por un supuesto sin decirlo.

## Resumen

| Tema | Estado | Qué hacemos ya | Qué tiene que hacer el equipo |
|---|---|---|---|
| Licencias de REE, SEPE, EEA, BOE, Transportes y PeeringDB | Confirmadas SEPE, EEA y BOE; REE y PeeringDB piden permiso; Transportes sin ficha propia | Atribución de cada fuente en el pie del mapa; PeeringDB solo como recuento por provincia | Enviar las solicitudes 1, 2 y 3 |
| Fibra (FTTH) y 5G por provincia (E25, E29) | El informe de SETELECO solo trae cifras nacionales en PDF; los Excel por municipio y provincia de datos.gob.es dan error | Nada: no se inventa | Enviar la solicitud 4 |
| Parcelas y suelo industrial (E34, E35) | **Integrado el 30/11/2026** con la estadística municipal del Catastro: solares sin edificar (también de 1 ha o más) e inmuebles industriales por provincia | En la ficha («Población y territorio») | Nada; el Catastro INSPIRE completo queda como mejora opcional |
| Calificación urbanística (E36) | SIU del Ministerio de Vivienda: enlace de descarga caído | Nada | Enviar la solicitud 5 |
| Calidad del agua (E18) | SINAC (Sanidad): solo PDF, casi todo por comunidad autónoma. MITECO (estado de las masas de agua): la descarga devuelve una página, no el fichero | Nada | Enviar la solicitud 6; reintentar la descarga de MITECO desde un navegador |
| Alquiler mayorista de un CPD en Madrid (€/kW·mes) | Ninguna cifra pública para Madrid; solo referencias de Londres y Fráncfort | Se mantiene la calibración (125 €/kW·mes en colocation, 120 en hiperescala y 130 en IA: el mínimo con el que Madrid es rentable) y se dice | Enviar la solicitud 7 o comprar el informe |

## 1. Licencias (detalle en el informe de origen, §1.4)

- **SEPE:** reutilización libre citando «Origen de los datos: SEPE» y la fecha. [Aviso legal](https://www.sepe.es/HomeSepe/mas-informacion-contacto/aviso-legal) · [ficha en datos.gob.es](https://datos.gob.es/es/catalogo/ea0041513-paro-registrado-por-municipio).
- **EEA (Natura 2000):** CC BY 4.0, con la cita en cada copia. [Aviso legal](https://www.eea.europa.eu/en/legal-notice).
- **BOE (NCSE-02):** reutilización comercial y no comercial citando «Fuente de los datos: Agencia Estatal Boletín Oficial del Estado». [Aviso legal](https://www.boe.es/informacion/aviso_legal/index.php).
- **Red Eléctrica:** el [aviso legal](https://www.ree.es/es/aviso-legal) permite el uso informativo citando a REE, pero copiar contenidos requiere autorización previa y por escrito. La API no tiene términos propios. **Hace falta la autorización** (solicitud 1).
- **PeeringDB:** la [Acceptable Use Policy](https://www.peeringdb.com/aup) prohíbe reproducir los datos o pasarlos en bloque. La web solo publica recuentos (centros de datos e IX por provincia y, desde el 12/12/2026, centros por municipio en el examen del modelo municipal), nunca los registros. El listado de Europa que usa ese modelo se queda en `data/raw/`, fuera del repositorio. Conviene confirmarlo por escrito (solicitud 2). Límite de la API sin clave: 20 peticiones por minuto ([documentación](https://docs.peeringdb.com/howto/work_within_peeringdbs_query_limits/)); el proyecto ya guarda caché de 7 días.
- **Ministerio de Transportes (precios de suelo):** no se encuentra la ficha de la estadística ni el aviso legal de transportes.gob.es. Aplica el marco general de la Ley 37/2007 y el RD 1495/2011 (reutilizar citando la fuente). Conviene confirmarlo (solicitud 3).

**Hecho en el proyecto:** el pie del mapa (`frontend/src/App.tsx`) cita ahora todas las fuentes con su licencia: REE con su fecha y como uso informativo, © colaboradores de OpenStreetMap (ODbL), EEA (CC BY 4.0), BOE, SEPE, INE, NASA POWER, EMSC y PeeringDB (solo agregados).

## 2. Fibra y 5G por provincia (E25, E29)

- **Fuente oficial:** Secretaría de Estado de Telecomunicaciones (SETELECO), [Informe de cobertura de banda ancha 2025](https://conectemos.digital.gob.es/content/dam/seteleco-portal-connect/resources/pdf/icba2025/Informe_Cobertura-BA-2025.pdf) (datos a 30/06/2025). Cifras de España: FTTH 95,92 % de los hogares y 5G 99,27 % (89,99 % en la banda de 3,4-3,8 GHz).
- **Problema:** el informe dice que hay datos por municipio, provincia y comunidad, pero en un visor sin descarga ([mapa de cobertura agregada](https://digital.gob.es/telecomunicaciones-infraestructuras-digitales/areas-interes/banda-ancha/informacion-cobertura/mapas-cobertura-agregada)). Los Excel históricos de [datos.gob.es](https://datos.gob.es/en/catalogo/e05251701-base-de-datos-historica-desde-2013-a2020-de-cobertura-banda-ancha-fija-y-movil) (2013-2024, con niveles MUN, PROV y CCAA) redirigen a una página HTML: hoy no se pueden descargar.
- **Propuesta:** pedir a SETELECO el Excel de 2025 por provincia o municipio (solicitud 4). Con él, el indicador `cobertura_fibra_pct` ya existe en el bloque de conectividad del score (`src/cpd/scoring.py`) y solo hay que rellenarlo. Si llega el Excel histórico 2021-2024, sirve igual: la cobertura cambia poco de un año a otro.

## 3. Parcelas y suelo industrial (E34, E35)

- **Hecho (30/11/2026):** se descargó la estadística por municipio del Catastro de 2026 ([URBANA2026.xls](https://www.catastro.hacienda.gob.es/documentos/estadisticas/URBANA2026.xls), 4 MB, y [PARCELAS2026.xls](https://www.catastro.hacienda.gob.es/documentos/estadisticas/PARCELAS2026.xls), 2 MB; campos en [DetalleCampos.pdf](https://www.catastro.hacienda.gob.es/documentos/estadisticas/DetalleCampos.pdf)) a `data/raw/catastro/`. `cpd.fuentes.indicadores_provincia.catastro_suelo` suma por provincia los solares sin edificar (también los de 1 ha o más), su superficie y los inmuebles de uso industrial con su valor catastral medio. Lo muestra la ficha. Sin País Vasco ni Navarra (catastro foral). Lo de abajo queda como mejora opcional.

- **No existe** una estadística oficial abierta de suelo industrial disponible por provincia.
- **Mejor aproximación con datos oficiales:** los **edificios del Catastro (INSPIRE)**. Cada municipio tiene un ZIP con los edificios y su uso (`currentUse = 3_industrial`), por ejemplo [Ajalvir](https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/28/28002-AJALVIR/A.ES.SDGC.BU.28002.zip): 595 edificios industriales de 1.296. Se lista por provincia con el [feed ATOM](https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/28/ES.SDGC.bu.atom_28.xml).
- **Licencia:** la [licencia INSPIRE del Catastro](https://www.catastro.hacienda.gob.es/webinspire/documentos/Licencia.pdf) permite el uso propio y los productos transformados, pero **no redistribuir los GML originales**: se procesan en local y solo se publican los resultados por provincia.
- **Coste:** unos 8.000 municipios (no incluye País Vasco ni Navarra, que tienen catastro foral), varios GB de descarga y varias horas con pausas entre peticiones.
- **Plan técnico** (recomendación, no viene de clase): un módulo `cpd.fuentes.catastro_industrial` que lea los feeds ATOM provincia a provincia, descargue cada ZIP con caché (capa Bronze, `data/raw/catastro/`, sin subir al repositorio), cuente los edificios y la superficie de uso industrial por municipio y lo agregue por provincia (`suelo_industrial_ha`, que ya espera el bloque de suelo del score). Se puede empezar por las provincias candidatas.
- **Alternativa más ligera:** la [estadística anual de bienes urbanos por uso del Catastro](https://www.catastro.hacienda.gob.es/documentos/estadisticas/metodologia_anuales_urbana.pdf) da el número de bienes industriales por provincia, pero su descarga es dinámica (sin URL fija). Se puede bajar a mano desde la sede del Catastro y guardarla en `data/raw/catastro/`.

## 4. Calificación urbanística (E36)

- **Fuente oficial:** Sistema de Información Urbana (SIU) del Ministerio de Vivienda y Agenda Urbana. La [ficha de datos.gob.es](https://datos.gob.es/es/catalogo/e05233601-siu-datos-graficos) (última actualización 01/03/2022, un shapefile nacional de 378 MB) apunta a un enlace que hoy da error 404. Hay una [solicitud ciudadana abierta](https://datos.gob.es/es/solicitud-de-datos/sistema-de-informacion-urbana-siu) pidiendo los datos.
- **Propuesta:** solicitud 5. Mientras tanto, el Catastro (§3) da el uso edificado, que no es la calificación pero se le acerca.

## 5. Calidad del agua (E18)

- **SINAC (Ministerio de Sanidad):** [tablas del informe de 2024](https://www.sanidad.gob.es/areas/sanidadAmbiental/calidadAguas/aguasConsumoHumano/publicaciones/docs/2024_INFORME_ANUAL_AGUA_DE_CONSUMO_TABLAS.pdf). Solo en PDF, casi todo por comunidad autónoma. No indica licencia.
- **MITECO, estado de las masas de agua (planes 2022-2027): integrado (01/12/2026).**
  - La [página de descargas](https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/agua/estado-masas-agua-phc-2022-2027.html) pide un CAPTCHA.
  - El mismo dato se obtiene sin CAPTCHA en el servicio WFS oficial de la IDE del MITECO (`cpd.fuentes.masas_agua`), con licencia CC BY 4.0.
  - Se cruza cada masa con las provincias que toca y sale el % de masas en buen estado global, por un lado las superficiales y por otro las subterráneas.
  - Aparece en la ficha de la provincia, en el bloque «Población y territorio».
- **Pendiente:** la solicitud 6 a Sanidad, enviada el 30/11/2026, para la calidad del agua de consumo por provincia. Para un CPD, lo más relevante es el estado de las masas de agua de las que tomaría agua, y eso ya está; el SINAC mide el agua de consumo.

## 6. Alquiler mayorista de un CPD en Madrid

- **No hay cifra pública para Madrid.** Los informes gratuitos de Cushman & Wakefield, JLL y Colliers sobre Madrid dan capacidad (538 MW de mercado y 1.105 MW previstos en 2030, [Cushman & Wakefield, junio de 2026](https://www.cushmanwakefield.com/es-es/spain/news/2026/06/madrid-ranks-among-the-top-five-data-center-markets-in-emea)), no precios.
- **Referencias fuera de Madrid** (solo de contexto, no se usan en el cálculo):
  - Londres, 250-500 kW: 180-215 US$/kW·mes (CBRE, primer trimestre de 2025; solo visto en resultados de búsqueda). Es la que ya usa el edge minorista.
  - Mercados principales, 250-500 kW: 184,06 US$/kW·mes ([Cloud News, 2025](https://cloudnews.tech/buyers-or-sellers-market-power-dynamics-in-the-spanish-colocation-sector-of-2025/); no nombra su fuente).
  - FLAP-D (Fráncfort, Londres, Ámsterdam, París, Dublín), 20 MW o más: «145 € por kW», con una subida prevista del 12 % en 2026 ([Datacentre Review, 21/05/2026](https://datacentrereview.com/2026/05/flap-d-data-centre-capacity-pricing-set-to-rise-12-in-2026/)). La nota no dice si es mensual: no se usa sin confirmarlo.
- **Lo que usa el proyecto:** 125 €/kW·mes en colocation, 120 en hiperescala y 130 en IA, calibrados como el mínimo con el que Madrid es rentable (regla decidida por Marc el 29/11/2026; los dos últimos se recalcularon el 12/12/2026 con el PUE publicado, antes 125 y 135). Si la nota de FLAP-D fuera mensual, el mercado europeo grande estaría por encima de ese valor, lo que haría el supuesto conservador. Está **sin confirmar**.
- **Propuesta:** solicitud 7 a CBRE España, JLL o Cushman & Wakefield (suelen atender a estudiantes y a universidades), o comprar el informe [Spain Colocation Data Center Portfolio Analysis 2025](https://www.globenewswire.com/news-release/2025/12/30/3211263/0/en/Spain-Colocation-Data-Center-Portfolio-Analysis-Report-2025-Existing-Upcoming-White-Floor-Space-IT-Load-Capacity-and-Colocation-Pricing-by-Rack-Size-and-kW.html), que dice incluir el precio mayorista por kW. Con el dato, se cambia `precio_venta_eur_kw_mes` en `config/settings.yaml` y se republica.

## 7. Borradores de solicitud (para que los envíe el equipo)

**Estado (30/11/2026).**

- Enviadas por correo el 30/11/2026, firmadas «Marc, en nombre del equipo del Proyecto 3 (Máster FP IA y Big Data, Stucom)»:
  - solicitud 1 (REE), a digame@redeia.com;
  - solicitud 2 (PeeringDB), a support@peeringdb.com, en inglés;
  - solicitud 6 (Sanidad), a aguas@sanidad.gob.es.
- Enviadas por el formulario de datos.gob.es el 30/11/2026, como «Datos abiertos»:
  - solicitud 4 (cobertura FTTH y 5G por provincia o municipio), en el sector «Ciencia y tecnología»;
  - solicitud 5 (SIU, clasificación y calificación del suelo), en el sector «Urbanismo e infraestructuras».
  El portal confirmó la creación de las dos peticiones y las asigna al organismo responsable. El nombre no se publica en el portal.
- Solicitud 7 (JLL): enviada por su formulario de contacto el 01/12/2026, con los datos de contacto de Marc. La web confirmó el envío («Gracias por enviar el formulario»).
- La 3 (Transportes) no se envía: no se ha encontrado un canal de contacto verificado.

Los textos enviados son los de abajo, con pequeños retoques de redacción.

**Solicitud 1 · Red Eléctrica (autorización de uso académico).** Por el formulario de contacto de ree.es:

> Asunto: Autorización para el uso académico de datos de REData y de capacidad de acceso
>
> Somos estudiantes del Máster de FP en Inteligencia Artificial y Big Data de Stucom (Barcelona). En nuestro proyecto final usamos datos públicos de REE (demanda y generación por comunidad, precios del mercado y capacidad de acceso de demanda en la red de transporte) para un mapa académico, sin fines comerciales, que estima la viabilidad de un centro de datos por provincia. Citamos a REE como fuente con la fecha de cada dato. Según su aviso legal, la reproducción requiere autorización previa: ¿nos autorizan a mostrar estos datos y sus agregados en el mapa del proyecto, que se entregará el 15/12/2026? Gracias. [Nombres del equipo]

**Solicitud 2 · PeeringDB (agregados por provincia).** A support@peeringdb.com:

> Subject: Academic use of aggregated facility/IX counts
>
> We are students of an AI and Big Data master's programme in Spain. Our non-commercial academic project shows, on a map of Spain, how many data-centre facilities and IXPs PeeringDB lists in each province (counts only, no records are republished), with PeeringDB credited as the source. We query the API anonymously within the rate limits and cache results for 7 days. Is this use compatible with the Acceptable Use Policy? Thank you. [Team names]

**Solicitud 3 · Ministerio de Transportes (condiciones de reutilización).** Por el buzón de estadística del ministerio:

> Asunto: Condiciones de reutilización de la Estadística de Precios de Suelo
>
> Reutilizamos la tabla de precio medio del suelo urbano por provincia (boletín estadístico, fichero 36400500) en un proyecto académico sin fines comerciales, citando al Ministerio como fuente. ¿Se aplican las condiciones generales de la Ley 37/2007 o hay condiciones específicas para esta estadística? Gracias. [Nombres]

**Solicitud 4 · SETELECO (cobertura de banda ancha por provincia).** Por el contacto de banda ancha de digital.gob.es:

> Asunto: Datos de cobertura FTTH y 5G por provincia (informe 2025)
>
> El Informe de Cobertura de Banda Ancha 2025 indica que las estadísticas de FTTH y 5G están disponibles por municipio, provincia y comunidad, pero no encontramos un fichero descargable, y los Excel históricos de datos.gob.es (2013-2024) ya no se pueden descargar. ¿Nos pueden facilitar los datos de 2025 (o 2024) por provincia o municipio en Excel o CSV, e indicar su licencia? Son para un proyecto académico sin fines comerciales. Gracias. [Nombres]

**Solicitud 5 · Ministerio de Vivienda y Agenda Urbana (SIU).** Por el formulario de datos.gob.es o el contacto del SIU:

> Asunto: Descarga del Sistema de Información Urbana (SIU)
>
> El enlace de descarga del SIU (datos gráficos y Excel por municipio) de la ficha de datos.gob.es da error. ¿Pueden indicarnos dónde descargar la clasificación y la calificación del suelo por municipio (último año disponible) y su licencia? Es para un proyecto académico. Gracias. [Nombres]

**Solicitud 6 · Ministerio de Sanidad (SINAC por provincia).** Al buzón de sanidad ambiental:

> Asunto: Calidad del agua de consumo por provincia (SINAC)
>
> El informe anual del SINAC publica la conformidad por comunidad autónoma en PDF. ¿Existe una tabla por provincia (por ejemplo, el % de boletines conformes por zona de abastecimiento) en Excel o CSV que se pueda reutilizar en un proyecto académico? Gracias. [Nombres]

**Solicitud 7 · CBRE, JLL o Cushman & Wakefield (precio de Madrid).** Al departamento de Data Centres de la oficina de Madrid:

> Asunto: Rango de precios de colocation mayorista en Madrid (proyecto académico)
>
> Para nuestro proyecto final de máster estimamos la rentabilidad de un centro de datos en España. ¿Podrían indicarnos un rango orientativo, citable, del precio de colocation mayorista en Madrid (€/kW al mes, para 1-5 MW y para 20 MW o más) o alguno de sus informes públicos que lo incluya? Lo citaremos como fuente. Gracias. [Nombres]
