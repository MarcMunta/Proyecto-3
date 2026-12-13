import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it } from "vitest";
import { aplicarIdioma, td } from "../i18n";
import { contarAciertos, contarMotivos, normalizarExamenMunicipal, normalizarPueReal } from "./examen";
import { normalizarPrevisiones } from "./previsiones";

const previsiones = normalizarPrevisiones(JSON.parse(readFileSync(new URL("../../public/data/previsiones.json", import.meta.url), "utf8")))!;
afterEach(() => aplicarIdioma("es"));

describe("examen del modelo municipal con CPD reales", () => {
  it("descarta filas sin puesto o sin altas y ordena por el puesto del modelo", () => {
    // Datos de PRUEBA (valores inventados solo para el test).
    const e = normalizarExamenMunicipal({
      modelo: "m", tope: 2,
      aciertos: [
        { codigo: "B", nombre: "B", altas: 1, puesto_modelo: 9, motivo: "fallo" },
        { codigo: "A", nombre: "A", altas: 3, puesto_modelo: 1, motivo: "acierto" },
        { codigo: "C", nombre: "C", altas: 1 },
      ],
    })!;
    expect(e.aciertos.map((a) => a.codigo)).toEqual(["A", "B"]);
    expect(contarAciertos(e)).toEqual({ dentro: 3, total: 4 });
    expect(contarMotivos(e).map((m) => [m.motivo, m.cpd])).toEqual([["acierto", 3], ["fallo", 1]]);
    expect(normalizarExamenMunicipal(null)).toBeNull();
    expect(normalizarExamenMunicipal({ modelo: "m", tope: 2, aciertos: [] })).toBeNull();
  });

  it("las cifras publicadas cuadran entre sí: aciertos, captura y CPD nuevos", () => {
    const e = previsiones.examenMunicipal!;
    const espana = e.metricas.find((m) => m.zona === "España" && m.modelo === e.modelo)!;
    const { dentro, total } = contarAciertos(e);
    expect(total).toBe(espana.cpdNuevos);
    expect((100 * dentro) / total).toBeCloseTo(espana.capturaTope!, 3);
    expect(contarMotivos(e).reduce((s, m) => s + m.cpd, 0)).toBe(total);
    for (const m of ["poisson_poblacion", "donde_ya_hay"]) expect(e.metricas.some((x) => x.modelo === m)).toBe(true);
  });
});

describe("matriz de confusión del examen", () => {
  it("cuenta los mismos municipios en cada lista y el modelo encuentra los que tuvieron CPD", () => {
    const e = previsiones.examenMunicipal!;
    const modelo = e.confusion.find((c) => c.modelo === e.modelo)!;
    const nunca = e.confusion.find((c) => c.modelo === "siempre_no")!;
    const conCpd = e.aciertos.length;
    for (const c of e.confusion) {
      expect(c.vp + c.fn, c.modelo).toBe(conCpd);
      expect(c.vp + c.fp + c.fn + c.vn, c.modelo).toBe(modelo.vp + modelo.fp + modelo.fn + modelo.vn);
    }
    expect(modelo.vp + modelo.fp).toBe(e.tope);
    expect(modelo.vp).toBe(e.aciertos.filter((a) => a.puestoModelo <= e.tope).length);
    expect(nunca.vp).toBe(0);
    expect(nunca.exactitud!).toBeGreaterThan(modelo.exactitud!);  // por eso no se elige por exactitud
  });
});

describe("PUE del simulador frente al publicado", () => {
  it("lee los centros y descarta los que no tienen PUE o temperatura", () => {
    const p = normalizarPueReal({ centros: [{ operador: "X", centro: "Y", pue: 1.1, temp_media_c: 10 }, { operador: "X", centro: "Z", pue: 1.1 }] })!;
    expect(p.centros).toHaveLength(1);
    expect(normalizarPueReal({ centros: [] })).toBeNull();
  });

  it("el PUE corregido se acerca mucho más a los centros reales y cada media lleva su fuente", () => {
    const p = previsiones.pueReal!;
    expect(Math.abs(p.errorAhora!)).toBeLessThan(0.03);
    expect(p.errorAntes!).toBeGreaterThan(0.3);
    for (const m of p.medias) expect(m.fuente).toMatch(/^https:\/\//);
  });
});

it("los textos nuevos que llegan de los datos tienen traducción al inglés", () => {
  const e = previsiones.examenMunicipal!, f = previsiones.fichas.find((x) => x.id === "cpd_municipal")!;
  const textos = [f.nombre, f.pregunta, f.usoTexto, f.metodo, f.evaluacion, f.limitaciones, ...f.calculo,
    ...e.importancia.map((i) => i.grupo), ...contarMotivos(e).map((m) => m.motivo)];
  aplicarIdioma("en");
  for (const texto of textos) expect(td(texto), texto).not.toBe(texto);
});
