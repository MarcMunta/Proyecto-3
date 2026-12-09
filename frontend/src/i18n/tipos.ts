/** Traducciones al inglés de textos que vienen de los datos: frases exactas y reglas con expresiones regulares. */
export interface Diccionario {
  exactos: Record<string, string>;
  reglas?: [RegExp, (m: RegExpMatchArray) => string][];
}
