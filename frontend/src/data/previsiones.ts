/**
 * Salidas de los modelos a 1 año (python -m cpd.modelos → data/curated/modelos/previsiones_1_anio.json, que npm run data
 * copia a public/data/previsiones.json): demanda y generación renovable de cada comunidad, reservas de agua de cada
 * ámbito y temperatura de cada provincia, mes a mes. El precio de la luz del VAN, la cuota renovable y las sociedades creadas
 * son datos reales, no previsiones (docs/analisis/seleccion_modelos.md). Aparte viajan los exámenes del modelo municipal,
 * del precio diario de la luz (./luz) y de las zonas con terremotos (./sismico).
 */

import type { ExamenMunicipal, PueReal } from "./examen";
import { normalizarExamenMunicipal, normalizarPueReal } from "./examen";
import type { PrecioLuz } from "./luz";
import { normalizarPrecioLuz } from "./luz";
import type { Sismico } from "./sismico";
import { normalizarSismico } from "./sismico";

export interface PuntoMes {
  /** AAAA-MM */
  mes: string;
  valor: number;
}

export interface PuntoPrevision extends PuntoMes {
  inferior: number | null;
  superior: number | null;
}

export interface SeriePrevista {
  modelo: string;
  miembros: string[];
  /** Error medio a 1 año del modelo en validación y test (MAPE en %, o MAE en la unidad de la serie). */
  errorValidacion: number | null;
  errorTest: number | null;
  /** Acierto (100 − WAPE, %) en validación y test, y si cumple el requisito (85 % ≤ acierto < 99,9 %). */
  aciertoValidacion: number | null;
  aciertoTest: number | null;
  historia: PuntoMes[];
  prevision: PuntoPrevision[];
}

export interface TemperaturaPrevista extends SeriePrevista {
  nombre: string;
  /** Media (°C) de los últimos 12 meses reales y de los 12 meses previstos, con su intervalo 10-90 %. */
  media12m: number | null;
  mediaPrevista: number | null;
  mediaInferior: number | null;
  mediaSuperior: number | null;
}

/** Media de 12 meses seguidos del precio de la luz (€/MWh) y su periodo (AAAA-MM). */
export interface Precio12m {
  valor: number;
  desde: string | null;
  hasta: string | null;
}

/** Precio de la luz observado (€/MWh), el que usa el VAN. A un año no se puede prever: la incertidumbre se enseña con el tramo más barato y el más caro. */
export interface PrecioReal {
  /** Primer mes del histórico (AAAA-MM). */
  desde: string | null;
  historia: PuntoMes[];
  ultimoMes: string | null;
  ultimoMesValor: number | null;
  media12m: number | null;
  media12mHasta: string | null;
  minimo12m: Precio12m | null;
  maximo12m: Precio12m | null;
}

/** % de generación renovable de una comunidad, observado. */
export interface RenovableReal {
  nombre: string;
  /** Último mes con dato (AAAA-MM). */
  hasta: string | null;
  media12m: number | null;
  historia: PuntoMes[];
}

export interface OperacionPrevista {
  pue: number | null;
  consumoMwh: number | null;
  /** t CO2/año con el mix de generación de su comunidad: previstas y del último año. */
  emisionesT: number | null;
  emisionesActualT: number | null;
  /** Reserva mínima prevista de los embalses del ámbito en los 12 meses siguientes (%) y su mes (AAAA-MM). */
  reservaMinimaPct: number | null;
  mesReservaMinima: string | null;
  /** Acierto de punta a punta (100 − WAPE, %) del consumo anual. */
  aciertoConsumo: number | null;
}

export interface ImpactoLocal {
  /** % del consumo del CPD sobre la demanda eléctrica de su comunidad (último año), y habitantes equivalentes. */
  pctDemanda: number | null;
  habitantesElectricidad: number | null;
  /** % de la capacidad de acceso libre de la red de su comunidad que ocuparía la potencia máxima del CPD. */
  pctCapacidad: number | null;
  capacidadLibreMw: number | null;
  sinCapacidadLibre: boolean;
  /** % del agua distribuida por la red pública de su comunidad (INE) y habitantes equivalentes. */
  pctAgua: number | null;
  habitantesAgua: number | null;
  anioAgua: number | null;
}

export interface Socioeconomico {
  /** Construcción (una vez): empleos-año y M€ del CAPEX que se quedan en España. */
  empleoObra: number | null;
  inversionEspanaMeur: number | null;
  /** Operación (cada año): plantilla, empleo en proveedores, VAB total (M€) y multiplicador de empleo. */
  empleoDirecto: number | null;
  empleoIndirecto: number | null;
  vabTotalMeur: number | null;
  multiplicador: number | null;
  anioPib: number | null;
  /** Por provincia: VAB directo / PIB provincial (%) y empleo directo / paro registrado (%). */
  provincias: Map<string, { pctPib: number | null; pctParoDirecto: number | null }>;
}

export interface EvaluacionModelo {
  modelo: string;
  estado: string;
  definicion: string | null;
  aciertoValidacion: number | null;
  aciertoTest: number | null;
  metodo: { nombre: string; miembros: string[] } | null;
}

/** Para qué se usa un modelo en la decisión (cpd.modelos.fichas.USOS). */
/** decision: cambia la clase; operar: ayuda a operar el CPD; contexto: se enseña; comparar: no se usa, es el contraejemplo. */
export type UsoModelo = "decision" | "operar" | "contexto" | "comparar";

/** Un dato de entrada de un modelo, con el periodo medido sobre la tabla curada. */
export interface DatoFicha {
  fuente: string;
  variable: string;
  unidad: string | null;
  desde: string | null;
  hasta: string | null;
  observaciones: number | null;
  series: number | null;
}

/** Candidato probado en el backtesting, con su acierto (%). En el de conteo (CPD por municipio), su devianza de Poisson
 *  × 1.000, su ROC-AUC y el % de CPD que captura en el 1 % de los municipios. */
export interface CandidatoFicha {
  modelo: string;
  validacion: number | null;
  prueba: number | null;
  rocAuc: number | null;
  devianza: number | null;
  captura: number | null;
  elegido: boolean;
  enCombinacion: boolean;
}

/**
 * Significancia del modelo frente a una referencia ingenua (cpd.modelos.significancia): Diebold-Mariano (HLN) en las
 * series y por municipio en el modelo de conteo. p-valor unilateral; significativo si p < 0,05.
 */
export interface ContrasteModelo {
  prueba: string;
  referencia: string;
  particion: string | null;
  /** Orígenes de validación (series) o municipios (modelo municipal). */
  n: number | null;
  horizonte: number | null;
  /** Estadístico DM corregido. */
  estadistico: number | null;
  pValor: number | null;
  /** Cuánto menos yerra que la referencia (%), con los mismos puntos. */
  mejoraPct: number | null;
  significativo: boolean;
  /** Regla «o significativo, o la referencia»: mejor candidato de la validación y si se acabó usando la referencia. */
  candidato: string | null;
  usaReferencia: boolean;
  /** Por qué no se pudo contrastar (pocos orígenes para el horizonte). */
  motivo: string | null;
}

export function leerContraste(v: unknown): ContrasteModelo | null {
  if (!v || typeof v !== "object") return null;
  const c = v as Record<string, unknown>;
  const prueba = texto(c.prueba);
  const referencia = texto(c.referencia);
  if (!prueba || !referencia) return null;
  return {
    prueba, referencia, particion: texto(c.particion), n: numero(c.n), horizonte: numero(c.horizonte),
    estadistico: numero(c.estadistico), pValor: numero(c.p_valor), mejoraPct: numero(c.mejora_pct),
    significativo: c.significativo === true,
    candidato: texto(c.candidato), usaReferencia: c.usa_referencia === true, motivo: texto(c.motivo),
  };
}

/** Ficha técnica de un modelo (cpd.modelos.fichas): pregunta, uso, datos, método, cálculo, evaluación y candidatos. */
export interface FichaModelo {
  id: string;
  nombre: string;
  /** Filas de la tabla de acierto que explica esta ficha. */
  filas: string[];
  pregunta: string;
  uso: UsoModelo;
  usoEtiqueta: string;
  usoTexto: string;
  /** Claves de la ablación de `tipos_cpd[].importancia` que miden este modelo. */
  importancia: string[];
  datos: DatoFicha[];
  metodo: string;
  calculo: string[];
  evaluacion: string;
  limitaciones: string;
  grupos: { etiqueta: string | null; elegido: string | null; miembros: string[]; candidatos: CandidatoFicha[]; contraste: ContrasteModelo | null }[];
  /** Significancia de la cadena sin candidatos propios (operación del CPD). */
  contraste: ContrasteModelo | null;
}

export interface Previsiones {
  generado: string | null;
  precio: PrecioReal | null;
  /** Por código INE de comunidad (dos dígitos). */
  demanda: Map<string, SeriePrevista & { nombre: string }>;
  demandaModelo: { modelo: string; miembros: string[]; errorValidacion: number | null; errorTest: number | null } | null;
  /** Reserva de los embalses por ámbito hidrográfico (%). */
  reservas: Map<string, SeriePrevista>;
  /** Temperatura media mensual (°C) por código INE de provincia, y la media del último año y de los 12 meses previstos. */
  temperatura: Map<string, TemperaturaPrevista>;
  /** % de generación renovable observado por código INE de comunidad. */
  renovables: Map<string, RenovableReal>;
  /** Generación renovable prevista (MWh al mes) por código INE de comunidad. */
  generacion: Map<string, SeriePrevista & { nombre: string }>;
  /** Operación prevista del CPD de referencia en los 12 meses siguientes, por código INE de provincia (objetivo A3). */
  operacion: Map<string, OperacionPrevista>;
  /** Impacto del CPD sobre la electricidad, la red y el agua de su comunidad, por provincia (P2). */
  impacto: Map<string, ImpactoLocal>;
  /** Empleo, inversión inducida y PIB (tablas input-output del INE; E39-E41). */
  socioeconomico: Socioeconomico | null;
  /** Atracción empresarial (E42): sociedades creadas en los últimos 12 meses por 10.000 habitantes (INE). */
  empresas: {
    hasta: string | null;
    provincias: Map<string, { por10000: number | null; cambioPct: number | null }>;
  } | null;
  /** Energía de la red otorgada y en trámite frente a la demanda actual de cada comunidad (%), escenarios P5. */
  redOtorgada: Map<string, { pctOtorgada: number | null; pctPendiente: number | null; factor: number | null }>;
  /** Requisito de acierto por modelo. */
  control: EvaluacionModelo[];
  escenarioDemanda: { mwOtorgados: number | null; factor: number | null; twhOtorgados: number | null } | null;
  /** Fichas técnicas de los modelos (vacío en versiones publicadas antes de que existieran). */
  fichas: FichaModelo[];
  /** Comparaciones con CPD reales: examen del modelo municipal y PUE publicado (null en versiones anteriores). */
  examenMunicipal: ExamenMunicipal | null;
  pueReal: PueReal | null;
  /** El precio de la luz de mañana a un año: hasta dónde acierta el mismo método. */
  precioLuz: PrecioLuz | null;
  /** Zonas de unos 25 km con algún terremoto en 12 meses. */
  sismico: Sismico | null;
  /** Nombre legible de cada candidato (el de los informes de docs/analisis). */
  nombresModelo: Record<string, string>;
}

/** Media de 12 meses con su periodo; null si no trae valor. */
function precio12m(v: unknown): Precio12m | null {
  const x = v as Record<string, unknown> | null | undefined;
  const valor = numero(x?.valor);
  return valor == null ? null : { valor, desde: esMes(x?.desde) ? x!.desde as string : null, hasta: esMes(x?.hasta) ? x!.hasta as string : null };
}

/** Nombres legibles de los candidatos: solo pares texto → texto. */
export function normalizarNombres(v: unknown): Record<string, string> {
  const crudo = (v as Record<string, unknown> | undefined)?.nombres;
  if (!crudo || typeof crudo !== "object") return {};
  return Object.fromEntries(Object.entries(crudo as Record<string, unknown>).flatMap(([k, x]) => (texto(x) ? [[k, texto(x)!]] : [])));
}

const USOS_MODELO: readonly UsoModelo[] = ["decision", "operar", "contexto", "comparar"];
const textos = (v: unknown): string[] => (Array.isArray(v) ? v.flatMap((x) => (texto(x) ? [texto(x)!] : [])) : []);

/** Valida las fichas técnicas; una ficha sin nombre, pregunta o uso conocido se descarta. */
export function normalizarFichas(v: unknown): FichaModelo[] {
  const lista = (v as Record<string, unknown> | undefined)?.fichas;
  if (!Array.isArray(lista)) return [];
  return lista.flatMap((f): FichaModelo[] => {
    const x = f as Record<string, unknown>;
    const id = texto(x?.id);
    const nombre = texto(x?.nombre);
    const pregunta = texto(x?.pregunta);
    const uso = USOS_MODELO.find((u) => u === x?.uso);
    if (!id || !nombre || !pregunta || !uso) return [];
    const datos = Array.isArray(x.datos) ? x.datos.flatMap((d): DatoFicha[] => {
      const y = d as Record<string, unknown>;
      const fuente = texto(y?.fuente);
      const variable = texto(y?.variable);
      return fuente && variable ? [{
        fuente, variable, unidad: texto(y.unidad), desde: texto(y.desde), hasta: texto(y.hasta),
        observaciones: numero(y.observaciones), series: numero(y.series),
      }] : [];
    }) : [];
    const grupos = Array.isArray(x.grupos) ? x.grupos.map((g) => {
      const y = g as Record<string, unknown>;
      const candidatos = Array.isArray(y?.candidatos) ? y.candidatos.flatMap((c): CandidatoFicha[] => {
        const z = c as Record<string, unknown>;
        const modelo = texto(z?.modelo);
        return modelo ? [{
          modelo, validacion: numero(z.validacion), prueba: numero(z.prueba), rocAuc: numero(z.roc_auc),
          devianza: numero(z.devianza), captura: numero(z.captura), elegido: z.elegido === true, enCombinacion: z.en_combinacion === true,
        }] : [];
      }) : [];
      return { etiqueta: texto(y?.etiqueta), elegido: texto(y?.elegido), miembros: miembros(y?.miembros), candidatos, contraste: leerContraste(y?.contraste) };
    }) : [];
    return [{
      id, nombre, filas: textos(x.filas), pregunta, uso, usoEtiqueta: texto(x.uso_etiqueta) ?? uso,
      usoTexto: texto(x.uso_texto) ?? "", importancia: textos(x.importancia), datos, metodo: texto(x.metodo) ?? "",
      calculo: textos(x.calculo), evaluacion: texto(x.evaluacion) ?? "", limitaciones: texto(x.limitaciones) ?? "", grupos,
      contraste: leerContraste(x.contraste),
    }];
  });
}

/** Mínimo de acierto exigido a los modelos (cpd.modelos.metricas.ACIERTO_MINIMO). */
export const ACIERTO_MINIMO = 85;

const numero = (v: unknown): number | null => {
  const n = typeof v === "number" ? v : typeof v === "string" && v.trim() ? Number(v) : NaN;
  return Number.isFinite(n) ? n : null;
};
const texto = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);
const esMes = (v: unknown): v is string => typeof v === "string" && /^\d{4}-\d{2}$/.test(v);

function puntos(v: unknown): PuntoMes[] {
  if (!Array.isArray(v)) return [];
  return v.flatMap((p) => {
    const valor = numero((p as Record<string, unknown>)?.valor);
    const mes = (p as Record<string, unknown>)?.mes;
    return esMes(mes) && valor != null ? [{ mes, valor }] : [];
  });
}

function puntosPrevision(v: unknown): PuntoPrevision[] {
  if (!Array.isArray(v)) return [];
  return v.flatMap((p) => {
    const fila = p as Record<string, unknown>;
    const valor = numero(fila?.valor);
    return esMes(fila?.mes) && valor != null ? [{ mes: fila.mes, valor, inferior: numero(fila.inferior), superior: numero(fila.superior) }] : [];
  });
}

const miembros = (v: unknown): string[] => (Array.isArray(v) ? v.filter((m): m is string => typeof m === "string") : []);

/** Valida el JSON de previsiones; lo que no tenga forma válida se descarta (nunca se rellena). */
export function normalizarPrevisiones(json: unknown): Previsiones | null {
  if (!json || typeof json !== "object") return null;
  const raiz = json as Record<string, Record<string, unknown> | undefined>;
  const p = raiz.precio;
  const historiaPrecio = puntos(p?.historia);
  const precio: PrecioReal | null = p && historiaPrecio.length ? {
    desde: esMes(p.desde) ? p.desde : null, historia: historiaPrecio,
    ultimoMes: esMes(p.ultimo_mes) ? p.ultimo_mes : null, ultimoMesValor: numero(p.ultimo_mes_valor),
    media12m: numero(p.media_12m), media12mHasta: esMes(p.media_12m_hasta) ? p.media_12m_hasta : null,
    minimo12m: precio12m(p.minimo_12m), maximo12m: precio12m(p.maximo_12m),
  } : null;
  const d = raiz.demanda;
  const demanda = new Map<string, SeriePrevista & { nombre: string }>();
  let demandaModelo: Previsiones["demandaModelo"] = null;
  if (d && texto(d.modelo)) {
    demandaModelo = { modelo: texto(d.modelo)!, miembros: miembros(d.miembros), errorValidacion: numero(d.error_validacion), errorTest: numero(d.error_test) };
    const porCcaa = d.ccaa && typeof d.ccaa === "object" ? (d.ccaa as Record<string, Record<string, unknown>>) : {};
    for (const [codigo, c] of Object.entries(porCcaa)) {
      if (!/^\d{2}$/.test(codigo) || !c) continue;
      const prevision = puntosPrevision(c.prevision);
      if (!prevision.length) continue;
      demanda.set(codigo, { ...demandaModelo, aciertoValidacion: numero(d.acierto_validacion), aciertoTest: numero(d.acierto_test), nombre: texto(c.nombre) ?? codigo, historia: puntos(c.historia), prevision });
    }
  }
  const reservas = new Map<string, SeriePrevista>();
  const r = raiz.reservas;
  if (r && texto(r.modelo)) {
    const porAmbito = r.ambitos && typeof r.ambitos === "object" ? (r.ambitos as Record<string, Record<string, unknown>>) : {};
    for (const [ambito, a] of Object.entries(porAmbito)) {
      const prevision = puntosPrevision(a?.prevision);
      if (!prevision.length) continue;
      reservas.set(ambito, {
        modelo: texto(r.modelo)!, miembros: miembros(r.miembros), errorValidacion: numero(r.error_validacion), errorTest: numero(r.error_test),
        aciertoValidacion: numero(r.acierto_validacion), aciertoTest: numero(r.acierto_test), historia: puntos(a.historia), prevision,
      });
    }
  }
  const temperatura = new Map<string, TemperaturaPrevista>();
  const t = raiz.temperatura;
  if (t && texto(t.modelo)) {
    const porProvincia = t.provincias && typeof t.provincias === "object" ? (t.provincias as Record<string, Record<string, unknown>>) : {};
    for (const [codigo, a] of Object.entries(porProvincia)) {
      const prevision = puntosPrevision(a?.prevision);
      if (!/^\d{2}$/.test(codigo) || !prevision.length) continue;
      temperatura.set(codigo, {
        modelo: texto(t.modelo)!, miembros: miembros(t.miembros), errorValidacion: numero(t.error_validacion), errorTest: numero(t.error_test),
        aciertoValidacion: numero(t.acierto_validacion), aciertoTest: numero(t.acierto_test), historia: puntos(a.historia), prevision,
        nombre: texto(a.nombre) ?? codigo, media12m: numero(a.media_12m_actual), mediaPrevista: numero(a.media_prevista),
        mediaInferior: numero(a.media_inferior), mediaSuperior: numero(a.media_superior),
      });
    }
  }
  const renovables = new Map<string, RenovableReal>();
  const v = raiz.renovables;
  if (v?.ccaa && typeof v.ccaa === "object") {
    for (const [codigo, a] of Object.entries(v.ccaa as Record<string, Record<string, unknown>>)) {
      const historia = puntos(a?.historia);
      if (!/^\d{2}$/.test(codigo) || !historia.length) continue;
      renovables.set(codigo, { nombre: texto(a.nombre) ?? codigo, hasta: esMes(a.hasta) ? a.hasta : null, media12m: numero(a.media_12m_actual), historia });
    }
  }
  const generacion = new Map<string, SeriePrevista & { nombre: string }>();
  const g = raiz.cobertura_renovable;
  if (g && texto(g.modelo) && g.ccaa && typeof g.ccaa === "object") {
    for (const [codigo, a] of Object.entries(g.ccaa as Record<string, Record<string, unknown>>)) {
      const prevision = puntosPrevision(a?.prevision);
      if (!/^\d{2}$/.test(codigo) || !prevision.length) continue;
      generacion.set(codigo, {
        modelo: texto(g.modelo)!, miembros: miembros(g.miembros), errorValidacion: numero(g.error_validacion), errorTest: numero(g.error_test),
        aciertoValidacion: numero(g.acierto_validacion), aciertoTest: numero(g.acierto_test), historia: puntos(a.historia), prevision,
        nombre: texto(a.nombre) ?? codigo,
      });
    }
  }
  const operacion = new Map<string, OperacionPrevista>();
  const o = raiz.operacion;
  if (o && o.provincias && typeof o.provincias === "object") {
    for (const [codigo, f] of Object.entries(o.provincias as Record<string, Record<string, unknown>>)) {
      if (!/^\d{2}$/.test(codigo) || !f) continue;
      operacion.set(codigo, {
        pue: numero(f.pue_previsto), consumoMwh: numero(f.consumo_previsto_mwh), emisionesT: numero(f.emisiones_previsto_t),
        emisionesActualT: numero(f.emisiones_actual_t), reservaMinimaPct: numero(f.reserva_minima_prevista_pct),
        mesReservaMinima: esMes(f.mes_reserva_minima) ? f.mes_reserva_minima : null,
        aciertoConsumo: numero(o.acierto_consumo),
      });
    }
  }
  const impacto = new Map<string, ImpactoLocal>();
  const il = raiz.impacto_local;
  if (il && il.provincias && typeof il.provincias === "object") {
    for (const [codigo, f] of Object.entries(il.provincias as Record<string, Record<string, unknown>>)) {
      if (!/^\d{2}$/.test(codigo) || !f) continue;
      impacto.set(codigo, {
        pctDemanda: numero(f.pct_demanda_ccaa), habitantesElectricidad: numero(f.habitantes_eq_electricidad),
        pctCapacidad: numero(f.pct_capacidad_disponible), capacidadLibreMw: numero(f.capacidad_disponible_mw),
        sinCapacidadLibre: f.sin_capacidad_libre === true, pctAgua: numero(f.pct_agua_ccaa), habitantesAgua: numero(f.habitantes_eq_agua),
        anioAgua: numero(il.anio_agua),
      });
    }
  }
  let socioeconomico: Socioeconomico | null = null;
  const se = raiz.impacto_socioeconomico;
  if (se && se.operacion && typeof se.operacion === "object") {
    const op = se.operacion as Record<string, Record<string, unknown> | unknown>;
    const obra = (se.construccion ?? {}) as Record<string, unknown>;
    const dir = (op.directo ?? {}) as Record<string, unknown>;
    const ind = (op.indirecto ?? {}) as Record<string, unknown>;
    const provincias = new Map<string, { pctPib: number | null; pctParoDirecto: number | null }>();
    if (se.provincias && typeof se.provincias === "object") {
      for (const [codigo, f] of Object.entries(se.provincias as Record<string, Record<string, unknown>>)) {
        if (/^\d{2}$/.test(codigo) && f) provincias.set(codigo, { pctPib: numero(f.pct_pib), pctParoDirecto: numero(f.pct_paro_directo) });
      }
    }
    socioeconomico = {
      empleoObra: numero(obra.empleo_anio), inversionEspanaMeur: numero(obra.en_espana_meur), empleoDirecto: numero(dir.empleo_etc),
      empleoIndirecto: numero(ind.empleo_etc), vabTotalMeur: numero(op.vab_total_meur), multiplicador: numero(op.multiplicador_empleo),
      anioPib: numero(se.anio_pib), provincias,
    };
  }
  let empresas: Previsiones["empresas"] = null;
  const em = raiz.empresas;
  if (em && em.provincias && typeof em.provincias === "object") {
    const provincias = new Map<string, { por10000: number | null; cambioPct: number | null }>();
    for (const [codigo, f] of Object.entries(em.provincias as Record<string, Record<string, unknown>>)) {
      if (/^\d{2}$/.test(codigo) && f) provincias.set(codigo, { por10000: numero(f.por_10000_hab), cambioPct: numero(f.cambio_pct) });
    }
    empresas = { hasta: esMes(em.hasta) ? em.hasta : null, provincias };
  }
  const redOtorgada = new Map<string, { pctOtorgada: number | null; pctPendiente: number | null; factor: number | null }>();
  const es = raiz.escenarios_demanda;
  if (es && es.ccaa && typeof es.ccaa === "object") {
    for (const [codigo, f] of Object.entries(es.ccaa as Record<string, Record<string, unknown>>)) {
      if (/^\d{2}$/.test(codigo) && f) {
        redOtorgada.set(codigo, { pctOtorgada: numero(f.pct_otorgada), pctPendiente: numero(f.pct_pendiente), factor: numero(es.factor_utilizacion) });
      }
    }
  }
  const prefijos: [string, Record<string, unknown> | undefined][] = [
    ["Demanda por comunidad", d],
    ["Reservas de agua a 1 año", r],
    ["Temperatura por provincia a 1 año", t],
    ["Generación renovable", g],
  ];
  const filasControl = (json as Record<string, unknown>).control_acierto;
  const control = Array.isArray(filasControl) ? filasControl.flatMap((c): EvaluacionModelo[] => {
    const modelo = texto(c?.modelo);
    const estado = texto(c?.estado);
    if (!modelo || !estado) return [];
    const datos = prefijos.find(([prefijo]) => modelo.startsWith(prefijo))?.[1];
    const nombre = texto(datos?.modelo);
    return [{
      modelo, estado, definicion: texto(c.definicion),
      aciertoValidacion: numero(c.acierto_validacion), aciertoTest: numero(c.acierto_test),
      metodo: nombre ? { nombre, miembros: miembros(datos?.miembros) } : null,
    }];
  }) : [];
  const escenarioDemanda = es ? {
    mwOtorgados: numero(es.otorgada_mw), factor: numero(es.factor_utilizacion), twhOtorgados: numero(es.otorgada_twh_anio),
  } : null;
  if (!control.length && !precio && !demanda.size && !reservas.size && !temperatura.size && !renovables.size && !generacion.size && !operacion.size && !impacto.size && !socioeconomico && !redOtorgada.size && !empresas && !escenarioDemanda) return null;
  return {
    generado: texto((json as Record<string, unknown>).generado), precio, demanda, demandaModelo, reservas, temperatura, renovables, generacion, operacion, impacto,
    socioeconomico, empresas, redOtorgada, control, escenarioDemanda,
    fichas: normalizarFichas((json as Record<string, unknown>).fichas_modelos),
    examenMunicipal: normalizarExamenMunicipal((json as Record<string, unknown>).cpd_municipal),
    pueReal: normalizarPueReal((json as Record<string, unknown>).pue_real),
    precioLuz: normalizarPrecioLuz((json as Record<string, unknown>).precio_luz),
    sismico: normalizarSismico((json as Record<string, unknown>).sismico),
    nombresModelo: normalizarNombres((json as Record<string, unknown>).fichas_modelos),
  };
}
