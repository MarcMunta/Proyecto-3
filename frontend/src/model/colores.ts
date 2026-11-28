import type { ClaseRentabilidad } from "../data/prediccion";
import type { Estado } from "../data/types";

// Mismos valores que las variables CSS de styles.css (el mapa WebGL no lee CSS).
export const C = {
  suelo: "#111214",
  superficie: "#17181b",
  contexto: "#1b1c1f",
  linea: "#26282c",
  texto: "#f1ecdf",
  texto2: "#b6b0a3",
  sinDatos: "#2b2d32",
  rayado: "#4f525a",
} as const;

/**
 * Rentabilidad: verde (alta) → amarillo (media) → naranja (baja) → rojo (VAN ≤ 0 en el lote publicado).
 * Tonos validados con scripts/validate_palette.js de la skill dataviz sobre #111214, todos los pares:
 * daltonismo ΔE ≥ 11 (deutan/protan), visión normal ΔE ≥ 15,2, contraste ≥ 3:1 con el fondo.
 * Nunca va solo: cada clase lleva además su icono de barras y su nombre.
 */
export type Paleta = "normal" | "daltonico";

export const PALETAS: Record<Paleta, Record<ClaseRentabilidad, string>> = {
  normal: { alta: "#40b97a", media: "#dcbc55", baja: "#e47b2f", no_rentable: "#b8383f" },
  /**
   * Modo daltónico: un solo tono (azul) que solo cambia de claridad, de claro (alta) a oscuro (no rentable). No depende
   * de distinguir colores, así que sirve para deuteranopía, protanopía y tritanopía. Validada con el validador de
   * paletas de la skill dataviz en modo ordinal sobre #111214: claridad monótona, saltos ≥ 0,06, tono único (6°) y el
   * extremo oscuro a 2,67:1 del fondo. Los iconos de barras y los nombres siguen acompañando al color.
   */
  daltonico: { alta: "#cce3fd", media: "#84b9f3", baja: "#338ced", no_rentable: "#1757ac" },
};

/** Paleta activa (la cambia aplicarPaleta). El mapa WebGL y los componentes leen estos valores. */
export const COLOR_CLASE: Record<ClaseRentabilidad, string> = { ...PALETAS.normal };

let activa: Paleta = "normal";
export const paletaActiva = (): Paleta => activa;

/** Cambia los colores de clase en todo el mapa y en las variables CSS (--alta, --media, --baja, --no-rentable). */
export function aplicarPaleta(paleta: Paleta): void {
  activa = paleta;
  Object.assign(COLOR_CLASE, PALETAS[paleta]);
  if (typeof document !== "undefined") {
    const raiz = document.documentElement;
    raiz.dataset.paleta = paleta;
    raiz.style.setProperty("--alta", COLOR_CLASE.alta);
    raiz.style.setProperty("--media", COLOR_CLASE.media);
    raiz.style.setProperty("--baja", COLOR_CLASE.baja);
    raiz.style.setProperty("--no-rentable", COLOR_CLASE.no_rentable);
  }
}

export const NOMBRE_CLASE: Record<ClaseRentabilidad, string> = {
  alta: "Alta",
  media: "Media",
  baja: "Baja",
  no_rentable: "No rentable",
};

/** Las copias antiguas y la demo agrupaban el descarte técnico y el financiero. */
export function nombreClaseDe(clase: ClaseRentabilidad, estado?: Estado | null, legado = false): string {
  if (clase !== "no_rentable" || !legado) return NOMBRE_CLASE[clase];
  return estado ? (estado === "No viable" ? "No viable" : "No rentable") : "Descarte o VAN ≤ 0";
}

/** Número de barras encendidas del icono (como la cobertura de un móvil). */
export const BARRAS_CLASE: Record<ClaseRentabilidad, number> = {
  alta: 3,
  media: 2,
  baja: 1,
  no_rentable: 0,
};

export const ORDEN_CLASE: ClaseRentabilidad[] = ["alta", "media", "baja", "no_rentable"];

export const colorClase = (c: ClaseRentabilidad | null | undefined) => (c ? COLOR_CLASE[c] : C.sinDatos);
