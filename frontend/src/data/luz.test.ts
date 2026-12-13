import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { normalizarPrecioLuz, ultimoPlazoUtil } from "./luz";

const publicado = (JSON.parse(readFileSync(resolve("public/data/previsiones.json"), "utf-8")) as Record<string, unknown>).precio_luz;

/** Datos de PRUEBA (valores inventados solo para el test). */
const plazo = (dias: number, gana: boolean, extra: Record<string, unknown> = {}) => ({
  dias, modelo: "ridge", regla: "media_7d", acierto_validacion: 80, acierto_test: 81, regla_validacion: 70, regla_test: 71, contraste: { p_valor: 0.01, significativo: gana }, ...extra,
});

describe("precio de la luz a distintos plazos", () => {
  it("ordena los plazos y descarta los incompletos", () => {
    const luz = normalizarPrecioLuz({ horizontes: [plazo(365, false), plazo(1, true), plazo(7, true, { acierto_test: null })] })!;
    expect(luz.plazos.map((p) => p.dias)).toEqual([1, 365]);
    expect(luz.plazos[0]).toMatchObject({ acierto: { validacion: 80, prueba: 81 }, gana: true, sinTiempo: null });
    expect(ultimoPlazoUtil(luz)).toBe(1);
  });

  it("sin el plazo de un día o el de un año no hay nada que comparar", () => {
    expect(normalizarPrecioLuz({ horizontes: [plazo(1, true)] })).toBeNull();
    expect(normalizarPrecioLuz(undefined)).toBeNull();
    expect(ultimoPlazoUtil(normalizarPrecioLuz({ horizontes: [plazo(1, false), plazo(365, false)] })!)).toBe(0);
  });

  it("lo publicado enseña un modelo bueno y uno flojo", () => {
    const luz = normalizarPrecioLuz(publicado)!;
    const manana = luz.plazos.find((p) => p.dias === 1)!, anio = luz.plazos.find((p) => p.dias === 365)!;
    expect(manana.gana).toBe(true);
    expect(anio.gana).toBe(false);
    expect(manana.acierto.prueba).toBeGreaterThan(anio.acierto.prueba + 20);
    expect(ultimoPlazoUtil(luz)).toBe(7);
    // El tiempo del día previsto es lo que hace bueno al modelo de mañana.
    expect(manana.acierto.prueba).toBeGreaterThan(manana.sinTiempo!.prueba);
    expect(anio.sinTiempo).toBeNull();
    // Nadie ahorra más que quien ya sabe los precios.
    const ahorro = Object.fromEntries(luz.ahorro.map((a) => [a.id, a.valor]));
    for (const a of luz.ahorro) expect(a.valor.prueba, a.id).toBeLessThanOrEqual(ahorro.perfecto!.prueba);
    expect(ahorro.modelo!.prueba).toBeGreaterThan(ahorro.fin_de_semana!.prueba);
    expect(luz.serie.length).toBeGreaterThan(60);
  });
});
