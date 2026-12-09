// Fig 3 de la presentación (en inglés): cómo se entrenan y se eligen los modelos de previsión.
//
// Un banco de selección de modelos: una cinta de papel con la demanda eléctrica mensual real (2015-01 a 2026-06) va de
// una bobina a otra sobre tres zonas, cada una tan larga como sus meses reales: entrenamiento (bandeja abierta, los modelos
// la leen), validación (bajo un cristal ahumado con bisagras: ahí se puntúan, no se aprende) y prueba (bajo una tapa
// metálica precintada que se abre una sola vez al final). Un pórtico lleva una torreta con un cartucho por candidato;
// la torreta los pone sobre la cinta de uno en uno, y las columnas del marcador dan su acierto en validación. El ganador
// se ilumina, el precinto cae, la tapa se abre y el ganador prevé la prueba: ese acierto se publica tal cual.
//
// Datos: entrenamiento.json (lo escribe entrenamiento.py con la ficha publicada y el código de cpd.modelos.anual).
// Kit: skill «anatomy» en ~/.claude/skills/anatomy (otra ruta con ANATOMY_DIR). Uso: node build.mjs [--light]
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANATOMY = process.env.ANATOMY_DIR ?? join(homedir(), ".claude", "skills", "anatomy");
const k = await import(pathToFileURL(join(ANATOMY, "kit", "iso-kit.mjs")).href);
const G = await import(pathToFileURL(join(ANATOMY, "kit", "lathe.mjs")).href);
const { kitScript } = await import(pathToFileURL(join(ANATOMY, "scripts", "inline-kit.mjs")).href);
const theme = process.argv.includes("--light") ? "light" : "dark";

const D = JSON.parse(readFileSync(join(HERE, "entrenamiento.json"), "utf8"));
const TR = D.tramos;

// ---------- Datos que mueven la figura ----------
// Orden de la gira: los modelos simples primero y la combinación al final (se forma con los 3 mejores ya puntuados).
const ORDEN = ["estacional", "estacional_tendencia", "ridge", "ets", "combinacion"];
const CANDS = ORDEN.map((m) => D.candidatos.find((c) => c.modelo === m));
const WIN = CANDS.findIndex((c) => c.elegido);
const GANADOR = CANDS[WIN];
const num = (v, d = 1) => v.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
const cap = (s) => s[0].toUpperCase() + s.slice(1);

const WIDTH = 760;
const HEIGHT = 430;

// ---------- Mundo: x a lo largo del tiempo (un mes = MES unidades), y hacia el espectador, z arriba ----------
const MES = 1.7;
const N_MESES = TR.entrenamiento.meses + TR.validacion.meses + TR.prueba.meses;
const TX0 = -(N_MESES * MES) / 2;
const xm = (i) => TX0 + MES * i; // inicio del mes i (0 = primer mes de la cinta)
const XA = xm(TR.entrenamiento.meses); // entrenamiento | validación
const XB = xm(TR.entrenamiento.meses + TR.validacion.meses); // validación | prueba
const TX1 = xm(N_MESES);
const indiceMes = (s) => {
  const [y, m] = s.split("-").map(Number);
  const [y0, m0] = TR.entrenamiento.desde.split("-").map(Number);
  return (y - y0) * 12 + (m - m0);
};

const PLATE = { x: -162, y: -58, w: 324, d: 98, r: 8 };
const PLATE_H = 12;
const FOOT_H = 5;
const BED = { x: -128, y: -17, w: 256, d: 34, r: 1.5 };
const BED_H = 8;
const ROLL_X = 138;
const GUIDE_X = 131;
const TAPE = { x: -ROLL_X, y: -12, w: 2 * ROLL_X, d: 24, r: 0.3 };
const TAPE_T = 0.6;
const TZ = BED_H + TAPE_T; // cara de la cinta
// Validación: paredes, cristal y marco.
const WALL_H = 4;
const GZ = BED_H + WALL_H; // apoyo del cristal
const GLASS_T = 0.6;
const GTOP = GZ + GLASS_T;
const FRAME_T = 1.2;
// Prueba: tapa con bisagra abajo-detrás.
const LID = { x0: XB + 1, x1: TX1 - 1, d: 34, h: 6.5 };
const LID_OPEN = (112 * Math.PI) / 180;
const LID_FRAMES = 41;
const SEAL_X = (LID.x0 + LID.x1) / 2;
// Pórtico, carro y torreta.
const POST_X = 141;
const BEAM = { x: -POST_X - 4, y: -32, w: 2 * POST_X + 8, d: 6, r: 1 };
const BEAM_Z = 54;
const BEAM_H = 7;
const TURRET_Y = -10;
const TURRET_R = 15;
const CART_R = 10; // radio de los cartuchos en la torreta
const DISC_Z = 44;
const DISC_H = 4;
const PEN_TIP = 18.5;
const DROP_GLASS = PEN_TIP - GTOP;
const DROP_TAPE = PEN_TIP - TZ;
const X_START = xm(1);
// Marcador.
const SB_X = -108; // marcador detrás de la zona de entrenamiento (a la vista cuando la torreta está en la prueba)
const PLINTH = { x: SB_X, y: -48, w: 105, d: 13, r: 1.5 };
const PLINTH_H = 5;
const SCALE = [92, 98]; // % de acierto: base y tope de las columnas
const COL_K = 4.4; // unidades por punto de acierto
const colH = (acc) => Math.max(0, (acc - SCALE[0]) * COL_K);
const COLS = CANDS.map((_, i) => ({ x: SB_X + 3 + 15 * i, y: -44.5, w: 11, d: 7, r: 1 }));
const TEST_COL = { x: SB_X + 90, y: -44.5, w: 11, d: 7, r: 1 };
const BOARD = { x: SB_X, y: -51, w: 105, d: 3, r: 0.8 };
const BOARD_H = PLINTH_H + (SCALE[1] - SCALE[0]) * COL_K + 3;

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [0, -32, BEAM_Z + 10], [BEAM.x + BEAM.w, -26, BEAM_Z + BEAM_H], [BEAM.x, -32, BEAM_Z + BEAM_H], [ROLL_X, 0, 30]],
  WIDTH,
  HEIGHT,
  { pad: 22, azimuth: 57 },
);

const at = (point) => k.iso(point, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const Dt = (points, style) => k.dotsSvg(points, style);
const depth = ([x, y]) => k.depthOf([x, y, 0], P);
const byDepth = (points) => [...points].sort((a, b) => depth(a) - depth(b));
const alongY = (x, y, z) => G.frameAlong([x, y, z], [0, 1, 0]);
const alongX = (x, y, z) => G.frameAlong([x, y, z], [1, 0, 0]);

// ---------- Bancada ----------
function plate() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(PLATE, 22))) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid", inner: L(k.sideSeam(PLATE, -PLATE_H / 2, P, 8), { tone: "faint" }) }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 10);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(Dt(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // Regla del tiempo: una marca por trimestre y una larga por enero; las fronteras de las zonas, en claro.
  const strip = { x: TX0 - 4, y: 21, w: TX1 - TX0 + 8, d: 7, r: 1 };
  out.push(S(k.slabOf(strip, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const ticks = k.topTicks(TX0, TX1, 3 * MES, 4, strip.y + 0.8, 0.6, [1.8, 3.6], P);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  const frontera = (x) => "M" + [[x, strip.y, 0.6], [x, strip.y + strip.d, 0.6], [x, strip.y + strip.d, 0]].map((p) => at(p).map((c) => c.toFixed(2)).join(" ")).join("L");
  out.push(L(frontera(XA) + frontera(XB), { tone: "hi" }));
  out.push(Dt([at([strip.x + 2, strip.y + 3.5, 0.6]), at([strip.x + strip.w - 2, strip.y + 3.5, 0.6])], { size: 0.45 }));
  // Placa de características (sin texto: tres líneas de grabado).
  const label = { x: -156, y: 26, w: 26, d: 10, r: 1.2 };
  out.push(S(k.slabOf(label, 0, 0.8, P, 4), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(label, 1.4), 0.8, P), { tone: "faint" }));
  out.push(L(k.lineOnTop([label.x + 5, label.y + 3.6], [label.x + 20, label.y + 3.6], 0.8, P), { tone: "mid", free: true }));
  out.push(L(k.lineOnTop([label.x + 5, label.y + 6], [label.x + 17, label.y + 6], 0.8, P), { tone: "lo", free: true }));
  out.push(L(k.lineOnTop([label.x + 5, label.y + 8.2], [label.x + 13, label.y + 8.2], 0.8, P), { tone: "lo", free: true }));
  out.push(Dt([at([label.x + 2.4, label.y + 2.4, 0.8]), at([label.x + label.w - 2.4, label.y + label.d - 2.4, 0.8])], { size: 0.45 }));
  return out.join("");
}

// Mejillas de las bobinas (la de detrás va antes que la cinta; la de delante, después).
const cheekPlan = (cx, y) => ({ x: cx - 11, y, w: 22, d: 2.6, r: 1.2 });
const CHEEK_Y = [-19.8, 17.2];
function cheek(cx, y, R) {
  const plan = cheekPlan(cx, y);
  const h = TZ + R + 4;
  const out = [S(k.slabOf(plan, 0, h, P, 3, 0.4), { tone: "mid" })];
  out.push(Dt([at([plan.x + 2.5, plan.y + 1.3, h]), at([plan.x + plan.w - 2.5, plan.y + 1.3, h])], { size: 0.4 }));
  return out.join("");
}
function cheekFront(cx, R, guideX) {
  const plan = cheekPlan(cx, CHEEK_Y[1]);
  const out = [cheek(cx, CHEEK_Y[1], R)];
  const yf = plan.y + plan.d;
  // Buje del eje de la bobina y del rodillo guía, en la cara delantera.
  const F = alongY(cx, yf, TZ + R);
  out.push(S(G.disc(0, 1.2, 3.4, F, P), { tone: "mid" }));
  out.push(S(G.disc(1.2, 2.4, 1.6, F, P), { tone: "hi" }));
  out.push(Dt([at([cx, yf + 2.4, TZ + R])], { size: 0.45, tone: "lo" }));
  const Fg = alongY(guideX, yf, BED_H - 2.4);
  out.push(S(G.disc(0, 0.9, 1.6, Fg, P), { tone: "mid" }));
  return out.join("");
}

function roll(cx, R, wound) {
  const out = [];
  const F = alongY(cx, -13.5, TZ + R);
  out.push(S(G.disc(-3, 0, 2.2, F, P), { tone: "mid" })); // eje detrás
  out.push(S(G.disc(0, 1.4, R + 3, F, P), { tone: "mid" }));
  out.push(S(G.solidOf([[1.4, wound], [25.6, wound]], F, P), { tone: "hi", crease: "lo" }));
  out.push(S(G.disc(25.6, 27, R + 3, F, P), { tone: "mid" }));
  out.push(Dt(G.dotsOf(F, 27, R + 0.6, 6, P, { all: true }), { size: 0.4 }));
  out.push(S(G.disc(27, 30, 2.2, F, P), { tone: "mid" })); // eje delante
  return out.join("");
}

function guideRoller(x) {
  const F = alongY(x, -14.5, BED_H - 2.4);
  return S(G.disc(0, 29, 2.4, F, P), { tone: "mid" });
}

function bed() {
  const out = [S(k.slabOf(BED, 0, BED_H, P, 4, 0.6), { tone: "mid", inner: L(k.sideSeam(BED, 2.2, P, 4), { tone: "faint" }) })];
  // Labios de la bandeja abierta (entrenamiento).
  for (const y of [-17, 14.6]) {
    const lip = { x: TX0, y, w: XA - TX0 - 1, d: 2.4, r: 0.6 };
    out.push(S(k.slabOf(lip, BED_H, 1.4, P, 2, 0.3), { tone: "lo" }));
  }
  out.push(Dt([TX0 + 6, (TX0 + XA) / 2, XA - 7].map((x) => at([x, 15.8, BED_H + 1.4])), { size: 0.4 }));
  return out.join("");
}

// Pisadores que sujetan la cinta en los dos extremos de la bandeja.
function tapeClamps() {
  const out = [];
  for (const x of [BED.x + 4, BED.x + BED.w - 8]) {
    const bar = { x, y: -15, w: 4, d: 30, r: 0.8 };
    out.push(S(k.slabOf(bar, TZ, 1.8, P, 2, 0.4), { tone: "mid" }));
    out.push(Dt([at([x + 2, -12.6, TZ + 1.8]), at([x + 2, 12.6, TZ + 1.8])], { size: 0.45 }));
  }
  return out.join("");
}

function tape() {
  const out = [S(k.slabOf(TAPE, BED_H, TAPE_T, P, 2), { tone: "hi", crease: "none", flat: true })];
  // Perforaciones: una por mes de la historia, en los dos bordes.
  const holes = [];
  for (let i = 0; i < N_MESES; i++) for (const y of [-10.4, 10.4]) holes.push(at([xm(i) + MES / 2, y, TZ]));
  out.push(Dt(holes, { size: 0.32, tone: "lo" }));
  // Línea impresa: demanda total real por mes (TWh), de 17 TWh delante a 25 TWh detrás; los huecos quedan en blanco.
  const Y = (twh) => 8 - ((twh - 17) / 8) * 16;
  const tramos = [];
  let actual = [];
  D.cinta.forEach((m, i) => {
    if (m.twh === null) { if (actual.length) tramos.push(actual); actual = []; return; }
    actual.push([xm(i) + MES / 2, Y(m.twh)]);
  });
  if (actual.length) tramos.push(actual);
  out.push(L(tramos.map((pts) => k.onTop(pts, TZ, P)).join(""), { tone: "mid" }));
  out.push(Dt(tramos.flatMap((pts) => [pts[0], pts[pts.length - 1]]).map(([x, y]) => at([x, y, TZ])), { size: 0.5, tone: "mid" }));
  return out.join("");
}

// ---------- Validación: cristal ahumado con marco y bisagras ----------
const GLASS = { x: XA + 0.5, y: -17, w: XB - XA - 1, d: 34, r: 1 };
function validationBack() {
  const out = [];
  for (const y of [-17]) out.push(S(k.slabOf({ x: XA + 0.5, y, w: XB - XA - 1, d: 3, r: 0.6 }, BED_H, WALL_H, P, 2, 0.3), { tone: "mid" }));
  for (const x of [XA + 0.5, XB - 3.5]) out.push(S(k.slabOf({ x, y: -14, w: 3, d: 28, r: 0.6 }, BED_H, WALL_H, P, 2, 0.3), { tone: "mid" }));
  return out.join("");
}
function validationFront() {
  const out = [S(k.slabOf({ x: XA + 0.5, y: 14, w: XB - XA - 1, d: 3, r: 0.6 }, BED_H, WALL_H, P, 2, 0.3), { tone: "mid" })];
  // Cristal: deja ver la cinta, oscurecida.
  const glass = k.slabOf(GLASS, GZ, GLASS_T, P, 2);
  out.push(`<path class="tb-glass" d="${glass.fill}"/>`);
  // Marco encima del cristal.
  const bars = [
    { x: GLASS.x, y: -17, w: GLASS.w, d: 3, r: 0.6 },
    { x: GLASS.x, y: -14, w: 3, d: 28, r: 0.4 },
    { x: XB - 3.5, y: -14, w: 3, d: 28, r: 0.4 },
    { x: GLASS.x, y: 14, w: GLASS.w, d: 3, r: 0.6 },
  ];
  for (const b of bars) out.push(S(k.slabOf(b, GTOP, FRAME_T, P, 2, 0.3), { tone: "mid" }));
  const fz = GTOP + FRAME_T;
  // Reflejos del cristal: diagonales de barra a barra.
  const glare = [];
  for (const x of [XA + 20, XA + 30, XA + 74]) glare.push(k.lineOnTop([x, 14], [x + 20, -14], GTOP, P));
  out.push(L(glare.join(""), { tone: "faint" }));
  // 48 orígenes de validación grabados en la barra delantera: una marca por origen.
  const o0 = xm(indiceMes(D.primer_origen)) + MES / 2;
  const marks = [];
  for (let i = 0; i < D.origenes_validacion; i++) marks.push(at([o0 + MES * i, 15.5, fz]));
  out.push(Dt(marks, { size: 0.3, tone: "lo" }));
  out.push(Dt([GLASS.x + 1.5, XB - 2].map((x) => at([x, 15.5, fz])), { size: 0.4 }));
  // Tirador delantero.
  const pull = { x: (XA + XB) / 2 - 6, y: 16.2, w: 12, d: 2.6, r: 0.8 };
  out.push(S(k.slabOf(pull, GTOP - 1.6, FRAME_T + 2.2, P, 2, 0.3), { tone: "hi" }));
  return out.join("");
}
function validationHinges() {
  const out = [];
  for (const x0 of [XA + 16, XB - 22]) {
    const F = alongX(x0, -17.6, fzOf());
    out.push(S(G.disc(0, 6, 1.4, F, P), { tone: "mid" }));
    out.push(L(G.arcOf(F, 2, 1.4, P) + G.arcOf(F, 4, 1.4, P), { tone: "faint" }));
  }
  return out.join("");
}
function fzOf() { return GTOP + FRAME_T - 0.6; }

// ---------- Prueba: tapa precintada (fotogramas de la apertura) ----------
const lidPoint = (th, u, v, x) => [x, -17 + u * Math.cos(th) - v * Math.sin(th), BED_H + u * Math.sin(th) + v * Math.cos(th)];
function lidFrame(th) {
  const F = G.frameOf([0, -17, BED_H], [1, 0, 0], [0, Math.cos(th), Math.sin(th)], [0, -Math.sin(th), Math.cos(th)]);
  const out = [];
  const view = G.viewOf(P);
  const facing = (n) => G.dot3(n, view) > 0;
  const nTop = [0, -Math.sin(th), Math.cos(th)];
  const nIn = nTop.map((c) => -c);
  out.push(S(G.prismOf(F, [[0, 0], [LID.d, 0], [LID.d, LID.h], [0, LID.h]], LID.x0, LID.x1, P), { tone: "hi", crease: "lo" }));
  const poly = (pts) => "M" + pts.map((p) => at(p).map((c) => c.toFixed(1)).join(" ")).join("L") + "Z";
  if (facing(nTop)) {
    // Panel embutido y tornillos en la cara de arriba.
    const v = LID.h;
    const g = [[3, LID.x0 + 3], [LID.d - 3, LID.x0 + 3], [LID.d - 3, LID.x1 - 3], [3, LID.x1 - 3]].map(([u, x]) => lidPoint(th, u, v, x));
    out.push(L(poly(g), { tone: "lo" }));
    out.push(Dt([[1.5, LID.x0 + 1.5], [LID.d - 1.5, LID.x0 + 1.5], [1.5, LID.x1 - 1.5], [LID.d - 1.5, LID.x1 - 1.5]].map(([u, x]) => at(lidPoint(th, u, v, x))), { size: 0.45 }));
  }
  if (facing(nIn)) {
    // Junta de goma por dentro de la tapa (se ve al abrir).
    const g = [[2, LID.x0 + 2], [LID.d - 2, LID.x0 + 2], [LID.d - 2, LID.x1 - 2], [2, LID.x1 - 2]].map(([u, x]) => lidPoint(th, u, 0, x));
    out.push(L(poly(g), { tone: "mid" }));
  }
  // Oreja del precinto en la cara delantera de la tapa.
  out.push(S(G.prismOf(F, [[LID.d, 1.2], [LID.d + 3, 1.2], [LID.d + 3, 2.4], [LID.d, 2.4]], SEAL_X - 2.5, SEAL_X + 2.5, P), { tone: "hi" }));
  const hole = lidPoint(th, LID.d + 1.6, 2.4, SEAL_X);
  if (facing(nTop)) out.push(Dt([at(hole)], { size: 0.55, tone: "lo" }));
  return out.join("");
}
const LID_SVG = Array.from({ length: LID_FRAMES }, (_, i) => lidFrame((LID_OPEN * i) / (LID_FRAMES - 1)));

function lidHinges() {
  const out = [];
  for (const x0 of [LID.x0 + 2.5, LID.x1 - 7.5]) {
    const F = alongX(x0, -17, BED_H);
    out.push(S(G.disc(0, 5, 1.5, F, P), { tone: "mid" }));
    out.push(L(G.arcOf(F, 2.5, 1.5, P), { tone: "faint" }));
  }
  return out.join("");
}

// Oreja fija del precinto en la cara delantera de la bandeja.
function bedEar() {
  const ear = { x: SEAL_X - 2.5, y: 17, w: 5, d: 3, r: 0.5 };
  return S(k.slabOf(ear, 5, 1.2, P, 2, 0.2), { tone: "mid" }) + Dt([at([SEAL_X, 18.6, 6.2])], { size: 0.55, tone: "lo" });
}
// Precinto de plomo: entero (cuelga del alambre) y roto (caído sobre la bancada).
const SEAL_R = 1.8;
const SEAL_C = [SEAL_X, 19, 2.6];
function sealIntact() {
  const out = [];
  const [sx, sy, sz] = SEAL_C;
  const top = sz + SEAL_R;
  const wire = [
    [sx - 0.7, sy + 0.6, top - 0.1], [sx - 0.5, 18.6, 6.2], [sx - 0.5, 18.6, BED_H + 2.4 + 0.2],
    [sx + 0.5, 18.6, BED_H + 2.4 + 0.2], [sx + 0.5, 18.6, 6.2], [sx + 0.7, sy + 0.6, top - 0.1],
  ];
  out.push(L("M" + wire.map((p) => at(p).map((c) => c.toFixed(2)).join(" ")).join("L"), { tone: "hi" }));
  const F = alongY(sx, sy, sz);
  out.push(S(G.disc(0, 1.2, SEAL_R, F, P), { tone: "hi", crease: "lo" }));
  out.push(L(G.circleOf(F, 1.2, SEAL_R - 0.7, P, 24), { tone: "lo" }));
  return out.join("");
}
function sealBroken() {
  const [sx] = SEAL_C;
  const out = [S(k.cylinder(sx + 6, 19.2, SEAL_R, 0, 1.2, P, 20), { tone: "hi", crease: "lo" })];
  out.push(L(k.ring(sx + 6, 19.2, SEAL_R - 0.7, 1.2, P, 20), { tone: "lo" }));
  // Cabos del alambre cortado: salen del precinto y acaban en un punto.
  const rr = SEAL_R - 0.7, on = (deg) => [sx + 6 + rr * Math.cos((deg * Math.PI) / 180), 19.2 + rr * Math.sin((deg * Math.PI) / 180), 1.2];
  const a = on(-150), b = [sx + 2.6, 18.2, 1.2], c = on(-110), d2 = [sx + 4.4, 17.4, 1.2];
  out.push(L(k.segment(a, b, P) + k.segment(c, d2, P), { tone: "hi" }));
  out.push(Dt([at(b), at(d2)], { size: 0.45, tone: "hi" }));
  return out.join("");
}

// ---------- Pórtico ----------
function gantryPost(x) {
  const post = { x: x - 3, y: -32, w: 6, d: 6, r: 1 };
  const out = [S(k.cylinder(x, -29, 6, 0, 1.4, P, 24), { tone: "lo" })];
  out.push(S(k.slabOf(post, 1.4, BEAM_Z - 1.4, P, 3, 0.4), { tone: "mid", inner: L(k.sideSeam(post, BEAM_Z - 8, P, 3), { tone: "faint" }) }));
  out.push(Dt(k.corners({ x: x - 6, y: -35, w: 12, d: 12, r: 6 }, 2.6).map(([px, py]) => at([px, py, 1.4])), { size: 0.4 }));
  return out.join("");
}
// Varilla guía del carro (pasa por dentro del bloque del carro) y motor en el poste izquierdo.
const ROD_Y = -24.2;
const ROD_Z = BEAM_Z + 1.6;
function guideRod() {
  const F = alongX(-POST_X - 2, ROD_Y, ROD_Z);
  const out = [S(G.disc(0, 2 * POST_X + 4, 1.1, F, P), { tone: "mid", crease: "none" })];
  // Soportes de la varilla en los dos postes.
  for (const x of [-POST_X - 3, POST_X - 3]) out.push(S(k.slabOf({ x, y: -26, w: 6, d: 3.4, r: 0.6 }, ROD_Z - 3, 6, P, 2, 0.3), { tone: "mid" }));
  out.push(Dt([-POST_X, POST_X].map((x) => at([x, -24.3, ROD_Z + 3])), { size: 0.4 }));
  return out.join("");
}
function motor() {
  const body = { x: -POST_X - 17, y: -34, w: 13, d: 10, r: 1.4 };
  const z0 = BEAM_Z - 4;
  const h = 14;
  const out = [S(k.slabOf(body, z0, h, P, 3, 0.5), { tone: "mid" })];
  // Aletas de refrigeración en la cara delantera, de arriba abajo.
  const fins = [];
  for (let i = 1; i < 6; i++) { const x = body.x + (body.w * i) / 6; fins.push(k.segment([x, body.y + body.d, z0], [x, body.y + body.d, z0 + h], P)); }
  out.push(L(fins.join(""), { tone: "lo" }));
  // Brida de unión al poste.
  out.push(S(k.slabOf({ x: -POST_X - 4, y: -33, w: 1.6, d: 8, r: 0.4 }, z0 + 1, h - 2, P, 2, 0.2), { tone: "mid" }));
  out.push(Dt(k.corners(body, 2).map(([x, y]) => at([x, y, z0 + h])), { size: 0.4 }));
  return out.join("");
}

function beam() {
  const out = [S(k.slabOf(BEAM, BEAM_Z, BEAM_H, P, 3, 0.5), { tone: "mid", inner: L(k.sideSeam(BEAM, BEAM_Z + BEAM_H / 2, P, 3), { tone: "faint" }) })];
  // Topes del carro en los dos extremos del carril.
  for (const x of [X_START - 17, TX1 + 6]) {
    const stop = { x, y: BEAM.y + 1, w: 4, d: BEAM.d - 2, r: 0.6 };
    out.push(S(k.slabOf(stop, BEAM_Z + BEAM_H, 2.6, P, 2, 0.3), { tone: "lo" }));
    out.push(Dt([at([x + 2, BEAM.y + BEAM.d / 2, BEAM_Z + BEAM_H + 2.6])], { size: 0.4 }));
  }
  // Regla del carril en la cara de arriba.
  const ticks = k.topTicks(TX0, TX1, 6 * MES, 2, BEAM.y + 0.8, BEAM_Z + BEAM_H, [1.2, 2.4], P);
  out.push(L(ticks.minor, { tone: "faint" }), L(ticks.major, { tone: "lo" }));
  out.push(Dt([-POST_X, POST_X].map((x) => at([x, -29, BEAM_Z + BEAM_H])), { size: 0.5 }));
  return out.join("");
}

// ---------- Carro y torreta (se mueven juntos con translateAlong) ----------
function carriage() {
  const out = [];
  const top = { x: -10, y: -33.5, w: 20, d: 12.5, r: 1.2 };
  const block = { x: -10, y: -26, w: 20, d: 5, r: 1 };
  out.push(S(k.slabOf(block, BEAM_Z - 3, BEAM_H + 5.5, P, 3, 0.5), { tone: "mid" }));
  out.push(S(k.slabOf(top, BEAM_Z + BEAM_H, 2.5, P, 3, 0.5), { tone: "mid" }));
  out.push(Dt(k.corners(top, 2.4).map(([x, y]) => at([x, y, BEAM_Z + BEAM_H + 2.5])), { size: 0.4 }));
  // Ruedas del carro (bujes en la cara delantera).
  for (const x of [-5.5, 5.5]) {
    const F = alongY(x, -21, BEAM_Z + 1.2);
    out.push(S(G.disc(0, 0.8, 1.6, F, P), { tone: "hi" }));
  }
  // Brazo hasta la torreta.
  const arm = { x: -4.5, y: -21, w: 9, d: 21 + TURRET_Y + 5, r: 1.2 };
  out.push(S(k.slabOf(arm, BEAM_Z + 2, 4, P, 3, 0.4), { tone: "mid" }));
  out.push(Dt([at([0, -19, BEAM_Z + 6])], { size: 0.4 }));
  return out.join("");
}
function spindle() {
  return S(k.cylinder(0, TURRET_Y, 2, DISC_Z + DISC_H, BEAM_Z + 2 - DISC_Z - DISC_H, P, 20), { tone: "mid", crease: "none" }) + L(k.sideArc(0, TURRET_Y, 2, DISC_Z + DISC_H + 2, P, 12), { tone: "faint" });
}
function hubKnob() {
  const z0 = BEAM_Z + 6;
  return (
    S(k.cylinder(0, TURRET_Y, 3.6, z0, 3.2, P, 28), { tone: "hi" }) +
    L(k.knurl(0, TURRET_Y, 3.6, z0, z0 + 3.2, 24, P), { tone: "lo" }) +
    Dt([at([0, TURRET_Y, z0 + 3.2])], { size: 0.5, tone: "mid" })
  );
}

// Piezas que se reconstruyen en la página (giro de la torreta y columnas): solo usan K (el kit) y sus argumentos.
function cartGeom(K, P, theta, i, n, cy, rc) {
  const phi = Math.PI / 2 + (2 * Math.PI * i) / n - theta;
  return [rc * Math.cos(phi), cy + rc * Math.sin(phi), phi];
}
function cartridgeSvg(K, P, x, y, kind, tone, lit, drop, rings) {
  // Cartucho colgado bajo el disco: pluma(s), nariz, cuerpo con anillos de índice, collar y cuello.
  const out = [];
  const pens = kind === "mezcla" ? [[0, 1.3], [2.094, 1.3], [4.189, 1.3]].map(([a, r]) => [x + r * Math.cos(a), y + r * Math.sin(a), 0.55]) : [[x, y, 0.75]];
  pens.sort((a, b) => K.depthOf([a[0], a[1], 0], P) - K.depthOf([b[0], b[1], 0], P));
  for (const [px, py, pr] of pens) out.push(K.solidSvg(K.cylinder(px, py, pr, 18.5 - drop, 15.5, P, 12), { tone: "hi", lit, crease: "none" }));
  const nose = kind === "mezcla" ? 2.8 : 2.4;
  out.push(K.solidSvg(K.cylinder(x, y, nose, 21.5, 4.5, P, 20), { tone: "mid", crease: "none", inner: K.lineSvg(K.sideArc(x, y, nose, 23.2, P, 12), { tone: "faint" }) }));
  out.push(K.solidSvg(K.cylinder(x, y, 4, 26, 14, P, 28, 0.5), { tone, lit, crease: "lo", inner: K.lineSvg(K.sideArc(x, y, 4, 38.2, P, 16), { tone: "faint" }) }));
  const marks = [];
  for (let r = 0; r < rings; r++) marks.push(K.sideArc(x, y, 4, 28.4 + 1.9 * r, P, 16));
  if (marks.length) out.push(K.lineSvg(marks.join(""), { tone: lit ? "mid" : "lo" }));
  out.push(K.solidSvg(K.cylinder(x, y, 3.2, 40, 1.6, P, 24), { tone: "mid" }));
  out.push(K.solidSvg(K.cylinder(x, y, 1.9, 41.6, 2.4, P, 16), { tone: "mid", crease: "none" }));
  return out.join("");
}
function discSvg(K, P, theta, n, cy, R, rc, z, h, station) {
  const out = [K.solidSvg(K.cylinder(0, cy, R, z, h, P, 64, 0.6), { tone: "mid", crease: "lo", inner: K.lineSvg(K.sideArc(0, cy, R, z + h / 2, P, 40), { tone: "faint" }) })];
  const top = z + h;
  out.push(K.lineSvg(K.ring(0, cy, R - 2.2, top, P, 64) + K.ring(0, cy, 3.4, top, P, 24), { tone: "lo" }));
  // Muescas de índice, una por cartucho (la que está en la estación, más clara).
  const marks = { lo: [], hi: [] };
  for (let i = 0; i < n; i++) {
    const phi = Math.PI / 2 + (2 * Math.PI * i) / n - theta;
    const c = Math.cos(phi), s = Math.sin(phi);
    marks[i === station ? "hi" : "lo"].push(K.lineOnTop([(R - 2.2) * c, cy + (R - 2.2) * s], [R * c, cy + R * s], top, P));
  }
  out.push(K.lineSvg(marks.lo.join(""), { tone: "lo" }), K.lineSvg(marks.hi.join(""), { tone: "hi" }));
  const bolts = [];
  for (let i = 0; i < n; i++) {
    const phi = Math.PI / 2 + (2 * Math.PI * (i + 0.5)) / n - theta;
    bolts.push(K.iso([rc * Math.cos(phi), cy + rc * Math.sin(phi), top], P));
  }
  out.push(K.dotsSvg(bolts, { size: 0.45 }));
  return out.join("");
}
function columnSvg(K, P, plan, z, h, tone, lit) {
  // Columna del marcador con su tapa (algo más ancha) arriba.
  if (h < 0.05) return "";
  const capH = Math.min(1.2, h);
  const cap = { x: plan.x - 0.6, y: plan.y - 0.6, w: plan.w + 1.2, d: plan.d + 1.2, r: plan.r + 0.4 };
  const out = [];
  if (h > capH) out.push(K.solidSvg(K.slabOf(plan, z, h - capH, P, 2, 0.4), { tone, lit, crease: tone === "hi" ? "lo" : "faint" }));
  out.push(K.solidSvg(K.slabOf(cap, z + h - capH, capH, P, 2, 0.3), { tone: lit ? "hi" : "mid", lit }));
  return out.join("");
}

// ---------- Marcador ----------
function scoreboard() {
  // Graduación del tablero: una línea por punto de acierto (92 % a 98 %), que rodea las caras visibles de borde a borde.
  const lines = { faint: [], lo: [] };
  for (let p = SCALE[0] + 1; p <= SCALE[1]; p++) (p % 2 === 0 ? lines.lo : lines.faint).push(k.sideSeam(BOARD, PLINTH_H + (p - SCALE[0]) * COL_K, P, 3));
  const out = [S(k.slabOf(BOARD, 0, BOARD_H, P, 3, 0.4), { tone: "mid", inner: L(lines.faint.join(""), { tone: "faint" }) + L(lines.lo.join(""), { tone: "lo" }) })];
  out.push(Dt([at([BOARD.x + 2.5, BOARD.y + BOARD.d, BOARD_H - 1.6]), at([BOARD.x + BOARD.w - 2.5, BOARD.y + BOARD.d, BOARD_H - 1.6])], { size: 0.4 }));
  out.push(S(k.slabOf(PLINTH, 0, PLINTH_H, P, 3, 0.5), { tone: "mid" }));
  out.push(L([...COLS, TEST_COL].map((c) => k.planOutline(k.insetPlan(c, -0.6), PLINTH_H, P, 2)).join(""), { tone: "lo" }));
  // Separador entre validación y prueba.
  out.push(S(k.slabOf({ x: SB_X + 81.5, y: -46, w: 2, d: 10, r: 0.5 }, PLINTH_H, 10, P, 2, 0.3), { tone: "mid" }));
  out.push(Dt([at([SB_X + 82.5, -44, PLINTH_H + 10]), at([SB_X + 82.5, -38, PLINTH_H + 10])], { size: 0.4 }));
  out.push(Dt([at([PLINTH.x + 2.5, PLINTH.y + PLINTH.d - 2, PLINTH_H]), at([PLINTH.x + PLINTH.w - 2.5, PLINTH.y + PLINTH.d - 2, PLINTH_H])], { size: 0.4 }));
  return out.join("");
}

const K = k; // en Node el kit es el módulo; en la página son las funciones globales del kit en línea
const RINGS = CANDS.map((c, i) => (c.modelo === "combinacion" ? 0 : i + 1));
const KINDS = CANDS.map((c) => (c.modelo === "combinacion" ? "mezcla" : "simple"));
const N = CANDS.length;

// Estado final (y el de la imagen fija): ganador iluminado, prueba abierta.
const FINAL = { theta: (2 * Math.PI * WIN) / N, cx: (XB + TX1) / 2, drop: DROP_TAPE, lit: true, lid: LID_FRAMES - 1 };
function cartridgesAt(theta, drop, litWin, activeTone) {
  const items = CANDS.map((_, i) => {
    const [x, y] = cartGeom(K, P, theta, i, N, TURRET_Y, CART_R);
    return { i, x, y, d: k.depthOf([x, y, 0], P) };
  }).sort((a, b) => a.d - b.d);
  const station = Math.round(theta / ((2 * Math.PI) / N)) % N;
  return items.map(({ i, x, y }) => `<g data-cart="${i}">${cartridgeSvg(K, P, x, y, KINDS[i], i === station ? activeTone : "mid", litWin && i === WIN, i === station ? drop : 0, RINGS[i])}</g>`).join("");
}

const finalRead = `${GANADOR.nombre_en.startsWith("ETS") ? "ETS" : cap(GANADOR.nombre_en)} · validation ${num(GANADOR.validacion)}% · test ${num(GANADOR.prueba)}% · published`;

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label:
    "A model selection bench. A paper tape with the real monthly electricity demand runs from a supply roll to a take-up roll across three zones: an open tray (training), a section under smoked glass (validation) and a short section under a sealed metal lid (test). A gantry carries a turret of five model cartridges over the tape; columns at the back show each model's validation accuracy. The chosen model is lit, the seal has been broken and the lid is open for the single test run.",
  body: [
    plate(),
    gantryPost(-POST_X),
    scoreboard(),
    `<g data-part="cols">${CANDS.map((c, i) => columnSvg(K, P, COLS[i], PLINTH_H, colH(c.validacion), "mid", i === WIN)).join("")}</g>`,
    `<g data-part="col-test">${columnSvg(K, P, TEST_COL, PLINTH_H, colH(GANADOR.prueba), "hi", true)}</g>`,
    cheek(-ROLL_X, CHEEK_Y[0], 11),
    cheek(ROLL_X, CHEEK_Y[0], 8),
    bed(),
    guideRoller(-GUIDE_X),
    guideRoller(GUIDE_X),
    tape(),
    tapeClamps(),
    validationBack(),
    validationFront(),
    validationHinges(),
    lidHinges(),
    bedEar(),
    `<g data-part="lid">${LID_SVG[FINAL.lid]}</g>`,
    `<g data-part="seal-intact" opacity="0">${sealIntact()}</g>`,
    `<g data-part="seal-broken">${sealBroken()}</g>`,
    gantryPost(POST_X),
    motor(),
    beam(),
    guideRod(),
    `<g data-part="carro" transform="${k.translateAlong(P, [FINAL.cx, 0, 0])}">`,
    carriage(),
    spindle(),
    `<g data-part="carts">${cartridgesAt(FINAL.theta, FINAL.drop, true, "hi")}</g>`,
    `<g data-part="disc">${discSvg(K, P, FINAL.theta, N, TURRET_Y, TURRET_R, CART_R, DISC_Z, DISC_H, WIN)}</g>`,
    hubKnob(),
    `</g>`,
    roll(-ROLL_X, 11, 9.6),
    cheekFront(-ROLL_X, 11, -GUIDE_X),
    roll(ROLL_X, 8, 6.4),
    cheekFront(ROLL_X, 8, GUIDE_X),
  ],
});

// ---------- Página viva ----------
const live = `
const P = ${JSON.stringify(P)};
const K = { cylinder, solidSvg, lineSvg, dotsSvg, sideArc, ring, lineOnTop, iso, depthOf, slabOf };
${cartGeom.toString()}
${cartridgeSvg.toString()}
${discSvg.toString()}
${columnSvg.toString()}
const CANDS = ${JSON.stringify(CANDS.map((c) => ({ nombre: c.nombre_en, val: c.validacion, test: c.prueba })))};
const N = CANDS.length, WIN = ${WIN}, RINGS = ${JSON.stringify(RINGS)}, KINDS = ${JSON.stringify(KINDS)};
const COLS = ${JSON.stringify(COLS)}, TEST_COL = ${JSON.stringify(TEST_COL)}, PLINTH_H = ${PLINTH_H}, SCALE0 = ${SCALE[0]}, COL_K = ${COL_K};
const TURRET_Y = ${TURRET_Y}, TURRET_R = ${TURRET_R}, CART_R = ${CART_R}, DISC_Z = ${DISC_Z}, DISC_H = ${DISC_H};
const X_START = ${X_START}, XA = ${XA}, XB = ${XB}, TX1 = ${TX1}, DROP_GLASS = ${DROP_GLASS}, DROP_TAPE = ${DROP_TAPE};
const LIDS = ${JSON.stringify(LID_SVG)};
const MESES = ${JSON.stringify({ entrenamiento: [TR.entrenamiento.desde, TR.entrenamiento.hasta], prueba: [TR.prueba.desde, TR.prueba.hasta] })};
const ORIGENES = ${D.origenes_validacion};
const FINAL_READ = ${JSON.stringify(finalRead)};
const STEP = 2 * Math.PI / N;
const colH = (acc) => Math.max(0, (acc - SCALE0) * COL_K);
const short = (i) => CANDS[i].nombre.startsWith("ETS") ? "ETS" : CANDS[i].nombre;
const title = (i) => { const s = short(i); return s[0].toUpperCase() + s.slice(1); };
const num = (v) => v.toLocaleString("en-GB", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const $ = (name) => svg.querySelector('[data-part="' + name + '"]');
const carro = $("carro"), carts = $("carts"), disc = $("disc"), cols = $("cols"), colTest = $("col-test"), lid = $("lid"), sealA = $("seal-intact"), sealB = $("seal-broken");
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const ease = (t) => t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const lerp = (a, b, t) => a + (b - a) * t;

// Guion de la gira (segundos).
const T = { index: 0.8, read: 1.1, drop: 0.25, score: 1.5, lift: 0.3 };
const PER = T.index + T.read + T.drop + T.score + T.lift;
const DECIDE = 1.8, SEAL = 0.9, OPEN = 1.2, READ_ALL = 1.4, TDROP = 0.3, TSCORE = 1.3, HOLD = 4.5, RESET = 1.4;
const TOTAL = N * PER + DECIDE + SEAL + OPEN + READ_ALL + TDROP + TSCORE + HOLD + RESET;
const TEST_X = [XB + 3, TX1 - 3];

function scripted(t) {
  const s = { theta: 0, cx: X_START, drop: 0, overTape: false, cols: CANDS.map(() => 0), testCol: 0, lit: false, lid: 0, seal: 0, active: -1, text: "" };
  for (let i = 0; i < N; i++) {
    const t0 = i * PER;
    if (t >= t0 + PER) { s.cols[i] = 1; continue; }
    if (t < t0) break;
    let u = t - t0;
    s.active = i;
    s.theta = lerp((i - 1) * STEP, i * STEP, i === 0 ? 1 : ease(u / T.index));
    if (u < T.index) { s.cx = lerp(i === 0 ? X_START : XB, X_START, ease(u / T.index)); s.text = title(i) + " · learning from the past only"; return s; }
    u -= T.index; s.theta = i * STEP;
    if (u < T.read) { s.cx = lerp(X_START, XA, u / T.read); s.text = title(i) + " · learning from the past only"; return s; }
    u -= T.read; s.cx = XA;
    if (u < T.drop) { s.drop = ease(u / T.drop); s.text = title(i) + " · scored on " + ORIGENES + " forecasts it never learned from"; return s; }
    u -= T.drop; s.drop = 1;
    if (u < T.score) { const f = u / T.score; s.cx = lerp(XA, XB - 4, f); s.cols[i] = f; s.text = title(i) + " · scored on " + ORIGENES + " forecasts it never learned from"; return s; }
    u -= T.score; s.cx = XB - 4; s.cols[i] = 1; s.drop = 1 - ease(u / T.lift);
    s.text = title(i) + " · validation " + num(CANDS[i].val) + "%";
    return s;
  }
  s.cols = CANDS.map(() => 1);
  let u = t - N * PER;
  s.active = WIN;
  if (u < DECIDE) { s.theta = lerp((N - 1) * STEP, WIN * STEP, ease(u / 0.9)); s.cx = lerp(XB - 4, XA, ease(u / DECIDE)); s.lit = u > 0.9; s.text = u > 0.9 ? title(WIN) + " · validation " + num(CANDS[WIN].val) + "% · chosen" : title(N - 1) + " · validation " + num(CANDS[N - 1].val) + "%"; return s; }
  s.theta = WIN * STEP; s.lit = true; u -= DECIDE;
  if (u < SEAL) { s.cx = XA; s.seal = ease(u / SEAL); s.text = title(WIN) + " · test opened once"; return s; }
  s.seal = 1; u -= SEAL;
  if (u < OPEN) { s.cx = lerp(XA, X_START, ease(u / OPEN)); s.lid = ease(u / OPEN); s.text = title(WIN) + " · test opened once"; return s; }
  s.lid = 1; u -= OPEN;
  if (u < READ_ALL) { s.cx = lerp(X_START, TEST_X[0], ease(u / READ_ALL)); s.text = title(WIN) + " · learns from everything before " + MESES.prueba[0]; return s; }
  s.cx = TEST_X[0]; u -= READ_ALL; s.overTape = true;
  if (u < TDROP) { s.drop = ease(u / TDROP); s.text = title(WIN) + " · forecasting " + MESES.prueba[0] + " to " + MESES.prueba[1]; return s; }
  s.drop = 1; u -= TDROP;
  if (u < TSCORE) { const f = u / TSCORE; s.cx = lerp(TEST_X[0], TEST_X[1], f); s.testCol = f; s.text = title(WIN) + " · forecasting " + MESES.prueba[0] + " to " + MESES.prueba[1]; return s; }
  s.cx = TEST_X[1]; s.testCol = 1; u -= TSCORE;
  if (u < HOLD) { s.text = FINAL_READ; return s; }
  u -= HOLD;
  const f = ease(u / RESET);
  s.drop = 1 - f; s.testCol = 1 - f; s.cols = CANDS.map(() => 1 - f); s.lid = 1 - f; s.seal = 1 - f; s.lit = f < 0.5; s.cx = lerp(TEST_X[1], X_START, f);
  s.theta = lerp(WIN * STEP, (N - 1) * STEP, f) ; s.text = FINAL_READ;
  return s;
}

// Pasos a mano (ratón o flechas): 0..N−1 = cada candidato en la estación; N = la prueba abierta.
function stepped(i) {
  const s = { theta: Math.min(i, N - 1) * STEP, cx: (XA + XB) / 2, drop: 1, overTape: false, cols: CANDS.map(() => 1), testCol: 0, lit: true, lid: 0, seal: 0, active: Math.min(i, N - 1), text: "" };
  if (i >= N) { Object.assign(s, { theta: WIN * STEP, cx: (TEST_X[0] + TEST_X[1]) / 2, overTape: true, testCol: 1, lid: 1, seal: 1, active: WIN, text: FINAL_READ }); return s; }
  s.text = title(i) + " · validation " + num(CANDS[i].val) + "%" + (i === WIN ? " · chosen" : "");
  return s;
}

let mode = still.matches ? "step" : "tour", step = N, clock = 0, frame = 0, last = 0, visible = false, idleTimer = 0;
const s0 = mode === "tour" ? scripted(0) : stepped(N);
const cur = { theta: s0.theta, cx: s0.cx, drop: s0.drop, cols: s0.cols.slice(), testCol: s0.testCol, lid: s0.lid, seal: s0.seal };
let drawn = { theta: null, drop: null, lit: null, active: null, cols: "", lid: -1, seal: -1, cx: null };
function draw(s) {
  carro.setAttribute("transform", translateAlong(P, [cur.cx, 0, 0]));
  const station = Math.round(cur.theta / STEP) % N;
  const dropUnits = cur.drop * (s.overTape ? DROP_TAPE : DROP_GLASS);
  if (drawn.theta !== cur.theta || drawn.drop !== dropUnits || drawn.lit !== s.lit || drawn.active !== s.active) {
    const items = CANDS.map((_, i) => { const g = cartGeom(K, P, cur.theta, i, N, TURRET_Y, CART_R); return { i, x: g[0], y: g[1], d: depthOf([g[0], g[1], 0], P) }; }).sort((a, b) => a.d - b.d);
    carts.innerHTML = items.map(({ i, x, y }) => '<g data-cart="' + i + '">' + cartridgeSvg(K, P, x, y, KINDS[i], i === station ? "hi" : "mid", s.lit && i === WIN, i === station ? dropUnits : 0, RINGS[i]) + "</g>").join("");
    disc.innerHTML = discSvg(K, P, cur.theta, N, TURRET_Y, TURRET_R, CART_R, DISC_Z, DISC_H, station);
    drawn.theta = cur.theta; drawn.drop = dropUnits; drawn.lit = s.lit; drawn.active = s.active;
  }
  const key = cur.cols.map((v) => v.toFixed(3)).join() + "|" + cur.testCol.toFixed(3) + "|" + s.lit + "|" + s.active;
  if (drawn.cols !== key) {
    cols.innerHTML = CANDS.map((c, i) => columnSvg(K, P, COLS[i], PLINTH_H, colH(c.val) * cur.cols[i], i === s.active && !s.lit ? "hi" : "mid", s.lit && i === WIN)).join("");
    colTest.innerHTML = columnSvg(K, P, TEST_COL, PLINTH_H, colH(CANDS[WIN].test) * cur.testCol, "hi", true);
    drawn.cols = key;
  }
  const li = Math.round(cur.lid * (LIDS.length - 1));
  if (drawn.lid !== li) { lid.innerHTML = LIDS[li]; drawn.lid = li; }
  if (drawn.seal !== cur.seal) {
    sealA.setAttribute("opacity", (1 - clamp(cur.seal * 2, 0, 1)).toFixed(3));
    sealA.setAttribute("transform", translateAlong(P, [0, 0, -1.6 * cur.seal]));
    sealB.setAttribute("opacity", clamp(cur.seal * 2 - 1, 0, 1).toFixed(3));
    drawn.seal = cur.seal;
  }
  if (readout.textContent !== s.text) readout.textContent = s.text;
  const n = mode === "step" ? step + 1 : (s.lid > 0.5 ? N + 1 : Math.max(0, s.active) + 1);
  stage.setAttribute("aria-valuenow", String(n));
  stage.setAttribute("aria-valuetext", s.text);
}
function follow(key, want, dt, tau) {
  const v = cur[key] + (want - cur[key]) * (1 - Math.exp(-dt / tau));
  cur[key] = Math.abs(want - v) < 1e-3 ? want : v;
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  if (mode === "tour") { clock += dt; if (clock > TOTAL) clock = 0; }
  const s = mode === "tour" ? scripted(clock) : stepped(step);
  const calm = still.matches;
  const tau = mode === "tour" ? 0.06 : 0.16;
  for (const key of ["theta", "cx", "drop", "testCol", "lid", "seal"]) calm ? (cur[key] = s[key]) : follow(key, s[key], dt, tau);
  cur.cols = cur.cols.map((v, i) => { const w = s.cols[i]; if (calm) return w; const nv = v + (w - v) * (1 - Math.exp(-dt / tau)); return Math.abs(w - nv) < 1e-3 ? w : nv; });
  draw(s);
  const settled = mode === "step" && ["theta", "cx", "drop", "testCol", "lid", "seal"].every((key) => cur[key] === s[key]) && cur.cols.every((v, i) => v === s.cols[i]);
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (next) => {
  mode = "step"; step = clamp(Math.round(next), 0, N);
  clearTimeout(idleTimer);
  if (!still.matches) idleTimer = setTimeout(() => { mode = "tour"; clock = 0; run(); }, 5000);
  run();
};
new IntersectionObserver((entries) => { visible = entries[entries.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
still.addEventListener("change", () => { if (still.matches) { mode = "step"; step = N; clearTimeout(idleTimer); } else { mode = "tour"; clock = 0; } run(); });
stage.addEventListener("pointermove", (event) => {
  const box = svg.getBoundingClientRect();
  const share = clamp(((event.clientX - box.left) / box.width - 0.12) / 0.76, 0, 1);
  if (mode === "step" && Math.round(share * N) === step) return;
  steer(share * N);
});
stage.addEventListener("keydown", (event) => {
  let to = null;
  const from = mode === "step" ? step : N;
  if (event.key === "ArrowRight" || event.key === "ArrowUp") to = from + 1;
  if (event.key === "ArrowLeft" || event.key === "ArrowDown") to = from - 1;
  if (event.key === "Home") to = 0;
  if (event.key === "End") to = N;
  if (to === null) return;
  event.preventDefault();
  steer(to);
});
window.__banco = { paso: (i) => steer(i), gira: (t) => { mode = "tour"; clock = t; run(); }, estado: () => ({ mode, step, clock, cur }) };
draw(s0);
`;

const keys = [
  { mark: "lit", label: `Chosen model: ${GANADOR.nombre_en}, its cartridge and its columns` },
  { mark: "raised", label: `Training: open tray, ${TR.entrenamiento.desde} to ${TR.entrenamiento.hasta} (${TR.entrenamiento.meses} months before the first forecast)` },
  { mark: "dim", label: `Validation: under glass, ${TR.validacion.desde} to ${TR.validacion.hasta} (${TR.validacion.meses} months)` },
  { mark: "edge", label: `Test: sealed lid, ${TR.prueba.desde} to ${TR.prueba.hasta} (last ${TR.prueba.meses} real months)` },
];
const R = D.regla;
const caption =
  `The tape is the real monthly electricity demand of Spain's ${D.series} regions (${D.fuente.replace(/ \(.*\)/, "")}), each zone as long as its months. ` +
  `Five candidates only ever learn from earlier months: ${D.origenes_validacion} times each one forecasts the next ${D.horizonte_meses} months from the past and is scored on the validation stretch; the back columns give that accuracy, from ${SCALE[0]}% at the base to ${SCALE[1]}% at the top. ` +
  `The blend of the top ${R.miembros_combinacion} is used unless one model alone makes more than ${num(100 * R.margen, 0)}% less error in validation; ETS makes ${num(R.mejora_frente_combinacion_pct)}% less, so it is chosen. ` +
  `Only then is the seal broken: ETS forecasts the last ${TR.prueba.meses} real months once, and its test accuracy, ${num(GANADOR.prueba)}%, is published as it came out.`;

const body = k.plateHtml({
  fig: "Fig 3",
  title: "How a model is trained",
  hint: "Mouse or arrows: step through the models",
  readout: finalRead,
  keys,
  caption,
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="Model selection bench: the arrow keys put each candidate model in turn over the tape, and the last step opens the test" aria-valuemin="1" aria-valuemax="${N + 1}" aria-valuenow="${N + 1}" aria-valuetext="${finalRead}">${svg}</div>`,
});

const CSS =
  `.tb-glass{fill:var(--anatomy-paper);fill-opacity:.58;stroke:none}` +
  `.iso[data-theme="light"] .tb-glass{fill:var(--anatomy-shade-0);fill-opacity:.5}` +
  `@media (max-width:560px){.iso-plate-corner[data-corner="hint"]{display:none}.iso-plate-corner[data-corner="readout"]{white-space:normal;max-width:calc(100% - 48px);text-align:right}}`;
const nombre = `banco-entrenamiento${theme === "light" ? "-light" : ""}.html`;
const html = k
  .pageHtml({ title: "How a model is trained", theme, body, script: kitScript() + live, width: 820 })
  .replace("</style>", CSS + "</style>");
writeFileSync(join(HERE, nombre), html);
console.log("escrito", nombre, "| tramos", XA, XB, TX1, "| ganador", GANADOR.modelo);
