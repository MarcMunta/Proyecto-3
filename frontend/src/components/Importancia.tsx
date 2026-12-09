/**
 * Qué pesa más en la decisión: el peso de cada pieza en la idoneidad (de la que sale la clase), cuántos puntos separa de
 * verdad a la mejor y a la peor provincia, y de qué fuente sale cada indicador. Lee pesos y notas ya publicados por la
 * simulación (frontend/scripts/simular_provincias.py); aquí no se recalcula la clase.
 */
import type { Prediccion, ProvinciaPrediccion, TipoCpd } from "../data/prediccion";
import type { FichaModelo, UsoModelo } from "../data/previsiones";
import { num } from "../format";
import { t, td } from "../i18n";
import { conGlosario } from "./Glosario";
import { pctN } from "./EvaluacionesModelos";
import { NOMBRE_BLOQUE } from "./TipoCpd";

/**
 * Fuente de cada indicador del score, tal como se monta la tabla provincial en simular_provincias.py
 * (`cargar_provincias`): Red Eléctrica da la red y la energía; NASA POWER, el clima; PeeringDB, la conectividad…
 * Los costes son un cálculo propio con la luz de Red Eléctrica y el PUE del clima.
 */
export const FUENTE_INDICADOR: Record<string, string> = {
  capacidad_acceso_mw: "Red Eléctrica",
  tension_subestacion_kv: "OpenStreetMap",
  cobertura_renovable_pct: "Red Eléctrica",
  estres_hidrico_idx: "WRI Aqueduct",
  pue_aplicado: "NASA POWER",
  humedad_media_pct: "NASA POWER",
  latencia_rtt_ms: "PeeringDB",
  latencia_hubs_rtt_ms: "PeeringDB",
  peligrosidad_sismica_g: "BOE (NCSE-02)",
  temp_max_hist_c: "NASA POWER",
  dias_calor_extremo: "NASA POWER",
  precio_suelo_urbano_eur_m2: "Ministerio de Transportes",
  opex_eur: "Cálculo propio",
  capex_total_eur: "Cálculo propio",
  poblacion: "INE",
  tasa_paro: "SEPE",
  pct_estudios_superiores: "INE",
  cpd_existentes: "PeeringDB",
  capacidad_demanda_otorgada_mw: "Red Eléctrica",
  impacto_local_pct: "Red Eléctrica",
  co2_t: "Red Eléctrica",
};

/** Agrupa el nombre de una fuente del catálogo o de una ficha en su organismo («Red Eléctrica (REData)» → «Red Eléctrica»). */
export function familiaFuente(nombre: string): string {
  if (/^Red El[eé]ctrica/i.test(nombre)) return "Red Eléctrica";
  if (/^INE \(Tablas Input/i.test(nombre)) return "INE (tablas input-output)";
  if (/^INE\b/.test(nombre)) return "INE";
  if (/^NASA POWER/i.test(nombre)) return "NASA POWER";
  if (/^MITECO/i.test(nombre)) return "MITECO";
  if (/^EMSC/i.test(nombre)) return "EMSC";
  if (/^BOE/i.test(nombre)) return "BOE (NCSE-02)";
  if (/^OpenStreetMap/i.test(nombre)) return "OpenStreetMap";
  if (/^WRI/i.test(nombre)) return "WRI Aqueduct";
  if (/^Ministerio de Transportes/i.test(nombre)) return "Ministerio de Transportes";
  if (/^EEA Natura/i.test(nombre)) return "Red Natura 2000 (EEA)";
  return nombre.replace(/\s*\(.*\)\s*$/, "");
}

export interface IndicadorPeso { columna: string; nombre: string; fuente: string; peso: number }

export interface Factor {
  id: string;
  nombre: string;
  /** Parte de la idoneidad (0-1). */
  peso: number;
  /** Puntos de idoneidad que separa este factor entre la mejor y la peor provincia: peso × (máx. − mín.). */
  separa: number | null;
  porque: string;
  indicadores: IndicadorPeso[];
  /** Indicadores del bloque sin dato provincial (no cuentan). */
  sinDato: number;
}

/** Parte media de la luz en el gasto anual (OPEX) de las provincias del mapa activo, o null sin finanzas. */
export function parteLuzOpex(provincias: ProvinciaPrediccion[]): number | null {
  const partes = provincias.flatMap((d) => {
    const f = d.finanzas;
    if (!f?.opex_energia_eur) return [];
    const total = (f.opex_energia_eur ?? 0) + (f.opex_agua_eur ?? 0) + (f.opex_personal_eur ?? 0)
      + (f.opex_mantenimiento_eur ?? 0) + (f.opex_impuestos_eur ?? 0);
    return total > 0 ? [f.opex_energia_eur / total] : [];
  });
  return partes.length ? partes.reduce((s, v) => s + v, 0) / partes.length : null;
}

/** Por qué cuenta cada pieza: una frase, con cifras del propio mapa cuando las hay. */
function porQue(id: string, tipo: TipoCpd, provincias: ProvinciaPrediccion[]): string {
  const v = tipo.validacion;
  switch (id) {
    case "demanda":
      return v?.spearman_idoneidad != null && v.spearman_solo_tecnica != null
        ? t(`Los CPD se construyen cerca de sus clientes: con ella, el orden se parece al de los ${num(tipo.cpd_existentes_total ?? 0)} CPD que ya existen (Spearman ${num(v.spearman_idoneidad, 2)}; sin ella, ${num(v.spearman_solo_tecnica, 2)}).`,
          `Data centres are built close to their customers: with it, the ranking resembles that of the ${num(tipo.cpd_existentes_total ?? 0)} data centres that already exist (Spearman ${num(v.spearman_idoneidad, 2)}; without it, ${num(v.spearman_solo_tecnica, 2)}).`)
        : t("Los CPD se construyen cerca de sus clientes.", "Data centres are built close to their customers.");
    case "red_otorgada":
      return t("Dónde Red Eléctrica ya concede red a grandes consumos: allí se anuncian los campus.", "Where Red Eléctrica already grants grid access to large consumers: that is where campuses are announced.");
    case "energia": {
      const luz = parteLuzOpex(provincias);
      return luz != null
        ? t(`La luz es el ${num(luz * 100)} % del gasto anual y sin red suficiente no hay CPD.`, `Electricity is ${num(luz * 100)}% of annual spending, and without enough grid there is no data centre.`)
        : t("La luz es el mayor gasto y sin red suficiente no hay CPD.", "Electricity is the biggest cost, and without enough grid there is no data centre.");
    }
    case "agua_refrigeracion":
      return t("Enfriar gasta energía y agua: el clima fija el PUE y el estrés hídrico puede descartar.", "Cooling uses energy and water: climate sets the PUE and water stress can rule a province out.");
    case "conectividad":
      return tipo.latencia_max_ms != null
        ? t(`Latencia hasta clientes y nodos de internet: este tipo pide ${num(tipo.latencia_max_ms)} ms como mucho.`, `Latency to customers and internet nodes: this type asks for ${num(tipo.latencia_max_ms)} ms at most.`)
        : t("Latencia hasta clientes y nodos de internet.", "Latency to customers and internet nodes.");
    case "riesgos_naturales":
      return t("Terremotos y calor extremo ponen en riesgo los equipos y encarecen la refrigeración.", "Earthquakes and extreme heat put equipment at risk and make cooling more expensive.");
    case "suelo_regulatorio":
      return t("Precio del terreno: pesa más cuanto más grande es el campus.", "Land price: it weighs more the bigger the campus is.");
    case "costes":
      return t("Cuánto cuesta construirlo (CAPEX) y operarlo cada año (OPEX) aquí.", "How much it costs to build (CAPEX) and to run each year (OPEX) here.");
    case "mercado_talento":
      return t("Técnicos para operarlo y empresas cliente cerca.", "Technicians to run it and customer companies nearby.");
    case "impacto":
      return t("Cuánto pesa el CPD en el consumo eléctrico y las emisiones de la zona.", "How much the data centre weighs in the area's electricity use and emissions.");
    default:
      return "";
  }
}

const rango = (v: (number | null | undefined)[]): number | null => {
  const ok = v.filter((x): x is number => x != null && Number.isFinite(x));
  return ok.length > 1 ? Math.max(...ok) - Math.min(...ok) : null;
};
const separacion = (r: number | null, peso: number) => (r == null ? null : r * peso);

/**
 * Piezas de la idoneidad del tipo de CPD activo, de la que más pesa a la que menos.
 * Peso: demanda y red otorgada tal cual; cada bloque técnico, (1 − demanda − red) × su peso. Dentro del bloque los
 * indicadores con dato pesan igual (el bloque es su media, cpd.scoring.calcular_sub_scores).
 */
export function factoresDecision(prediccion: Prediccion, tipo: TipoCpd): Factor[] {
  const provincias = [...prediccion.provincias.values()];
  const pd = tipo.peso_demanda ?? 0;
  const po = tipo.peso_red_otorgada ?? 0;
  const pt = Math.max(0, 1 - pd - po);
  const factores: Factor[] = [];
  if (pd > 0) {
    factores.push({
      id: "demanda", nombre: t("Demanda de clientes", "Customer demand"), peso: pd, sinDato: 0,
      separa: separacion(rango(provincias.map((d) => d.score_demanda)), pd),
      porque: porQue("demanda", tipo, provincias),
      indicadores: [{ columna: "poblacion_demanda", nombre: t("Clientes cerca (población)", "Nearby customers (population)"), fuente: "INE", peso: pd }],
    });
  }
  if (po > 0) {
    factores.push({
      id: "red_otorgada", nombre: t("Red ya otorgada", "Grid already granted"), peso: po, sinDato: 0,
      separa: separacion(rango(provincias.map((d) => d.score_red_otorgada)), po),
      porque: porQue("red_otorgada", tipo, provincias),
      indicadores: [{ columna: "red_otorgada_ccaa", nombre: t("Red otorgada a grandes consumos en la comunidad", "Grid granted to large consumers in the region"), fuente: "Red Eléctrica", peso: po }],
    });
  }
  const suma = Object.values(tipo.pesos).reduce((s, p) => s + p, 0) || 1;
  for (const [bloque, w] of Object.entries(tipo.pesos)) {
    const peso = (pt * w) / suma;
    const def = prediccion.bloques?.find((b) => b.id === bloque);
    const conDato = def?.indicadores.filter((i) => i.conDatos) ?? [];
    factores.push({
      id: bloque, nombre: NOMBRE_BLOQUE[bloque] ?? bloque, peso,
      separa: separacion(rango(provincias.map((d) => d.sub_scores?.[bloque])), peso),
      porque: porQue(bloque, tipo, provincias),
      sinDato: (def?.indicadores.length ?? 0) - conDato.length,
      indicadores: conDato.map((i) => ({
        columna: i.columna, nombre: td(i.nombre), fuente: FUENTE_INDICADOR[i.columna] ?? "—", peso: peso / conDato.length,
      })),
    });
  }
  // A igual peso, primero el que más separa a las provincias.
  return factores.sort((a, b) => (Math.abs(b.peso - a.peso) > 1e-9 ? b.peso - a.peso : (b.separa ?? 0) - (a.separa ?? 0)));
}

export interface FuentePeso { fuente: string; peso: number; indicadores: IndicadorPeso[] }

/** Peso de cada fuente en la clase: suma de los indicadores que aporta, de la que más pesa a la que menos. */
export function fuentesDecision(factores: Factor[]): FuentePeso[] {
  const porFuente = new Map<string, FuentePeso>();
  for (const ind of factores.flatMap((f) => f.indicadores)) {
    const g = porFuente.get(ind.fuente) ?? { fuente: ind.fuente, peso: 0, indicadores: [] };
    g.peso += ind.peso;
    g.indicadores.push(ind);
    porFuente.set(ind.fuente, g);
  }
  return [...porFuente.values()].map((g) => ({ ...g, indicadores: g.indicadores.sort((a, b) => b.peso - a.peso) }))
    .sort((a, b) => b.peso - a.peso);
}

export const pctPeso = (v: number) => pctN(v * 100, v < 0.095 ? 1 : 0);

/** Ranking de las piezas de la clase: peso, puntos que separan provincias, por qué cuenta y de qué indicadores sale. */
export function RankingFactores({ factores }: { factores: Factor[] }) {
  if (!factores.length) return null;
  const max = factores[0]!.peso || 1;
  return (
    <div className="importa">
      <div className="importa-cab" aria-hidden="true">
        <span />
        <span>{t("Pieza y por qué cuenta", "Piece and why it counts")}</span>
        <span>{t("Peso en la clase", "Weight in the class")}</span>
        <span>{t("Separa", "Spread")}</span>
      </div>
      <ol>
        {factores.map((f, i) => (
          <li key={f.id} className={i < 3 ? "es-clave" : undefined}>
            <details>
              <summary>
                <span className="importa-n" aria-hidden="true">{i + 1}</span>
                <span className="importa-nombre">
                  {f.nombre}
                  <small>{conGlosario(f.porque)}</small>
                </span>
                <span className="importa-peso">
                  <span className="importa-pista" aria-hidden="true"><span style={{ width: `${(f.peso / max) * 100}%` }} /></span>
                  <strong>{pctPeso(f.peso)}</strong>
                </span>
                <span className="importa-separa">
                  {f.separa != null ? <>{num(f.separa, f.separa < 10 ? 1 : 0)}<small> {t("pts", "pts")}</small></> : "—"}
                  <span className="sr-only"> {t("de idoneidad entre la mejor y la peor provincia", "of suitability between the best and the worst province")}</span>
                </span>
              </summary>
              <ul className="importa-ind">
                {f.indicadores.map((ind) => (
                  <li key={ind.columna}>
                    <span>{conGlosario(ind.nombre)}</span>
                    <span className="fuente-chip">{td(ind.fuente)}</span>
                    <strong>{pctPeso(ind.peso)}</strong>
                  </li>
                ))}
                {f.sinDato > 0 && (
                  <li className="sin-dato">
                    <span>{num(f.sinDato)} {f.sinDato === 1 ? t("indicador", "indicator") : t("indicadores", "indicators")} {t("sin dato por provincia: no cuentan", "without data by province: not counted")}</span>
                  </li>
                )}
              </ul>
            </details>
          </li>
        ))}
      </ol>
    </div>
  );
}

export const ETIQUETA_USO: Record<UsoModelo, string> = {
  get decision() { return t("decide la clase", "decides the class"); },
  get escenario() { return t("escenario", "scenario"); },
  get entrada() { return t("entrada de otro modelo", "input to another model"); },
  get contexto() { return t("contexto", "context"); },
  get no_usado() { return t("no se usa", "not used"); },
};

export interface FuenteDatos { fuente: string; peso: number; indicadores: IndicadorPeso[]; modelos: { nombre: string; uso: UsoModelo }[] }

/** Fuentes del catálogo con su peso en la clase y los modelos que alimentan, de la que más pesa a la que menos. */
export function fuentesConPapel(fuentesCatalogo: string[], factores: Factor[], fichas: FichaModelo[]): FuenteDatos[] {
  const pesos = new Map(fuentesDecision(factores).map((f) => [f.fuente, f]));
  const familias = [...new Set([...fuentesCatalogo.map(familiaFuente), ...pesos.keys()])].filter((f) => f !== "Cálculo propio");
  return familias.map((fuente) => {
    const modelos = new Map<string, UsoModelo>();
    for (const f of fichas) if (f.datos.some((d) => familiaFuente(d.fuente) === fuente)) modelos.set(td(f.nombre), f.uso);
    return {
      fuente, peso: pesos.get(fuente)?.peso ?? 0, indicadores: pesos.get(fuente)?.indicadores ?? [],
      modelos: [...modelos].map(([nombre, uso]) => ({ nombre, uso })),
    };
  }).sort((a, b) => b.peso - a.peso || b.modelos.length - a.modelos.length || a.fuente.localeCompare(b.fuente, "es"));
}

/** Papel de una fuente sin peso en la clase: los modelos que alimenta, o lo que aporta al mapa. */
export function papelFuente(f: FuenteDatos): string {
  if (!f.modelos.length) {
    if (f.fuente === "Eurostat GISCO") return t("límites de las provincias en el mapa", "province boundaries on the map");
    if (f.fuente === "Open-Meteo") return t("tiempo actual en la ficha", "current weather in the sheet");
    if (f.fuente === "INE (tablas input-output)") return t("empleo e impacto económico", "jobs and economic impact");
    if (f.fuente === "Red Natura 2000 (EEA)") return t("filtro de zonas protegidas", "protected-areas filter");
    return t("contexto de la ficha", "context for the sheet");
  }
  return f.modelos.map((m) => `${m.nombre} (${ETIQUETA_USO[m.uso]})`).join(" · ");
}

/** Ranking de fuentes por su peso en la clase: barra y qué indicadores aportan; debajo, las que no pesan y su papel. */
export function RankingFuentes({ fuentes }: { fuentes: FuenteDatos[] }) {
  const con = fuentes.filter((f) => f.peso > 0);
  const sin = fuentes.filter((f) => f.peso === 0);
  const max = con[0]?.peso || 1;
  return (
    <div className="importa importa-fuentes">
      <ol>
        {con.map((f, i) => (
          <li key={f.fuente} className={i < 3 ? "es-clave" : undefined}>
            <div className="importa-fila">
              <span className="importa-n" aria-hidden="true">{i + 1}</span>
              <span className="importa-nombre">
                {td(f.fuente)}
                <small>{[...new Set(f.indicadores.map((x) => x.nombre.replace(/\s*\([^)]*\)$/, "")))].join(" · ")}</small>
              </span>
              <span className="importa-peso">
                <span className="importa-pista" aria-hidden="true"><span style={{ width: `${(f.peso / max) * 100}%` }} /></span>
                <strong>{pctPeso(f.peso)}</strong>
              </span>
            </div>
          </li>
        ))}
      </ol>
      {sin.length > 0 && (
        <div className="importa-resto">
          <h4 className="datos-h4">{t("Sin peso directo en la clase", "No direct weight in the class")} <span className="h-nota">{t("alimentan modelos, filtros o la ficha", "they feed models, filters or the sheet")}</span></h4>
          <ul>
            {sin.map((f) => <li key={f.fuente}><strong>{td(f.fuente)}</strong> <span>{papelFuente(f)}</span></li>)}
          </ul>
        </div>
      )}
    </div>
  );
}
