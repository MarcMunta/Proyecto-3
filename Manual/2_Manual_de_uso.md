# Manual de uso

Sistema de Predicción de Viabilidad para la Instalación de un CPD · Proyecto 3 · F9 (M4RA2, M4RA4) · 14/12/2026

Este manual es para quien **usa** la web: no hace falta saber de informática ni de modelos. Las cifras y las capturas son de la publicación del 13/12/2026 (datos hasta octubre de 2026); con datos nuevos pueden cambiar.

| Si quieres… | Ve a |
|---|---|
| Empezar ya | [2. Tus primeros cinco minutos](#2-tus-primeros-cinco-minutos) |
| Saber qué es cada cosa de la pantalla | [3. Las pantallas](#3-las-pantallas) |
| Entender la ficha de una provincia | [5. Lee la ficha](#5-lee-la-ficha-de-una-provincia) |
| Ver un caso completo | [7. Ejemplo: ¿Madrid o Zaragoza?](#7-ejemplo-completo-madrid-o-zaragoza) |
| Saber cuánto te puedes fiar | [9. Cuánto te puedes fiar](#9-cuánto-te-puedes-fiar) |
| Buscar una palabra | [14. Glosario](#14-glosario) |

## 1. Qué es y para qué sirve

Un **CPD** (centro de procesamiento de datos) es el edificio donde están los ordenadores que dan servicio a empresas, webs o inteligencia artificial. Gasta mucha electricidad, necesita refrigeración y conviene que esté cerca de sus clientes. Elegir mal el sitio cuesta cientos de millones.

La web responde a una pregunta: **¿en qué provincia española encaja mejor un CPD, y por qué?** Para cada provincia da:

- una **clase** (alta, media, baja o descartada), que es el color del mapa;
- el **dinero**: cuánto cuesta construirlo, cuánto cuesta usarlo y cuánto deja;
- los **motivos**: qué tiene a favor, qué tiene en contra y qué falta por comprobar.

**Lo que no hace.** No elige la parcela, no sustituye al estudio técnico, no pide permisos y no es una recomendación de inversión. Compara provincias con datos públicos para que sepas dónde merece la pena mirar primero.

![Recorrido en seis pasos: elegir tipo, mirar el mapa, abrir una provincia, leer los avisos, entender el porqué y comparar](diagramas/recorrido.svg)

## 2. Tus primeros cinco minutos

1. Abre <https://marcmunta.github.io/Proyecto-3/> en Chrome o Edge. Verás el mapa de España por colores.
2. En **«Tipo de CPD»**, deja **Colocation** (50 MW). Es el de referencia: un edificio que alquila espacio a varias empresas.
3. Mira el mapa. Verde es **alta**; amarillo, **media**; naranja, **baja**; rojo, **descartada**.
4. Escribe **Madrid** en «Buscar provincia» y ábrela. A la derecha aparece su ficha.
5. Lee por este orden: el aviso naranja de arriba, la clase («Idoneidad alta») y las tres cifras grandes (VAN, ROI y recuperación).
6. Pulsa **«Toda España»** o la tecla `Esc` para volver al mapa.

Ya sabes usarla. El resto del manual explica cómo interpretar lo que ves.

> **¿Se ve en blanco o sin colores?** Recarga con `Ctrl + F5`. Si sigue igual, avisa a quien mantiene la web: la solución está en la [parte 9 del manual de instalación](1_Manual_de_instalacion_y_despliegue.md#la-web-pública-se-ve-en-blanco-o-sin-estilos).

## 3. Las pantallas

![Mapa, ficha, Modelos y Datos, y cómo pasar de una a otra](diagramas/pantallas.svg)

Esta es la pantalla principal. Los números azules no están en la web: son para la tabla de debajo.

![Pantalla principal con doce elementos numerados](capturas/mapa.png)

| N.º | Qué es | Para qué lo usas |
|---|---|---|
| 1 | **Mapa, Modelos, Datos** | Cambiar de pantalla. La provincia elegida se conserva |
| 2 | **Luz nacional** | Precio de la electricidad ahora mismo. Es informativo: no cambia la clase |
| 3 | **Panel y avisos** | Mes de los datos. Púlsalo para leer los avisos |
| 4 | **ES / EN** | Ver la web en español o en inglés |
| 5 | **Color** | Cambiar los colores si tienes daltonismo |
| 6 | **Tipo de CPD** | Elegir el tamaño. Cambia el mapa, la lista y la ficha |
| 7 | **Qué tiene en cuenta un CPD** | Ver los supuestos del tipo elegido |
| 8 | **Barra de clases** | Cuántas provincias hay en cada clase |
| 9 | **Buscar provincia** | Escribir el nombre e ir directo |
| 10 | **Los cuatro pasos del dinero** | Construirlo, operarlo, recuperarlo y lo que deja en 20 años |
| 11 | **El mapa** | Pulsar una provincia para abrir su ficha |
| 12 | **Leyenda** | Qué significa cada color |

Las palabras subrayadas con puntos se explican solas: pasa el ratón por encima o tócalas en el móvil.

## 4. Lee el mapa y la lista

### Primero, el tipo de CPD

No hay una provincia mejor para todo. Un CPD pequeño necesita clientes cerca; uno enorme, electricidad. Por eso el mapa cambia entero con el tipo:

| Tipo | Tamaño | Inversión | Qué manda |
|---|---|---|---|
| **Edge** | 5 MW | 43,5 M€ | Estar muy cerca de los usuarios |
| **Colocation** | 50 MW | 435 M€ | Estar cerca de las empresas clientes |
| **Hiperescala** | 150 MW | 1.305 M€ | Red eléctrica, agua y suelo |
| **Campus de IA** | 300 MW | 2.830 M€ | Red eléctrica, energía y agua |

Pulsa «Qué tiene en cuenta un CPD…» para ver los supuestos: personal, obreros, velocidad de conexión y peso de cada factor.

![Supuestos de un CPD de tipo Colocation](capturas/tipo_cpd.png)

### Después, la clase

| Clase | Qué significa | Qué **no** significa |
|---|---|---|
| **Alta** | Está en el tercio de las provincias que mejor encajan | Que el proyecto esté aprobado o sea seguro |
| **Media** | Está en el tercio central | Que sea mala: puede ganar a una «alta» en algún aspecto |
| **Baja** | Está en el último tercio, o le falta red eléctrica o mano de obra | Que sea imposible |
| **Descartada** | No cumple una condición necesaria o pierde dinero | Que lo sea para todos los tipos: prueba otro tamaño |

La clase es **relativa**: compara provincias entre sí. Con Colocation hay 17 altas, 15 medias, 17 bajas y 3 descartadas: Las Palmas y Santa Cruz de Tenerife, porque los datos tardan demasiado en ir y volver de la península (26 ms, con un máximo de 10), y Ceuta, porque no tiene red eléctrica libre.

### Y por último, la lista

Si bajas por el panel de la derecha, están todas las provincias, agrupadas por clase. Dentro de cada grupo van de mayor a menor VAN.

![Lista de provincias de clase alta con años de recuperación, lo que deja y VAN](capturas/lista.png)

| Columna | En palabras sencillas |
|---|---|
| **Recupera** | Años que tarda en devolver lo invertido |
| **Deja** | Millones que quedan en 20 años, ya pagada la inversión |
| **VAN** | Lo que queda después de recuperar la inversión **y** ganar un 7 % al año. Si es negativo, no compensa |

> **Cuidado con las diferencias pequeñas.** En Colocation, los VAN van de 3,0 a 8,4 M€ sobre una inversión de 435 M€. Uno o dos millones de diferencia no deciden nada: un cambio de 1 €/MWh en la luz mueve el VAN 1,08 M€.

## 5. Lee la ficha de una provincia

![Ficha de Madrid con seis elementos numerados](capturas/ficha.png)

| N.º | Qué es | Qué mirar |
|---|---|---|
| 1 | **Toda España** | Vuelve al mapa. También con `Esc` |
| 2 | **Tipo de CPD** | Puedes cambiarlo sin salir de la provincia |
| 3 | **Pendiente de verificar** | Qué datos faltan. **No es un sí** |
| 4 | **Clase** | El resultado, comparado con el resto |
| 5 | **VAN, ROI y recuperación** | El dinero en tres cifras. Debajo, explicado en una frase |
| 6 | **Cómo sale su clase** | De dónde sale el color, paso a paso |

Si bajas, encuentras estos bloques. Los de «Modelos» se abren al pulsarlos:

| Bloque | Responde a |
|---|---|
| **Cómo sale su clase** | ¿Por qué tiene este color? |
| **Precio de la luz** | ¿Qué pasa si la luz sube o baja? |
| **Inversión, red y mercado** | ¿Cómo sale el VAN? ¿Hay red eléctrica libre? |
| **Demanda eléctrica** | ¿Cuánta luz se gasta en la zona y cuánta se gastará? |
| **Renovables** | ¿Cuánta energía limpia hay? |
| **Clima y agua** | ¿Hace calor? ¿Falta agua? |
| **Operación e impacto** | ¿Cuánto consume y cuánto emite? |
| **Mano de obra** | ¿Hay obreros suficientes para construirlo? |
| **Población y territorio** | ¿Cuánta gente vive allí? |
| **Verificación territorial y motivos** | ¿Qué está a favor, qué en contra y qué falta? |

### Lee siempre los motivos

El último bloque es el más importante antes de decidir. Está escrito en frases:

![Motivos y datos pendientes de Madrid](capturas/ficha_verificacion.png)

«Filtros evaluados: 3 de 6» quiere decir que se han comprobado tres condiciones de seis. Las otras tres (zona inundable, Red Natura 2000 y distancia a una subestación) dependen de la parcela exacta, y eso no se puede saber a escala de provincia.

## 6. Por qué una provincia sale de un color

![Tres pasos y el ejemplo de Madrid y Zaragoza](diagramas/clase.svg)

1. **¿Se puede y gana dinero?** Si no cumple una condición necesaria o el VAN es negativo, queda descartada.
2. **¿Cuánto encaja?** Se calcula la **idoneidad**, de 0 a 100. En Colocation, el 70 % es la demanda (clientes cerca, medidos con la población) y el 30 % es la viabilidad técnica.
3. **¿En qué tercio cae?** Las provincias que pasan se ordenan y se parten en tres: alta, media y baja.

**¿Por qué pesa tanto la demanda?** Porque es lo que mejor explica dónde hay CPD hoy. Al comparar el orden de la web con los 70 CPD que existen, el parecido es de 0,56 (1 sería idéntico y 0, ninguna relación). Sin la demanda, es negativo.

La ficha enseña la cuenta completa:

![Cuenta de la idoneidad de Madrid: 70,0 de demanda más 16,9 de viabilidad técnica](capturas/ficha_clase.png)

Cada bloque técnico va de 0 (la peor provincia) a 100 (la mejor). En Madrid, «Suelo y regulación» tiene un 6: es de las más caras y con menos suelo libre.

### De dónde sale el VAN

En «Inversión, red y mercado». Las barras azules son ingresos y las grises, gastos de un año:

![Ingresos y gastos de un año en Madrid, y el valor de 20 años frente a la inversión](capturas/ficha_van.png)

En Madrid entran 63,8 M€ de alquiler y 32,8 M€ de luz que pagan los clientes. Salen 41,0 M€ de luz y 13,9 M€ del resto. Quedan **41,6 M€ al año**. Veinte años así valen hoy 441 M€; restados los 435 M€ de inversión, el VAN es de **6,1 M€**.

### Qué pasa si cambia el precio de la luz

En «Precio de la luz». Es la pregunta que más cambia el resultado:

![El VAN de Madrid según el precio de la luz](capturas/ficha_van_luz.png)

El mapa usa el precio medio real de los últimos 12 meses (80,5 €/MWh). El **precio de equilibrio** (86,1 €/MWh en Madrid) es el límite: por encima, el proyecto pierde dinero. Los puntos rosas son precios que **ya han ocurrido**.

## 7. Ejemplo completo: ¿Madrid o Zaragoza?

**La situación.** Una empresa quiere construir un CPD de alquiler de 50 MW. Duda entre Madrid y Zaragoza.

**Paso 1. Elige el tipo.** Colocation.

**Paso 2. Abre Madrid y apunta.** Después, `Esc`, busca Zaragoza y haz lo mismo.

| Qué mirar | Madrid | Zaragoza | Quién gana |
|---|---|---|---|
| Clase | Alta | Alta | Empate |
| Idoneidad | 86,9 | 58,0 | Madrid |
| — puntos por demanda | 70,0 | 38,9 | Madrid |
| — puntos por viabilidad técnica | 16,9 | 19,1 | Zaragoza |
| VAN | 6,1 M€ | 5,0 M€ | Casi igual |
| Recuperación | 10,5 años | 10,5 años | Empate |
| Precio de equilibrio de la luz | 86,1 €/MWh | 85,1 €/MWh | Casi igual |
| Red eléctrica libre en la comunidad | 0 MW | 89 MW | Zaragoza, por poco |
| Red libre en el mejor punto de conexión («nudo más libre») | 0 MW | 0 MW | Empate: mal las dos |
| Red ya concedida a otros proyectos en la provincia | 2.245 MW | 2.777 MW | Casi igual |
| Energía renovable frente a la demanda | 3 % | 153 % | Zaragoza |
| Nota de suelo y regulación | 6 | 76 | Zaragoza |

**Paso 3. Mira qué pasa si la luz se encarece.** Abre «Precio de la luz» en las dos.

| Si la luz costara como en… | Madrid | Zaragoza |
|---|---|---|
| Los 12 meses más baratos (33,3 €/MWh) | +57,0 M€ | +56,5 M€ |
| Los últimos 12 meses (80,5 €/MWh) | +6,1 M€ | +5,0 M€ |
| Los 12 meses más caros (193,3 €/MWh) | −115,6 M€ | −118,2 M€ |

El riesgo es el mismo en las dos. **La luz no ayuda a elegir entre ellas**, pero sí dice que hay que cerrar un buen contrato de electricidad antes de construir.

**Paso 4. Lee los motivos.**

- **Madrid:** no queda red libre; hay que comprar o compartir una parte de los 2.245 MW ya concedidos a otros. Falta agua (0,94 sobre 1). A cambio, ya tiene 31 centros de datos, y con ellos clientes y proveedores.
- **Zaragoza:** sobra energía renovable y el suelo es más barato (140 €/m² frente a 398). Pero los 89 MW libres son de **todo Aragón**: en los puntos de conexión de la provincia no queda nada, y el CPD necesita más de 70 MW. También habría que comprar o compartir red.

**Paso 5. Decide qué investigar.** La web no dice «construye en Madrid». Dice esto:

> Las dos encajan, dan casi el mismo dinero y tienen el mismo problema: **la red eléctrica**. Si lo importante es tener a los clientes cerca, Madrid. Si lo importante es la energía limpia y un suelo más barato, Zaragoza. En las dos, lo primero es conseguir el punto de conexión. Después, comprobar en la parcela la zona inundable, la Red Natura 2000 y la distancia a una subestación.

**Lo que enseña este ejemplo.** Una clase «alta» no quiere decir que no haya problemas. La red es el más serio aquí, y solo se ve al abrir la ficha: está en «Inversión, red y mercado», en «Red de transporte en la provincia».

## 8. Otro ejemplo: un campus de inteligencia artificial

Cambia el tipo a **Campus de IA** (300 MW). El mapa se da la vuelta: solo quedan 2 provincias en alta (A Coruña y Pontevedra), 14 en media, 34 en baja y 2 descartadas (Navarra y Ceuta).

![Mapa para un campus de IA de 300 MW](capturas/mapa_campus_ia.png)

¿Por qué? Porque ya no manda la cercanía a los clientes, sino tener red eléctrica y gente para construirlo. Necesita unos 335 MW de red y 3.000 obreros a la vez.

| Qué mirar | Badajoz | Zaragoza | Madrid |
|---|---|---|---|
| Clase | Media | Media | Baja |
| Idoneidad | 66,3 | 61,8 | 48,1 |
| VAN | 116 M€ | 117 M€ | 119 M€ |
| Red eléctrica libre en la comunidad | 4.462 MW | 89 MW | 0 MW |
| Red libre en el mejor punto de conexión («nudo más libre») | 774 MW | 0 MW | 0 MW |
| Energía renovable frente a la demanda | 303 % | 153 % | 3 % |

**La lección:** de las tres, Madrid tiene el VAN más alto y la peor clase. El VAN supone que el CPD se construye; si no hay red, no se construye. Por eso no se elige solo por el VAN. Badajoz es la única de las tres con un punto de conexión donde cabe el campus entero.

## 9. Cuánto te puedes fiar

### De los modelos

Parte de los datos no existe todavía, como la electricidad que se consumirá el año que viene. Eso lo calculan los **modelos**: programas que aprenden del pasado. A cada uno se le hace un examen con datos que no ha visto, y la pantalla **Modelos** publica la nota.

![Nota de cada modelo, con la línea del 85 % exigido](capturas/modelos_acierto.png)

Cinco de las ocho evaluaciones llegan al 85 % exigido. Las que no llegan se enseñan igual y se dice. El precio de la luz a un año está **solo para comparar**: falla, y por eso la web usa precios reales y no previstos.

La pregunta siguiente es si un modelo **importa**. La web rehace el mapa sin cada uno y cuenta cuántas provincias cambian de color:

![Provincias que cambian de clase al quitar cada modelo o dato](capturas/modelos_decide.png)

Quitar la previsión de renovables cambia 6 provincias de 52. Quitar la demanda de clientes cambia 34. Es decir: **lo que más decide es un dato medido, la población, y no una previsión**.

Si quieres entrar en el detalle, estas son las partes más útiles de la pantalla Modelos:

| Apartado | Úsalo para |
|---|---|
| **Qué pesa más en la clase** | Ver de un vistazo qué factores cuentan |
| **Qué importa en cada fase del CPD** | Saber qué preocupa en la obra y qué cuando ya funciona |
| **El cálculo completo de una provincia** | Enseñar la cuenta entera a otra persona |
| **Los modelos frente a los CPD reales** | Comprobar si el mapa se parece a la realidad |
| **Cada modelo, por dentro** | Buscar un modelo y ver sus datos, su nota y sus límites |

![Qué pesa más en la clase de un CPD Colocation](capturas/modelos.png)

![Ficha de un modelo: datos, candidatos, nota y uso](capturas/modelo_por_dentro.png)

### De los datos

La pantalla **Datos** dice de dónde sale todo: 22 fuentes, casi todas oficiales (INE, Red Eléctrica, NASA, ministerios). Para cada una muestra cuánto pesa, de qué fecha es y qué aporta.

![Fuentes ordenadas por su peso en la clase](capturas/datos.png)

## 10. Avisos y límites

### Avisos que puedes ver

| Aviso | Qué significa | Qué haces |
|---|---|---|
| **«2 avisos»** junto a «Panel» | Los datos son válidos, con límites conocidos | Púlsalo y léelos |
| **Pendiente de verificar** | Faltan condiciones que dependen de la parcela | Compruébalas sobre el terreno antes de decidir |
| **Publicación de más de siete días** | Los datos no son de esta semana | Nada, salvo que necesites lo último |
| **Sin conexión** en «Luz nacional» | Red Eléctrica no responde | Espera. No afecta a la clase |
| **Datos de respaldo** (sello naranja) | La web no encuentra la última publicación y usa una copia | Recarga. Si sigue, no uses las cifras y avisa |

![Avisos desplegados en la cabecera](capturas/avisos.png)

![Sello naranja de datos de respaldo](capturas/respaldo.png)

### Lo que la web no puede saber

- **La parcela.** Trabaja por provincias. Dos terrenos de la misma provincia pueden ser muy distintos.
- **El futuro de la luz.** El VAN supone el mismo precio durante 20 años. No pasará. Mira siempre el apartado «Precio de la luz».
- **Los contratos.** El alquiler, la ocupación (85 %) y el interés (7 %) son supuestos iguales para todas las provincias, pendientes de ajustar con datos de mercado.
- **La red exacta.** La capacidad libre es la de la comunidad, publicada en una fecha. La del punto de conexión la da el gestor de la red.
- **Permisos, vecinos y política.** No entran en el cálculo.

## 11. Adáptala a ti

**Colores.** Si confundes colores, elige otra paleta arriba a la derecha. La clase también va siempre escrita y con un icono, así que no dependes del color.

![Las cuatro opciones de color](capturas/colores.png)

| Opción | Para quién |
|---|---|
| Color normal | Sin dificultad con los colores |
| Rojo-verde | Protanopía y deuteranopía, las más comunes |
| Azul-amarillo | Tritanopía |
| Un solo tono | Cualquier tipo, o para imprimir en gris |

**Idioma.** Pulsa ES o EN. Para enviar un enlace en inglés, añade `?lang=en` a la dirección: <https://marcmunta.github.io/Proyecto-3/?lang=en>.

**Móvil.** Funciona igual, con el mapa arriba y la información debajo.

![La web en un móvil: mapa y ficha](capturas/movil.png)

**Teclado.** `Tab` pasa de un botón al siguiente, `Intro` pulsa y `Esc` vuelve atrás.

**Compartir.** La dirección guarda la pantalla y la provincia. Copia, por ejemplo, la de Madrid (`…/#/provincia/28`) y quien la abra verá su ficha. El tipo de CPD no va en la dirección: díselo.

**Tabla de datos.** Debajo de los gráficos, «Ver los datos» abre las cifras en una tabla que puedes copiar.

La web recuerda en tu navegador el tipo de CPD, los colores y el idioma. No pide registro ni contraseña.

## 12. El simulador

Es una aplicación aparte que se abre en el equipo donde está instalada ([cómo abrirla](1_Manual_de_instalacion_y_despliegue.md#45-abre-el-simulador)). Sirve para jugar con los supuestos: «¿y si el CPD fuera de 20 MW?», «¿y si lo refrigero con agua?».

![Simulador con los parámetros a la izquierda y el ranking a la derecha](capturas/simulador.png)

> **Los datos del simulador son inventados.** Sus 28 municipios existen, pero los indicadores son de demostración. Úsalo para entender cómo influye cada supuesto, nunca para comparar sitios reales. Para eso está la web.

1. Cambia un valor a la izquierda, por ejemplo «Potencia TI (MW)».
2. Mira cómo cambia el **Ranking**.
3. Elige un municipio en «Municipio para el detalle» y abre **Ficha municipio** o **Económico**.
4. En **Escenarios**, compara con la luz más cara o con sequía.

## 13. Preguntas frecuentes

### ¿Por qué mi provincia sale baja si hay sitio y la luz es barata?

Con Edge y Colocation pesa sobre todo tener clientes cerca. Prueba con Hiperescala o Campus de IA, donde mandan la red y la energía.

### ¿Por qué una provincia «media» tiene más VAN que una «alta»?

La clase mide cuánto encaja y el VAN, cuánto dinero deja. Los VAN son muy parecidos entre provincias, así que el color decide más que esa diferencia.

### ¿«Pendiente de verificar» quiere decir que algo va mal?

No. Quiere decir que falta información que solo se tiene con una parcela concreta. Les pasa a todas las provincias.

### La luz en directo está a 238 €/MWh. ¿Por qué el cálculo usa 80,5?

El directo es el precio de este momento. El cálculo usa la media real de 12 meses, porque un CPD paga luz durante años.

### ¿Cada cuánto se actualizan los datos?

La luz, la demanda y el tiempo, en directo. El resto, cuando el equipo publica: mira el mes en «Panel».

### ¿Puedo fiarme de la previsión del precio de la luz?

La de mañana acierta un 86,6 %. La de dentro de un año, solo un 30,4 %: por eso no se usa.

### ¿Puedo enseñar una cifra en un informe?

Sí. Indica el tipo de CPD, la provincia y el mes del panel, y copia los motivos que la acompañan.

### ¿Puedo descargar los datos?

Desde la web puedes copiar las tablas de «Ver los datos». Los ficheros completos están en el [repositorio](https://github.com/MarcMunta/Proyecto-3).

## 14. Glosario

| Palabra | Qué significa |
|---|---|
| **Capacidad libre** | Electricidad que la red aún puede dar a nuevos consumidores de la zona |
| **Capacidad otorgada** | Electricidad ya reservada por otros proyectos |
| **CAPEX** | Lo que cuesta construir el CPD |
| **Clase** | Alta, media, baja o descartada: el color del mapa |
| **CPD** | Centro de procesamiento de datos |
| **Demanda (en la idoneidad)** | Clientes cerca, medidos con la población |
| **Estrés hídrico** | Cuánta agua se gasta frente a la que hay. Cerca de 1 es mucho |
| **Filtro** | Condición necesaria. Si no se cumple, la provincia se descarta |
| **Idoneidad** | Nota de 0 a 100 de lo bien que encaja el CPD en la provincia |
| **Latencia** | Lo que tarda un dato en ir y volver, en milésimas de segundo (ms) |
| **MW, GWh y MWh** | El MW mide potencia (50 MW es un CPD grande). El MWh y el GWh miden consumo: 1 GWh son 1.000 MWh |
| **M€** | Millones de euros |
| **Modelo** | Programa que aprende de datos pasados para calcular uno que falta |
| **Nudo** | Punto de la red eléctrica donde se puede conectar un gran consumidor |
| **OPEX** | Lo que cuesta usar el CPD cada año |
| **Panel** | El conjunto de datos publicado. El mes indica hasta cuándo llega |
| **Precio de equilibrio** | Precio de la luz con el que el proyecto ni gana ni pierde |
| **PUE** | Electricidad total del CPD dividida entre la que usan los ordenadores. 1 sería perfecto; el resto es refrigeración |
| **Rack** | Armario donde van los ordenadores |
| **Recuperación** | Años que tarda en devolver la inversión |
| **Red Natura 2000** | Espacios naturales protegidos de la Unión Europea |
| **ROI** | Beneficio total comparado con la inversión. Un 91 % es ganar 91 € por cada 100 € invertidos |
| **Subestación** | Instalación donde el CPD se conecta a la red eléctrica |
| **VAN** | Valor actual neto: lo que queda, en dinero de hoy, tras recuperar la inversión y ganar un 7 % al año |
| **Viabilidad técnica** | Nota de 0 a 100 que suma energía, agua, conexión, costes, riesgos, suelo, mercado e impacto |
