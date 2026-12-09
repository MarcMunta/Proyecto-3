import { describe, expect, it } from "vitest";
import { buscarPorTecleo, filtrarOpciones, moverCiclico, moverIndice, normalizar } from "./listas";

describe("moverIndice (lista desplegable)", () => {
  it("baja y sube sin dar la vuelta", () => {
    expect(moverIndice(0, 4, "ArrowDown")).toBe(1);
    expect(moverIndice(3, 4, "ArrowDown")).toBe(3);
    expect(moverIndice(0, 4, "ArrowUp")).toBe(0);
  });
  it("sin opción activa, ↓ va a la primera y ↑ a la última", () => {
    expect(moverIndice(-1, 4, "ArrowDown")).toBe(0);
    expect(moverIndice(-1, 4, "ArrowUp")).toBe(3);
  });
  it("Inicio, Fin y páginas de diez", () => {
    expect(moverIndice(5, 52, "Home")).toBe(0);
    expect(moverIndice(5, 52, "End")).toBe(51);
    expect(moverIndice(5, 52, "PageDown")).toBe(15);
    expect(moverIndice(48, 52, "PageDown")).toBe(51);
    expect(moverIndice(5, 52, "PageUp")).toBe(0);
  });
  it("en un campo de texto, Inicio y Fin son del cursor", () => {
    expect(moverIndice(5, 52, "Home", false)).toBeNull();
    expect(moverIndice(5, 52, "End", false)).toBeNull();
  });
  it("otras teclas o lista vacía no mueven", () => {
    expect(moverIndice(1, 4, "a")).toBeNull();
    expect(moverIndice(0, 0, "ArrowDown")).toBeNull();
  });
});

describe("moverCiclico (grupo de radio)", () => {
  it("las flechas dan la vuelta en los dos sentidos", () => {
    expect(moverCiclico(3, 4, "ArrowRight")).toBe(0);
    expect(moverCiclico(0, 4, "ArrowLeft")).toBe(3);
    expect(moverCiclico(1, 4, "ArrowDown")).toBe(2);
    expect(moverCiclico(1, 4, "ArrowUp")).toBe(0);
  });
  it("Inicio y Fin; otras teclas no mueven", () => {
    expect(moverCiclico(2, 4, "Home")).toBe(0);
    expect(moverCiclico(0, 4, "End")).toBe(3);
    expect(moverCiclico(0, 4, "Enter")).toBeNull();
  });
});

describe("filtro y búsqueda al teclear", () => {
  const provincias = ["A Coruña", "Álava", "Albacete", "Ávila", "Las Palmas", "Palencia"].map((etiqueta) => ({ etiqueta }));

  it("normaliza tildes y mayúsculas", () => {
    expect(normalizar("  Ávila ")).toBe("avila");
    expect(normalizar("A Coruña")).toBe("a coruna");
  });
  it("filtra sin tildes y pone primero las que empiezan por el texto", () => {
    expect(filtrarOpciones(provincias, "avila").map((p) => p.etiqueta)).toEqual(["Ávila"]);
    expect(filtrarOpciones(provincias, "pal").map((p) => p.etiqueta)).toEqual(["Palencia", "Las Palmas"]);
    expect(filtrarOpciones(provincias, "")).toHaveLength(6);
    expect(filtrarOpciones(provincias, "zzz")).toEqual([]);
  });
  it("teclear salta a la siguiente opción que empieza por la letra y da la vuelta", () => {
    const nombres = provincias.map((p) => p.etiqueta);
    expect(buscarPorTecleo(nombres, "a", 0)).toBe(0);
    expect(buscarPorTecleo(nombres, "a", 1)).toBe(1);
    expect(buscarPorTecleo(nombres, "av", 0)).toBe(3);
    expect(buscarPorTecleo(nombres, "p", 0)).toBe(5);
    expect(buscarPorTecleo(nombres, "a", 4)).toBe(0);
    expect(buscarPorTecleo(nombres, "x", 0)).toBe(-1);
  });
});
