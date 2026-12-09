import { afterEach, describe, expect, it } from "vitest";
import { aplicarIdioma, idiomaActivo, t, td } from ".";
import { mesLegible, num, pct } from "../format";
import { aplicarPaleta, COLOR_CLASE, NOMBRE_CLASE, OPCIONES_PALETA, PALETAS, paletaValida } from "../model/colores";

afterEach(() => {
  aplicarIdioma("es");
  aplicarPaleta("normal");
});

describe("idioma", () => {
  it("empieza en español y cambia al inglés", () => {
    expect(idiomaActivo()).toBe("es");
    expect(t("Mapa", "Map")).toBe("Mapa");
    aplicarIdioma("en");
    expect(t("Mapa", "Map")).toBe("Map");
  });

  it("los números y los meses siguen al idioma", () => {
    expect(num(1234.5, 1)).toBe("1.234,5");
    expect(pct(0.125, 1)).toBe("12,5 %");
    expect(mesLegible("2026-10")).toBe("octubre de 2026");
    aplicarIdioma("en");
    expect(num(1234.5, 1)).toBe("1,234.5");
    expect(pct(0.125, 1)).toBe("12.5%");
    expect(mesLegible("2026-10")).toBe("October 2026");
  });

  it("los nombres de clase se leen en el idioma activo", () => {
    expect(NOMBRE_CLASE.no_rentable).toBe("Descartada");
    aplicarIdioma("en");
    expect(NOMBRE_CLASE.alta).toBe("High");
    expect(NOMBRE_CLASE.no_rentable).toBe("Discarded");
  });

  it("td no toca el español y deja el original si no hay traducción", () => {
    expect(td("Pendiente de verificar")).toBe("Pendiente de verificar");
    aplicarIdioma("en");
    expect(td("un texto que no está en ningún diccionario")).toBe("un texto que no está en ningún diccionario");
    expect(td(null)).toBeNull();
  });
});

describe("selector de colores para daltonismo", () => {
  it("ofrece las cuatro paletas y cada una cambia los colores de clase", () => {
    expect(OPCIONES_PALETA.map((o) => o.id)).toEqual(["normal", "rojoVerde", "azulAmarillo", "daltonico"]);
    for (const o of OPCIONES_PALETA) {
      aplicarPaleta(o.id);
      expect(COLOR_CLASE).toEqual(PALETAS[o.id]);
      expect(new Set(Object.values(PALETAS[o.id])).size).toBe(4);
    }
  });

  it("un valor guardado desconocido vuelve a la paleta normal", () => {
    expect(paletaValida("rojoVerde")).toBe("rojoVerde");
    expect(paletaValida("daltonico")).toBe("daltonico");
    expect(paletaValida("otra")).toBe("normal");
    expect(paletaValida(null)).toBe("normal");
  });
});
