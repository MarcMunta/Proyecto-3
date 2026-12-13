import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import metaJson from "./provincias.json";
import type { ProvinciaMeta } from "./types";
import { normalizarReal } from "./prediccion";
import { normalizarFichas, normalizarNombres, normalizarPrevisiones } from "./previsiones";
import { transiciones } from "../components/FichasModelos";

const META = metaJson as ProvinciaMeta[];
const leer = (fichero: string) => JSON.parse(readFileSync(new URL(`../../public/data/${fichero}`, import.meta.url), "utf8")) as unknown;

describe("fichas técnicas de los modelos", () => {
  it("valida cada ficha y descarta las que no tienen nombre, pregunta o uso conocido", () => {
    // Datos de PRUEBA (valores inventados solo para el test).
    const fichas = normalizarFichas({
      fichas: [
        {
          id: "demanda", nombre: "Demanda", pregunta: "¿Cuánta?", uso: "decision", uso_etiqueta: "Cambia la clase",
          filas: ["Demanda por comunidad a 1 año", 3], importancia: ["cobertura_renovable"],
          datos: [{ fuente: "REE", variable: "Demanda", unidad: "MWh", desde: "2015-01", hasta: "2026-10", observaciones: 10, series: 2 }, { fuente: "" }],
          calculo: ["a = b"], metodo: "ETS", evaluacion: "Backtesting", limitaciones: "Ninguna",
          grupos: [{ etiqueta: null, elegido: "ets", miembros: ["ets"], candidatos: [
            { modelo: "ets", validacion: 90, prueba: 88, elegido: true, en_combinacion: true },
            { modelo: "random_forest", validacion: null, prueba: null, roc_auc: 0.8, devianza: 0.4 },
            { validacion: 1 },
          ] }],
        },
        { id: "malo", nombre: "Sin uso", pregunta: "¿?", uso: "inventado" },
        { id: "sin_nombre", pregunta: "¿?", uso: "contexto" },
      ],
    });
    expect(fichas).toHaveLength(1);
    const f = fichas[0]!;
    expect(f.filas).toEqual(["Demanda por comunidad a 1 año"]);
    expect(f.datos).toHaveLength(1);
    expect(f.datos[0]).toMatchObject({ desde: "2015-01", hasta: "2026-10", observaciones: 10, series: 2 });
    expect(f.grupos[0]!.candidatos.map((c) => c.modelo)).toEqual(["ets", "random_forest"]);
    expect(f.grupos[0]!.candidatos[0]).toMatchObject({ elegido: true, enCombinacion: true, rocAuc: null });
    expect(f.grupos[0]!.candidatos[1]).toMatchObject({ elegido: false, rocAuc: 0.8, devianza: 0.4 });
    expect(normalizarFichas(null)).toEqual([]);
    expect(normalizarNombres({ nombres: { ets: "ETS", malo: 3 } })).toEqual({ ets: "ETS" });
  });

  it("las fichas publicadas explican todas las filas de la tabla de acierto", () => {
    const previsiones = normalizarPrevisiones(leer("previsiones.json"))!;
    // Los que se quedan (docs/analisis/seleccion_modelos.md): ninguno a 10 años. El precio a 1 año solo se enseña para comparar.
    expect(previsiones.fichas.map((f) => f.id).sort()).toEqual([
      "cpd_municipal", "demanda", "generacion_renovable", "operacion", "precio_luz_anio", "precio_luz_dia", "reservas", "sismico", "temperatura",
    ]);
    expect(previsiones.fichas.filter((f) => f.uso === "comparar").map((f) => f.id)).toEqual(["precio_luz_anio"]);
    const explicadas = new Set(previsiones.fichas.flatMap((f) => f.filas));
    for (const fila of previsiones.control) expect(explicadas.has(fila.modelo)).toBe(true);
    for (const f of previsiones.fichas) {
      expect(f.datos.length).toBeGreaterThan(0);
      for (const d of f.datos) expect(d.observaciones ?? 0).toBeGreaterThan(0);
    }
  });
});

describe("importancia de cada modelo (ablación)", () => {
  const base = normalizarReal(leer("provincias_simuladas.json"), META, "simulacion")!;

  it("cada tipo de CPD publica la ablación con cambios coherentes", () => {
    for (const tipo of base.tipos!) {
      const filas = tipo.importancia ?? [];
      expect(filas.map((f) => f.id)).toEqual(expect.arrayContaining(["cobertura_renovable", "pue_clima", "precio_luz_minimo_12m", "precio_luz_maximo_12m"]));
      for (const f of filas) {
        expect(f.cambian_clase).toBe(f.cambios.length);
        expect(f.cambian_clase).toBeLessThanOrEqual(52);
      }
    }
  });

  it("agrupa los cambios por transición, de la más numerosa a la menos", () => {
    const grupos = transiciones({
      id: "x", nombre: "X", tipo: "modelo", uso: "decision", variante: "", max_salto_puesto: 1, spearman: 1, cambian_clase: 3,
      cambios: [
        { codigo: "01", provincia: "A", de: "alta", a: "media" },
        { codigo: "02", provincia: "B", de: "baja", a: "no_rentable" },
        { codigo: "03", provincia: "C", de: "baja", a: "no_rentable" },
      ],
    });
    expect(grupos.map(([clave, g]) => [clave, g.provincias])).toEqual([["baja>no_rentable", ["B", "C"]], ["alta>media", ["A"]]]);
  });
});
