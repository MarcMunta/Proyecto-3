import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { aciertosZonas, normalizarSismico, REGLAS_SISMICO } from "./sismico";

const publicado = (JSON.parse(readFileSync(resolve("public/data/previsiones.json"), "utf-8")) as Record<string, unknown>).sismico;

/** Datos de PRUEBA (valores inventados solo para el test). */
const minimo = {
  modelo: "combinacion", referencia: "densidad_30km", magnitud: 3, lado_grados: 0.25,
  periodos: { test: ["2025-01-01", "2025-12-31"], prevision: ["2026-01-01", "2026-12-31"] },
  celdas: [[37, -4, 60, 1, 55], [38, -4, 40, 0, 35], [39, -4, 5, 1, 4], [40, -4, 1, null, 1], [41]],
};

describe("zonas con terremotos", () => {
  it("descarta las celdas incompletas y cuenta las que temblaron entre las primeras", () => {
    const s = normalizarSismico(minimo)!;
    expect(s.celdas).toHaveLength(3);
    expect(aciertosZonas(s, 2)).toEqual({ dentro: 1, total: 2 });
    expect(aciertosZonas(s, 3)).toEqual({ dentro: 2, total: 2 });
  });

  it("sin celdas o sin el periodo que se examina no se dibuja", () => {
    expect(normalizarSismico({ ...minimo, celdas: [] })).toBeNull();
    expect(normalizarSismico({ ...minimo, periodos: { prevision: minimo.periodos.prevision } })).toBeNull();
    expect(normalizarSismico(null)).toBeNull();
  });

  it("lo publicado cuadra: celdas, provincias y captura", () => {
    const s = normalizarSismico(publicado)!;
    expect(s.provincias).toHaveLength(52);
    for (const c of s.celdas) for (const p of [c.prueba, c.prevista]) expect(p >= 0 && p <= 100).toBe(true);
    const { dentro, total } = aciertosZonas(s);
    const pct = s.captura.find((c) => c.modelo === s.modelo)!.pct;
    expect(Math.abs((100 * dentro) / total - pct)).toBeLessThan(3);  // las probabilidades van redondeadas a 0,1 puntos
    for (const r of REGLAS_SISMICO) expect(s.captura.map((c) => c.modelo)).toContain(r);
    // El modelo se equivoca menos que la mejor regla en todas las ventanas examinadas.
    expect(s.ventanas.every((v) => v.mejora > 0)).toBe(true);
    expect(s.prevision.desde > s.prueba.hasta).toBe(true);
  });
});
