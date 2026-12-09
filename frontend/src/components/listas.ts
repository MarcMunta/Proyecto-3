/**
 * Lógica de teclado y de filtro de las listas propias (desplegables y grupos de opciones). Son funciones puras para
 * poder probarlas sin navegador.
 */

/** Paso de Re Pág / Av Pág en una lista larga. */
const PASO_PAGINA = 10;

/**
 * Nueva opción activa de una lista desplegable tras pulsar una tecla, sin dar la vuelta (como un select nativo).
 * Devuelve null si la tecla no mueve. Sin opción activa (-1), ↓ va a la primera y ↑ a la última.
 */
export function moverIndice(actual: number, total: number, tecla: string, conInicioFin = true): number | null {
  if (total <= 0) return null;
  const ultimo = total - 1;
  switch (tecla) {
    case "ArrowDown": return actual < 0 ? 0 : Math.min(actual + 1, ultimo);
    case "ArrowUp": return actual < 0 ? ultimo : Math.max(actual - 1, 0);
    case "PageDown": return Math.min(Math.max(actual, 0) + PASO_PAGINA, ultimo);
    case "PageUp": return Math.max((actual < 0 ? ultimo : actual) - PASO_PAGINA, 0);
    case "Home": return conInicioFin ? 0 : null;
    case "End": return conInicioFin ? ultimo : null;
    default: return null;
  }
}

/** Opción siguiente de un grupo de botones de radio: las flechas dan la vuelta, Inicio y Fin van a los extremos. */
export function moverCiclico(actual: number, total: number, tecla: string): number | null {
  if (total <= 0) return null;
  const desde = actual < 0 ? 0 : actual;
  switch (tecla) {
    case "ArrowRight":
    case "ArrowDown": return (desde + 1) % total;
    case "ArrowLeft":
    case "ArrowUp": return (desde - 1 + total) % total;
    case "Home": return 0;
    case "End": return total - 1;
    default: return null;
  }
}

/** Texto para comparar: minúsculas y sin tildes («Ávila» y «avila» son lo mismo). */
export function normalizar(texto: string): string {
  return texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
}

/** Opciones cuyo nombre contiene el texto; primero las que empiezan por él, y cada grupo en su orden original. */
export function filtrarOpciones<T extends { etiqueta: string }>(opciones: T[], texto: string): T[] {
  const buscado = normalizar(texto);
  if (!buscado) return opciones;
  const empiezan: T[] = [];
  const contienen: T[] = [];
  for (const opcion of opciones) {
    const nombre = normalizar(opcion.etiqueta);
    if (nombre.startsWith(buscado)) empiezan.push(opcion);
    else if (nombre.includes(buscado)) contienen.push(opcion);
  }
  return [...empiezan, ...contienen];
}

/**
 * Búsqueda al teclear en una lista cerrada o abierta: la primera opción, a partir de `desde` y dando la vuelta, cuyo
 * nombre empieza por lo tecleado. -1 si ninguna.
 */
export function buscarPorTecleo(etiquetas: string[], tecleado: string, desde: number): number {
  const buscado = normalizar(tecleado);
  if (!buscado || etiquetas.length === 0) return -1;
  const total = etiquetas.length;
  const inicio = ((desde % total) + total) % total;
  for (let paso = 0; paso < total; paso++) {
    const i = (inicio + paso) % total;
    if (normalizar(etiquetas[i]!).startsWith(buscado)) return i;
  }
  return -1;
}
