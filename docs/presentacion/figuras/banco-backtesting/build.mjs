// Fig 1 de la presentación: el banco de backtesting que comparten todos los modelos de previsión.
//
// Un registrador de plumas: el carro para en cada uno de los 48 orígenes de validación (jul-2020 a jun-2024) y dos
// plumas marcan en el papel el error (WAPE, %) de los 12 meses previstos desde ese origen: la del candidato (ETS) y la de
// la referencia ingenua (el mismo mes del año anterior). El reloj de la derecha lleva el contraste de Diebold-Mariano
// con los orígenes vistos hasta ahí y la palanca pasa al modelo solo si p < 0,05: «o significativo, o la referencia».
//
// Datos: errores_por_origen.json (lo escribe errores_por_origen.py con el backtesting real de la demanda por comunidad).
// Kit: skill «anatomy» (https://github.com/wheresryan22/anatomy, MIT), instalada en ~/.claude/skills/anatomy;
// otra ruta con ANATOMY_DIR. Uso: node build.mjs [--light] [--en] (--en: textos en inglés, para la presentación)
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANATOMY = process.env.ANATOMY_DIR ?? join(homedir(), ".claude", "skills", "anatomy");
const k = await import(pathToFileURL(join(ANATOMY, "kit", "iso-kit.mjs")).href);
const { kitScript } = await import(pathToFileURL(join(ANATOMY, "scripts", "inline-kit.mjs")).href);
const theme = process.argv.includes("--light") ? "light" : "dark";
const EN = process.argv.includes("--en");
/** Texto en español o, con --en, en inglés. */
const TX = (es, en) => (EN ? en : es);

const DATOS = JSON.parse(readFileSync(join(HERE, "errores_por_origen.json"), "utf8"));
const ORIGENES = DATOS.origenes;
const N = ORIGENES.length;
const FINAL = ORIGENES[N - 1];

const WIDTH = 760;
const HEIGHT = 430;

// Mundo: x a lo largo del tiempo, y hacia el espectador, z arriba.
const PLATE = { x: -156, y: -70, w: 300, d: 140, r: 8 };
const PLATE_H = 12;
const FOOT_H = 5;
const X0 = -120; // origen 1 (2020-07)
const PASO = 4; // un origen = un mes
const X = (i) => X0 + PASO * i;
const PEN = { ref: -3.5, modelo: 3.5 }; // las plumas van desplazadas en x, como en un registrador real
const ERR = [2, 6]; // escala del papel, % de WAPE
const YE = (e) => 44 - (e - ERR[0]) * 11; // 2 % delante (y = 44), 6 % al fondo (y = 0)
const PAPER = { x: -128, y: -2, w: 204, d: 48, r: 0.6 };
const TRAY = { x: -134, y: -6, w: 216, d: 56, r: 2 };
const PAPER_Z = 1.6;
const RAILS_Y = [-40, -28];
const RAIL = [-140, 86];
const FRONT_RAIL = { x: -140, y: 50, w: 226, d: 4, r: 1 };
const ARM = { x: -7, y: -38, w: 14, d: 92, r: 2 };
const ARM_Z = 22;
const ARM_T = 3.5;
const CARRIER_Z = ARM_Z + ARM_T;
const DIAL = [116, -19];
const DIAL_R = 14;
const DIAL_Z = 18;
const DIAL_H = 8;
const DIAL_TOP = DIAL_Z + DIAL_H;
const DM_MAX = 4;
const SWEEP = [-(2 * Math.PI) / 3, (4 * Math.PI) / 3]; // de −120° a +120°
const T_CRIT = 1.678; // t de Student unilateral al 5 % con 47 grados de libertad (n = 48)
const LEVER = { x: 100, y: 14, w: 32, d: 14, r: 2 };
const LEVER_H = 7;
const KNOB = { ref: 108, modelo: 124, y: 21 };

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [0, ARM.y, CARRIER_Z + 4], [X(N - 1), ARM.y + ARM.d, CARRIER_Z + 4], [DIAL[0] + DIAL_R, DIAL[1], DIAL_TOP]],
  WIDTH,
  HEIGHT,
  { pad: 28, azimuth: 38 },
);

const at = (point) => k.iso(point, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const byDepth = (points) => [...points].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));

function plate() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(PLATE, 22))) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 10);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // Regla del tiempo: una marca por origen y una larga en cada enero.
  const strip = { x: -124, y: 60, w: 196, d: 7, r: 1 };
  out.push(S(k.slabOf(strip, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const ticks = k.topTicks(X(0), X(N - 1), PASO, 12, strip.y + 0.8, 0.6, [2, 3.8], P);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  out.push(D([at([strip.x + 2, strip.y + 3.5, 0.6]), at([strip.x + strip.w - 2, strip.y + 3.5, 0.6])], { size: 0.45 }));
  // Placa de características.
  const label = { x: 100, y: 38, w: 32, d: 18, r: 1.2 };
  out.push(S(k.slabOf(label, 0, 0.8, P, 4), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(label, 1.6), 0.8, P), { tone: "faint" }));
  out.push(L(k.lineOnTop([label.x + 5, label.y + 6], [label.x + 24, label.y + 6], 0.8, P), { tone: "mid", free: true }));
  out.push(L(k.lineOnTop([label.x + 5, label.y + 9.5], [label.x + 20, label.y + 9.5], 0.8, P), { tone: "lo", free: true }));
  out.push(L(k.lineOnTop([label.x + 5, label.y + 13], [label.x + 15, label.y + 13], 0.8, P), { tone: "lo", free: true }));
  out.push(D([at([label.x + 2.6, label.y + 2.6, 0.8]), at([label.x + label.w - 2.6, label.y + label.d - 2.6, 0.8])], { size: 0.45 }));
  return out.join("");
}

function rails() {
  const out = [];
  for (const y of RAILS_Y) {
    out.push(S(k.slabOf({ x: RAIL[0], y, w: RAIL[1] - RAIL[0], d: 5, r: 1 }, 0, 3, P, 3, 0.4), { tone: "mid" }));
    out.push(D([RAIL[0] + 6, (RAIL[0] + RAIL[1]) / 2, RAIL[1] - 6].map((x) => at([x, y + 2.5, 3])), { size: 0.4 }));
  }
  for (const x of [RAIL[0] - 5, RAIL[1]]) {
    out.push(S(k.slabOf({ x, y: RAILS_Y[0] - 3, w: 5, d: RAILS_Y[1] - RAILS_Y[0] + 11, r: 1.2 }, 0, 7, P, 3, 0.5), { tone: "mid" }));
    out.push(D([at([x + 2.5, RAILS_Y[0], 7]), at([x + 2.5, RAILS_Y[1] + 5, 7])], { size: 0.45 }));
  }
  return out.join("");
}

function paper() {
  const out = [];
  out.push(S(k.slabOf(TRAY, 0, 1.2, P, 4, 0.3), { tone: "lo" }));
  out.push(S(k.slabOf(PAPER, 1.2, PAPER_Z - 1.2, P, 2), { tone: "hi", crease: "none", flat: true }));
  // Cuadrícula: una línea por punto de WAPE (2-6 %) y una por enero, de borde a borde del papel.
  const filas = [];
  for (let e = ERR[0]; e <= ERR[1]; e++) filas.push(k.lineOnTop([PAPER.x, YE(e)], [PAPER.x + PAPER.w, YE(e)], PAPER_Z, P));
  const columnas = [6, 18, 30, 42].map((i) => k.lineOnTop([X(i), PAPER.y], [X(i), PAPER.y + PAPER.d], PAPER_Z, P));
  out.push(L(filas.join("") + columnas.join(""), { tone: "faint" }));
  // Barras que sujetan el papel, con dos tornillos cada una.
  for (const x of [PAPER.x - 4, PAPER.x + PAPER.w - 1]) {
    const bar = { x, y: TRAY.y + 1, w: 5, d: TRAY.d - 2, r: 1 };
    out.push(S(k.slabOf(bar, PAPER_Z, 2, P, 3, 0.4), { tone: "mid" }));
    out.push(D([at([x + 2.5, bar.y + 4, PAPER_Z + 2]), at([x + 2.5, bar.y + bar.d - 4, PAPER_Z + 2])], { size: 0.45 }));
  }
  out.push(S(k.slabOf(FRONT_RAIL, 0, 3, P, 3, 0.4), { tone: "mid" }));
  out.push(D([FRONT_RAIL.x + 6, FRONT_RAIL.x + FRONT_RAIL.w - 6].map((x) => at([x, FRONT_RAIL.y + 2, 3])), { size: 0.4 }));
  return out.join("");
}

function lever() {
  const out = [];
  out.push(S(k.slabOf(LEVER, 0, LEVER_H, P, 4, 0.6), { tone: "mid" }));
  out.push(L(k.planOutline({ x: KNOB.ref - 3, y: KNOB.y - 1.6, w: KNOB.modelo - KNOB.ref + 6, d: 3.2, r: 1.6 }, LEVER_H, P), { tone: "lo" }));
  out.push(D([at([KNOB.ref, KNOB.y - 5, LEVER_H])], { size: 0.5, tone: "lo" }));
  out.push(D([at([KNOB.modelo, KNOB.y - 5, LEVER_H])], { size: 0.5, tone: "hi" }));
  out.push(D(k.corners(LEVER, 3).map(([x, y]) => at([x, y, LEVER_H])), { size: 0.4 }));
  return out.join("");
}

function knob() {
  const out = [];
  out.push(S(k.cylinder(0, KNOB.y, 1.1, LEVER_H, 3, P, 16), { tone: "mid", crease: "none" }));
  out.push(S(k.cylinder(0, KNOB.y, 3.2, LEVER_H + 3, 4, P, 28), { tone: "hi" }));
  out.push(L(k.knurl(0, KNOB.y, 3.2, LEVER_H + 3, LEVER_H + 7, 24, P), { tone: "lo" }));
  out.push(D([at([0, KNOB.y, LEVER_H + 7])], { size: 0.5, tone: "mid" }));
  return out.join("");
}

function dial() {
  const out = [];
  const [x, y] = DIAL;
  const stand = { x: 100, y: -34, w: 32, d: 30, r: 3 };
  out.push(S(k.slabOf(stand, 0, DIAL_Z, P, 4, 0.8), { tone: "mid" }));
  out.push(D(k.corners(stand, 3.5).map(([sx, sy]) => at([sx, sy, DIAL_Z])), { size: 0.45 }));
  out.push(S(k.cylinder(x, y, DIAL_R, DIAL_Z, DIAL_H, P, 64, 0.8), { tone: "hi", crease: "lo" }));
  out.push(L(k.knurl(x, y, DIAL_R, DIAL_TOP - 3, DIAL_TOP, 72, P, 0.3), { tone: "lo" }));
  out.push(L(k.sideArc(x, y, DIAL_R, DIAL_TOP - 3, P, 40), { tone: "faint" }));
  out.push(L(k.ring(x, y, DIAL_R - 2, DIAL_TOP, P, 64), { tone: "lo" }));
  const ticks = k.radialTicks(x, y, DIAL_R - 2, 40, 10, DIAL_TOP, [1.2, 2.6], P, SWEEP[0], SWEEP[1]);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  const crit = SWEEP[0] + (T_CRIT / DM_MAX) * SWEEP[1];
  const r0 = DIAL_R - 2;
  out.push(L(k.lineOnTop([x + Math.sin(crit) * (r0 - 4.2), y - Math.cos(crit) * (r0 - 4.2)], [x + Math.sin(crit) * r0, y - Math.cos(crit) * r0], DIAL_TOP, P), { tone: "hi" }));
  out.push(L(k.ring(x, y, 1.5, DIAL_TOP, P, 16), { tone: "mid" }));
  out.push(k.faceTextSvg(k.topMatrix([x, y + 6.5], DIAL_TOP, P, "x"), "DM", { size: 2.4, tone: "lo", anchor: "middle" }));
  return out.join("");
}

const needleAt = (dm) => {
  const angle = SWEEP[0] + (Math.max(0, Math.min(DM_MAX, dm)) / DM_MAX) * SWEEP[1];
  const [x, y] = DIAL;
  return k.lineOnTop([x - Math.sin(angle) * 2.6, y + Math.cos(angle) * 2.6], [x + Math.sin(angle) * (DIAL_R - 4), y - Math.cos(angle) * (DIAL_R - 4)], DIAL_TOP + 0.2, P);
};

function carriage() {
  const body = { x: -11, y: RAILS_Y[0] - 6, w: 22, d: RAILS_Y[1] - RAILS_Y[0] + 17, r: 3 };
  const out = [`<path class="iso-halo" d="${k.haloOf(k.insetPlan(body, 3), 3, 0.1, P)}" style="filter:blur(4px)"/>`];
  for (const [bx, by] of byDepth(k.corners(body, 3.5))) {
    out.push(S(k.slabOf({ x: bx - 2.5, y: by - 2, w: 5, d: 4, r: 1 }, 3, 8, P, 3, 0.4), { tone: "mid" }));
  }
  out.push(S(k.slabOf(body, 3, 6, P, 5, 0.6), { tone: "mid" }));
  out.push(D([-6, 0, 6].map((x) => at([x, body.y + body.d - 2.4, 9])), { size: 0.4, tone: "lo" }));
  out.push(L(k.lineOnTop([body.x, RAILS_Y[0] + 2.5], [body.x + body.w, RAILS_Y[0] + 2.5], 9, P), { tone: "faint" }));
  out.push(L(k.lineOnTop([body.x, RAILS_Y[1] + 2.5], [body.x + body.w, RAILS_Y[1] + 2.5], 9, P), { tone: "faint" }));
  // Mando del carro.
  out.push(S(k.cylinder(-6.5, body.y + 4, 2.6, 9, 4, P, 20), { tone: "mid" }));
  out.push(L(k.knurl(-6.5, body.y + 4, 2.6, 9, 13, 18, P), { tone: "lo" }));
  // Columna trasera con su collar.
  out.push(S(k.cylinder(0, -34, 4, 9, 2.4, P, 24), { tone: "mid" }));
  out.push(S(k.cylinder(0, -34, 2.8, 11.4, ARM_Z - 11.4, P, 24), { tone: "mid", crease: "none" }));
  out.push(L(k.sideArc(0, -34, 2.8, 16, P, 14), { tone: "faint" }));
  return out.join("");
}

function frontShoe() {
  const out = [];
  const shoe = { x: -8, y: FRONT_RAIL.y - 2, w: 16, d: 8, r: 2 };
  out.push(S(k.slabOf(shoe, 3, 4, P, 4, 0.5), { tone: "mid" }));
  out.push(D([at([-5, shoe.y + 4, 7]), at([5, shoe.y + 4, 7])], { size: 0.4 }));
  out.push(S(k.cylinder(0, FRONT_RAIL.y + 2, 2.4, 7, ARM_Z - 7, P, 20), { tone: "mid", crease: "none" }));
  out.push(L(k.sideArc(0, FRONT_RAIL.y + 2, 2.4, 14, P, 12), { tone: "faint" }));
  return out.join("");
}

function penBody(clave) {
  const x = PEN[clave];
  const lit = clave === "modelo";
  const out = [];
  out.push(S(k.cylinder(x, 0, 0.55, PAPER_Z, 1.6, P, 12), { tone: "hi", lit, crease: "none" }));
  out.push(S(k.cylinder(x, 0, 1.3, PAPER_Z + 1.6, ARM_Z - PAPER_Z - 1.6, P, 16), { tone: lit ? "hi" : "mid", lit, crease: "none" }));
  out.push(L(k.sideArc(x, 0, 1.3, 8, P, 10), { tone: "faint" }));
  return out.join("");
}

function arm() {
  const out = [];
  out.push(S(k.slabOf(ARM, ARM_Z, ARM_T, P, 4, 0.5), { tone: "mid" }));
  for (const x of [PEN.ref, PEN.modelo]) {
    out.push(L(k.planOutline({ x: x - 1, y: ARM.y + 4, w: 2, d: ARM.d - 8, r: 1 }, CARRIER_Z, P), { tone: "lo" }));
  }
  out.push(D([at([0, ARM.y + 2.2, CARRIER_Z]), at([0, ARM.y + ARM.d - 2.2, CARRIER_Z])], { size: 0.45 }));
  return out.join("");
}

function carrier(clave) {
  const x = PEN[clave];
  const out = [];
  const plan = { x: x - 2.6, y: -3, w: 5.2, d: 6, r: 1 };
  out.push(S(k.slabOf(plan, CARRIER_Z, 3.4, P, 3, 0.4), { tone: clave === "modelo" ? "hi" : "mid" }));
  out.push(D([at([x, 0, CARRIER_Z + 3.4])], { size: 0.45, tone: "lo" }));
  return out.join("");
}

const start = ORIGENES[0];
const groupAt = (by, part, inner) => `<g data-part="${part}" transform="${k.translateAlong(P, by)}">${inner}</g>`;
const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label:
    "Un registrador de plumas sobre una bancada. Un carro recorre 48 paradas a lo largo de una regla de tiempo; dos plumas marcan en el papel el error de cada origen de validación, la del modelo candidato y la de la referencia. A la derecha, un reloj marca el estadístico de Diebold-Mariano acumulado y una palanca elige el modelo o la referencia.",
  body: [
    plate(),
    rails(),
    paper(),
    `<path data-part="traza-ref" class="iso-line" data-tone="hi" d="" style="stroke-width:.8"/>`,
    `<path data-part="traza-modelo" class="iso-line" data-tone="lit" d="" style="stroke-width:1.4"/>`,
    // Donde cada pluma tocó el papel por primera vez (origen 1): el trazo empieza en un punto, no en el aire.
    D([at([X(0) + PEN.ref, YE(start.wape_referencia), PAPER_Z])], { size: 0.6, tone: "hi" }),
    D([at([X(0) + PEN.modelo, YE(start.wape_modelo), PAPER_Z])], { size: 0.7, tone: "hi" }),
    lever(),
    groupAt([KNOB.ref, 0, 0], "palanca", knob()),
    dial(),
    `<path data-part="aguja" class="iso-line" data-tone="hi" data-free="start" d="${needleAt(0)}" style="stroke-width:1.1"/>`,
    `<g data-part="carro" transform="${k.translateAlong(P, [X(0), 0, 0])}">`,
    carriage(),
    groupAt([0, YE(start.wape_referencia), 0], "pluma-ref", penBody("ref")),
    groupAt([0, YE(start.wape_modelo), 0], "pluma-modelo", penBody("modelo")),
    frontShoe(),
    arm(),
    groupAt([0, YE(start.wape_referencia), 0], "carro-ref", carrier("ref")),
    groupAt([0, YE(start.wape_modelo), 0], "carro-modelo", carrier("modelo")),
    `</g>`,
  ],
});

const live = `
const P = ${JSON.stringify(P)};
const O = ${JSON.stringify(ORIGENES)};
const N = O.length, X0 = ${X0}, PASO = ${PASO}, PEN = ${JSON.stringify(PEN)}, PAPER_Z = ${PAPER_Z};
const DIAL = ${JSON.stringify(DIAL)}, DIAL_R = ${DIAL_R}, DIAL_TOP = ${DIAL_TOP}, DM_MAX = ${DM_MAX}, SWEEP = ${JSON.stringify(SWEEP)};
const KNOB = ${JSON.stringify(KNOB)};
const YE = (e) => 44 - (e - ${ERR[0]}) * 11;
const needleAt = ${needleAt.toString().replace("k.lineOnTop", "lineOnTop")};
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const $ = (name) => svg.querySelector('[data-part="' + name + '"]');
const carro = $("carro"), plumaRef = $("pluma-ref"), plumaMod = $("pluma-modelo"), carroRef = $("carro-ref"), carroMod = $("carro-modelo");
const trazaRef = $("traza-ref"), trazaMod = $("traza-modelo"), aguja = $("aguja"), palanca = $("palanca");
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const num = (v, d) => v.toLocaleString("${TX("es-ES", "en-GB")}", { minimumFractionDigits: d, maximumFractionDigits: d });
const pTexto = (p) => (p < 0.001 ? "${TX("< 0,001", "< 0.001")}" : "= " + num(p, 3));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const valor = (pos, clave) => {
  const i = Math.floor(pos), f = pos - i, a = O[clamp(i, 0, N - 1)], b = O[clamp(i + 1, 0, N - 1)];
  return a[clave] + (b[clave] - a[clave]) * f;
};
let pos = 0, target = 0, dm = 0, dmRate = 0, knob = KNOB.ref, frame = 0, last = 0, clock = 0, touring = true, visible = false, idleTimer = 0, pause = 0;
function traza(clave, off) {
  const pts = [];
  const hasta = Math.floor(pos);
  for (let i = 0; i <= hasta; i++) pts.push([X0 + PASO * i + off, YE(O[i][clave])]);
  if (pos > hasta) pts.push([X0 + PASO * pos + off, YE(valor(pos, clave))]);
  return pts.length > 1 ? onTop(pts, PAPER_Z + 0.05, P) : "";
}
function draw() {
  const yr = YE(valor(pos, "wape_referencia")), ym = YE(valor(pos, "wape_modelo"));
  carro.setAttribute("transform", translateAlong(P, [X0 + PASO * pos, 0, 0]));
  plumaRef.setAttribute("transform", translateAlong(P, [0, yr, 0]));
  carroRef.setAttribute("transform", translateAlong(P, [0, yr, 0]));
  plumaMod.setAttribute("transform", translateAlong(P, [0, ym, 0]));
  carroMod.setAttribute("transform", translateAlong(P, [0, ym, 0]));
  trazaRef.setAttribute("d", traza("wape_referencia", PEN.ref));
  trazaMod.setAttribute("d", traza("wape_modelo", PEN.modelo));
  aguja.setAttribute("d", needleAt(dm));
  palanca.setAttribute("transform", translateAlong(P, [knob, 0, 0]));
  const o = O[Math.round(pos)];
  const n = Math.round(pos) + 1;
  const contraste = o.dm === null ? "${TX("sin DM (n = ", "no DM yet (n = ")}" + n + ")" : "DM " + num(o.dm, 2) + " · p " + pTexto(o.p) + (o.p < 0.05 ? "${TX(" → modelo", " → model")}" : "${TX(" → ref.", " → baseline")}");
  const text = o.origen + " · ETS " + num(o.wape_modelo, 1) + "${TX(" % · ref. ", "% · baseline ")}" + num(o.wape_referencia, 1) + "${TX(" % · ", "% · ")}" + contraste;
  if (readout.textContent !== text) readout.textContent = text;
  stage.setAttribute("aria-valuenow", String(n));
  stage.setAttribute("aria-valuetext", text);
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (touring) {
    clock += dt;
    if (target >= N - 1) { pause += dt; if (pause > 4) { target = 0; pause = 0; clock = 0; } }
    else if (clock > 0.42) { clock = 0; target += 1; }
  }
  const tau = target === 0 && pos > 2 ? 0.5 : 0.18;
  pos = calm ? target : pos + (target - pos) * (1 - Math.exp(-dt / tau));
  if (Math.abs(target - pos) < 0.002) pos = target;
  const o = O[Math.round(pos)];
  const want = o.dm === null ? 0 : o.dm;
  const stiff = 160, drag = calm ? 2 * Math.sqrt(160) : 18;
  for (let i = 0; i < 4; i++) { dmRate += ((want - dm) * stiff - dmRate * drag) * dt / 4; dm += dmRate * dt / 4; }
  if (Math.abs(want - dm) < 0.001 && Math.abs(dmRate) < 0.001) { dm = want; dmRate = 0; }
  const kWant = o.p !== null && o.p < 0.05 ? KNOB.modelo : KNOB.ref;
  knob = calm ? kWant : knob + (kWant - knob) * (1 - Math.exp(-dt / 0.25));
  if (Math.abs(kWant - knob) < 0.01) knob = kWant;
  draw();
  const settled = !touring && pos === target && dmRate === 0 && dm === want && knob === kWant;
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (next) => { touring = false; target = clamp(Math.round(next), 0, N - 1); clearTimeout(idleTimer); idleTimer = setTimeout(() => { touring = !still.matches; clock = 0; run(); }, 4000); run(); };
new IntersectionObserver((entries) => { visible = entries[entries.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
if (still.matches) { touring = false; pos = target = N - 1; }
stage.addEventListener("pointermove", (event) => {
  const box = svg.getBoundingClientRect();
  const share = clamp(((event.clientX - box.left) / box.width - 0.08) / 0.62, 0, 1);
  steer(share * (N - 1));
});
stage.addEventListener("keydown", (event) => {
  let to = null;
  if (event.key === "ArrowRight" || event.key === "ArrowUp") to = target + 1;
  if (event.key === "ArrowLeft" || event.key === "ArrowDown") to = target - 1;
  if (event.key === "Home") to = 0;
  if (event.key === "End") to = N - 1;
  if (to === null) return;
  event.preventDefault();
  steer(to);
});
window.__banco = { ir: (i) => { steer(i); }, estado: () => ({ pos, target, dm, knob }) };
draw();
`;

const num = (v, d) => v.toLocaleString(TX("es-ES", "en-GB"), { minimumFractionDigits: d, maximumFractionDigits: d });
const body = k.plateHtml({
  fig: TX("Fig 1", "Fig 4"),
  title: TX("Banco de backtesting", "Backtesting bench"),
  hint: TX("Ratón o flechas: mover el carro", "Mouse or arrows: move the carriage"),
  readout: TX(
    `${start.origen} · ETS ${num(start.wape_modelo, 1)} % · ref. ${num(start.wape_referencia, 1)} % · sin DM (n = 1)`,
    `${start.origen} · ETS ${num(start.wape_modelo, 1)}% · baseline ${num(start.wape_referencia, 1)}% · no DM yet (n = 1)`,
  ),
  keys: [
    { mark: "lit", label: TX("Pluma y trazo del candidato (ETS, demanda por comunidad)", "Candidate pen and trace (ETS, electricity demand by region)") },
    { mark: "raised", label: TX("Pluma y trazo de la referencia: el mismo mes del año anterior", "Baseline pen and trace: the same month last year") },
  ],
  caption: EN ? (
    `Each stop of the carriage is a validation origin, from ${ORIGENES[0].origen} to ${FINAL.origen}: using only data up to that month, each model forecasts the next 12 months and its pen marks the error (WAPE, % of real demand; the paper runs from 2% at the front to 6% at the back). ` +
    `The dial tracks the Diebold-Mariano test over the origins seen so far; it only exists once there are more origins than forecast months (13 or more). The light mark is the 5% critical value with all 48. ` +
    `The lever moves to the model only if p < 0.05; otherwise the map uses the baseline. Over the ${N} origins, ETS has the smaller error in ${ORIGENES.filter((o) => o.wape_modelo < o.wape_referencia).length}: DM ${num(DATOS.contraste.estadistico, 2)}, p ${DATOS.contraste.p_valor < 0.001 ? "< 0.001" : "= " + num(DATOS.contraste.p_valor, 4)}, ${num(DATOS.contraste.mejora_pct, 1)}% less error. Every forecasting model in the project goes through the same bench.`
  ) :
    `Cada parada del carro es un origen de validación, de ${ORIGENES[0].origen} a ${FINAL.origen}: con los datos hasta ese mes, cada modelo prevé los 12 meses siguientes y la pluma marca su error (WAPE, % del consumo real; el papel va del 2 % delante al 6 % al fondo). ` +
    `El reloj lleva el contraste de Diebold-Mariano con los orígenes vistos hasta ahí, y solo existe con más orígenes que meses de horizonte (13 o más); la marca clara es el valor crítico al 5 % con los 48. ` +
    `La palanca pasa al modelo solo si p < 0,05: si no, el mapa usa la referencia. Con los ${N} orígenes, ETS yerra menos en ${ORIGENES.filter((o) => o.wape_modelo < o.wape_referencia).length}: DM ${num(DATOS.contraste.estadistico, 2)}, p ${DATOS.contraste.p_valor < 0.001 ? "< 0,001" : "= " + num(DATOS.contraste.p_valor, 4)}, un ${num(DATOS.contraste.mejora_pct, 1)} % menos de error. Es el mismo banco para todos los modelos de previsión del proyecto.`,
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="${TX("Banco de backtesting: las flechas mueven el carro de un origen a otro", "Backtesting bench: the arrow keys move the carriage from one origin to the next")}" aria-valuemin="1" aria-valuemax="${N}" aria-valuenow="1">${svg}</div>`,
});

const nombre = `banco-backtesting${theme === "light" ? "-claro" : ""}${EN ? "-en" : ""}.html`;
const MOVIL = `@media (max-width:560px){.iso-plate-corner[data-corner="hint"]{display:none}.iso-plate-corner[data-corner="readout"]{white-space:normal;max-width:calc(100% - 48px);text-align:right}}`;
const html = k
  .pageHtml({ title: TX("Banco de backtesting", "Backtesting bench"), theme, body, script: kitScript() + live, width: 820 })
  .replace('<html lang="en">', `<html lang="${TX("es", "en")}">`)
  .replace("</style>", MOVIL + "</style>");
writeFileSync(join(HERE, nombre), html);
console.log("escrito", nombre);
