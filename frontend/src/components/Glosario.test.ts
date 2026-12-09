import { describe, expect, it } from "vitest";
import { definicionDe, nombreModelo, textoLegible } from "./Glosario";

describe("glosario", () => {
  it("da nombres legibles y sin faltas a los identificadores de los modelos", () => {
    expect(nombreModelo("ets_5_anios_sin_tendencia_dias_habiles")).toBe("ETS 5 años sin tendencia días hábiles");
    expect(nombreModelo("ets_5_anios", { ets_5_anios: "ETS de 5 años con tendencia amortiguada" })).toBe("ETS de 5 años con tendencia amortiguada");
  });

  it("limpia los textos de la instantánea de modelos", () => {
    expect(textoLegible("accuracy dejando fuera cada CCAA")).toBe("acierto dejando fuera cada comunidad autónoma");
    expect(textoLegible("accuracy (validación 2018-2024, test 2025)")).toBe("acierto (validación 2018-2024, prueba 2025)");
    expect(textoLegible("Presencia actual de CPD (prob_cpd)")).toBe("Presencia actual de CPD");
  });

  it("explica los términos técnicos y no confunde palabras corrientes", () => {
    expect(definicionDe("WAPE")).toMatch(/Error porcentual/);
    expect(definicionDe("ETS")).toMatch(/Suavizado exponencial/);
    expect(definicionDe("PUE")).toMatch(/Eficiencia energética/);
    expect(definicionDe("van")).toBeUndefined();  // el verbo, no el valor actual neto
  });
});
