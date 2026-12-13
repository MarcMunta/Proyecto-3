/**
 * Los modelos frente a los CPD reales: examen del modelo municipal (cpd.modelos.cpd_municipal) y PUE del simulador frente
 * al que publican los operadores (cpd.modelos.pue_real). Los dos bloques viajan en previsiones.json.
 */

export interface MetricaExamen {
  zona: string;
  modelo: string;
  municipios: number | null;
  cpdNuevos: number | null;
  /** % de los CPD nuevos que cayó en los 50 primeros municipios de la lista. */
  capturaTope: number | null;
  /** Lo mismo con una lista al azar. */
  azarTope: number | null;
}

/** Municipio que tuvo CPD nuevos después del corte, con el puesto que le daba cada lista antes de que llegaran. */
export interface AciertoMunicipio {
  codigo: string;
  nombre: string;
  altas: number;
  cpdAntes: number | null;
  puestoModelo: number;
  puestoPoblacion: number | null;
  motivo: string | null;
}

/** Matriz de confusión de marcar los primeros municipios de una lista; `modelo` = «siempre_no» es responder siempre «no». */
export interface ConfusionExamen {
  modelo: string;
  vp: number;
  fp: number;
  fn: number;
  vn: number;
  /** En tanto por uno. */
  precision: number | null;
  recall: number | null;
  exactitud: number | null;
}

export interface ExamenMunicipal {
  modelo: string;
  tope: number;
  municipios: number | null;
  paises: number | null;
  examen: string | null;
  metricas: MetricaExamen[];
  /** El examen como clasificador de municipios: los `tope` primeros frente a los que tuvieron algún CPD nuevo. */
  confusion: ConfusionExamen[];
  /** Ventaja del modelo en puntos de captura, con su intervalo al 95 % (remuestreo de municipios). */
  intervalos: { zona: string; referencia: string; diferencia: number; inferior: number; superior: number; concluyente: boolean }[];
  aciertos: AciertoMunicipio[];
  campus: { codigo: string; nombre: string; operador: string | null; puestoModelo: number; puestoPoblacion: number | null }[];
  /** Cuánto empeora el error al desordenar cada grupo de datos (%). */
  importancia: { grupo: string; empeora: number }[];
  clasificacion: { puesto: number; codigo: string; provincia: string | null; municipio: string; cpdActuales: number | null; altasAnio: number | null }[];
}

export interface PueReal {
  centros: { operador: string; centro: string; pais: string | null; pue: number; temp: number }[];
  medias: { operador: string; centro: string; periodo: string | null; pue: number; fuente: string | null }[];
  ajuste: { n: number | null; pendiente: number | null; inferior: number | null; superior: number | null } | null;
  antes: { temp: number; pue: number }[];
  ahora: { temp: number; pue: number }[];
  errorAntes: number | null;
  errorAhora: number | null;
}

type Fila = Record<string, unknown>;
const numero = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const texto = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);
const filas = (v: unknown): Fila[] => (Array.isArray(v) ? v.filter((x): x is Fila => !!x && typeof x === "object") : []);
const objeto = (v: unknown): Fila => (v && typeof v === "object" && !Array.isArray(v) ? (v as Fila) : {});

/** Valida el examen del modelo municipal; null si falta (versiones publicadas antes del 12/12/2026) o no trae municipios. */
export function normalizarExamenMunicipal(v: unknown): ExamenMunicipal | null {
  const x = objeto(v);
  const modelo = texto(x.modelo), tope = numero(x.tope);
  const aciertos = filas(x.aciertos).flatMap((a): AciertoMunicipio[] => {
    const codigo = texto(a.codigo), nombre = texto(a.nombre), altas = numero(a.altas), puestoModelo = numero(a.puesto_modelo);
    return codigo && nombre && altas != null && puestoModelo != null
      ? [{ codigo, nombre, altas, puestoModelo, cpdAntes: numero(a.cpd_2019), puestoPoblacion: numero(a.puesto_poblacion), motivo: texto(a.motivo) }] : [];
  }).sort((a, b) => a.puestoModelo - b.puestoModelo);
  if (!modelo || tope == null || !aciertos.length) return null;
  const datos = objeto(x.datos);
  return {
    modelo, tope, municipios: numero(datos.municipios), paises: numero(datos.paises), examen: texto(objeto(x.periodos).examen), aciertos,
    metricas: filas(x.metricas).flatMap((m) => {
      const zona = texto(m.zona), nombre = texto(m.modelo);
      return zona && nombre ? [{ zona, modelo: nombre, municipios: numero(m.municipios), cpdNuevos: numero(m.cpd_nuevos),
        capturaTope: numero(m[`captura_top${tope}_pct`]), azarTope: numero(m[`azar_top${tope}_pct`]) }] : [];
    }),
    confusion: filas(x.clasificacion_examen).flatMap((c): ConfusionExamen[] => {
      const nombre = texto(c.modelo), vp = numero(c.vp), fp = numero(c.fp), fn = numero(c.fn), vn = numero(c.vn);
      return nombre && vp != null && fp != null && fn != null && vn != null
        ? [{ modelo: nombre, vp, fp, fn, vn, precision: numero(c.precision), recall: numero(c.recall), exactitud: numero(c.exactitud) }] : [];
    }),
    intervalos: filas(x.intervalos).flatMap((i) => {
      const zona = texto(i.zona), referencia = texto(i.referencia);
      const diferencia = numero(i.diferencia_pp), inferior = numero(i.inferior_pp), superior = numero(i.superior_pp);
      return zona && referencia && diferencia != null && inferior != null && superior != null
        ? [{ zona, referencia, diferencia, inferior, superior, concluyente: i.concluyente === true }] : [];
    }),
    campus: filas(x.campus).flatMap((c) => {
      const codigo = texto(c.codigo), nombre = texto(c.nombre), puestoModelo = numero(c.puesto_modelo);
      return codigo && nombre && puestoModelo != null
        ? [{ codigo, nombre, puestoModelo, operador: texto(c.operador), puestoPoblacion: numero(c.puesto_poblacion) }] : [];
    }).sort((a, b) => a.puestoModelo - b.puestoModelo),
    importancia: filas(x.importancia).flatMap((i) => {
      const grupo = texto(i.grupo), empeora = numero(i.empeora_pct);
      return grupo && empeora != null ? [{ grupo, empeora }] : [];
    }),
    clasificacion: filas(x.clasificacion).flatMap((c) => {
      const puesto = numero(c.puesto), codigo = texto(c.codigo), municipio = texto(c.municipio);
      return puesto != null && codigo && municipio
        ? [{ puesto, codigo, municipio, provincia: texto(c.codigo_provincia), cpdActuales: numero(c.cpd_actuales), altasAnio: numero(c.altas_previstas_anio) }] : [];
    }),
  };
}

/** Valida la comparación del PUE; null si no hay centros reales. */
export function normalizarPueReal(v: unknown): PueReal | null {
  const x = objeto(v);
  const centros = filas(x.centros).flatMap((c) => {
    const operador = texto(c.operador), centro = texto(c.centro), pue = numero(c.pue), temp = numero(c.temp_media_c);
    return operador && centro && pue != null && temp != null ? [{ operador, centro, pue, temp, pais: texto(c.pais) }] : [];
  });
  if (!centros.length) return null;
  const recta = (r: unknown) => filas(r).flatMap((p) => {
    const temp = numero(p.temp_c), pue = numero(p.pue);
    return temp != null && pue != null ? [{ temp, pue }] : [];
  });
  const modelo = objeto(x.modelo), error = objeto(x.error_medio), ajuste = objeto(x.ajuste);
  return {
    centros, antes: recta(modelo.antes), ahora: recta(modelo.ahora), errorAntes: numero(error.antes), errorAhora: numero(error.ahora),
    ajuste: numero(ajuste.n) == null ? null
      : { n: numero(ajuste.n), pendiente: numero(ajuste.pendiente), inferior: numero(ajuste.inferior), superior: numero(ajuste.superior) },
    medias: filas(x.medias).flatMap((m) => {
      const operador = texto(m.operador), centro = texto(m.centro), pue = numero(m.pue);
      return operador && centro && pue != null ? [{ operador, centro, pue, periodo: texto(m.periodo), fuente: texto(m.fuente) }] : [];
    }),
  };
}

/** CPD nuevos de la lista de municipios y cuántos cayeron en los primeros `tope` puestos del modelo. */
export function contarAciertos(examen: ExamenMunicipal): { dentro: number; total: number } {
  const suma = (lista: AciertoMunicipio[]) => lista.reduce((s, a) => s + a.altas, 0);
  return { dentro: suma(examen.aciertos.filter((a) => a.puestoModelo <= examen.tope)), total: suma(examen.aciertos) };
}

/** CPD nuevos por motivo del acierto o del fallo, del más frecuente al menos. */
export function contarMotivos(examen: ExamenMunicipal): { motivo: string; cpd: number; municipios: string[] }[] {
  const grupos = new Map<string, { motivo: string; cpd: number; municipios: string[] }>();
  for (const a of examen.aciertos) {
    if (!a.motivo) continue;
    const g = grupos.get(a.motivo) ?? { motivo: a.motivo, cpd: 0, municipios: [] };
    g.cpd += a.altas;
    g.municipios.push(a.nombre);
    grupos.set(a.motivo, g);
  }
  return [...grupos.values()].sort((a, b) => b.cpd - a.cpd);
}
