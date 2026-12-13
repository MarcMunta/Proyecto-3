import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import metaJson from "../data/provincias.json";
import type { ProvinciaMeta } from "../data/types";
import { conTipo, normalizarReal } from "../data/prediccion";
import { leerContraste, normalizarPrevisiones } from "../data/previsiones";
import { textoP } from "./EstadisticaModelo";

const META = metaJson as ProvinciaMeta[];
const leer = (nombre: string) => JSON.parse(readFileSync(new URL(`../../public/data/${nombre}`, import.meta.url), "utf8")) as unknown;
const base = normalizarReal(leer("provincias_simuladas.json"), META, "simulacion")!;
const previsiones = normalizarPrevisiones(leer("previsiones.json"))!;

describe("significancia y regresión de la rentabilidad de cada modelo", () => {
  it("escribe el p-valor con los decimales justos", () => {
    expect(textoP(0.0004)).toBe("< 0,001");
    expect(textoP(0.0034)).toBe("0,003");
    expect(textoP(0.158)).toBe("0,16");
    expect(textoP(null)).toBe("—");
  });

  it("lee un contraste y descarta uno sin prueba o sin referencia", () => {
    const c = leerContraste({ prueba: "Diebold-Mariano (HLN)", referencia: "estacional", n: 24, p_valor: 0.01, mejora_pct: 12.3, significativo: true });
    expect(c).toMatchObject({ n: 24, pValor: 0.01, mejoraPct: 12.3, significativo: true });
    expect(leerContraste({ referencia: "estacional" })).toBeNull();
    expect(leerContraste(null)).toBeNull();
  });

  it("regla: cada modelo entrenado o supera a su referencia con p < 0,05 o se usa la referencia", () => {
    const REFERENCIAS = ["estacional", "naive", "climatologia"];
    for (const f of previsiones.fichas) {
      for (const g of f.grupos.filter((x) => x.candidatos.length > 0)) {
        const c = g.contraste;
        if (!c) {
          expect(REFERENCIAS, `${f.id} ${g.etiqueta ?? ""}`).toContain(g.elegido);  // ya era la referencia
          continue;
        }
        if (f.uso === "comparar") {
          expect(c.significativo, f.id).toBe(false);  // el flojo se enseña tal cual, pero no entra en ningún cálculo
          continue;
        }
        if (c.usaReferencia) expect(g.elegido, f.id).toBe(c.referencia);
        else expect(c.significativo && c.pValor! < 0.05, f.id).toBe(true);
      }
    }
    expect(previsiones.fichas.find((f) => f.id === "operacion")?.contraste).not.toBeNull();
  });

  it("todas las fichas tienen regresión del VAN o el motivo por el que no la hay", () => {
    const colocation = base.tipos!.find((t) => t.id === "colocation")!;
    for (const f of previsiones.fichas) {
      const r = colocation.regresion_van?.[f.id];
      expect(r, f.id).toBeDefined();
      expect(r!.motivo != null || (r!.pendiente != null && r!.r2 != null && r!.pValor != null), f.id).toBe(true);
    }
    expect(colocation.regresion_van!.cpd_municipal!.motivo).toBeTruthy();
  });

  it("separa la relación propia del modelo de la que viene del clima (misma temperatura)", () => {
    const colocation = base.tipos!.find((t) => t.id === "colocation")!.regresion_van!;
    // La demanda se asocia al VAN solo porque las comunidades grandes son más cálidas: con la misma temperatura, no.
    expect(colocation.demanda!.significativo).toBe(true);
    // El VAN de cada provincia es función de su temperatura: con ella fija no cambia (sin p-valor de ruido numérico).
    expect(colocation.demanda!.controlada).toMatchObject({ significativo: false, exacta: true, pendiente: 0 });
    // Los modelos que son el propio clima no se controlan por la temperatura.
    for (const id of ["temperatura", "operacion"]) expect(colocation[id]?.controlada ?? null, id).toBeNull();
  });

  it("la recta publicada es la de mínimos cuadrados de los puntos que se dibujan", () => {
    const vista = conTipo(base, "colocation");
    const reg = vista.tipos!.find((t) => t.id === "colocation")!.regresion_van!.operacion!;
    const salida = base.salidasModelos!.get("operacion")!;
    const pares = [...vista.provincias.values()].flatMap((p) => {
      const x = salida.valores.get(p.codigo);
      return x != null && p.van_eur != null ? [[x, p.van_eur] as const] : [];
    });
    const mx = pares.reduce((s, [x]) => s + x, 0) / pares.length;
    const my = pares.reduce((s, [, y]) => s + y, 0) / pares.length;
    const pendiente = pares.reduce((s, [x, y]) => s + (x - mx) * (y - my), 0) / pares.reduce((s, [x]) => s + (x - mx) ** 2, 0);
    expect(pares.length).toBe(reg.n);
    expect(pendiente / reg.pendiente!).toBeCloseTo(1, 3);
  });

  it("en la vida del CPD, los obreros que faltan solo separan provincias en la obra y la temperatura en la operación", () => {
    for (const id of ["colocation", "hiperescala"]) {
      const f = base.tipos!.find((t) => t.id === id)!.fases!;
      const fila = (factor: string) => f.factores.find((x) => x.id === factor)!.porAnio;
      const obra = f.calendario.flatMap((a, i) => (a.fase === "obra" ? [i] : []));
      const opera = f.calendario.flatMap((a, i) => (a.fase !== "obra" ? [i] : []));
      expect(obra.some((i) => fila("mano_obra")[i]?.significativo), id).toBe(true);
      expect(opera.every((i) => !fila("mano_obra")[i]?.significativo), id).toBe(true);
      expect(opera.every((i) => fila("clima")[i]?.significativo), id).toBe(true);   // temperatura media → PUE
      expect(obra.every((i) => !fila("clima")[i]?.significativo), id).toBe(true);
      expect(f.factores.filter((x) => x.motivo).length).toBeGreaterThan(5);                // el resto, con su motivo
      expect(f.flujo[0]!.media!).toBeLessThan(0);
      expect(f.flujo[f.flujo.length - 1]!.media!).toBeGreaterThan(0);
    }
  });
});
