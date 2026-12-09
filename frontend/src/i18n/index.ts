// Idioma de la web: español (por defecto) o inglés. Mismo patrón que la paleta: un valor global que App fija antes de
// pintar, así que cualquier componente lo lee durante el render sin pasar props.
import { DATOS_DATOS } from "./datos-datos";
import { DATOS_MAPA } from "./datos-mapa";
import { DATOS_MODELOS } from "./datos-modelos";
import type { Diccionario } from "./tipos";

export type Idioma = "es" | "en";
export const IDIOMAS: { id: Idioma; corto: string; nombre: string }[] = [
  { id: "es", corto: "ES", nombre: "Español" },
  { id: "en", corto: "EN", nombre: "English" },
];

let actual: Idioma = "es";

/** Idioma activo (lo cambia aplicarIdioma). */
export const idiomaActivo = (): Idioma => actual;

/** Locale para Intl según el idioma: es-ES o en-GB (separadores 1.234,5 frente a 1,234.5). */
export const localeActivo = (): string => (actual === "en" ? "en-GB" : "es-ES");

/** Cambia el idioma de toda la web: textos, formato de números y atributo lang del documento. */
export function aplicarIdioma(idioma: Idioma): void {
  actual = idioma;
  if (typeof document !== "undefined") {
    document.documentElement.lang = idioma;
    document.title = t("¿Dónde construir un CPD? · Mapa de España", "Where to build a data centre? · Map of Spain");
  }
}

/** Texto de la interfaz en el idioma activo: t("Mapa", "Map"). */
export function t(es: string, en: string): string {
  return actual === "en" ? en : es;
}

const DICCIONARIOS: Diccionario[] = [DATOS_MAPA, DATOS_MODELOS, DATOS_DATOS];

/**
 * Texto que llega de los datos (JSON generado en Python, siempre en español). En inglés se busca primero la frase
 * exacta y después las reglas con expresiones regulares; si no hay traducción se deja el texto original.
 */
export function td(texto: string): string;
export function td(texto: string | null | undefined): string | null | undefined;
export function td(texto: string | null | undefined): string | null | undefined {
  if (actual !== "en" || !texto) return texto;
  for (const d of DICCIONARIOS) {
    const exacto = d.exactos[texto];
    if (exacto !== undefined) return exacto;
  }
  for (const d of DICCIONARIOS) {
    for (const [patron, cambio] of d.reglas ?? []) {
      const m = texto.match(patron);
      if (m) return cambio(m);
    }
  }
  return texto;
}
