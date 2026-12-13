/**
 * Precio diario de la luz con el mismo método a distintos plazos (cpd.modelos.precio_luz): acierta para mañana y no sirve
 * a un año. Viaja en `precio_luz` de previsiones.json. Todos los aciertos son 100 − WAPE, en %.
 */

/** Cifra en la validación (con la que se elige) y en la prueba (el último año, que no se usa para elegir). */
export interface Par { validacion: number; prueba: number }

export interface PlazoLuz {
  dias: number;
  modelo: string;
  regla: string;
  acierto: Par;
  /** Acierto de la mejor regla sin entrenar (repetir el precio de hoy, medias recientes…). */
  aciertoRegla: Par;
  /** Sin saber el tiempo del día que se prevé; null a partir de 7 días (nadie lo sabe). */
  sinTiempo: Par | null;
  /** Con el tiempo mal previsto a propósito. */
  conError: Par | null;
  pValor: number | null;
  gana: boolean;
}

export type EstrategiaAhorro = "perfecto" | "modelo" | "modelo_con_error" | "fin_de_semana" | "modelo_sin_tiempo" | "semana_pasada";

export interface PrecioLuz {
  desde: string | null;
  hasta: string | null;
  dias: number | null;
  variables: number | null;
  plazos: PlazoLuz[];
  /** Previsión del gas: acierta mucho para mañana y aun así no gana a repetir el precio de hoy. */
  gas: { dias: number; acierto: Par; aciertoRegla: Par; gana: boolean }[];
  /** Acierto para mañana sin el precio del gas. */
  sinGas: Par | null;
  /** Ahorro por MWh movido de los 2 días más caros a los 2 más baratos de cada semana (€/MWh). */
  ahorro: { id: EstrategiaAhorro; valor: Par }[];
  ejemplo: { pctMovible: number; eurAnio: number; eurAnioConError: number | null } | null;
  /** Últimos días con el precio real y lo previsto un día antes y un año antes (€/MWh). */
  serie: { fecha: string; real: number; dia: number | null; anio: number | null }[];
}

type Fila = Record<string, unknown>;
const ESTRATEGIAS: readonly EstrategiaAhorro[] = ["perfecto", "modelo", "modelo_con_error", "fin_de_semana", "modelo_sin_tiempo", "semana_pasada"];
const numero = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const texto = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);
const filas = (v: unknown): Fila[] => (Array.isArray(v) ? v.filter((x): x is Fila => !!x && typeof x === "object") : []);
const objeto = (v: unknown): Fila => (v && typeof v === "object" && !Array.isArray(v) ? (v as Fila) : {});
const par = (x: Fila, clave: string): Par | null => {
  const validacion = numero(x[`${clave}_validacion`]), prueba = numero(x[`${clave}_test`]);
  return validacion != null && prueba != null ? { validacion, prueba } : null;
};

/** Valida el bloque publicado; null si falta o no trae ni el plazo de un día ni el de un año (sin ellos no hay qué comparar). */
export function normalizarPrecioLuz(v: unknown): PrecioLuz | null {
  const x = objeto(v), datos = objeto(x.datos), ahorro = objeto(x.ahorro), ejemplo = objeto(ahorro.ejemplo);
  const plazos = filas(x.horizontes).flatMap((h): PlazoLuz[] => {
    const dias = numero(h.dias), modelo = texto(h.modelo), regla = texto(h.regla), acierto = par(h, "acierto"), aciertoRegla = par(h, "regla");
    if (dias == null || !modelo || !regla || !acierto || !aciertoRegla) return [];
    const c = objeto(h.contraste);
    return [{ dias, modelo, regla, acierto, aciertoRegla, sinTiempo: par(h, "sin_tiempo"), conError: par(h, "con_error"), pValor: numero(c.p_valor), gana: c.significativo === true }];
  }).sort((a, b) => a.dias - b.dias);
  if (![1, 365].every((d) => plazos.some((p) => p.dias === d))) return null;
  const sinGas = objeto(x.sin_gas), vGas = numero(sinGas.validacion), pGas = numero(sinGas.test);
  const pct = numero(ejemplo.pct_movible), eur = numero(ejemplo.eur_anio);
  return {
    desde: texto(datos.desde), hasta: texto(datos.hasta), dias: numero(datos.dias), variables: numero(datos.variables), plazos,
    gas: filas(x.gas).flatMap((g) => {
      const dias = numero(g.dias), acierto = par(g, "acierto"), aciertoRegla = par(g, "regla");
      return dias != null && acierto && aciertoRegla ? [{ dias, acierto, aciertoRegla, gana: objeto(g.contraste).significativo === true }] : [];
    }),
    sinGas: vGas != null && pGas != null ? { validacion: vGas, prueba: pGas } : null,
    ahorro: filas(ahorro.filas).flatMap((f) => {
      const id = ESTRATEGIAS.find((e) => e === f.id), validacion = numero(f.validacion), prueba = numero(f.test);
      return id && validacion != null && prueba != null ? [{ id, valor: { validacion, prueba } }] : [];
    }),
    ejemplo: pct != null && eur != null ? { pctMovible: pct, eurAnio: eur, eurAnioConError: numero(ejemplo.eur_anio_con_error) } : null,
    serie: filas(x.serie).flatMap((s) => {
      const fecha = texto(s.fecha), real = numero(s.real);
      return fecha && real != null ? [{ fecha, real, dia: numero(s.dia), anio: numero(s.anio) }] : [];
    }),
  };
}

/** Plazo más largo en el que el modelo gana a la mejor regla sin entrenar (0 si nunca). */
export const ultimoPlazoUtil = (luz: PrecioLuz): number => Math.max(0, ...luz.plazos.filter((p) => p.gana).map((p) => p.dias));
