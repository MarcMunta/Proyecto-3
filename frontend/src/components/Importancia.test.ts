import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import metaJson from "../data/provincias.json";
import type { ProvinciaMeta } from "../data/types";
import { conTipo, normalizarReal } from "../data/prediccion";
import { factoresDecision, familiaFuente, fuentesDecision, FUENTE_INDICADOR } from "./Importancia";

const META = metaJson as ProvinciaMeta[];
const simulacion = JSON.parse(readFileSync(new URL("../../public/data/provincias_simuladas.json", import.meta.url), "utf8")) as unknown;
const base = normalizarReal(simulacion, META, "simulacion")!;

describe("qué pesa más en la clase", () => {
  it("los pesos de las piezas suman 1 en cada tipo y salen de mayor a menor", () => {
    for (const tipo of base.tipos!) {
      const factores = factoresDecision(conTipo(base, tipo.id), tipo);
      expect(factores.reduce((s, f) => s + f.peso, 0)).toBeCloseTo(1, 6);
      for (let i = 1; i < factores.length; i++) expect(factores[i - 1]!.peso).toBeGreaterThanOrEqual(factores[i]!.peso - 1e-9);
    }
  });

  it("en colocation manda la demanda; en hiperescala, la energía y la red otorgada entra con su 10 %", () => {
    const colocation = base.tipos!.find((t) => t.id === "colocation")!;
    const f = factoresDecision(conTipo(base, "colocation"), colocation);
    expect(f[0]!.id).toBe("demanda");
    expect(f[0]!.peso).toBeCloseTo(0.7, 6);
    const energia = f.find((x) => x.id === "energia")!;
    expect(energia.peso).toBeCloseTo(0.3 * colocation.pesos.energia!, 6);

    const hiper = base.tipos!.find((t) => t.id === "hiperescala")!;
    const h = factoresDecision(conTipo(base, "hiperescala"), hiper);
    expect(h[0]!.id).toBe("energia");
    expect(h.find((x) => x.id === "red_otorgada")!.peso).toBeCloseTo(0.1, 6);
    expect(h.some((x) => x.id === "demanda")).toBe(false);
  });

  it("los indicadores con dato reparten el peso de su bloque a partes iguales y todos tienen fuente", () => {
    const tipo = base.tipos!.find((t) => t.id === "colocation")!;
    for (const f of factoresDecision(conTipo(base, "colocation"), tipo)) {
      expect(f.indicadores.reduce((s, i) => s + i.peso, 0)).toBeCloseTo(f.peso, 9);
      for (const i of f.indicadores) expect(i.fuente).not.toBe("—");
    }
    for (const b of base.bloques ?? []) for (const i of b.indicadores.filter((x) => x.conDatos)) expect(FUENTE_INDICADOR[i.columna]).toBeDefined();
  });

  it("separa = peso × (mejor − peor provincia) en esa pieza", () => {
    const tipo = base.tipos!.find((t) => t.id === "colocation")!;
    const vista = conTipo(base, "colocation");
    const demanda = factoresDecision(vista, tipo).find((f) => f.id === "demanda")!;
    const valores = [...vista.provincias.values()].map((d) => d.score_demanda).filter((v): v is number => v != null);
    expect(demanda.separa).toBeCloseTo(0.7 * (Math.max(...valores) - Math.min(...valores)), 6);
  });

  it("el peso por fuente suma la clase entera y el INE encabeza colocation", () => {
    const tipo = base.tipos!.find((t) => t.id === "colocation")!;
    const fuentes = fuentesDecision(factoresDecision(conTipo(base, "colocation"), tipo));
    expect(fuentes.reduce((s, f) => s + f.peso, 0)).toBeCloseTo(1, 6);
    expect(fuentes[0]!.fuente).toBe("INE");
    expect(fuentes[0]!.peso).toBeGreaterThanOrEqual(0.7);
  });

  it("agrupa las fuentes del catálogo por organismo", () => {
    expect(familiaFuente("Red Eléctrica (REData API)")).toBe("Red Eléctrica");
    expect(familiaFuente("Red Eléctrica (capacidad de acceso)")).toBe("Red Eléctrica");
    expect(familiaFuente("INE padrón municipal (29005)")).toBe("INE");
    expect(familiaFuente("INE (Tablas Input-Output)")).toBe("INE (tablas input-output)");
    expect(familiaFuente("NASA POWER (MERRA-2)")).toBe("NASA POWER");
    expect(familiaFuente("MITECO embalses")).toBe("MITECO");
    expect(familiaFuente("WRI Aqueduct 4.0")).toBe("WRI Aqueduct");
  });
});
