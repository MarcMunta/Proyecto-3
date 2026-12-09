import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import metaJson from "./provincias.json";
import type { ProvinciaMeta } from "./types";
import { conTipo, normalizarReal } from "./prediccion";
import { aplicarPaleta, COLOR_CLASE, PALETAS, paletaActiva } from "../model/colores";

const META = metaJson as ProvinciaMeta[];
const simulacion = JSON.parse(readFileSync(new URL("../../public/data/provincias_simuladas.json", import.meta.url), "utf8")) as unknown;

describe("tipos de CPD (escala)", () => {
  const base = normalizarReal(simulacion, META, "simulacion")!;

  it("lee los tipos, el tipo por defecto, los perfiles y la mano de obra", () => {
    expect(base.tipos?.map((t) => t.id)).toEqual(["edge", "colocation", "hiperescala", "ia"]);
    expect(base.tipoPorDefecto).toBe("colocation");
    const madrid = base.provincias.get("28")!;
    expect(Object.keys(madrid.perfiles ?? {})).toEqual(["edge", "colocation", "hiperescala", "ia"]);
    expect(madrid.mano_obra?.paro_construccion).toBeGreaterThan(0);
    for (const t of base.tipos!) expect(Object.values(t.pesos).reduce((s, v) => s + v, 0)).toBeCloseTo(1, 3);
  });

  it("el tipo por defecto deja las cifras base; otro tipo cambia clase, VAN e inversión", () => {
    const colocation = conTipo(base, "colocation");
    const hiper = conTipo(base, "hiperescala");
    expect(colocation.provincias.get("28")!.van_eur).toBe(base.provincias.get("28")!.van_eur);
    expect(hiper.tipoActivo).toBe("hiperescala");
    const h = hiper.provincias.get("28")!;
    expect(h.capex_eur).toBe(base.provincias.get("28")!.perfiles!.hiperescala!.capex_eur);
    expect(h.capex_eur).not.toBe(base.provincias.get("28")!.capex_eur);
    expect(h.trabajadores_obra_pico).toBe(1500);
    expect(h.mano_obra).toEqual(base.provincias.get("28")!.mano_obra);  // la mano de obra no depende del tipo
  });

  it("un tipo desconocido o vacío vuelve al tipo por defecto, con las mismas cifras que la fila base", () => {
    expect(conTipo(base, "no-existe").tipoActivo).toBe("colocation");
    const sinTipo = conTipo(base, null);
    expect(sinTipo.tipoActivo).toBe("colocation");
    const madrid = sinTipo.provincias.get("28")!;
    expect(madrid.van_eur).toBe(base.provincias.get("28")!.van_eur);
    expect(madrid.clase).toBe(base.provincias.get("28")!.clase);
  });

  it("cada perfil trae el desglose del cálculo y cuadra con sus cifras", () => {
    const madrid = conTipo(base, "colocation").provincias.get("28")!;
    const tipo = base.tipos!.find((t) => t.id === "colocation")!;
    // Viabilidad técnica = Σ bloque × peso (todos los bloques con dato en Madrid).
    const tecnica = Object.entries(tipo.pesos).reduce((s, [b, p]) => s + (madrid.sub_scores![b] ?? 0) * p, 0);
    expect(tecnica).toBeCloseTo(madrid.score!, 0);
    // Idoneidad = peso de la demanda × demanda + resto × viabilidad técnica.
    const idoneidad = tipo.peso_demanda! * madrid.score_demanda! + (1 - tipo.peso_demanda!) * madrid.score!;
    expect(idoneidad).toBeCloseTo(madrid.score_idoneidad!, 0);
    // Flujo de un año = ingresos − costes; VAN = flujo × factor de anualidad − inversión.
    const f = madrid.finanzas!;
    const costes = f.opex_energia_eur! + f.opex_agua_eur! + f.opex_personal_eur! + f.opex_mantenimiento_eur! + f.opex_impuestos_eur!;
    expect(f.ingresos_alquiler_eur! + f.ingresos_energia_eur! - costes).toBeCloseTo(f.flujo_caja_anual_eur!, -1);
    const s = base.supuestosFinancieros!;
    const factor = (1 - (1 + s.tasa_descuento!) ** -s.vida_util_anos!) / s.tasa_descuento!;
    expect(f.flujo_caja_anual_eur! * factor - madrid.capex_eur!).toBeCloseTo(madrid.van_eur!, -3);
    expect(tipo.precio_venta_eur_kw_mes).toBeGreaterThan(0);
    expect(base.bloques?.map((b) => b.id)).toContain("energia");
  });
});

describe("modo daltónico", () => {
  it("cambia los colores de clase y vuelve a los normales", () => {
    aplicarPaleta("daltonico");
    expect(paletaActiva()).toBe("daltonico");
    expect(COLOR_CLASE).toEqual(PALETAS.daltonico);
    aplicarPaleta("normal");
    expect(COLOR_CLASE).toEqual(PALETAS.normal);
  });

  it("la paleta daltónica va de claro (alta) a oscuro (no rentable)", () => {
    const luz = (hex: string) => {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
      return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
    };
    const p = PALETAS.daltonico;
    expect(luz(p.alta)).toBeGreaterThan(luz(p.media));
    expect(luz(p.media)).toBeGreaterThan(luz(p.baja));
    expect(luz(p.baja)).toBeGreaterThan(luz(p.no_rentable));
  });
});
