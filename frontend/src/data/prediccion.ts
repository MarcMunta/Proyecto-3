import type { Estado, Municipio, ProvinciaMeta, Viabilidad } from "./types";

export type ClaseRentabilidad = "alta" | "media" | "baja" | "no_rentable";

const CLASES: readonly ClaseRentabilidad[] = ["alta", "media", "baja", "no_rentable"];
const ESTADOS: readonly Estado[] = ["Viable", "Viable con condiciones", "No viable", "Pendiente de verificar"];

/** Una provincia tal como la pinta el mapa (formato de data/curated/predicciones_provincia.json). */
export interface ProvinciaPrediccion {
  codigo: string;
  nombre: string;
  ccaa: string | null;
  /** Código INE de la comunidad (dos dígitos), para cruzar con la previsión de demanda. */
  codigo_ccaa?: string | null;
  /** Ámbito hidrográfico de la provincia (para cruzar con la previsión de reservas). */
  ambito_hidrografico?: string | null;
  clase: ClaseRentabilidad | null;
  score: number | null;
  estado: Estado | null;
  van_eur: number | null;
  roi: number | null;
  payback_anos: number | null;
  /** Precio de compra de electricidad que deja el VAN en cero (€/MWh); no es un plazo. */
  precio_equilibrio_electricidad_eur_mwh?: number | null;
  /** Cobertura de filtros eliminatorios que se ha podido comprobar para la provincia. */
  filtros_evaluados?: number | null;
  filtros_totales?: number | null;
  cobertura_filtros_pct?: number | null;
  cobertura_score_pct?: number | null;
  filtros_pendientes?: string[];
  capex_eur: number | null;
  opex_eur_anual: number | null;
  precio_luz_actual_eur_mwh: number | null;
  precio_luz_previsto_eur_mwh: number | null;
  temp_media_anual_c: number | null;
  horas_free_cooling_anual: number | null;
  reserva_hidrica_pct: number | null;
  estres_hidrico: number | null;
  prob_cpd: number | null;
  cpd_existentes: number | null;
  motivos: string[];
  generado_en: string | null;
  /** Simulación: precio de la luz con el que se ha calculado (media spot de 12 meses). */
  precio_luz_usado_eur_mwh?: number | null;
  pue?: number | null;
  latencia_rtt_ms?: number | null;
  /** Comunidad: generación renovable / demanda prevista para 12 meses (%) y capacidad de red de REE para demanda (MW):
   * otorgada a nuevos grandes consumos, pendiente de resolver y aún disponible. */
  cobertura_renovable_pct?: number | null;
  capacidad_demanda_otorgada_mw?: number | null;
  capacidad_demanda_pendiente_mw?: number | null;
  capacidad_acceso_disponible_mw?: number | null;
  /** Provincia: red otorgada y nudo con más capacidad libre (MW) con los nudos de REE asignados a la provincia;
   * `red_nivel` = "ccaa" si la provincia no tiene nudos asignados y se usa el dato de su comunidad. */
  red_provincia_otorgada_mw?: number | null;
  red_provincia_max_libre_mw?: number | null;
  red_nivel?: string | null;
  red_nudos?: number | null;
  /** Suelo urbano (€/m², mediana de 4 trimestres, Ministerio de Transportes) y latencia RTT al más lejano de los dos
   * grandes nodos de internet (ms). */
  precio_suelo_urbano_eur_m2?: number | null;
  latencia_hubs_rtt_ms?: number | null;
  /** Aceleración sísmica básica de la capital (g, norma NCSE-02; 0,04 = la norma da 0,04 o no la lista: ≤ 0,04). */
  aceleracion_sismica_g?: number | null;
  /** Demanda eléctrica de la comunidad (MWh): 12 últimos meses válidos y previsión de los 12 siguientes (cpd.modelos). */
  demanda_ccaa_ultimos_12m_mwh?: number | null;
  demanda_ccaa_prevision_12m_mwh?: number | null;
  demanda_ccaa_prevision_inferior_mwh?: number | null;
  demanda_ccaa_prevision_superior_mwh?: number | null;
  /** Último mes (AAAA-MM) de los 12 meses de demanda. */
  demanda_ccaa_hasta?: string | null;
  /** VAN (€) con el precio de la luz en el extremo bajo y alto de su rango probable y con el del último mes. */
  van_eur_precio_previsto?: number | null;
  van_eur_precio_inferior?: number | null;
  van_eur_precio_superior?: number | null;
  van_eur_precio_ultimo_mes?: number | null;
  /** Entradas que faltan para esta provincia (se dice en la ficha). */
  faltan?: string[];
  /** Solo en la demostración: municipios analizados de la provincia (el mejor primero). */
  municipios?: string[];
  /** Mano de obra de la provincia (SEPE y Censo del INE); igual para todos los tipos de CPD. */
  mano_obra?: ManoObra | null;
  /** Territorio (cpd.fuentes.indicadores_provincia): superficie, densidad, población, envejecimiento, red y máxima. */
  territorio?: Territorio | null;
  /** Cifras de cada tipo de CPD (escala): sustituyen a las de arriba al elegir el tipo (conTipo). */
  perfiles?: Record<string, PerfilProvincia>;
  /** Del tipo elegido: obreros en el pico de la obra, parados de construcción e industria y su cociente. */
  trabajadores_obra_pico?: number | null;
  parados_construccion_industria?: number | null;
  cobertura_mano_obra_obra?: number | null;
  /** Del tipo elegido: si la red llega para su potencia (si no, la clase se queda como mucho en «baja»). */
  red_suficiente?: boolean | null;
  /** Del tipo elegido, piezas del cálculo (0-100): idoneidad, demanda (población), red otorgada y cada bloque. */
  score_idoneidad?: number | null;
  score_demanda?: number | null;
  score_red_otorgada?: number | null;
  sub_scores?: Record<string, number | null>;
  /** Del tipo elegido: desglose anual del flujo de caja (€) y consumo eléctrico (MWh). */
  finanzas?: Finanzas | null;
}

/** Un año del CPD en euros (salida de cpd.scoring.simular_municipio); el flujo se repite cada año de vida útil. */
export interface Finanzas {
  ingresos_alquiler_eur: number | null;
  ingresos_energia_eur: number | null;
  opex_energia_eur: number | null;
  opex_agua_eur: number | null;
  opex_personal_eur: number | null;
  opex_mantenimiento_eur: number | null;
  opex_impuestos_eur: number | null;
  flujo_caja_anual_eur: number | null;
  consumo_mwh: number | null;
  coste_suelo_eur: number | null;
}

/** Supuestos del cálculo financiero (config/settings.yaml), comunes a todos los tipos de CPD. */
export interface SupuestosFinancieros {
  tasa_descuento: number | null;
  vida_util_anos: number | null;
  ocupacion: number | null;
  repercusion_energia_pct: number | null;
  factor_carga: number | null;
  precio_luz_eur_mwh: number | null;
}

/** Un bloque de la viabilidad técnica y sus indicadores (cpd.scoring.INDICADORES_POR_BLOQUE). */
export interface BloqueScore {
  id: string;
  indicadores: { columna: string; nombre: string; mejor: "mayor" | "menor"; conDatos: boolean }[];
}

export interface ManoObra {
  paro_construccion: number | null;
  paro_industria: number | null;
  paro_servicios: number | null;
  poblacion_15_mas: number | null;
  estudios_superiores_15_mas: number | null;
  pct_estudios_superiores_15_mas: number | null;
  paro_desde: string | null;
  paro_hasta: string | null;
  anio_estudios: number | null;
}

/** Lo que cambia en una provincia según el tipo de CPD. */
export type PerfilProvincia = Pick<ProvinciaPrediccion,
  "clase" | "score" | "estado" | "van_eur" | "roi" | "payback_anos" | "capex_eur" | "opex_eur_anual" | "motivos"> &
  Partial<Pick<ProvinciaPrediccion, "precio_equilibrio_electricidad_eur_mwh" | "filtros_evaluados" | "filtros_totales" |
    "cobertura_filtros_pct" | "cobertura_score_pct" | "filtros_pendientes" | "pue" | "van_eur_precio_previsto" |
    "van_eur_precio_inferior" | "van_eur_precio_superior" | "van_eur_precio_ultimo_mes" | "trabajadores_obra_pico" |
    "parados_construccion_industria" | "cobertura_mano_obra_obra" | "red_suficiente" | "score_idoneidad" | "score_demanda" |
    "score_red_otorgada" | "sub_scores" | "finanzas">>;

/**
 * Regresión lineal del VAN (€) de las provincias sobre la salida de un modelo (cpd.modelos.significancia):
 * VAN = ordenada + pendiente × salida. p-valor bilateral de la pendiente; `motivo` si no se puede calcular.
 */
export interface RegresionVan {
  n: number | null;
  pendiente: number | null;
  ordenada: number | null;
  r2: number | null;
  pValor: number | null;
  ic95: [number, number] | null;
  significativo: boolean;
  nota: string | null;
  motivo: string | null;
  /** La misma pendiente con la temperatura fija (la que fija el PUE); null en los modelos que son el propio clima. */
  controlada: RegresionControlada | null;
}

/** Pendiente del VAN sobre la salida de un modelo con la misma temperatura (regresión con dos variables). */
export interface RegresionControlada {
  n: number | null;
  pendiente: number | null;
  pValor: number | null;
  ic95: [number, number] | null;
  significativo: boolean;
  /** La temperatura explica el VAN entero: con ella fija, el VAN no cambia (pendiente 0 sin error). */
  exacta: boolean;
}

/** Un año de la vida del CPD (cpd.fases): obra, arranque u operación. */
export interface FaseAnio { t: number; fase: "obra" | "arranque" | "operacion"; etiqueta: string }

/** Aporte de un factor al flujo de un año: único (contraste F, con los demás factores) y solo (R² del factor). */
export interface AporteFactor { r2Unico: number | null; r2Simple: number | null; pValor: number | null; significativo: boolean }

export interface RangoCifra { media: number | null; min: number | null; max: number | null }

/** Vida del CPD por fases para un tipo: flujo por año, qué separa a las provincias cada año, VAN y supuestos. */
export interface FasesTipo {
  calendario: FaseAnio[];
  flujo: RangoCifra[];
  /** R² de los factores juntos, por año (null si ese año el flujo es igual en todas las provincias). */
  r2: (number | null)[];
  /** Filas: las que mueven el flujo entre provincias (con su aporte de cada año) y el resto de modelos con su motivo. */
  factores: { id: string; nombre: string; unidad: string; porAnio: (AporteFactor | null)[]; motivo: string | null }[];
  van: RangoCifra;
  recuperacionAnios: RangoCifra;
  provinciasConDesplazados: number | null;
  supuestos: {
    obraAnios: number | null; repartoInversion: number[]; obrerosPico: number | null; obrerosPorAnio: number[];
    dietaDesplazadoEurDia: number | null; arranqueOcupacion: number[]; ocupacion: number | null; superficieM2: number | null;
  };
}

const numeros = (v: unknown): number[] => (Array.isArray(v) ? v.flatMap((x) => (numero(x) == null ? [] : [numero(x)!])) : []);
const rangoCifra = (v: unknown): RangoCifra => {
  const r = (v && typeof v === "object" ? v : {}) as Record<string, unknown>;
  return { media: numero(r.media), min: numero(r.min), max: numero(r.max) };
};

function leerFases(v: unknown): FasesTipo | null {
  if (!v || typeof v !== "object") return null;
  const f = v as Record<string, unknown>;
  const calendario = Array.isArray(f.calendario) ? f.calendario.flatMap((a): FaseAnio[] => {
    const x = a as Record<string, unknown> | null;
    const fase = x?.fase;
    return x && (fase === "obra" || fase === "arranque" || fase === "operacion") && numero(x.t) != null
      ? [{ t: numero(x.t)!, fase, etiqueta: texto(x.etiqueta) ?? "" }] : [];
  }) : [];
  if (!calendario.length) return null;
  const factores = Array.isArray(f.factores) ? f.factores.flatMap((c) => {
    const x = c as Record<string, unknown> | null;
    const id = x ? texto(x.id) : null;
    if (!id) return [];
    const porAnio = Array.isArray(x!.por_anio) ? x!.por_anio.map((a): AporteFactor | null => {
      if (!a || typeof a !== "object") return null;
      const y = a as Record<string, unknown>;
      return { r2Unico: numero(y.r2_unico), r2Simple: numero(y.r2_simple), pValor: numero(y.p_valor), significativo: y.significativo === true };
    }) : [];
    return [{ id, nombre: texto(x!.nombre) ?? id, unidad: texto(x!.unidad) ?? "", porAnio, motivo: texto(x!.motivo) }];
  }) : [];
  const s = (f.supuestos && typeof f.supuestos === "object" ? f.supuestos : {}) as Record<string, unknown>;
  return {
    calendario,
    flujo: Array.isArray(f.flujo) ? f.flujo.map(rangoCifra) : [],
    r2: Array.isArray(f.r2) ? f.r2.map((x) => numero(x)) : [],
    factores, van: rangoCifra(f.van), recuperacionAnios: rangoCifra(f.recuperacion_anios),
    provinciasConDesplazados: numero(f.provincias_con_desplazados),
    supuestos: {
      obraAnios: numero(s.obra_anios), repartoInversion: numeros(s.reparto_inversion), obrerosPico: numero(s.obreros_pico),
      obrerosPorAnio: numeros(s.obreros_por_anio), dietaDesplazadoEurDia: numero(s.dieta_desplazado_eur_dia),
      arranqueOcupacion: numeros(s.arranque_ocupacion), ocupacion: numero(s.ocupacion), superficieM2: numero(s.superficie_m2),
    },
  };
}

/** Salida de un modelo en cada provincia: el eje x de su regresión del VAN. */
export interface SalidaModelo {
  variable: string;
  unidad: string;
  valores: Map<string, number>;
}

function leerIc(v: unknown): [number, number] | null {
  const ic = Array.isArray(v) && v.length === 2 ? [numero(v[0]), numero(v[1])] : null;
  return ic && ic[0] != null && ic[1] != null ? [ic[0], ic[1]] : null;
}

function leerControlada(v: unknown): RegresionControlada | null {
  if (!v || typeof v !== "object") return null;
  const r = v as Record<string, unknown>;
  const pendiente = numero(r.pendiente);
  if (pendiente == null) return null;
  return { n: numero(r.n), pendiente, pValor: numero(r.p_valor), ic95: leerIc(r.ic95), significativo: r.significativo === true, exacta: r.exacta === true };
}

function leerRegresiones(v: unknown): Record<string, RegresionVan> | undefined {
  if (!v || typeof v !== "object") return undefined;
  const salida: Record<string, RegresionVan> = {};
  for (const [modelo, crudo] of Object.entries(v as Record<string, unknown>)) {
    if (!crudo || typeof crudo !== "object") continue;
    const r = crudo as Record<string, unknown>;
    const ic = Array.isArray(r.ic95) && r.ic95.length === 2 ? [numero(r.ic95[0]), numero(r.ic95[1])] : null;
    salida[modelo] = {
      n: numero(r.n), pendiente: numero(r.pendiente), ordenada: numero(r.ordenada), r2: numero(r.r2), pValor: numero(r.p_valor),
      ic95: ic && ic[0] != null && ic[1] != null ? [ic[0], ic[1]] : null, significativo: r.significativo === true,
      nota: texto(r.nota), motivo: texto(r.motivo), controlada: leerControlada(r.controlada),
    };
  }
  return salida;
}

function leerSalidas(v: unknown): Map<string, SalidaModelo> {
  const salida = new Map<string, SalidaModelo>();
  if (!v || typeof v !== "object") return salida;
  for (const [modelo, crudo] of Object.entries(v as Record<string, unknown>)) {
    const s = crudo as Record<string, unknown> | null;
    const variable = s ? texto(s.variable) : null;
    if (!variable || !s!.valores || typeof s!.valores !== "object") continue;
    const valores = new Map<string, number>();
    for (const [codigo, x] of Object.entries(s!.valores as Record<string, unknown>)) {
      const n = numero(x);
      if (/^\d{2}$/.test(codigo) && n != null) valores.set(codigo, n);
    }
    salida.set(modelo, { variable, unidad: texto(s!.unidad) ?? "", valores });
  }
  return salida;
}

/** Un tipo de CPD (escala) que se puede elegir en el mapa: qué supone y qué modelos y bloques tiene en cuenta. */
export interface TipoCpd {
  id: string;
  nombre: string;
  descripcion: string;
  potencia_ti_mw: number | null;
  inversion_eur: number | null;
  personal: number | null;
  latencia_max_ms: number | null;
  trabajadores_obra_pico: number | null;
  /** Alquiler de la capacidad de TI (€/kW/mes): supuesto a calibrar. */
  precio_venta_eur_kw_mes?: number | null;
  /** Peso de cada bloque del score (suman 1). */
  pesos: Record<string, number>;
  modelos: { id: string; nombre: string }[];
  /** Parte de la idoneidad que viene de la demanda (población); el resto es la viabilidad técnica. */
  peso_demanda?: number;
  /** Correlación de Spearman con los CPD existentes (PeeringDB), con y sin la demanda. */
  validacion?: { spearman_idoneidad: number | null; spearman_solo_tecnica: number | null };
  cpd_existentes_total?: number;
  /** Parte de la idoneidad que viene de la red ya otorgada a grandes consumos en la comunidad. */
  peso_red_otorgada?: number;
  /** Puesto (1 = mejor de 52) y clase de las provincias con grandes campus anunciados. */
  proyectos_anunciados?: { provincia: string; proyectos: string; puesto: number; clase: string | null }[];
  /** Ablación: cuánto cambia el mapa de este tipo sin cada modelo (o con otra entrada). */
  importancia?: ImportanciaModelo[];
  /** Regresión lineal del VAN de este tipo sobre la salida de cada modelo (id de la ficha → regresión). */
  regresion_van?: Record<string, RegresionVan>;
  /** Vida del CPD por fases (obra, arranque, operación) y qué separa a las provincias cada año. */
  fases?: FasesTipo | null;
  /** Dimensionado (D1, D3): potencia media por rack (kW), m² de sala por rack, racks y superficie de sala (m²). */
  densidad_kw_rack?: number | null;
  m2_sala_por_rack?: number | null;
  racks?: number | null;
  superficie_sala_m2?: number | null;
}

/** Indicadores territoriales de la provincia (E2, E3, E4, E10, E20), calculados con datos oficiales. */
export interface Territorio {
  superficie_km2: number | null;
  densidad_hab_km2: number | null;
  poblacion: number | null;
  anio_poblacion: number | null;
  variacion_poblacion_1_anio_pct: number | null;
  variacion_poblacion_10_anios_pct: number | null;
  pct_65_mas: number | null;
  edad_media: number | null;
  cambio_pct_65_mas_pp: number | null;
  anio_demografia: number | null;
  anio_demografia_base: number | null;
  dist_subestacion_220_400_km: number | null;
  dist_subestacion_400_km: number | null;
  tmax_diaria_max_c: number | null;
  fecha_tmax_max: string | null;
  tmax_desde: string | null;
  tmax_hasta: string | null;
  /** Catastro (datos a 31 de diciembre del año anterior; sin País Vasco ni Navarra). */
  inmuebles_industriales?: number | null;
  valor_catastral_medio_industrial_eur?: number | null;
  solares_urbanos?: number | null;
  solares_1_ha_o_mas?: number | null;
  solares_01_a_1_ha?: number | null;
  superficie_solares_ha?: number | null;
  anio_catastro?: number | null;
  /** Estado de las masas de agua, PHC 2022-2027 (MITECO): masas que se cruzan con la provincia, con dato de estado. */
  masas_superficiales?: number | null;
  masas_superficiales_buen_estado?: number | null;
  pct_masas_superficiales_buen_estado?: number | null;
  masas_subterraneas?: number | null;
  masas_subterraneas_buen_estado?: number | null;
  pct_masas_subterraneas_buen_estado?: number | null;
  masas_sin_datos_estado?: number | null;
}

const CAMPOS_TERRITORIO_TEXTO = ["fecha_tmax_max", "tmax_desde", "tmax_hasta"] as const;

function leerTerritorio(v: unknown): Territorio | null {
  if (!v || typeof v !== "object") return null;
  const r = v as Record<string, unknown>;
  const salida = {} as Record<string, number | string | null>;
  for (const [clave, valor] of Object.entries(r)) {
    salida[clave] = (CAMPOS_TERRITORIO_TEXTO as readonly string[]).includes(clave) ? texto(valor) : numero(valor);
  }
  return salida as unknown as Territorio;
}

/** Resultado de repetir el cálculo del mapa quitando o cambiando una sola entrada (simular_provincias.py). */
export interface ImportanciaModelo {
  id: string;
  nombre: string;
  /** «modelo» (salida de un modelo) o «dato» (dato medido que pesa en la fórmula). */
  tipo: "modelo" | "dato";
  /** «decision»: entra en la clase publicada; «escenario»: solo en el VAN de los escenarios de la ficha. */
  uso: "decision" | "escenario";
  variante: string;
  cambian_clase: number;
  cambios: { codigo: string; provincia: string; de: string; a: string | null }[];
  max_salto_puesto: number | null;
  spearman: number | null;
}

function leerImportancia(v: unknown): ImportanciaModelo[] | undefined {
  if (!Array.isArray(v)) return undefined;
  const filas = v.flatMap((x): ImportanciaModelo[] => {
    const r = x as Record<string, unknown> | null;
    const id = r ? texto(r.id) : null;
    const cambian = r ? numero(r.cambian_clase) : null;
    if (!r || !id || cambian == null || (r.uso !== "decision" && r.uso !== "escenario")) return [];
    const cambios = Array.isArray(r.cambios) ? r.cambios.flatMap((c) => {
      const y = c as Record<string, unknown> | null;
      const provincia = y ? texto(y.provincia) : null;
      const de = y ? texto(y.de) : null;
      return y && provincia && de ? [{ codigo: texto(y.codigo) ?? "", provincia, de, a: texto(y.a) }] : [];
    }) : [];
    return [{
      id, nombre: texto(r.nombre) ?? id, tipo: r.tipo === "dato" ? "dato" : "modelo", uso: r.uso,
      variante: texto(r.variante) ?? "", cambian_clase: cambian, cambios,
      max_salto_puesto: numero(r.max_salto_puesto), spearman: numero(r.spearman),
    }];
  });
  return filas.length ? filas : undefined;
}

export interface ResumenModelos {
  prob_cpd?: { modelo: string; roc_auc: number | null; provincias_con_cpd: number | null };
  demanda?: { modelo: string; mape_test_pct: number | null };
  precio_luz?: {
    modelo: string;
    media_prevista_eur_mwh: number | null;
    inferior_eur_mwh: number | null;
    superior_eur_mwh: number | null;
    ultimo_mes: string | null;
    ultimo_mes_eur_mwh: number | null;
    mae_test_eur_mwh: number | null;
    futuro_gas_anio_eur_mwh?: number | null;
  };
}

export interface Prediccion {
  /**
   * "real" = predicción del modelo (data/curated/predicciones_provincia.json);
   * "simulacion" = modelo determinista del proyecto con datos reales por provincia (provincias_simuladas.json);
   * "demo" = modelo sobre municipios sintéticos.
   */
  tipo: "real" | "simulacion" | "demo";
  /** Procedencia explícita, para no confundir un fichero personalizado con una publicación. */
  origen: "personalizado" | "publicacion_versionada" | "legado" | "demostracion";
  generado: string | null;
  /** Momento de la última actualización de los datos de entrada. */
  actualizado?: string | null;
  /** Último mes completo de clima, agua y precios (AAAA-MM). */
  mesReferencia?: string | null;
  /** Lo que el modelo no puede evaluar a escala provincial. */
  noEvaluado?: string[];
  /** Resumen de los modelos de predicción (python -m cpd.modelos) usados en los datos. */
  modelos?: ResumenModelos;
  provincias: Map<string, ProvinciaPrediccion>;
  /** Solo en la demostración: clase de cada municipio analizado. */
  clasesMunicipio: Map<string, ClaseRentabilidad>;
  /** Tipos de CPD que se pueden elegir (escala) y el que coincide con las cifras base. */
  tipos?: TipoCpd[];
  tipoPorDefecto?: string | null;
  /** Tipo cuyas cifras lleva esta predicción (lo fija conTipo). */
  tipoActivo?: string | null;
  /** Supuestos del VAN (tasa, vida útil, ocupación, repercusión de la energía) y precio de la luz usado. */
  supuestosFinancieros?: SupuestosFinancieros;
  /** Indicadores de cada bloque de la viabilidad técnica. */
  bloques?: BloqueScore[];
  /** Salida de cada modelo por provincia (id de la ficha → valores), para la regresión del VAN. */
  salidasModelos?: Map<string, SalidaModelo>;
}

function leerSupuestos(v: unknown): SupuestosFinancieros | undefined {
  if (!v || typeof v !== "object" || Array.isArray(v)) return undefined;
  const s = v as Record<string, unknown>;
  return {
    tasa_descuento: numero(s.tasa_descuento),
    vida_util_anos: numero(s.vida_util_anos),
    ocupacion: numero(s.ocupacion),
    repercusion_energia_pct: numero(s.repercusion_energia_pct),
    factor_carga: numero(s.factor_carga),
    precio_luz_eur_mwh: numero(s.precio_luz_eur_mwh),
  };
}

function leerBloques(v: unknown): BloqueScore[] | undefined {
  if (!Array.isArray(v)) return undefined;
  const bloques = v.flatMap((crudo): BloqueScore[] => {
    const b = crudo as Record<string, unknown> | null;
    const id = b ? texto(b.id) : null;
    if (!id) return [];
    const indicadores = Array.isArray(b!.indicadores) ? b!.indicadores.flatMap((x) => {
      const i = x as Record<string, unknown> | null;
      const columna = i ? texto(i.columna) : null;
      return columna
        ? [{ columna, nombre: texto(i!.nombre) ?? columna, mejor: i!.mejor === "menor" ? "menor" as const : "mayor" as const, conDatos: i!.con_datos === true }]
        : [];
    }) : [];
    return [{ id, indicadores }];
  });
  return bloques.length ? bloques : undefined;
}

function leerFinanzas(v: unknown): Finanzas | null {
  if (!v || typeof v !== "object" || Array.isArray(v)) return null;
  const f = v as Record<string, unknown>;
  return {
    ingresos_alquiler_eur: numero(f.ingresos_alquiler_eur),
    ingresos_energia_eur: numero(f.ingresos_energia_eur),
    opex_energia_eur: numero(f.opex_energia_eur),
    opex_agua_eur: numero(f.opex_agua_eur),
    opex_personal_eur: numero(f.opex_personal_eur),
    opex_mantenimiento_eur: numero(f.opex_mantenimiento_eur),
    opex_impuestos_eur: numero(f.opex_impuestos_eur),
    flujo_caja_anual_eur: numero(f.flujo_caja_anual_eur),
    consumo_mwh: numero(f.consumo_mwh),
    coste_suelo_eur: numero(f.coste_suelo_eur),
  };
}

function leerSubScores(v: unknown): Record<string, number | null> | undefined {
  if (!v || typeof v !== "object" || Array.isArray(v)) return undefined;
  return Object.fromEntries(Object.entries(v as Record<string, unknown>).map(([b, x]) => [b, numero(x)]));
}

const numero = (v: unknown): number | null => {
  if (v == null || v === "") return null;
  const n = typeof v === "number" ? v : Number(v);
  return Number.isFinite(n) ? n : null;
};
const texto = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);

/**
 * Valida y normaliza el array de data/curated/predicciones_provincia.json. Descarta filas sin un código
 * de provincia válido; cualquier valor ausente o no numérico queda en null (nunca se rellena).
 * Devuelve null si no queda ninguna provincia utilizable.
 */
export function normalizarReal(
  json: unknown,
  meta: ProvinciaMeta[],
  tipo: "real" | "simulacion" = "real",
  origen: Prediccion["origen"] = tipo === "real" ? "personalizado" : "legado",
): Prediccion | null {
  // Acepta la lista sola (contrato de predicciones) o un objeto { provincias: [...], ...metadatos } (simulación).
  const cabecera = json && typeof json === "object" && !Array.isArray(json) ? (json as Record<string, unknown>) : null;
  if (cabecera) json = cabecera.provincias;
  if (!Array.isArray(json)) return null;
  const nombres = new Map(meta.map((m) => [m.codigo, m.nombre]));
  const versionada = origen === "publicacion_versionada";
  if (versionada && json.length !== nombres.size) return null;
  const provincias = new Map<string, ProvinciaPrediccion>();
  let generado: string | null = null;
  for (const fila of json as Record<string, unknown>[]) {
    if (!fila || typeof fila !== "object") continue;
    const crudo = texto(fila.codigo_provincia) ?? (typeof fila.codigo_provincia === "number" ? String(fila.codigo_provincia) : null);
    const codigo = crudo?.padStart(2, "0");
    if (!codigo || !nombres.has(codigo)) continue;
    if (versionada && provincias.has(codigo)) return null;
    const claseCruda = fila.rentabilidad_financiera_clase ?? fila.rentabilidad_clase;
    const clase = CLASES.includes(claseCruda as ClaseRentabilidad) ? (claseCruda as ClaseRentabilidad) : null;
    const estadoLeido = ESTADOS.includes(fila.estado as Estado) ? (fila.estado as Estado) : null;
    const antiguaSinAuditoria = origen === "legado" && numero(fila.filtros_totales) === null
      && (estadoLeido === "Viable" || estadoLeido === "Viable con condiciones");
    const estado = antiguaSinAuditoria ? "Pendiente de verificar" : estadoLeido;
    const motivos = Array.isArray(fila.motivos) ? fila.motivos.filter((m): m is string => typeof m === "string") : [];
    const gen = texto(fila.generado_en);
    if (gen && (!generado || gen > generado)) generado = gen;
    provincias.set(codigo, {
      codigo,
      nombre: texto(fila.provincia) ?? nombres.get(codigo)!,
      ccaa: texto(fila.ccaa),
      codigo_ccaa: texto(fila.codigo_ccaa),
      ambito_hidrografico: texto(fila.ambito_hidrografico),
      clase,
      score: numero(fila.score_viabilidad),
      estado,
      van_eur: numero(fila.van_eur),
      roi: numero(fila.roi),
      payback_anos: numero(fila.payback_anos),
      precio_equilibrio_electricidad_eur_mwh: numero(fila.precio_equilibrio_electricidad_eur_mwh),
      filtros_evaluados: numero(fila.filtros_evaluados),
      filtros_totales: numero(fila.filtros_totales),
      cobertura_filtros_pct: numero(fila.cobertura_filtros_pct),
      cobertura_score_pct: numero(fila.cobertura_score_pct),
      filtros_pendientes: Array.isArray(fila.filtros_pendientes) ? fila.filtros_pendientes.filter((m): m is string => typeof m === "string") : [],
      capex_eur: numero(fila.capex_eur),
      opex_eur_anual: numero(fila.opex_eur_anual),
      precio_luz_actual_eur_mwh: numero(fila.precio_luz_actual_eur_mwh),
      precio_luz_previsto_eur_mwh: numero(fila.precio_luz_previsto_eur_mwh),
      temp_media_anual_c: numero(fila.temp_media_anual_c),
      horas_free_cooling_anual: numero(fila.horas_free_cooling_anual),
      reserva_hidrica_pct: numero(fila.reserva_hidrica_pct),
      estres_hidrico: numero(fila.estres_hidrico),
      prob_cpd: numero(fila.prob_cpd),
      cpd_existentes: numero(fila.cpd_existentes),
      motivos: antiguaSinAuditoria
        ? [...motivos.filter((m) => !m.startsWith("Cumple todos")), "La copia de respaldo carece de auditoría de filtros."]
        : motivos,
      generado_en: gen,
      precio_luz_usado_eur_mwh: numero(fila.precio_luz_usado_eur_mwh),
      pue: numero(fila.pue),
      latencia_rtt_ms: numero(fila.latencia_rtt_ms),
      cobertura_renovable_pct: numero(fila.cobertura_renovable_pct),
      capacidad_demanda_otorgada_mw: numero(fila.capacidad_demanda_otorgada_mw),
      capacidad_demanda_pendiente_mw: numero(fila.capacidad_demanda_pendiente_mw),
      capacidad_acceso_disponible_mw: numero(fila.capacidad_acceso_disponible_mw),
      red_provincia_otorgada_mw: numero(fila.red_ccaa_otorgada_mw),
      red_provincia_max_libre_mw: numero(fila.red_nudo_max_libre_mw),
      red_nivel: texto(fila.red_nivel),
      red_nudos: numero(fila.red_nudos),
      precio_suelo_urbano_eur_m2: numero(fila.precio_suelo_urbano_eur_m2),
      latencia_hubs_rtt_ms: numero(fila.latencia_hubs_rtt_ms),
      aceleracion_sismica_g: numero(fila.aceleracion_sismica_g),
      demanda_ccaa_ultimos_12m_mwh: numero(fila.demanda_ccaa_ultimos_12m_mwh),
      demanda_ccaa_prevision_12m_mwh: numero(fila.demanda_ccaa_prevision_12m_mwh),
      demanda_ccaa_prevision_inferior_mwh: numero(fila.demanda_ccaa_prevision_inferior_mwh),
      demanda_ccaa_prevision_superior_mwh: numero(fila.demanda_ccaa_prevision_superior_mwh),
      demanda_ccaa_hasta: texto(fila.demanda_ccaa_hasta),
      van_eur_precio_previsto: numero(fila.van_eur_precio_previsto),
      van_eur_precio_inferior: numero(fila.van_eur_precio_inferior),
      van_eur_precio_superior: numero(fila.van_eur_precio_superior),
      van_eur_precio_ultimo_mes: numero(fila.van_eur_precio_ultimo_mes),
      faltan: Array.isArray(fila.faltan) ? fila.faltan.filter((m): m is string => typeof m === "string") : [],
      mano_obra: leerManoObra(fila.mano_obra),
      territorio: leerTerritorio(fila.territorio),
      perfiles: leerPerfiles(fila.perfiles),
    });
  }
  if (!provincias.size || (versionada && provincias.size !== nombres.size)) return null;
  return {
    tipo,
    origen,
    generado: texto(cabecera?.generado) ?? generado,
    actualizado: texto(cabecera?.actualizado) ?? generado,
    mesReferencia: texto(cabecera?.mes_referencia),
    noEvaluado: Array.isArray(cabecera?.no_evaluado_a_escala_provincial)
      ? (cabecera!.no_evaluado_a_escala_provincial as unknown[]).filter((m): m is string => typeof m === "string")
      : [],
    modelos: leerModelos(cabecera?.modelos),
    provincias,
    clasesMunicipio: new Map(),
    tipos: leerTipos(cabecera?.tipos_cpd),
    tipoPorDefecto: texto(cabecera?.tipo_cpd_por_defecto),
    tipoActivo: texto(cabecera?.tipo_cpd_por_defecto),
    supuestosFinancieros: leerSupuestos(cabecera?.supuestos_financieros),
    bloques: leerBloques(cabecera?.bloques),
    salidasModelos: leerSalidas(cabecera?.salidas_modelos),
  };
}

const textos = (v: unknown): string[] => (Array.isArray(v) ? v.filter((m): m is string => typeof m === "string") : []);

function leerManoObra(v: unknown): ManoObra | null {
  if (!v || typeof v !== "object") return null;
  const m = v as Record<string, unknown>;
  return {
    paro_construccion: numero(m.paro_construccion),
    paro_industria: numero(m.paro_industria),
    paro_servicios: numero(m.paro_servicios),
    poblacion_15_mas: numero(m.poblacion_15_mas),
    estudios_superiores_15_mas: numero(m.estudios_superiores_15_mas),
    pct_estudios_superiores_15_mas: numero(m.pct_estudios_superiores_15_mas),
    paro_desde: texto(m.paro_desde),
    paro_hasta: texto(m.paro_hasta),
    anio_estudios: numero(m.anio_estudios),
  };
}

function leerPerfiles(v: unknown): Record<string, PerfilProvincia> | undefined {
  if (!v || typeof v !== "object" || Array.isArray(v)) return undefined;
  const salida: Record<string, PerfilProvincia> = {};
  for (const [tipo, crudo] of Object.entries(v as Record<string, unknown>)) {
    if (!crudo || typeof crudo !== "object") continue;
    const f = crudo as Record<string, unknown>;
    salida[tipo] = {
      clase: CLASES.includes(f.rentabilidad_clase as ClaseRentabilidad) ? (f.rentabilidad_clase as ClaseRentabilidad) : null,
      score: numero(f.score_viabilidad),
      estado: ESTADOS.includes(f.estado as Estado) ? (f.estado as Estado) : null,
      van_eur: numero(f.van_eur),
      roi: numero(f.roi),
      payback_anos: numero(f.payback_anos),
      capex_eur: numero(f.capex_eur),
      opex_eur_anual: numero(f.opex_eur_anual),
      motivos: textos(f.motivos),
      precio_equilibrio_electricidad_eur_mwh: numero(f.precio_equilibrio_electricidad_eur_mwh),
      filtros_evaluados: numero(f.filtros_evaluados),
      filtros_totales: numero(f.filtros_totales),
      cobertura_filtros_pct: numero(f.cobertura_filtros_pct),
      cobertura_score_pct: numero(f.cobertura_score_pct),
      filtros_pendientes: textos(f.filtros_pendientes),
      pue: numero(f.pue),
      van_eur_precio_previsto: numero(f.van_eur_precio_previsto),
      van_eur_precio_inferior: numero(f.van_eur_precio_inferior),
      van_eur_precio_superior: numero(f.van_eur_precio_superior),
      van_eur_precio_ultimo_mes: numero(f.van_eur_precio_ultimo_mes),
      trabajadores_obra_pico: numero(f.trabajadores_obra_pico),
      parados_construccion_industria: numero(f.parados_construccion_industria),
      cobertura_mano_obra_obra: numero(f.cobertura_mano_obra_obra),
      red_suficiente: typeof f.red_suficiente === "boolean" ? f.red_suficiente : null,
      score_idoneidad: numero(f.score_idoneidad),
      score_demanda: numero(f.score_demanda),
      score_red_otorgada: numero(f.score_red_otorgada),
      sub_scores: leerSubScores(f.sub_scores),
      finanzas: leerFinanzas(f.finanzas),
    };
  }
  return Object.keys(salida).length ? salida : undefined;
}

function leerTipos(v: unknown): TipoCpd[] | undefined {
  if (!Array.isArray(v)) return undefined;
  const tipos: TipoCpd[] = [];
  for (const crudo of v) {
    if (!crudo || typeof crudo !== "object") continue;
    const t = crudo as Record<string, unknown>;
    const id = texto(t.id);
    if (!id) continue;
    const pesos: Record<string, number> = {};
    if (t.pesos && typeof t.pesos === "object") {
      for (const [bloque, peso] of Object.entries(t.pesos as Record<string, unknown>)) {
        const n = numero(peso);
        if (n != null) pesos[bloque] = n;
      }
    }
    tipos.push({
      id,
      nombre: texto(t.nombre) ?? id,
      descripcion: texto(t.descripcion) ?? "",
      potencia_ti_mw: numero(t.potencia_ti_mw),
      inversion_eur: numero(t.inversion_eur),
      personal: numero(t.personal),
      latencia_max_ms: numero(t.latencia_max_ms),
      trabajadores_obra_pico: numero(t.trabajadores_obra_pico),
      precio_venta_eur_kw_mes: numero(t.precio_venta_eur_kw_mes),
      peso_demanda: numero(t.peso_demanda) ?? 0,
      validacion: t.validacion && typeof t.validacion === "object"
        ? {
            spearman_idoneidad: numero((t.validacion as Record<string, unknown>).spearman_idoneidad),
            spearman_solo_tecnica: numero((t.validacion as Record<string, unknown>).spearman_solo_tecnica),
          }
        : undefined,
      cpd_existentes_total: numero(t.cpd_existentes_total) ?? undefined,
      peso_red_otorgada: numero(t.peso_red_otorgada) ?? 0,
      importancia: leerImportancia(t.importancia),
      regresion_van: leerRegresiones(t.regresion_van),
      fases: leerFases(t.fases),
      densidad_kw_rack: numero(t.densidad_kw_rack),
      m2_sala_por_rack: numero(t.m2_sala_por_rack),
      racks: numero(t.racks),
      superficie_sala_m2: numero(t.superficie_sala_m2),
      proyectos_anunciados: Array.isArray(t.proyectos_anunciados)
        ? t.proyectos_anunciados.flatMap((x) => {
            const r = x as Record<string, unknown> | null;
            const provincia = r ? texto(r.provincia) : null;
            const puesto = r ? numero(r.puesto) : null;
            return provincia && puesto != null
              ? [{ provincia, proyectos: texto(r!.proyectos) ?? "", puesto, clase: texto(r!.clase) }]
              : [];
          })
        : undefined,
      pesos,
      modelos: Array.isArray(t.modelos)
        ? t.modelos.flatMap((m) => {
            const r = m as Record<string, unknown> | null;
            const mid = r ? texto(r.id) : null;
            return mid ? [{ id: mid, nombre: texto(r!.nombre) ?? mid }] : [];
          })
        : [],
    });
  }
  return tipos.length ? tipos : undefined;
}

/**
 * Predicción con las cifras del tipo de CPD elegido: cada provincia toma su perfil (clase, VAN, estado, motivos…).
 * Si el tipo no existe o la provincia no tiene perfil, se quedan las cifras base (las del tipo por defecto).
 */
export function conTipo(p: Prediccion, tipo: string | null | undefined): Prediccion {
  // Sin elección válida se usa el tipo por defecto: sus cifras son las de la fila base, y su perfil añade el desglose.
  const efectivo = tipo && p.tipos?.some((t) => t.id === tipo) ? tipo : p.tipoPorDefecto ?? null;
  if (!efectivo) return { ...p, tipoActivo: null };
  const provincias = new Map<string, ProvinciaPrediccion>();
  for (const [codigo, d] of p.provincias) {
    const perfil = d.perfiles?.[efectivo];
    provincias.set(codigo, perfil ? { ...d, ...perfil } : d);
  }
  return { ...p, provincias, tipoActivo: efectivo };
}

/** Valida el bloque `modelos` de la cabecera (lo que falte queda sin definir o en null). */
function leerModelos(v: unknown): ResumenModelos | undefined {
  if (!v || typeof v !== "object") return undefined;
  const m = v as Record<string, Record<string, unknown> | undefined>;
  const salida: ResumenModelos = {};
  const p = m.prob_cpd;
  if (p && texto(p.modelo)) salida.prob_cpd = { modelo: texto(p.modelo)!, roc_auc: numero(p.roc_auc), provincias_con_cpd: numero(p.provincias_con_cpd) };
  const d = m.demanda;
  if (d && texto(d.modelo)) salida.demanda = { modelo: texto(d.modelo)!, mape_test_pct: numero(d.mape_test_pct) };
  const l = m.precio_luz;
  if (l && texto(l.modelo))
    salida.precio_luz = {
      modelo: texto(l.modelo)!,
      media_prevista_eur_mwh: numero(l.media_prevista_eur_mwh),
      inferior_eur_mwh: numero(l.inferior_eur_mwh),
      superior_eur_mwh: numero(l.superior_eur_mwh),
      ultimo_mes: texto(l.ultimo_mes),
      ultimo_mes_eur_mwh: numero(l.ultimo_mes_eur_mwh),
      mae_test_eur_mwh: numero(l.mae_test_eur_mwh),
      futuro_gas_anio_eur_mwh: numero(l.futuro_gas_anio_eur_mwh),
    };
  return salida.prob_cpd || salida.demanda || salida.precio_luz ? salida : undefined;
}

/**
 * Rango del VAN (€) de las provincias con clase alta, media o baja. Sirve para avisar de que la clase es relativa:
 * si el rango es estrecho, una diferencia pequeña de VAN cambia el color. Devuelve null si no hay ninguna.
 */
export function rangoVanClasificadas(p: Prediccion): { min: number; max: number } | null {
  const van = [...p.provincias.values()]
    .filter((x) => x.clase && x.clase !== "no_rentable" && x.van_eur != null)
    .map((x) => x.van_eur!);
  return van.length ? { min: Math.min(...van), max: Math.max(...van) } : null;
}

/**
 * Regla de la DEMOSTRACIÓN para dar una clase de rentabilidad a datos sintéticos:
 * "No viable" → no rentable; el resto se reparte en tercios según su VAN
 * (tercio superior = alta, medio = media, inferior = baja). Es relativa a la tabla de demostración,
 * no un umbral económico; la predicción real trae su propia clase.
 */
export function clasesDemo<T>(items: T[], estado: (x: T) => Estado, van: (x: T) => number | null): Map<T, ClaseRentabilidad> {
  const salida = new Map<T, ClaseRentabilidad>();
  const viables = items.filter((x) => estado(x) !== "No viable" && van(x) != null).sort((a, b) => van(b)! - van(a)!);
  const n = viables.length;
  viables.forEach((x, i) => salida.set(x, i < n / 3 ? "alta" : i < (2 * n) / 3 ? "media" : "baja"));
  for (const x of items) if (estado(x) === "No viable") salida.set(x, "no_rentable");
  return salida;
}

/** Construye la vista por provincia a partir del modelo de demostración (viabilidad.json). */
export function desdeDemo(v: Viabilidad, meta: ProvinciaMeta[]): Prediccion {
  const porIne = new Map(v.municipios.map((m) => [m.codigo_ine, m]));
  const nombres = new Map(meta.map((m) => [m.codigo, m]));
  const mejores = Object.values(v.provincias)
    .map((r) => ({ r, m: porIne.get(r.mejor) }))
    .filter((x): x is { r: (typeof x)["r"]; m: Municipio } => Boolean(x.m));
  const claseProv = clasesDemo(mejores, (x) => x.m.estado, (x) => x.m.salidas.van_eur);
  const claseMun = clasesDemo(v.municipios, (m) => m.estado, (m) => m.salidas.van_eur);

  const provincias = new Map<string, ProvinciaPrediccion>();
  for (const x of mejores) {
    const { r, m } = x;
    provincias.set(r.codigo, {
      codigo: r.codigo,
      nombre: nombres.get(r.codigo)?.nombre ?? m.provincia ?? r.codigo,
      ccaa: m.ccaa,
      clase: claseProv.get(x) ?? null,
      score: m.score_global,
      estado: m.estado,
      van_eur: m.salidas.van_eur,
      roi: m.salidas.roi,
      payback_anos: m.salidas.payback_anos,
      capex_eur: m.salidas.capex_total_eur,
      opex_eur_anual: m.salidas.opex_eur,
      precio_luz_actual_eur_mwh: v.precios.precio_electricidad_eur_mwh,
      precio_luz_previsto_eur_mwh: null,
      temp_media_anual_c: m.entradas.temp_media_c ?? null,
      horas_free_cooling_anual: null,
      reserva_hidrica_pct: null,
      estres_hidrico: m.entradas.estres_hidrico_idx ?? null,
      prob_cpd: null,
      cpd_existentes: null,
      motivos: m.motivos,
      generado_en: v.generado,
      municipios: r.municipios,
    });
  }
  return {
    tipo: "demo",
    origen: "demostracion",
    generado: v.generado,
    provincias,
    clasesMunicipio: new Map(v.municipios.map((m) => [m.codigo_ine, claseMun.get(m)!])),
  };
}
