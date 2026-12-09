import type { Diccionario } from "./tipos";

/** Frases exactas (español → inglés) de los datos que se muestran en la zona «mapa»: ficha, lista, tipos de CPD y fases. */
const exactos: Record<string, string> = {
  // Estado de la verificación territorial
  "Viable": "Viable",
  "Viable con condiciones": "Viable with conditions",
  "No viable": "Not viable",
  "Pendiente de verificar": "Pending verification",
  "La copia de respaldo carece de auditoría de filtros.": "The backup copy has no filter audit.",

  // Comprobaciones pendientes y datos que faltan
  "zona inundable": "flood zone",
  "Red Natura 2000": "Red Natura 2000",
  "distancia a subestación": "distance to substation",
  "distancia a la subestación": "distance to substation",
  "capacidad de acceso a la red": "grid access capacity",
  "subestaciones de 220/400 kV": "220/400 kV substations",
  "reservas de los embalses": "reservoir levels",
  "parcela dentro de Red Natura 2000": "plot inside Red Natura 2000",
  "peligrosidad sísmica (g)": "seismic hazard (g)",
  "precio y superficie de suelo industrial": "price and area of industrial land",
  "cobertura de fibra, autopista y aeropuerto": "fibre coverage, motorway and airport",

  // Tipos de CPD
  "Edge": "Edge",
  "Colocation": "Colocation",
  "Hiperescala": "Hyperscale",
  "Campus de IA": "AI campus",
  "CPD pequeño cerca de los usuarios; manda la latencia y la población cercana.":
    "Small data centre close to users; latency and nearby population matter most.",
  "Campus de entrenamiento de IA tipo Colossus (xAI, Memphis: 200.000 GPU y unos 300 MW; su fase 1 costó hasta 4.000 M$ con las GPU). Aquí solo se calcula la infraestructura (edificio, red y refrigeración líquida); las GPU las pone el cliente. Mandan la red eléctrica, la energía y el agua.":
    "AI training campus of the Colossus type (xAI, Memphis: 200,000 GPUs and about 300 MW; its phase 1 cost up to 4,000 M$ including the GPUs). Only the infrastructure is calculated here (building, grid and liquid cooling); the customer supplies the GPUs. The electricity grid, energy and water matter most.",

  // Modelos que usa cada tipo
  "Precio de la luz a 1 año": "Electricity price at 1 year",
  "Demanda eléctrica por comunidad": "Electricity demand by region",
  "Probabilidad de que la provincia tenga CPD": "Probability that the province has a data centre",
  "Temperatura (PUE y free cooling)": "Temperature (PUE and free cooling)",
  "Reservas de agua de los embalses": "Reservoir water reserves",
  "Generación renovable por comunidad": "Renewable generation by region",
  "Precio del gas (entrada del precio de la luz)": "Gas price (input to the electricity price)",
  "Capacidad de red y escenarios de demanda": "Grid capacity and demand scenarios",

  // Grandes campus anunciados
  "AWS (El Burgo de Ebro, Villanueva de Gállego), Blackstone/QTS en Calatorao (7.500 M€), Microsoft":
    "AWS (El Burgo de Ebro, Villanueva de Gállego), Blackstone/QTS in Calatorao (7,500 M€), Microsoft",
  "AWS (Huesca)": "AWS (Huesca)",
  "Nostrum Evergreen (1.900 M€)": "Nostrum Evergreen (1,900 M€)",
  "Meta en Talavera de la Reina (~1.000 M€, 125 ha, PSI aprobado en 2024), EdgeMode y Bloom en Mora (300 MW, 3.000 M€) y Box2bit de Capital Energy (con Guadalajara, 3.000 M€)":
    "Meta in Talavera de la Reina (~1,000 M€, 125 ha, PSI approved in 2024), EdgeMode and Bloom in Mora (300 MW, 3,000 M€) and Box2bit by Capital Energy (with Guadalajara, 3,000 M€)",
  "Nostrum GUA1 en El Ruiseñor (29 MW de TI, >1.000 M€) y Box2bit de Capital Energy (con Toledo)":
    "Nostrum GUA1 in El Ruiseñor (29 MW of IT load, >1,000 M€) and Box2bit by Capital Energy (with Toledo)",
  "Solaria en Puertollano (40 MW, hasta 200 MW, >150 M€)": "Solaria in Puertollano (40 MW, up to 200 MW, >150 M€)",

  // Fases del CPD: factores que separan a las provincias y motivos por los que otros modelos no lo hacen
  "Obreros que faltan en la provincia (frente a sus parados de construcción e industria)":
    "Workers missing in the province (against its unemployed in construction and industry)",
  "Precio del suelo urbano": "Urban land price",
  "Clima previsto para ese año (modelo de clima a 10 años): más calor, más PUE y más factura":
    "Forecast climate for that year (10-year climate model): more heat, higher PUE and a bigger bill",
  "Demanda eléctrica por comunidad a 1 año": "Electricity demand by region at 1 year",
  "Generación renovable por comunidad a 1 año": "Renewable generation by region at 1 year",
  "Porcentaje renovable por comunidad a 1 año": "Renewable share by region at 1 year",
  "Temperatura por provincia a 1 año": "Temperature by province at 1 year",
  "Reservas de agua a 1 año": "Water reserves at 1 year",
  "Operación del CPD (consumo y emisiones)": "Data-centre operation (consumption and emissions)",
  "Impacto eléctrico local (P2)": "Local electricity impact (P2)",
  "Atracción empresarial (sociedades creadas)": "Business attraction (companies created)",
  "Gas y tiempo (entradas del precio)": "Gas and weather (price inputs)",
  "Demanda eléctrica nacional a 10 años": "National electricity demand at 10 years",
  "Presencia actual de CPD (probabilidad)": "Current data-centre presence (probability)",
  "Riesgo sísmico anual": "Annual earthquake risk",
  "personas": "people",
  "Cambia la clase del mapa, no el flujo de caja: el mismo CPD paga y cobra lo mismo en cada provincia.":
    "Changes the map class, not the cash flow: the same data centre pays and earns the same in every province.",
  "Se enseña en la ficha: no cambia ni la clase ni el flujo de caja.": "Shown on the province sheet: it changes neither the class nor the cash flow.",
  "Prevé los 12 meses siguientes, que caen en la obra; en la operación manda el clima a 10 años.":
    "It forecasts the next 12 months, which fall in the construction phase; during operation the 10-year climate takes over.",
  "El PUE sale del clima previsto: su efecto está en la fila del clima a 10 años.": "PUE comes from the forecast climate: its effect is in the 10-year climate row.",
  "Es nacional: mueve el flujo de todas las provincias por igual, así que no las separa.":
    "It is national: it moves the cash flow of every province equally, so it does not tell them apart.",
  "Entra en el precio de la luz, que es nacional: no separa a las provincias.": "It feeds into the electricity price, which is national: it does not tell provinces apart.",
  "Es nacional: la misma cifra en todas las provincias.": "It is national: the same figure in every province.",
  "No se usa en la decisión.": "Not used in the decision.",
};

/** Traduce una lista «a, b, c» de las frases exactas de arriba (lo que no está se deja tal cual). */
const lista = (texto: string): string =>
  texto
    .split(", ")
    .map((x) => exactos[x] ?? x)
    .join(", ");

const plural = (n: string, uno: string, varios: string) => (Number(n) === 1 ? uno : varios);

/** Frases con cifras (motivos de la verificación territorial, descripciones de los tipos de CPD, años de las fases). */
const reglas: [RegExp, (m: RegExpMatchArray) => string][] = [
  [/^Pendiente de verificar: faltan datos de (.+)$/, (m) => `Pending verification: no data for ${lista(m[1]!)}`],
  [/^Sin dato de (.+): esa parte no se ha evaluado$/, (m) => `No data on ${lista(m[1]!)}: that part has not been assessed`],
  [
    /^Estrés hídrico alto \(([\d.,]+)\): requiere fuente de agua alternativa o refrigeración sin agua \((M\d+)\)$/,
    (m) => `High water stress (${m[1]}): needs an alternative water source or waterless cooling (${m[2]})`,
  ],
  [
    /^(\d+) terremotos? de magnitud ≥ (\d+) este año en la provincia$/,
    (m) => `${m[1]} ${plural(m[1]!, "earthquake", "earthquakes")} of magnitude ≥ ${m[2]} this year in the province`,
  ],
  [
    /^El (\d+) % de la provincia es Red Natura 2000: menos suelo disponible$/,
    (m) => `${m[1]}% of the province is Red Natura 2000: less land available`,
  ],
  [
    /^Ya hay (\d+) centros? de datos en la provincia \(ecosistema existente\)$/,
    (m) => `There ${plural(m[1]!, "is", "are")} already ${m[1]} ${plural(m[1]!, "data centre", "data centres")} in the province (existing ecosystem)`,
  ],
  [
    /^(.+) ya tiene (\d+) MW de red otorgados a nuevos grandes consumos: allí se concentran los proyectos de CPD que ya han reservado la red$/,
    (m) => `${m[1]} already has ${m[2]} MW of grid capacity granted to new large loads: this is where data-centre projects that have already reserved grid capacity are concentrated`,
  ],
  [
    /^Peligrosidad sísmica ([\d.,]+) g >= ([\d.,]+) g: diseño sísmico reforzado \((M\d+)\)$/,
    (m) => `Seismic hazard ${m[1]} g >= ${m[2]} g: reinforced seismic design (${m[3]})`,
  ],
  [
    /^Red insuficiente: el nudo con más capacidad libre de (.+) tiene ([\d.,]+) MW y este CPD pide ([\d.,]+) MW \(habría que ampliar la red o comprar capacidad ya otorgada\)$/,
    (m) => `Insufficient grid: the node with the most free capacity in ${m[1]} has ${m[2]} MW and this data centre needs ${m[3]} MW (the grid would have to be expanded or already-granted capacity bought)`,
  ],
  [
    /^Capacidad libre ([\d.,]+) MW < potencia total ([\d.,]+) MW, pero la zona ya tiene ([\d.,]+) MW otorgados a nuevos consumos \((M\d+)\): hay que comprar o compartir capacidad otorgada o ampliar la red$/,
    (m) => `Free capacity ${m[1]} MW < total power ${m[2]} MW, but the area already has ${m[3]} MW granted to new loads (${m[4]}): granted capacity has to be bought or shared, or the grid expanded`,
  ],
  [
    /^Capacidad de acceso ([\d.,]+) MW < potencia total ([\d.,]+) MW \((M\d+)\)$/,
    (m) => `Access capacity ${m[1]} MW < total power ${m[2]} MW (${m[3]})`,
  ],
  [
    /^Latencia RTT ([\d.,]+) ms > máximo ([\d.,]+) ms \((M\d+)\)$/,
    (m) => `RTT latency ${m[1]} ms > maximum ${m[2]} ms (${m[3]})`,
  ],
  [
    /^Mano de obra local corta para la obra: ([\d.,]+) parados en construcción e industria para ([\d.,]+) trabajadores en el pico \(habrá que traer personal de fuera\)$/,
    (m) => `Local workforce too small for the build: ${m[1]} unemployed in construction and industry for ${m[2]} workers at the peak (staff will have to be brought in)`,
  ],
  [/^Cumple todos los filtros eliminatorios \((.+)\)$/, (m) => `Passes all the exclusion filters (${m[1]})`],
  [
    /^Temperatura máxima histórica ([\d.,]+) °C: refrigeración de reserva \((M\d+)\)$/,
    (m) => `Record high temperature ${m[1]} °C: backup cooling (${m[2]})`,
  ],
  [
    /^Suelo industrial disponible ([\d.,]+) ha < ([\d.,]+) ha \((M\d+)\)$/,
    (m) => `Available industrial land ${m[1]} ha < ${m[2]} ha (${m[3]})`,
  ],
  [/^Espacio Red Natura 2000 \((M\d+)\): exclusión regulatoria$/, (m) => `Red Natura 2000 area (${m[1]}): excluded by regulation`],
  [/^Zona inundable \((M\d+)\): exclusión por riesgo de inundación$/, (m) => `Flood zone (${m[1]}): excluded because of flood risk`],
  [
    /^Subestación a ([\d.,]+) km; el límite para CPD > ([\d.,]+) MW es ([\d.,]+) km \((M\d+)\)$/,
    (m) => `Substation ${m[1]} km away; the limit for data centres > ${m[2]} MW is ${m[3]} km (${m[4]})`,
  ],

  // Tipos de CPD: la potencia sale en la descripción
  [
    /^CPD de referencia del proyecto \(([\d.,]+) MW de TI\) que alquila espacio y energía a varios clientes\.$/,
    (m) => `The project's reference data centre (${m[1]} MW of IT load), which rents space and power to several customers.`,
  ],
  [
    /^Campus de gran potencia \(([\d.,]+) MW de TI\) para nube e IA; mandan la red eléctrica, el agua y el suelo\.$/,
    (m) => `High-power campus (${m[1]} MW of IT load) for cloud and AI; the electricity grid, water and land matter most.`,
  ],

  // Años del calendario de las fases
  [/^Obra (\d+)$/, (m) => `Build ${m[1]}`],
  [/^Año (\d+)$/, (m) => `Year ${m[1]}`],
];

/** Textos de los datos (en español) que se muestran en la zona «mapa», con su traducción al inglés. */
export const DATOS_MAPA: Diccionario = { exactos, reglas };
