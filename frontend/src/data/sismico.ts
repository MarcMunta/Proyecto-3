/**
 * Zonas de unos 25 km con algún terremoto de magnitud 3 o más en 12 meses (cpd.modelos.sismico). Viaja en `sismico` de
 * previsiones.json. Las probabilidades van en %.
 */

export interface CeldaSismica {
  /** Centro de la celda (grados). */
  lat: number;
  lon: number;
  /** Probabilidad que el modelo dio para la ventana de prueba, antes de que pasara. */
  prueba: number;
  hubo: boolean;
  /** Probabilidad para los 12 meses siguientes al último dato. */
  prevista: number;
}

export interface Sismico {
  magnitud: number;
  /** Lado de la celda (grados). */
  lado: number;
  /** Por debajo de esta probabilidad (%) la zona se llama «tranquila». */
  tranquila: number;
  modelo: string;
  referencia: string;
  terremotos: number | null;
  terremotosM3: number | null;
  desde: string | null;
  hasta: string | null;
  prueba: { desde: string; hasta: string };
  prevision: { desde: string; hasta: string };
  celdas: CeldaSismica[];
  terremotosPrueba: { lat: number; lon: number; magnitud: number }[];
  /** Cada ventana de 12 meses examinada: cuánto menos se equivoca el modelo que la mejor regla (%). */
  ventanas: { desde: string; hasta: string; mejora: number; auc: number | null }[];
  calibracion: { desde: number; hasta: number; celdas: number; prevista: number; observada: number }[];
  importancia: { grupo: string; empeora: number }[];
  provincias: { codigo: string; nombre: string; probabilidad: number; tranquila: number | null; aceleracion: number | null }[];
  spearmanNorma: number | null;
  /** Zonas con terremoto de la prueba que cada candidato tenía entre sus 100 primeras (%). */
  captura: { modelo: string; pct: number }[];
}

type Fila = Record<string, unknown>;
const numero = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const texto = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);
const filas = (v: unknown): Fila[] => (Array.isArray(v) ? v.filter((x): x is Fila => !!x && typeof x === "object") : []);
const objeto = (v: unknown): Fila => (v && typeof v === "object" && !Array.isArray(v) ? (v as Fila) : {});
/** Filas publicadas como lista de números ([lat, lon, …]); descarta las incompletas. */
const tuplas = (v: unknown, largo: number): number[][] => (Array.isArray(v) ? v.filter((t): t is number[] => Array.isArray(t) && t.length >= largo && t.every((n) => numero(n) != null)) : []);
const periodo = (v: unknown): { desde: string; hasta: string } | null => {
  const [desde, hasta] = Array.isArray(v) ? [texto(v[0]), texto(v[1])] : [null, null];
  return desde && hasta ? { desde, hasta } : null;
};

/** Valida el bloque publicado; null si falta, no trae zonas o no dice qué periodo examina. */
export function normalizarSismico(v: unknown): Sismico | null {
  const x = objeto(v), datos = objeto(x.datos), periodos = objeto(x.periodos);
  const celdas = tuplas(x.celdas, 5).map(([lat, lon, prueba, hubo, prevista]) => ({ lat: lat!, lon: lon!, prueba: prueba!, hubo: hubo === 1, prevista: prevista! }));
  const modelo = texto(x.modelo), referencia = texto(x.referencia), magnitud = numero(x.magnitud), lado = numero(x.lado_grados);
  const prueba = periodo(periodos.test), prevision = periodo(periodos.prevision);
  if (!celdas.length || !modelo || !referencia || magnitud == null || !lado || !prueba || !prevision) return null;
  return {
    magnitud, lado, modelo, referencia, celdas, prueba, prevision, tranquila: 100 * (numero(x.prob_tranquila) ?? 0),
    terremotos: numero(datos.terremotos), terremotosM3: numero(datos.terremotos_m3), desde: texto(datos.desde), hasta: texto(datos.hasta),
    terremotosPrueba: tuplas(x.terremotos_prueba, 3).map(([lat, lon, m]) => ({ lat: lat!, lon: lon!, magnitud: m! })),
    ventanas: filas(x.ventanas).flatMap((w) => {
      const desde = texto(w.desde), hasta = texto(w.hasta), mejora = numero(w.mejora_pct);
      return desde && hasta && mejora != null ? [{ desde, hasta, mejora, auc: numero(w.auc_modelo) }] : [];
    }),
    calibracion: filas(x.calibracion).flatMap((c) => {
      const desde = numero(c.desde_pct), hasta = numero(c.hasta_pct), n = numero(c.celdas), prevista = numero(c.prevista_pct), observada = numero(c.observada_pct);
      return desde != null && hasta != null && n != null && prevista != null && observada != null ? [{ desde, hasta, celdas: n, prevista, observada }] : [];
    }),
    importancia: filas(x.importancia).flatMap((i) => {
      const grupo = texto(i.grupo), empeora = numero(i.empeora_pct);
      return grupo && empeora != null ? [{ grupo, empeora }] : [];
    }),
    provincias: filas(x.provincias).flatMap((p) => {
      const codigo = texto(p.codigo), nombre = texto(p.nombre), probabilidad = numero(p.prob_pct);
      return codigo && nombre && probabilidad != null ? [{ codigo, nombre, probabilidad, tranquila: numero(p.pct_tranquila), aceleracion: numero(p.aceleracion_g) }] : [];
    }),
    spearmanNorma: numero(x.spearman_norma),
    captura: filas(x.metricas).flatMap((m) => {
      const id = texto(m.modelo), pct = numero(m.captura_top_pct);
      return id && pct != null && m.particion === "test" ? [{ modelo: id, pct }] : [];
    }),
  };
}

/** Reglas sin entrenar con las que se compara (cpd.modelos.sismico.REFERENCIAS). */
export const REGLAS_SISMICO = ["frecuencia_historica", "como_ultimo_anio", "densidad_30km"];

/** Zonas que temblaron en la prueba y cuántas estaban entre las `tope` con más probabilidad (antes de que pasara). */
export function aciertosZonas(s: Sismico, tope = 100): { dentro: number; total: number } {
  const orden = [...s.celdas].sort((a, b) => b.prueba - a.prueba);
  return { dentro: orden.slice(0, tope).filter((c) => c.hubo).length, total: orden.filter((c) => c.hubo).length };
}
