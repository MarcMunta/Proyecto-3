"use strict";
/* Visor de una tabla: pinta solo las filas que se ven y pide al disco el trozo que hace falta al bajar. */
const META = JSON.parse(document.getElementById("meta").textContent);
const $ = (id) => document.getElementById(id);
const lienzo = $("lienzo"), alto = $("alto"), marco = $("marco"), tabla = $("tabla");
const cabecera = $("cabecera"), cuerpo = $("cuerpo"), anchos = $("anchos");
const buscador = $("buscar"), irA = $("ir"), selector = $("hoja"), mapa = $("mapa");

let maxPx = 30_000_000;           // los navegadores no admiten elementos más altos: por encima, la barra va a escala
const MAX_ORDENAR = 300_000;
const MAX_GUARDADAS = 20_000;     // filas encontradas que se guardan enteras para no volver a pedir su trozo
const A_LA_VEZ = 12;              // trozos que se leen a la vez al buscar
const entero = new Intl.NumberFormat("es-ES", { useGrouping: "always" });
const decimal = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 4 });
const pequeno = new Intl.NumberFormat("es-ES", { maximumSignificantDigits: 3 });
const sinPuntos = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 4, useGrouping: false });
const ES_CODIGO = /(^|_)(id|sk|cod|codigo|anio|year|mes|dia)(_|$)/i;

// fijo: primer trozo, incrustado en la página; no tiene fichero y por eso nunca se descarta
const HOJAS = META.hojas.map((h, k) => ({ ...h, k, fijo: null, cache: new Map(), vistos: new Set(), pendientes: new Map() }));
let hoja = HOJAS[META.inicial];
let vista = null;                 // null: todas las filas en su orden; si no, números de fila (búsqueda u orden)
let encontradas = null;           // resultado de la búsqueda, antes de ordenar
let guardadas = new Map();
let terminos = [], buscado = "", orden = { col: -1, dir: 1 }, turno = 0, aviso = "", marcada = -1;
let altoFila = 30, altoCabecera = 40, filasDom = [], esperaTrozo = 0;

/* ---------- trozos ---------- */
function guardar(h, n, columnas) {
  h.cache.set(n, columnas);
  h.vistos.add(n);
  const limite = h.filas <= MAX_ORDENAR ? Infinity : 200;
  while (h.cache.size > limite) h.cache.delete(h.cache.keys().next().value);
}
window.P3 = (k, n, columnas) => guardar(HOJAS[k], n, columnas);
function enMemoria(h, n) {
  if (n === 0 && h.fijo) return h.fijo;
  const columnas = h.cache.get(n);
  if (columnas) { h.cache.delete(n); h.cache.set(n, columnas); }       // recién usado: será el último en descartarse
  return columnas;
}

function pedir(h, n) {
  const listo = enMemoria(h, n);
  if (listo) return Promise.resolve(listo);
  if (h.pendientes.has(n)) return h.pendientes.get(n);
  const promesa = new Promise((bien, mal) => {
    const guion = document.createElement("script");
    guion.src = `../datos/${META.ruta}/h${h.k}_${String(n).padStart(5, "0")}.js`;
    guion.onload = () => { guion.remove(); h.cache.has(n) ? bien(h.cache.get(n)) : mal(new Error(guion.src)); };
    guion.onerror = () => { guion.remove(); mal(new Error(guion.src)); };
    document.head.append(guion);
  }).finally(() => h.pendientes.delete(n));
  h.pendientes.set(n, promesa);
  promesa.catch(() => {
    aviso = "Falta un fichero de datos. Copia la carpeta «tablas_html» entera, no solo el .html.";
    pintarEstado();
  });
  return promesa;
}
const valor = (columna, fila) => Array.isArray(columna) ? columna[fila] : columna.i ? columna.v[columna.i[fila]] : columna.v[0];
const filasDelTrozo = (h, n) => Math.min(h.tam, h.filas - n * h.tam);

function filaLista(numero) {
  const guardada = guardadas.get(numero);
  if (guardada) return guardada;
  const n = Math.floor(numero / hoja.tam), columnas = enMemoria(hoja, n);
  return columnas ? columnas.map((c) => valor(c, numero - n * hoja.tam)) : null;
}

/* ---------- textos ---------- */
const normal = (t) => {
  t = String(t).toLowerCase();
  return /[^\x00-\x7f]/.test(t) ? t.normalize("NFD").replace(/[\u0300-\u036f]/g, "") : t;
};
function texto(v, columna) {
  if (v === null) return "—";
  if (columna.t === "bool" || typeof v === "boolean") return v ? "Sí" : "No";
  if (columna.t !== "num" || typeof v !== "number") return String(v);
  if (ES_CODIGO.test(columna.n)) return sinPuntos.format(v);
  return v !== 0 && Math.abs(v) < 0.001 ? pequeno.format(v) : decimal.format(v);
}
function numero(v, columna) {
  if (v === null || typeof v === "number") return v;
  let t = String(v).trim();
  if (columna.f === "es") t = t.replaceAll(".", "").replace(",", ".");
  const x = Number(t);
  return t === "" || Number.isNaN(x) ? null : x;
}

/* ---------- tabla ---------- */
function total() { return vista ? vista.length : hoja.filas; }

function montar() {
  altoFila = Math.round(parseFloat(getComputedStyle(document.documentElement).fontSize) * 1.95);
  document.documentElement.style.setProperty("--fila", altoFila + "px");
  const letra = parseFloat(getComputedStyle(tabla).fontSize);
  const visible = lienzo.clientWidth;
  const numeros = Math.ceil(String(entero.format(hoja.filas)).length * letra * 0.62 + letra * 1.8);
  let medidas = hoja.columnas.map((c) => {
    const palabra = Math.max(...c.n.split(/[\s/_]+/).map((p) => p.length));
    const titulo = Math.min(26, Math.max(palabra + 1, c.n.length / 2.2));
    const dato = Math.min(c.a, 44) * (c.t !== "txt" ? 0.6 : c.a <= 14 ? 0.7 : 0.55);   // los textos cortos suelen ser códigos en mayúsculas
    return Math.ceil(Math.max(4 * letra, titulo * letra * 0.58 + letra, dato * letra) + letra * 1.7);
  });
  let suma = medidas.reduce((a, b) => a + b, numeros);
  hoja.columnas.forEach((c, j) => {       // el sitio que sobra es primero para las columnas con textos cortados
    const extra = Math.min(visible - suma, (c.a - 44) * letra * 0.5);
    if (extra > 0) { medidas[j] += Math.floor(extra); suma += Math.floor(extra); }
  });
  if (suma < visible) { const f = Math.min(1.6, (visible - numeros) / (suma - numeros)); medidas = medidas.map((m) => Math.floor(m * f)); }
  const ancho = medidas.reduce((a, b) => a + b, numeros);
  anchos.innerHTML = [numeros, ...medidas].map((m) => `<col style="width:${m}px">`).join("") + "<col>";
  tabla.style.width = Math.max(ancho, visible) + "px";
  alto.style.width = Math.max(ancho, visible) + "px";
  marco.style.width = visible + "px";
  marco.style.height = lienzo.clientHeight + "px";

  cabecera.replaceChildren();
  const esquina = document.createElement("th");
  esquina.className = "n"; esquina.scope = "col"; esquina.textContent = "Fila";
  cabecera.append(esquina);
  hoja.columnas.forEach((c, j) => {
    const th = document.createElement("th"), boton = document.createElement("button"), nombre = document.createElement("span");
    th.scope = "col"; th.className = c.t === "txt" || c.t === "bool" ? "" : "num";
    th.setAttribute("aria-sort", orden.col === j ? (orden.dir === 1 ? "ascending" : "descending") : "none");
    boton.type = "button"; boton.dataset.col = j; boton.title = `${c.n}. Pulsa para ordenar`;
    nombre.textContent = c.n.replaceAll("_", "_\u200b");
    boton.append(nombre); boton.insertAdjacentHTML("beforeend", '<svg viewBox="0 0 8 8" aria-hidden="true"><path d="M4 1.5 7.2 6.5H.8z"/></svg>');
    th.append(boton); cabecera.append(th);
  });
  cabecera.append(Object.assign(document.createElement("th"), { className: "resto" }));
  altoCabecera = cabecera.offsetHeight;

  const caben = Math.ceil(Math.max(0, lienzo.clientHeight - altoCabecera) / altoFila) + 1;
  cuerpo.replaceChildren();
  filasDom = Array.from({ length: caben }, () => {
    const tr = document.createElement("tr"), n = document.createElement("th");
    n.className = "n"; n.scope = "row"; tr.append(n);
    const celdas = hoja.columnas.map((c) => { const td = document.createElement("td"); tr.append(td); return td; });
    tr.append(Object.assign(document.createElement("td"), { className: "resto" }));
    cuerpo.append(tr);
    return { tr, n, celdas };
  });
  tabla.setAttribute("aria-colcount", hoja.columnas.length + 1);
  medirAlto();
}

function medirAlto() {
  const pedido = altoCabecera + total() * altoFila;
  alto.style.height = Math.min(maxPx, pedido) + "px";
  // El máximo baja en Firefox y con la pantalla o el zoom ampliados: se reduce hasta que el navegador lo acepte.
  while (maxPx > 1_000_000 && alto.offsetHeight < Math.min(maxPx, pedido) * 0.99) {
    maxPx *= 0.6;
    alto.style.height = Math.min(maxPx, pedido) + "px";
  }
  tabla.setAttribute("aria-rowcount", total() + 1);
}

/* Primera fila visible (con decimales). Si la tabla no cabe en maxPx, la barra de desplazamiento va a escala. */
function posicion() {
  const hueco = lienzo.clientHeight - altoCabecera;
  const recorrido = Math.max(0, total() * altoFila - hueco), barra = alto.offsetHeight - lienzo.clientHeight;
  if (recorrido <= 0 || barra <= 0) return 0;
  return Math.min(recorrido, lienzo.scrollTop * (recorrido / barra)) / altoFila;
}
function irAFila(i) {
  const hueco = lienzo.clientHeight - altoCabecera;
  const recorrido = Math.max(1, total() * altoFila - hueco), barra = alto.offsetHeight - lienzo.clientHeight;
  lienzo.scrollTop = Math.min(1, (i * altoFila) / recorrido) * barra;
}

function pintar() {
  const inicio = posicion(), primera = Math.floor(inicio), cuantas = total(), faltan = new Set();
  tabla.style.transform = `translateX(${-lienzo.scrollLeft}px)`;
  tabla.style.setProperty("--x", lienzo.scrollLeft + "px");
  cuerpo.style.transform = `translateY(${-Math.round((inicio - primera) * altoFila)}px)`;
  filasDom.forEach((dom, d) => {
    const k = primera + d;
    if (k >= cuantas) { dom.tr.hidden = true; dom.tr.className = ""; return; }
    const numeroFila = vista ? vista[k] : k, datos = filaLista(numeroFila);
    dom.tr.hidden = false;
    dom.tr.className = (k % 2 ? "par" : "") + (datos ? "" : " cargando") + (numeroFila === marcada ? " marcada" : "");
    dom.tr.setAttribute("aria-rowindex", k + 2);
    dom.n.textContent = entero.format(numeroFila + 1);
    if (!datos) faltan.add(Math.floor(numeroFila / hoja.tam));
    dom.celdas.forEach((td, j) => {
      const c = hoja.columnas[j], v = datos ? datos[j] : undefined;
      const t = v === undefined ? "" : texto(v, c);
      if (td.firstChild) { if (td.firstChild.data !== t) td.firstChild.data = t; } else td.append(t);
      const hallado = terminos.length && datos && v !== null && terminos.some((q) => coincide(v, c, q));
      td.className = (c.t === "txt" || c.t === "bool" ? "" : "num") + (v === null ? " vacio" : "") + (hallado ? " hallado" : "");
      if (t.length > 20) td.title = t; else td.removeAttribute("title");
    });
  });
  if (faltan.size) {
    clearTimeout(esperaTrozo);
    const h = hoja;
    esperaTrozo = setTimeout(() => {
      for (const n of faltan) pedir(h, n).then(() => { if (h === hoja) programar(); }, () => {});
    }, 30);
  } else if (!vista && cuantas) {           // el trozo siguiente se adelanta para que al bajar ya esté
    const n = Math.floor((primera + filasDom.length) / hoja.tam), h = hoja;
    const cerca = (primera + filasDom.length) % hoja.tam > hoja.tam * 0.6;
    if (cerca && n + 1 < h.trozos && !enMemoria(h, n + 1)) pedir(h, n + 1).then(() => { if (h === hoja) programar(); }, () => {});
  }
  pintarEstado(primera, cuantas);
}
let pedida = false, alFinal = false;      // alFinal: se ha bajado hasta la última fila; al cambiar el tamaño, se sigue allí
function programar() { if (!pedida) { pedida = true; requestAnimationFrame(() => { pedida = false; pintar(); }); } }

function pintarEstado(primera = Math.floor(posicion()), cuantas = total()) {
  const ultima = Math.min(cuantas, primera + Math.max(1, filasDom.length - 1));
  alFinal = lienzo.scrollTop > 0 && ultima === cuantas;
  $("donde").textContent = !cuantas ? (terminos.length ? "Ninguna fila coincide" : "Esta hoja está vacía en el original")
    : `Filas ${entero.format(primera + 1)} a ${entero.format(ultima)} de ${entero.format(cuantas)}`
      + (vista && cuantas < hoja.filas ? ` encontradas (la tabla tiene ${entero.format(hoja.filas)})` : "");
  let cargadas = 0;
  for (const n of hoja.vistos) cargadas += filasDelTrozo(hoja, n);
  const parte = hoja.filas ? cargadas / hoja.filas : 1;
  $("cargado").textContent = parte >= 1 ? "Tabla cargada entera"
    : `Cargadas ${entero.format(cargadas)} filas (${parte < 0.001 ? "menos del 0,1" : parte < 0.1 ? decimal.format(Math.round(parte * 1000) / 10) : Math.round(parte * 100)} %)`;
  $("aviso").textContent = aviso;
  pintarMapa(primera, ultima, cuantas);
}

/* Barra superior: la tabla entera de izquierda a derecha, con lo ya cargado en el color de la capa. */
function pintarMapa(primera, ultima, cuantas) {
  const escala = devicePixelRatio || 1, ancho = mapa.clientWidth * escala, altoPx = mapa.clientHeight * escala;
  if (mapa.width !== Math.round(ancho)) mapa.width = Math.round(ancho);
  if (mapa.height !== Math.round(altoPx)) mapa.height = Math.round(altoPx);
  const dibujo = mapa.getContext("2d"), estilo = getComputedStyle(document.body);
  dibujo.clearRect(0, 0, ancho, altoPx);
  dibujo.fillStyle = estilo.getPropertyValue("--capa");
  for (const n of hoja.vistos) {
    const x = (n * hoja.tam / hoja.filas) * ancho;
    dibujo.fillRect(x, 0, Math.max(escala, filasDelTrozo(hoja, n) / hoja.filas * ancho + 0.5), altoPx);
  }
  if (!vista && cuantas) {
    dibujo.fillStyle = estilo.getPropertyValue("--texto");
    dibujo.fillRect(Math.min(ancho - 4 * escala, primera / cuantas * ancho), 0,
      Math.max(4 * escala, (ultima - primera) / cuantas * ancho), altoPx);
  }
}

/* ---------- buscar y ordenar (leen la tabla entera, trozo a trozo) ---------- */
function coincide(v, c, q) {
  if (typeof v === "number") return q.cifra !== null && (String(v).includes(q.cifra) || String(v).includes(q.t));
  if (typeof v === "boolean") return normal(v ? "Sí" : "No") === q.t;
  return normal(v).includes(q.t);
}
function buscarEnTrozo(columnas, filas) {
  let quedan = null;
  for (const q of terminos) {
    const marca = new Uint8Array(filas);
    columnas.forEach((c, j) => {
      const meta = hoja.columnas[j];
      if (Array.isArray(c)) { for (let r = 0; r < filas; r++) if (!marca[r] && c[r] !== null && coincide(c[r], meta, q)) marca[r] = 1; return; }
      const si = c.v.map((v) => v !== null && coincide(v, meta, q));
      if (!si.includes(true)) return;
      if (!c.i) marca.fill(1); else for (let r = 0; r < filas; r++) if (si[c.i[r]]) marca[r] = 1;
    });
    quedan = quedan ? quedan.map((x, r) => x & marca[r]) : marca;
  }
  return quedan;
}
async function recorrer(h, trozos, mio, hacer, rotulo) {
  let siguiente = 0, hechos = 0, ultimo = 0;
  const listos = new Map();
  let turnoOrden = 0;
  const trabajador = async () => {
    while (siguiente < trozos.length && mio === turno) {
      const puesto = siguiente++;
      listos.set(puesto, await pedir(h, trozos[puesto]));
      while (listos.has(turnoOrden) && mio === turno) {      // en orden, para que las filas salgan ordenadas
        hacer(trozos[turnoOrden], listos.get(turnoOrden)); listos.delete(turnoOrden++);
      }
      hechos++;
      if (mio === turno && performance.now() - ultimo > 120) {
        ultimo = performance.now();
        aviso = `${rotulo} ${Math.round(hechos / trozos.length * 100)} %`;
        medirAlto(); programar();
        await new Promise((r) => setTimeout(r));
      }
    }
  };
  await Promise.all(Array.from({ length: A_LA_VEZ }, trabajador));
}
async function aplicar() {
  const mio = ++turno, h = hoja;
  const q = normal(buscador.value.trim());
  terminos = q ? q.split(/\s+/).map((t) => ({ t, cifra: /\d/.test(t) ? t.replaceAll(".", "").replace(",", ".") : null })) : [];
  const repetida = encontradas && q === buscado;       // solo cambia el orden: la búsqueda ya está hecha
  if (!repetida) { guardadas = new Map(); encontradas = null; }
  vista = encontradas; marcada = -1; aviso = ""; buscado = "";
  lienzo.scrollTop = 0;
  try {
    if (terminos.length && !repetida) {
      vista = encontradas = [];
      await recorrer(h, Array.from({ length: h.trozos }, (_, n) => n), mio, (n, columnas) => {
        const marca = buscarEnTrozo(columnas, filasDelTrozo(h, n));
        for (let r = 0; r < marca.length; r++) if (marca[r]) {
          const i = n * h.tam + r;
          encontradas.push(i);
          if (guardadas.size < MAX_GUARDADAS) guardadas.set(i, columnas.map((c) => valor(c, r)));
        }
      }, "Buscando…");
      if (mio !== turno) return;
      aviso = "";
    }
    buscado = q;
    if (orden.col >= 0) await ordenar(h, mio);
  } catch { return; }
  if (mio !== turno) return;
  medirAlto(); programar();
}
async function ordenar(h, mio) {
  const filas = encontradas ?? Array.from({ length: h.filas }, (_, i) => i);
  if (h.filas > MAX_ORDENAR && filas.length > MAX_GUARDADAS) {
    orden = { col: -1, dir: 1 };
    aviso = `Busca algo antes de ordenar: esta tabla pasa de ${entero.format(MAX_ORDENAR)} filas.`;
    montar(); return;
  }
  const c = h.columnas[orden.col], valores = new Map();
  if (guardadas.size >= filas.length) for (const i of filas) valores.set(i, guardadas.get(i)[orden.col]);
  else await recorrer(h, Array.from({ length: h.trozos }, (_, n) => n), mio, (n, columnas) => {
    for (let r = 0, m = filasDelTrozo(h, n); r < m; r++) valores.set(n * h.tam + r, valor(columnas[orden.col], r));
  }, "Ordenando…");
  if (mio !== turno) return;
  const claves = new Map();
  if (c.t === "num" || c.t === "crudo") for (const v of new Set(valores.values())) claves.set(v, numero(v, c));
  else {
    const idioma = new Intl.Collator("es", { numeric: true });
    [...new Set(valores.values())].filter((v) => v !== null && v !== "").sort((a, b) => idioma.compare(a, b)).forEach((v, k) => claves.set(v, k));
  }
  const clave = (i) => claves.get(valores.get(i)) ?? null;
  vista = filas.slice().sort((a, b) => {
    const x = clave(a), y = clave(b);
    if (x === null || y === null) return x === y ? a - b : x === null ? 1 : -1;
    return (x - y) * orden.dir || a - b;
  });
  aviso = "";
}

/* ---------- mandos ---------- */
function abrirHoja(k) {
  hoja = HOJAS[k]; orden = { col: -1, dir: 1 }; encontradas = null; guardadas = new Map(); lienzo.scrollLeft = 0;
  $("nota").textContent = hoja.nota; $("nota").hidden = !hoja.nota;
  const n = hoja.columnas.length;
  $("medidas").textContent = `${entero.format(hoja.filas)} ${hoja.filas === 1 ? "fila" : "filas"} × ${entero.format(n)} ${n === 1 ? "columna" : "columnas"}`;
  irA.max = hoja.filas;
  montar(); aplicar();
}
let pausa;
buscador.addEventListener("input", () => { clearTimeout(pausa); pausa = setTimeout(aplicar, 280); });
$("ir-a").addEventListener("submit", (e) => {
  e.preventDefault();
  const i = Math.min(total(), Math.max(1, Math.round(Number(irA.value) || 1))) - 1;
  marcada = vista ? vista[i] : i; irAFila(i); programar(); lienzo.focus({ preventScroll: true });
});
cabecera.addEventListener("click", (e) => {
  const boton = e.target.closest("button[data-col]");
  if (!boton) return;
  const col = Number(boton.dataset.col);
  orden = orden.col !== col ? { col, dir: 1 } : orden.dir === 1 ? { col, dir: -1 } : { col: -1, dir: 1 };
  const x = lienzo.scrollLeft;
  montar(); lienzo.scrollLeft = x; aplicar();
  cabecera.querySelector(`button[data-col="${col}"]`)?.focus({ preventScroll: true });
});
if (selector) selector.addEventListener("change", () => { buscador.value = ""; abrirHoja(Number(selector.value)); });
lienzo.addEventListener("scroll", programar, { passive: true });
new ResizeObserver(() => {
  const i = Math.floor(posicion()), fin = alFinal;
  montar();
  if (fin) lienzo.scrollTop = alto.offsetHeight; else irAFila(i);
  pintar();
}).observe(lienzo);
$("tema").addEventListener("click", () => requestAnimationFrame(pintar));

for (const bloque of document.querySelectorAll("script[data-trozo]")) {
  const h = HOJAS[bloque.dataset.trozo];
  h.fijo = JSON.parse(bloque.textContent); h.vistos.add(0);
}
document.fonts?.ready.then(() => { montar(); pintar(); });
if (selector) selector.value = META.inicial;
abrirHoja(META.inicial);
lienzo.focus({ preventScroll: true });
