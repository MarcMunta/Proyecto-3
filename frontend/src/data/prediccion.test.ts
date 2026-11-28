import { existsSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import metaJson from "./provincias.json";
import { desdeDemo, normalizarReal, rangoVanClasificadas } from "./prediccion";
import { nombreClaseDe } from "../model/colores";
import type { ProvinciaMeta, Viabilidad } from "./types";

const META = metaJson as ProvinciaMeta[];
const demo = JSON.parse(readFileSync(new URL("../../public/data/viabilidad.json", import.meta.url), "utf8")) as Viabilidad;

// Filas de PRUEBA con el formato del contrato (valores inventados solo para el test).
const filas = [
  { codigo_provincia: "28", provincia: "Madrid", ccaa: "Comunidad de Madrid", rentabilidad_clase: "alta", score_viabilidad: 81, estado: "Viable", van_eur: 1e7, roi: 0.5, payback_anos: 9, capex_eur: null, motivos: ["ok"], generado_en: "2026-11-20T10:00:00+01:00" },
  { codigo_provincia: 8, provincia: "Barcelona", rentabilidad_clase: "rara", score_viabilidad: "70", estado: "Quizá", van_eur: "no-num", motivos: "x" },
  { codigo_provincia: "99", provincia: "Nada" },
  null,
];

describe("normalizarReal", () => {
  it("normaliza códigos, deja en null lo ausente o inválido y descarta filas sin provincia", () => {
    const p = normalizarReal(filas, META)!;
    expect(p.tipo).toBe("real");
    expect([...p.provincias.keys()].sort()).toEqual(["08", "28"]);
    const mad = p.provincias.get("28")!;
    expect(mad.clase).toBe("alta");
    expect(mad.capex_eur).toBeNull();
    expect(mad.motivos).toEqual(["ok"]);
    const bcn = p.provincias.get("08")!;
    expect(bcn.clase).toBeNull();
    expect(bcn.estado).toBeNull();
    expect(bcn.score).toBe(70);
    expect(bcn.van_eur).toBeNull();
    expect(bcn.motivos).toEqual([]);
    expect(p.generado).toBe("2026-11-20T10:00:00+01:00");
  });

  it("devuelve null si el fichero no es una lista utilizable", () => {
    expect(normalizarReal({}, META)).toBeNull();
    expect(normalizarReal([], META)).toBeNull();
    expect(normalizarReal([{ codigo_provincia: "00" }], META)).toBeNull();
  });
});

describe("provincias_simuladas.json (simulación con datos reales, npm run data)", () => {
  const ruta = new URL("../../public/data/provincias_simuladas.json", import.meta.url);
  it.skipIf(!existsSync(ruta))("carga las 52 provincias, todas con clase, sin sello de demostración", () => {
    const p = normalizarReal(JSON.parse(readFileSync(ruta, "utf8")), META, "simulacion")!;
    expect(p.tipo).toBe("simulacion");
    expect(p.provincias.size).toBe(52);
    for (const prov of p.provincias.values()) {
      expect(prov.clase).not.toBeNull();
      expect(prov.van_eur).not.toBeNull();
    }
    expect(p.actualizado).toBeTruthy();
    expect(p.mesReferencia).toMatch(/^\d{4}-\d{2}$/);
  });
});

describe("desdeDemo", () => {
  it("da clase a cada provincia con datos: No viable = no rentable, el resto por tercios de VAN", () => {
    const p = desdeDemo(demo, META);
    expect(p.tipo).toBe("demo");
    expect(p.provincias.size).toBe(Object.keys(demo.provincias).length);
    for (const prov of p.provincias.values()) {
      expect(prov.clase).not.toBeNull();
      if (prov.estado === "No viable") expect(prov.clase).toBe("no_rentable");
      else expect(prov.clase).not.toBe("no_rentable");
    }
    const viables = [...p.provincias.values()].filter((x) => x.estado !== "No viable");
    const vanAlta = Math.min(...viables.filter((x) => x.clase === "alta").map((x) => x.van_eur!));
    const vanBaja = Math.max(...viables.filter((x) => x.clase === "baja").map((x) => x.van_eur!));
    expect(vanAlta).toBeGreaterThanOrEqual(vanBaja);
    expect(p.clasesMunicipio.size).toBe(demo.municipios.length);
  });
});

describe("rangoVanClasificadas y nombreClaseDe", () => {
  // Filas de PRUEBA (valores inventados solo para el test).
  const prueba = [
    { codigo_provincia: "28", rentabilidad_clase: "no_rentable", estado: "No viable", van_eur: 9e7 },
    { codigo_provincia: "42", rentabilidad_clase: "alta", estado: "Viable", van_eur: 2.5e7 },
    { codigo_provincia: "41", rentabilidad_clase: "baja", estado: "Viable con condiciones", van_eur: 2e7 },
    { codigo_provincia: "08", rentabilidad_clase: "no_rentable", estado: "Viable", van_eur: -1e6 },
  ];

  it("el rango solo cuenta las provincias con clase alta, media o baja", () => {
    const p = normalizarReal(prueba, META, "simulacion")!;
    expect(rangoVanClasificadas(p)).toEqual({ min: 2e7, max: 2.5e7 });
  });

  it("la última clase es «Descartada»; en las copias antiguas distingue no viable y VAN ≤ 0", () => {
    expect(nombreClaseDe("no_rentable", "No viable")).toBe("Descartada");
    expect(nombreClaseDe("no_rentable", "No viable", true)).toBe("No viable");
    expect(nombreClaseDe("no_rentable", null, true)).toBe("Descarte o VAN ≤ 0");
    expect(nombreClaseDe("no_rentable", "Viable")).toBe("Descartada");
    expect(nombreClaseDe("no_rentable", "Viable", true)).toBe("VAN ≤ 0");
    expect(nombreClaseDe("alta", "Viable")).toBe("Alta");
  });
});

describe("salidas de los modelos en la simulación", () => {
  it("lee prob_cpd, la demanda de la comunidad y el resumen de modelos; descarta lo inválido", () => {
    // Datos de PRUEBA (valores inventados solo para el test).
    const json = {
      modelos: { prob_cpd: { modelo: "solo_poblacion", roc_auc: 0.88, provincias_con_cpd: 14 }, demanda: { modelo: "", mape_test_pct: 4.9 } },
      provincias: [
        {
          codigo_provincia: "28", prob_cpd: 0.95, demanda_ccaa_ultimos_12m_mwh: 2.9e7, demanda_ccaa_prevision_12m_mwh: "x", demanda_ccaa_hasta: "2026-06",
          estado: "Pendiente de verificar", filtros_evaluados: 6, filtros_totales: 8, cobertura_filtros_pct: 75,
          filtros_pendientes: ["zona inundable"], precio_equilibrio_electricidad_eur_mwh: 91.5,
        },
      ],
    };
    const p = normalizarReal(json, META, "simulacion")!;
    const mad = p.provincias.get("28")!;
    expect(mad.prob_cpd).toBe(0.95);
    expect(mad.demanda_ccaa_ultimos_12m_mwh).toBe(2.9e7);
    expect(mad.demanda_ccaa_prevision_12m_mwh).toBeNull();
    expect(mad.demanda_ccaa_hasta).toBe("2026-06");
    expect(mad.estado).toBe("Pendiente de verificar");
    expect(mad.filtros_evaluados).toBe(6);
    expect(mad.filtros_totales).toBe(8);
    expect(mad.cobertura_filtros_pct).toBe(75);
    expect(mad.filtros_pendientes).toEqual(["zona inundable"]);
    expect(mad.precio_equilibrio_electricidad_eur_mwh).toBe(91.5);
    expect(p.modelos?.prob_cpd).toEqual({ modelo: "solo_poblacion", roc_auc: 0.88, provincias_con_cpd: 14 });
    expect(p.modelos?.demanda).toBeUndefined();
  });
});

describe("modelo del precio de la luz en la simulación", () => {
  it("lee el resumen del precio y los VAN con distintos precios", () => {
    // Datos de PRUEBA (valores inventados solo para el test).
    const json = {
      modelos: { precio_luz: { modelo: "media_12m", media_prevista_eur_mwh: 80, inferior_eur_mwh: 45, superior_eur_mwh: "x", ultimo_mes: "2026-10", ultimo_mes_eur_mwh: 167, mae_test_eur_mwh: 36 } },
      provincias: [{ codigo_provincia: "28", van_eur_precio_ultimo_mes: -7e7, van_eur_precio_inferior: 6e7 }],
    };
    const p = normalizarReal(json, META, "simulacion")!;
    expect(p.modelos?.precio_luz?.superior_eur_mwh).toBeNull();
    expect(p.modelos?.precio_luz?.ultimo_mes).toBe("2026-10");
    const mad = p.provincias.get("28")!;
    expect(mad.van_eur_precio_ultimo_mes).toBe(-7e7);
    expect(mad.van_eur_precio_superior).toBeNull();
  });
});
