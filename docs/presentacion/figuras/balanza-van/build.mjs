// Fig 3 de la presentación: el VAN de un CPD de colocation (50 MW) como una balanza de dos platillos.
//
// Platillo izquierdo: la inversión, un bloque de 435 M€. Platillo derecho: 20 pilas de monedas, una por año, cada una tan
// alta como el flujo de caja de ese año descontado al 7 % (flujo / 1,07^t), así que encogen año a año. Bloque y monedas
// tienen la misma densidad (mismo volumen por M€), de modo que la balanza pesa de verdad 435 M€ contra Σ flujo/1,07^t.
// El astil se inclina hacia el platillo que pesa más, con un ángulo proporcional al VAN (exagerado: GANANCIA grados por
// M€, con tope), y el fiel que sube desde la cuchilla central marca el VAN en M€ sobre una escala en arco.
// La visita recorre las 52 provincias por VAN de mayor a menor; la primera imagen y el modo sin movimiento muestran A Coruña.
//
// Datos: van_por_provincia.json (lo escribe van_por_provincia.py desde la versión publicada del mapa).
// Kit: skill «anatomy» (MIT), instalada en ~/.claude/skills/anatomy; otra ruta con ANATOMY_DIR.
// Uso: node build.mjs [--light] [--check]
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANATOMY = process.env.ANATOMY_DIR ?? join(homedir(), ".claude", "skills", "anatomy");
const desde = (ruta) => import(pathToFileURL(join(ANATOMY, ruta)).href);
const k = await desde("kit/iso-kit.mjs");
const G = await desde("kit/lathe.mjs");
const T = await desde("kit/tube.mjs");
const { kitScript } = await desde("scripts/inline-kit.mjs");
const theme = process.argv.includes("--light") ? "light" : "dark";

// ---------------------------------------------------------------------------------------------------------------- datos
const DATOS = JSON.parse(readFileSync(join(HERE, "van_por_provincia.json"), "utf8"));
const TASA = DATOS.tasa_descuento; // 0,07
const ANOS = DATOS.vida_util_anos; // 20
const INVERSION = DATOS.inversion_eur; // 435 M€
const FACTOR = DATOS.factor_anualidad; // Σ 1/1,07^t ≈ 10,594
const DESC = DATOS.provincias; // VAN de mayor a menor (orden de la lista del mapa)
const ASC = [...DESC].reverse(); // de menor a mayor: izquierda → derecha en el puntero
const N = ASC.length;
const CORUNA = ASC.findIndex((p) => p.provincia === "A Coruña");
if (CORUNA < 0) throw new Error("A Coruña no está en los datos");
const INICIO = ASC[CORUNA];

// ----------------------------------------------------------------------------------------------------- mundo (unidades)
// x a lo largo del astil (inversión a la izquierda, flujos a la derecha), y hacia el espectador, z arriba.
const WIDTH = 760;
const HEIGHT = 520;
const PLATE = { x: -114, y: -38, w: 228, d: 76, r: 8 };
const PLATE_H = 12;
const FOOT_H = 5;

const L = 70; // brazo: de la cuchilla central a cada cuchilla de extremo
const GANANCIA = 1.4; // grados de inclinación por M€ de VAN (exagerado para que se vean unos pocos M€)
const TOPE = 14; // grados como máximo (±10 M€ en la escala)
const ESCALA_M = 10; // la escala va de −10 a +10 M€

const PAN_R = 27; // platillo
const PAN_H = 2.4;
const ZP = 24; // base del platillo con el astil horizontal
const CARRIER_H = 2.2; // barra que sostiene el platillo
const BOW_R = 30; // arco del estribo (en el plano del astil)
const BOW_T = 1.0; // radio de la varilla del arco
const ZS = ZP + PAN_H + 2; // arranque del semicírculo
const HOOK = 4; // gancho entre el arco y el estribo
const STIR = { half: 3, cheekY: [2.4, 3.6], bar: 1.4, drop: 8 }; // estribo: marco que abraza el extremo del astil
const ZC = ZS + BOW_R + BOW_T + HOOK + STIR.drop + STIR.bar; // altura de las tres cuchillas (eje de giro)

// Astil: dos brazos convexos en (x, z relativo al eje). Arriba de 9 a −2,2; abajo de 1,2 a −5,4; acaba en x = ±75.
const BEAM_END = 75;
const BEAM_Y = 1.5; // medio grosor del astil
const ARM = {
  left: [[-BEAM_END, -5.4], [0, 1.2], [0, 9], [-BEAM_END, -2.2]],
  right: [[0, 1.2], [BEAM_END, -5.4], [BEAM_END, -2.2], [0, 9]],
};
const beamTop = (x) => 9 - (11.2 * Math.abs(x)) / BEAM_END;
const beamBottom = (x) => 1.2 - (6.6 * Math.abs(x)) / BEAM_END;
const HOLES = [16, 32, 48].flatMap((x) => [-x, x]).map((x) => ({ x, z: (beamTop(x) + beamBottom(x)) / 2, r: Math.min(2.1, (beamTop(x) - beamBottom(x)) * 0.29) }));
const HUB = { z: 4.9, r: 3.5 }; // placa central que tapa la unión de los dos brazos
const KNIFE = [[-1.4, 2.4], [1.4, 2.4], [0, 0]]; // cuchilla central: arista abajo, en el eje
const KNIFE_Y = 5.2;
const NUT = { r: 1.7, len: 3, z: (-2.2 - 5.4) / 2 }; // tuerca de tara en cada extremo
const TONGUE = { from: 9, to: 36.3, nut: [15, 17.6], nutR: 1.25 }; // fiel: del vértice del astil a la escala
const DIAL = { r: 37.5, bottom: 27, y0: -2, y1: -0.8, step: GANANCIA, span: 19.6 }; // placa de la escala (detrás del fiel)
const POST = { x: 0, y: -9.5, r: 1.4 };

// Monedas y bloque, con la misma densidad: COIN unidades de altura por M€ en pilas de radio COIN_R.
const COIN_R = 3.3;
const COIN = 0.5; // unidades por M€
const COIN_T = 1.0; // grosor de cada moneda (2 M€)
const GRID = 7.6;
const STACKS = Array.from({ length: ANOS }, (_, i) => ({ t: i + 1, x: -2 * GRID + (i % 5) * GRID, y: -1.5 * GRID + Math.floor(i / 5) * GRID }));
const BLOCK_W = 22;
const BLOCK_H = (Math.PI * COIN_R * COIN_R * COIN * (INVERSION / 1e6)) / (BLOCK_W * BLOCK_W);
const FLOOR = ZP + PAN_H; // donde apoyan monedas y bloque

const P = k.fitProjection(
  [
    ...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0),
    [0, DIAL.y1, ZC + DIAL.r],
    [-(L + BOW_R + BOW_T), 0, ZS + BOW_R],
    [L + BOW_R + BOW_T, 0, ZS],
  ],
  WIDTH,
  HEIGHT,
  { pad: 30, azimuth: 60 },
);

const at = (point) => k.iso(point, P);
const S = (paths, style) => k.solidSvg(paths, style);
const Ln = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const depth = ([x, y, z = 0]) => k.depthOf([x, y, z], P);
const byDepth = (points) => [...points].sort((a, b) => depth(a) - depth(b));
const f2 = (v) => Math.round(v * 100) / 100;

// -------------------------------------------------------------------------------------- modelo: VAN → ángulo, desplazamientos
const RAD = Math.PI / 180;
const anguloDe = (van) => Math.max(-TOPE, Math.min(TOPE, (GANANCIA * van) / 1e6)) * RAD; // positivo: baja el platillo derecho
const flujoDescontado = (flujo, t) => flujo / (1 + TASA) ** t;
const alturaPila = (flujo, t) => (COIN * flujoDescontado(flujo, t)) / 1e6;
// Giro en el plano x-z alrededor del eje (0, ·, ZC): un punto (x, y, z relativo) del astil.
const girado = (phi, [x, y, zr]) => [x * Math.cos(phi) + zr * Math.sin(phi), y, ZC - x * Math.sin(phi) + zr * Math.cos(phi)];
const marco = (phi, o, a) => ({ o, a, u: [Math.cos(phi), 0, -Math.sin(phi)], v: [Math.sin(phi), 0, Math.cos(phi)] });
const panOffset = (phi, side) => [side * (L * Math.cos(phi) - L), 0, -side * L * Math.sin(phi)];

// ------------------------------------------------------------------------------------------- sólidos con ranuras (vivos)
// Igual que solidSvg, pero con todos los trazos presentes y etiquetados, para reescribirlos cada fotograma.
function slotSvg(paths, { tone = "mid", crease = "faint", part, inner = "", lit = false }) {
  const shade = [0, 1, 2, 3].map((i) => `<path class="iso-shade" data-shade="${i}" data-r="s${i}" d="${paths.shades[i] ?? ""}"/>`).join("");
  return (
    `<g class="iso-solid"${lit ? " data-lit" : ""} data-part="${part}"><path class="iso-fill" data-r="fill" d="${paths.fill}"/>${shade}` +
    `<path class="iso-top" data-r="top" d="${paths.top}"/><path class="iso-line iso-crease" data-tone="${crease}" data-r="crease" d="${paths.crease ?? ""}"/>` +
    `<path class="iso-line iso-bevel" data-tone="${crease}" data-r="bevel" d="${paths.bevel ?? ""}"/>${inner}` +
    `<path class="iso-line iso-edge" data-tone="${tone}" data-r="edge" d="${paths.outline}"/></g>`
  );
}

// Piezas que giran con el astil (se reconstruyen en la página con las mismas funciones).
const armPaths = (phi, side) => G.prismOf(marco(phi, [0, 0, ZC], [0, -1, 0]), ARM[side], -BEAM_Y, BEAM_Y, P);
const knifePaths = (phi, y0, y1) => G.prismOf(marco(phi, [0, 0, ZC], [0, -1, 0]), KNIFE, -y1, -y0, P);
const HEX = (r) => Array.from({ length: 6 }, (_, i) => [r * Math.cos((i * Math.PI) / 3 + Math.PI / 6), r * Math.sin((i * Math.PI) / 3 + Math.PI / 6)]);
const nutPaths = (phi, side) => {
  const o = girado(phi, [side * BEAM_END, 0, NUT.z]);
  const a = [side * Math.cos(phi), 0, -side * Math.sin(phi)];
  return G.prismOf({ o, a, u: [0, 1, 0], v: [Math.sin(phi), 0, Math.cos(phi)] }, HEX(NUT.r), 0, NUT.len, P);
};
const tongueNutPaths = (phi) => {
  const o = girado(phi, [0, 0, TONGUE.nut[0]]);
  const a = [Math.sin(phi), 0, Math.cos(phi)];
  return G.prismOf({ o, a, u: [Math.cos(phi), 0, -Math.sin(phi)], v: [0, 1, 0] }, HEX(TONGUE.nutR), 0, TONGUE.nut[1] - TONGUE.nut[0], P);
};
const tongueAt = (phi) => k.pathOf([at(girado(phi, [0, 0, TONGUE.from])), at(girado(phi, [0, 0, TONGUE.to]))]);
const screenShift = (from, to) => {
  const a = at(from);
  const b = at(to);
  return `translate(${f2(b[0] - a[0])} ${f2(b[1] - a[1])})`;
};

// ------------------------------------------------------------------------------------------------------------- bancada
function base() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  const feet = k.corners(PLATE, 18);
  for (const [x, y] of byDepth(feet)) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
    // Las dos patas delanteras son tornillos de nivelación: cuerpo moleteado.
    if (y > 0) out.push(Ln(k.knurl(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, -PLATE_H, 22, P, 0.3), { tone: "lo" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid" }));
  out.push(Ln(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 9);
  out.push(Ln(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // Sombra suave bajo cada platillo colgado.
  for (const side of [-1, 1]) {
    out.push(`<path class="iso-halo" d="${k.cylinder(side * L, 0, PAN_R - 6, 0, 0.1, P, 48).fill}" style="filter:blur(5px);opacity:.32"/>`);
  }
  // Placa de características.
  const label = { x: 76, y: 22, w: 28, d: 10, r: 1.2 };
  out.push(S(k.slabOf(label, 0, 0.8, P, 4), { tone: "lo" }));
  out.push(Ln(k.planOutline(k.insetPlan(label, 1.4), 0.8, P), { tone: "faint" }));
  out.push(Ln(k.lineOnTop([label.x + 4.5, label.y + 3.4], [label.x + 21, label.y + 3.4], 0.8, P), { tone: "mid", free: true }));
  out.push(Ln(k.lineOnTop([label.x + 4.5, label.y + 5.4], [label.x + 17, label.y + 5.4], 0.8, P), { tone: "lo", free: true }));
  out.push(Ln(k.lineOnTop([label.x + 4.5, label.y + 7.4], [label.x + 13, label.y + 7.4], 0.8, P), { tone: "lo", free: true }));
  out.push(D([at([label.x + 2.3, label.y + 2.3, 0.8]), at([label.x + label.w - 2.3, label.y + label.d - 2.3, 0.8])], { size: 0.45 }));
  // Nivel de burbuja.
  const vial = [-92, 24];
  out.push(S(k.cylinder(vial[0], vial[1], 4.6, 0, 2.2, P, 32, 0.4), { tone: "mid" }));
  out.push(Ln(k.ring(vial[0], vial[1], 3.4, 2.2, P, 32), { tone: "lo" }));
  out.push(Ln(k.ring(vial[0], vial[1], 1.3, 2.2, P, 20), { tone: "faint" }));
  out.push(D([at([vial[0], vial[1], 2.2])], { size: 0.9, tone: "hi" }));
  // Apoyos de los platillos (el freno los sube; ahora están bajados).
  for (const side of [-1, 1]) {
    out.push(S(k.cylinder(side * L, 0, 3.2, 0, 3, P, 24), { tone: "mid" }));
    out.push(S(k.cylinder(side * L, 0, 5.6, 3, 1.4, P, 32, 0.4), { tone: "lo" }));
    out.push(Ln(k.ring(side * L, 0, 3.6, 4.4, P, 24), { tone: "faint" }));
  }
  return out.join("");
}

// Palanca del freno (arrest): pivote, brazo, pomo y placa con las dos posiciones; está en «suelto».
function arrest() {
  const out = [];
  const pivot = [14, 20];
  const arm = 12;
  const suelto = -10 * RAD;
  const frenado = 50 * RAD;
  const index = { x: 20.5, y: 13.5, w: 12, d: 21, r: 2 };
  out.push(S(k.slabOf(index, 0, 0.6, P, 4), { tone: "lo" }));
  const mark = (angle) => at([pivot[0] + 15 * Math.cos(angle), pivot[1] + 15 * Math.sin(angle), 0.6]);
  out.push(D([mark(frenado)], { size: 0.7, tone: "lo" }));
  out.push(D([mark(suelto)], { size: 0.7, tone: "hi" }));
  out.push(D([at([index.x + 2, index.y + index.d - 2, 0.6]), at([index.x + index.w - 2, index.y + 2, 0.6])], { size: 0.4 }));
  out.push(S(k.cylinder(pivot[0], pivot[1], 3.4, 0, 3, P, 28, 0.4), { tone: "mid" }));
  const tip = [pivot[0] + arm * Math.cos(suelto), pivot[1] + arm * Math.sin(suelto)];
  const ring = [];
  for (let i = 0; i <= 8; i++) {
    const a = suelto + Math.PI / 2 + (i / 8) * Math.PI;
    ring.push([pivot[0] + 1.3 * Math.cos(a), pivot[1] + 1.3 * Math.sin(a)]);
  }
  for (let i = 0; i <= 8; i++) {
    const a = suelto - Math.PI / 2 + (i / 8) * Math.PI;
    ring.push([tip[0] + 1.3 * Math.cos(a), tip[1] + 1.3 * Math.sin(a)]);
  }
  out.push(S(k.extrude(ring, 3, 1.3, P), { tone: "mid" }));
  out.push(S(k.cylinder(pivot[0], pivot[1], 1.5, 4.3, 1, P, 16), { tone: "mid" }));
  out.push(D([at([pivot[0], pivot[1], 5.3])], { size: 0.45, tone: "lo" }));
  out.push(S(k.cylinder(tip[0], tip[1], 1.9, 4.3, 3.2, P, 20), { tone: "mid" }));
  out.push(Ln(k.knurl(tip[0], tip[1], 1.9, 4.3, 7.5, 16, P, 0.3), { tone: "lo" }));
  return out.join("");
}

// --------------------------------------------------------------------------------------------------- columna y soporte
function pillar() {
  const out = [];
  const plinth = { x: -12, y: -12, w: 24, d: 24, r: 2 };
  out.push(S(k.slabOf(plinth, 0, 4, P, 4, 0.8), { tone: "mid" }));
  out.push(D(k.corners(plinth, 2.6).map(([x, y]) => at([x, y, 4])), { size: 0.45 }));
  out.push(S(k.cylinder(0, 0, 7, 4, 2.4, P, 40, 0.5), { tone: "mid" }));
  const top = ZC - 7.5;
  out.push(S(k.cylinder(0, 0, 4.6, 6.4, top - 6.4, P, 36), { tone: "mid", crease: "none", inner: Ln([20, 46].map((z) => k.sideArc(0, 0, 4.6, z, P, 18)).join(""), { tone: "faint" }) }));
  out.push(S(k.cylinder(0, 0, 6.6, top, 3.5, P, 40, 0.5), { tone: "mid" }));
  const bearing = { x: -9, y: -12.5, w: 18, d: 21, r: 1.5 };
  out.push(S(k.slabOf(bearing, ZC - 4, 2, P, 4, 0.5), { tone: "mid" }));
  out.push(D([at([bearing.x + 2, bearing.y + bearing.d - 2, ZC - 2]), at([bearing.x + bearing.w - 2, bearing.y + bearing.d - 2, ZC - 2]), at([bearing.x + bearing.w - 2, -5, ZC - 2])], { size: 0.42 }));
  // Poste de la escala, detrás del astil, con su collar y la ménsula que llega a la placa.
  out.push(S(k.cylinder(POST.x, POST.y, 2.4, ZC - 2, 1.2, P, 24, 0.3), { tone: "mid" }));
  out.push(S(k.cylinder(POST.x, POST.y, POST.r, ZC - 0.8, DIAL.bottom - 2 + 0.8, P, 20), { tone: "mid", crease: "none", inner: Ln(k.sideArc(POST.x, POST.y, POST.r, ZC + 12, P, 12), { tone: "faint" }) }));
  const bracket = { x: -2.5, y: POST.y - 1.4, w: 5, d: DIAL.y0 - (POST.y - 1.4), r: 0.8 };
  out.push(S(k.slabOf(bracket, ZC + DIAL.bottom - 2, 4, P, 3, 0.4), { tone: "mid" }));
  out.push(D([at([0, POST.y, ZC + DIAL.bottom + 2])], { size: 0.45, tone: "lo" }));
  return out.join("");
}

// Placa de la escala (la etiqueta va en la mitad izquierda, fuera del recorrido del fiel con VAN > 0): un segmento de corona en el plano x-z, detrás del fiel, con una marca por M€.
const dialAngles = () => {
  const out = [];
  const count = Math.round((2 * DIAL.span) / DIAL.step);
  for (let i = 0; i <= count; i++) out.push(-DIAL.span + i * DIAL.step);
  return out;
};
function dial() {
  const angles = dialAngles();
  const poly = [
    [DIAL.r * Math.sin(-DIAL.span * RAD), DIAL.bottom],
    ...angles.map((a) => [DIAL.r * Math.sin(a * RAD), DIAL.r * Math.cos(a * RAD)]),
    [DIAL.r * Math.sin(DIAL.span * RAD), DIAL.bottom],
  ];
  const F = { o: [0, 0, ZC], a: [0, -1, 0], u: [1, 0, 0], v: [0, 0, 1] };
  const out = [S(G.prismOf(F, poly, -DIAL.y1, -DIAL.y0, P), { tone: "mid", crease: "lo" })];
  const tick = (mEur, len) => {
    const a = mEur * GANANCIA * RAD;
    const p = (r) => at([r * Math.sin(a), DIAL.y1, ZC + r * Math.cos(a)]);
    return k.pathOf([p(DIAL.r), p(DIAL.r - len)]);
  };
  const minor = [];
  const major = [];
  for (let m = -ESCALA_M; m <= ESCALA_M; m++) {
    if (m === 0) continue;
    (m % 5 === 0 ? major : minor).push(tick(m, m % 5 === 0 ? 3.4 : 2));
  }
  out.push(Ln(minor.join(""), { tone: "lo" }), Ln(major.join(""), { tone: "mid" }), Ln(tick(0, 4.4), { tone: "hi" }));
  // Un punto al pie de cada marca larga (cada 5 M€) y del cero: así se leen como en una escala grabada.
  const pie = (mEur, len) => {
    const a = mEur * GANANCIA * RAD;
    return at([(DIAL.r - len) * Math.sin(a), DIAL.y1, ZC + (DIAL.r - len) * Math.cos(a)]);
  };
  out.push(D([-10, -5, 5, 10].map((m) => pie(m, 3.4)), { size: 0.5, tone: "mid" }), D([pie(0, 4.4)], { size: 0.6, tone: "hi" }));
  // Arco guía que une el pie de las marcas, de la primera a la última.
  const arc = [];
  for (let a = -ESCALA_M * GANANCIA; a <= ESCALA_M * GANANCIA + 1e-9; a += GANANCIA / 2) arc.push(at([(DIAL.r - 2) * Math.sin(a * RAD), DIAL.y1, ZC + (DIAL.r - 2) * Math.cos(a * RAD)]));
  out.push(Ln(k.pathOf(arc), { tone: "faint" }));
  out.push(k.faceTextSvg(k.sideMatrix([-6, DIAL.y1], ZC + 29.4, P, "left"), "NPV · M€", { size: 1.9, tone: "lo", anchor: "middle" }));
  out.push(D([at([-DIAL.r * Math.sin(DIAL.span * RAD) + 1.8, DIAL.y1, ZC + DIAL.bottom + 1.1]), at([DIAL.r * Math.sin(DIAL.span * RAD) - 1.8, DIAL.y1, ZC + DIAL.bottom + 1.1])], { size: 0.42 }));
  return out.join("");
}

function pillowBlock(y0, y1) {
  const plan = { x: -5, y: y0, w: 10, d: y1 - y0, r: 0.6 };
  return [
    S(k.slabOf(plan, ZC - 2, 2, P, 3, 0.4), { tone: "mid" }),
    Ln(k.planOutline({ x: -3.2, y: y0 + 0.7, w: 6.4, d: y1 - y0 - 1.4, r: 0.4 }, ZC, P, 3), { tone: "faint" }),
    D([at([-4, (y0 + y1) / 2, ZC]), at([4, (y0 + y1) / 2, ZC])], { size: 0.38 }),
  ].join("");
}

// ----------------------------------------------------------------------------------------------------- platillos
function stackPaths(s, flujo) {
  const h = alturaPila(flujo, s.t);
  const paths = k.cylinder(s.x, s.y, COIN_R, FLOOR, h, P, 24, 0.3);
  const seams = [];
  for (let z = FLOOR + COIN_T; z < FLOOR + h - 0.35; z += COIN_T) seams.push(k.sideArc(s.x, s.y, COIN_R, z, P, 14));
  return { paths, seams: seams.join(""), rim: k.ring(s.x, s.y, COIN_R - 0.75, FLOOR + h, P, 20) };
}
function stackSvg(s, flujo, side) {
  const { paths, seams, rim } = stackPaths({ ...s, x: s.x + side * L }, flujo);
  const inner = `<path class="iso-line" data-tone="faint" data-r="seams" d="${seams}"/>`;
  return slotSvg(paths, { tone: "hi", crease: "lo", part: `pila-${s.t}`, inner }).replace("</g>", `<path class="iso-line" data-tone="faint" data-r="rim" d="${rim}"/></g>`);
}

function bowSvg(cx) {
  const route = [[cx - BOW_R, 0, ZP]];
  for (let i = 0; i <= 48; i++) {
    const a = Math.PI - (i / 48) * Math.PI;
    route.push([cx + BOW_R * Math.cos(a), 0, ZS + BOW_R * Math.sin(a)]);
  }
  route.push([cx + BOW_R, 0, ZP]);
  return T.tubePieces(route, BOW_T, P, { maxLength: 400 }).map((piece) => T.tubeSvg(piece, { tone: "mid" })).join("");
}

function panLower(side, flujo) {
  const cx = side * L;
  const out = [];
  const carrier = { x: cx - BOW_R - 1.2, y: -1.3, w: 2 * BOW_R + 2.4, d: 2.6, r: 0.8 };
  out.push(S(k.slabOf(carrier, ZP - CARRIER_H, CARRIER_H, P, 3, 0.4), { tone: "mid" }));
  out.push(S(k.cylinder(cx, 0, PAN_R, ZP, PAN_H, P, 64, 0.6), { tone: "mid", crease: "lo" }));
  out.push(Ln(k.ring(cx, 0, PAN_R - 2.4, FLOOR, P, 64), { tone: "faint" }));
  if (side < 0) {
    // La inversión: un bloque macizo con la misma densidad que las monedas.
    const plan = { x: cx - BLOCK_W / 2, y: -BLOCK_W / 2, w: BLOCK_W, d: BLOCK_W, r: 1.2 };
    out.push(S(k.slabOf(plan, FLOOR, BLOCK_H, P, 4, 0.9), { tone: "hi", crease: "lo" }));
    out.push(Ln(k.planOutline(k.insetPlan(plan, 3), FLOOR + BLOCK_H, P, 3), { tone: "faint" }));
    out.push(D([at([plan.x + 1.6, plan.y + 1.6, FLOOR + BLOCK_H]), at([plan.x + plan.w - 1.6, plan.y + plan.d - 1.6, FLOOR + BLOCK_H])], { size: 0.42 }));
    out.push(bowSvg(cx));
  } else {
    const sorted = [...STACKS].sort((a, b) => depth([a.x, a.y]) - depth([b.x, b.y]));
    out.push(...sorted.filter((s) => s.y < 0).map((s) => stackSvg(s, flujo, side)));
    out.push(bowSvg(cx));
    out.push(...sorted.filter((s) => s.y > 0).map((s) => stackSvg(s, flujo, side)));
  }
  // Gancho y travesaño inferior del estribo.
  const apex = ZS + BOW_R + Math.sqrt(BOW_T * BOW_T - 0.55 * 0.55);
  const barZ = ZC - STIR.drop - STIR.bar;
  out.push(S(k.cylinder(cx, 0, 0.55, apex, barZ - 1.1 - apex, P, 14), { tone: "mid", crease: "none" }));
  out.push(S(k.cylinder(cx, 0, 1.1, barZ - 1.1, 1.1, P, 18), { tone: "mid" }));
  out.push(S(k.slabOf({ x: cx - STIR.half, y: -STIR.cheekY[1], w: 2 * STIR.half, d: 2 * STIR.cheekY[1], r: 0.5 }, barZ, STIR.bar, P, 3, 0.3), { tone: "mid" }));
  return out.join("");
}
const cheek = (cx, y0, y1) => S(k.slabOf({ x: cx - STIR.half, y: y0, w: 2 * STIR.half, d: y1 - y0, r: 0.4 }, ZC - STIR.drop, STIR.drop, P, 3, 0.3), { tone: "mid" });
const stirrupBack = (side) => cheek(side * L, -STIR.cheekY[1], -STIR.cheekY[0]);
function stirrupFront(side) {
  const cx = side * L;
  const bridge = { x: cx - STIR.half, y: -STIR.cheekY[1], w: 2 * STIR.half, d: 2 * STIR.cheekY[1], r: 0.5 };
  return [
    cheek(cx, STIR.cheekY[0], STIR.cheekY[1]),
    S(k.slabOf(bridge, ZC, STIR.bar, P, 3, 0.4), { tone: "mid" }),
    D([at([cx, -2, ZC + STIR.bar]), at([cx, 2, ZC + STIR.bar])], { size: 0.4 }),
  ].join("");
}

// ---------------------------------------------------------------------------------------------------- astil (estado)
function circleOnFront(x, zr, r) {
  const pts = [];
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2;
    pts.push(at([x + r * Math.cos(a), BEAM_Y, ZC + zr + r * Math.sin(a)]));
  }
  return k.pathOf(pts, true);
}
function holeSvg(h, i, phi) {
  const front = circleOnFront(h.x, h.z, h.r);
  const ptsBack = [];
  for (let j = 0; j < 36; j++) {
    const a = (j / 36) * Math.PI * 2;
    ptsBack.push(at([h.x + h.r * Math.cos(a), -BEAM_Y, ZC + h.z + h.r * Math.sin(a)]));
  }
  const back = k.pathOf(ptsBack, true);
  const move = screenShift([h.x, BEAM_Y, ZC + h.z], girado(phi, [h.x, BEAM_Y, h.z]));
  return (
    `<g data-part="hueco-${i}" transform="${move}"><clipPath id="hueco-${i}"><path d="${front}"/></clipPath>` +
    `<path class="iso-shade" data-shade="1" d="${front}"/><path class="iso-fill" d="${back}" clip-path="url(#hueco-${i})"/>` +
    `${Ln(front, { tone: "lo" })}</g>`
  );
}
function hubSvg(phi) {
  const F = G.frameAlong([0, BEAM_Y, ZC + HUB.z], [0, 1, 0]);
  const disc = G.disc(0, 0.8, HUB.r, F, P);
  const move = screenShift([0, BEAM_Y, ZC + HUB.z], girado(phi, [0, BEAM_Y, HUB.z]));
  return `<g data-part="cubo" transform="${move}">${S(disc, { tone: "mid" })}${D([at([0, BEAM_Y + 0.8, ZC + HUB.z])], { size: 0.5, tone: "lo" })}</g>`;
}

// ----------------------------------------------------------------------------------------------------- comprobaciones
if (process.argv.includes("--check")) {
  const phiMax = TOPE * RAD;
  const gapRest = ZP - CARRIER_H - 4.4; // de la barra del platillo al apoyo
  const caida = L * Math.sin(phiMax);
  const dataMax = Math.max(...ASC.map((p) => Math.abs(anguloDe(p.van_eur)))) / RAD;
  // Astil frente al puente del estribo: punto superior del astil dentro del estribo, girado alrededor de la cuchilla.
  let puente = Infinity;
  for (let x = L - STIR.half; x <= L + STIR.half; x += 0.25) {
    for (const s of [-1, 1]) {
      const rel = [x - L, beamTop(x)];
      const z = rel[1] * Math.cos(phiMax) + s * rel[0] * Math.sin(phiMax);
      puente = Math.min(puente, -z);
    }
  }
  // Astil sobre el arco del estribo (el arco cuelga nivelado de la cuchilla de extremo; el astil gira respecto a ella).
  let arco = Infinity;
  for (let d = -(BEAM_END - L); d < BOW_R; d += 0.25) {
    const archTop = ZS + Math.sqrt(Math.max(0, BOW_R * BOW_R - d * d)) + BOW_T - ZC; // relativo a la cuchilla
    for (const s of [-1, 1]) arco = Math.min(arco, -d * s * Math.sin(phiMax) + beamBottom(L - d) * Math.cos(phiMax) - archTop);
  }
  console.log(`ZC ${f2(ZC)} · bloque ${f2(BLOCK_W)}×${f2(BLOCK_W)}×${f2(BLOCK_H)} · ángulos de los datos hasta ${f2(dataMax)}° (tope ${TOPE}°)`);
  console.log(`caída del platillo al tope ${f2(caida)} frente a holgura ${f2(gapRest)} · astil bajo el puente ≥ ${f2(puente)} · astil sobre el arco ≥ ${f2(arco)}`);
}

// -------------------------------------------------------------------------------------------------------------- figura
const PHI0 = anguloDe(INICIO.van_eur);
const F0 = INICIO.flujo_eur;
const panGroup = (side, inner) => `<g data-part="${side < 0 ? "platillo-izq" : "platillo-der"}" transform="${k.translateAlong(P, panOffset(PHI0, side))}">${inner}</g>`;
const followGroup = (side, name, inner) => `<g data-part="${name}" transform="${k.translateAlong(P, panOffset(PHI0, side))}">${inner}</g>`;

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label:
    "An equal-arm balance on a base plate. The left pan carries one heavy block, the 435 M€ investment; the right pan carries 20 stacks of coins, one per year, each as tall as that year's cash flow discounted at 7 %, so they shrink year by year. The beam tips toward the heavier pan, and the needle above the central knife edge reads the net present value on an arc scale in M€.",
  body: [
    base(),
    arrest(),
    pillar(),
    dial(),
    panGroup(-1, panLower(-1, F0)),
    panGroup(1, panLower(1, F0)),
    pillowBlock(-6, -2.5),
    slotSvg(knifePaths(PHI0, -KNIFE_Y, -BEAM_Y), { tone: "mid", crease: "lo", part: "cuchilla-tras" }),
    followGroup(-1, "estribo-izq-tras", stirrupBack(-1)),
    followGroup(1, "estribo-der-tras", stirrupBack(1)),
    slotSvg(nutPaths(PHI0, -1), { tone: "mid", part: "tuerca-izq" }),
    slotSvg(armPaths(PHI0, "left"), { tone: "mid", part: "brazo-izq" }),
    slotSvg(armPaths(PHI0, "right"), { tone: "mid", part: "brazo-der" }),
    slotSvg(nutPaths(PHI0, 1), { tone: "mid", part: "tuerca-der" }),
    ...HOLES.map((h, i) => holeSvg(h, i, PHI0)),
    hubSvg(PHI0),
    `<path data-part="fiel" class="iso-line" data-tone="lit" data-free="end" d="${tongueAt(PHI0)}" style="stroke-width:1.15"/>`,
    slotSvg(tongueNutPaths(PHI0), { tone: "mid", part: "tuerca-fiel" }),
    pillowBlock(2.5, 6),
    slotSvg(knifePaths(PHI0, BEAM_Y, KNIFE_Y), { tone: "mid", crease: "lo", part: "cuchilla-del" }),
    followGroup(-1, "estribo-izq-del", stirrupFront(-1)),
    followGroup(1, "estribo-der-del", stirrupFront(1)),
  ],
});

// ------------------------------------------------------------------------------------------------------------ página viva
const latheSource = readFileSync(join(ANATOMY, "kit", "lathe.mjs"), "utf8").replace(/^import .*$/m, "").replace(/^export /gm, "");
const latheScript = `const G = (() => {${latheSource}\nreturn { prismOf };})();\n`;
const DATA = ASC.map((p) => ({ n: p.provincia, t: p.temp_c, f: p.flujo_eur, v: p.van_eur, pue: p.pue, rank: p.puesto }));

const live = `
const P = ${JSON.stringify(P)};
const D = ${JSON.stringify(DATA)};
const N = D.length, START = ${CORUNA};
const ZC = ${ZC}, L = ${L}, GANANCIA = ${GANANCIA}, TOPE = ${TOPE}, TASA = ${TASA}, COIN = ${COIN}, COIN_R = ${COIN_R}, COIN_T = ${COIN_T}, FLOOR = ${FLOOR};
const BEAM_END = ${BEAM_END}, BEAM_Y = ${BEAM_Y}, KNIFE_Y = ${KNIFE_Y};
const ARM = ${JSON.stringify(ARM)}, KNIFE = ${JSON.stringify(KNIFE)}, NUT = ${JSON.stringify(NUT)}, TONGUE = ${JSON.stringify(TONGUE)};
const HOLES = ${JSON.stringify(HOLES)}, HUB = ${JSON.stringify(HUB)}, STACKS = ${JSON.stringify(STACKS)};
const RAD = Math.PI / 180;
const f2 = (v) => Math.round(v * 100) / 100;
const at = (p) => iso(p, P);
const anguloDe = ${anguloDe.toString()};
const alturaPila = ${alturaPila.toString()};
const flujoDescontado = ${flujoDescontado.toString()};
const girado = ${girado.toString()};
const marco = ${marco.toString()};
const panOffset = ${panOffset.toString()};
const HEX = ${HEX.toString()};
const armPaths = ${armPaths.toString()};
const knifePaths = ${knifePaths.toString()};
const nutPaths = ${nutPaths.toString()};
const tongueNutPaths = ${tongueNutPaths.toString()};
const tongueAt = (phi) => pathOf([at(girado(phi, [0, 0, TONGUE.from])), at(girado(phi, [0, 0, TONGUE.to]))]);
const screenShift = ${screenShift.toString()};
const k = { cylinder, sideArc, ring, pathOf };
const stackPaths = ${stackPaths.toString()};

const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const $ = (name) => svg.querySelector('[data-part="' + name + '"]');
const slots = (el) => Object.fromEntries([...el.querySelectorAll("[data-r]")].map((node) => [node.dataset.r, node]));
const paint = (s, paths) => {
  s.fill.setAttribute("d", paths.fill);
  for (let i = 0; i < 4; i++) s["s" + i].setAttribute("d", paths.shades[i] || "");
  s.top.setAttribute("d", paths.top || "");
  s.crease.setAttribute("d", paths.crease || "");
  s.bevel.setAttribute("d", paths.bevel || "");
  s.edge.setAttribute("d", paths.outline);
};
const parts = {
  armL: slots($("brazo-izq")), armR: slots($("brazo-der")), knifeB: slots($("cuchilla-tras")), knifeF: slots($("cuchilla-del")),
  nutL: slots($("tuerca-izq")), nutR: slots($("tuerca-der")), tNut: slots($("tuerca-fiel")),
};
const tongue = $("fiel"), hub = $("cubo");
const holes = HOLES.map((_, i) => $("hueco-" + i));
const follow = [["platillo-izq", -1], ["platillo-der", 1], ["estribo-izq-tras", -1], ["estribo-der-tras", 1], ["estribo-izq-del", -1], ["estribo-der-del", 1]].map(([name, side]) => [$(name), side]);
const stacks = STACKS.map((s) => ({ s: { ...s, x: s.x + L }, slots: slots($("pila-" + s.t)) }));
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const num = (v, d) => v.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
const signed = (v, d) => (v > 0 ? "+" : v < 0 ? "\\u2212" : "") + num(Math.abs(v), d);
// Espacios duros: en el móvil el texto parte por los «·» y nunca separa «NPV», la cifra y la unidad.
const textOf = (p) => p.n + " · " + num(p.t, 1) + " °C · " + num(p.f / 1e6, 2) + " M€/yr → NPV " + signed(p.v / 1e6, 2) + " M€";
const sayOf = (p) => p.n + ", rank " + p.rank + " of " + N + " by NPV: NPV " + signed(p.v / 1e6, 2) + " million euros; cash flow " + num(p.f / 1e6, 2) + " million euros a year; " + num(p.t, 1) + " degrees; PUE " + num(p.pue, 3);

let sel = START, phi = anguloDe(D[START].v), rate = 0, flow = D[START].f, drawnFlow = flow;
let frame = 0, last = 0, clock = 0, touring = true, visible = false, idleTimer = 0;
function drawBeam() {
  paint(parts.armL, armPaths(phi, "left"));
  paint(parts.armR, armPaths(phi, "right"));
  paint(parts.knifeB, knifePaths(phi, -KNIFE_Y, -BEAM_Y));
  paint(parts.knifeF, knifePaths(phi, BEAM_Y, KNIFE_Y));
  paint(parts.nutL, nutPaths(phi, -1));
  paint(parts.nutR, nutPaths(phi, 1));
  paint(parts.tNut, tongueNutPaths(phi));
  tongue.setAttribute("d", tongueAt(phi));
  HOLES.forEach((h, i) => holes[i].setAttribute("transform", screenShift([h.x, BEAM_Y, ZC + h.z], girado(phi, [h.x, BEAM_Y, h.z]))));
  hub.setAttribute("transform", screenShift([0, BEAM_Y, ZC + HUB.z], girado(phi, [0, BEAM_Y, HUB.z])));
  for (const [el, side] of follow) el.setAttribute("transform", translateAlong(P, panOffset(phi, side)));
}
function drawStacks() {
  for (const st of stacks) {
    const { paths, seams, rim } = stackPaths(st.s, flow);
    paint(st.slots, paths);
    st.slots.seams.setAttribute("d", seams);
    st.slots.rim.setAttribute("d", rim);
  }
  drawnFlow = flow;
}
function say() {
  const p = D[sel];
  const text = textOf(p);
  if (readout.textContent !== text) readout.textContent = text;
  stage.setAttribute("aria-valuenow", String(sel + 1));
  stage.setAttribute("aria-valuetext", sayOf(p));
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (touring) {
    clock += dt;
    if (clock > 1.2) { clock = 0; sel = (sel - 1 + N) % N; say(); }
  }
  const p = D[sel];
  const want = anguloDe(p.v);
  if (calm) { phi = want; rate = 0; }
  else {
    const stiff = 30, drag = 6.6;
    for (let i = 0; i < 4; i++) { rate += ((want - phi) * stiff - rate * drag) * dt / 4; phi += rate * dt / 4; }
    if (Math.abs(want - phi) < 2e-5 && Math.abs(rate) < 2e-5) { phi = want; rate = 0; }
  }
  flow = calm ? p.f : flow + (p.f - flow) * (1 - Math.exp(-dt / 0.3));
  if (Math.abs(p.f - flow) < 1) flow = p.f;
  drawBeam();
  if (Math.abs(flow - drawnFlow) > 0.5) drawStacks();
  const settled = !touring && phi === want && rate === 0 && flow === p.f;
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (next) => {
  touring = false;
  clearTimeout(idleTimer);
  const to = clamp(Math.round(next), 0, N - 1);
  if (to !== sel) { sel = to; say(); }
  idleTimer = setTimeout(() => { touring = !still.matches; clock = 0; run(); }, 3600);
  run();
};
new IntersectionObserver((entries) => { visible = entries[entries.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
if (still.matches) touring = false;
// La visita espera un poco más en la primera provincia (A Coruña) antes de seguir bajando por la lista.
clock = -1.2;
stage.addEventListener("pointermove", (event) => {
  const box = svg.getBoundingClientRect();
  const share = clamp(((event.clientX - box.left) / box.width - 0.1) / 0.8, 0, 1);
  steer(share * (N - 1));
});
stage.addEventListener("focus", () => steer(sel));
stage.addEventListener("keydown", (event) => {
  const step = event.shiftKey ? 5 : 1;
  let to = null;
  if (event.key === "ArrowRight" || event.key === "ArrowUp") to = sel + step;
  if (event.key === "ArrowLeft" || event.key === "ArrowDown") to = sel - step;
  if (event.key === "Home") to = 0;
  if (event.key === "End") to = N - 1;
  if (to === null) return;
  event.preventDefault();
  steer(to);
});
window.__balanza = {
  ir: (which) => steer(typeof which === "number" ? which : D.findIndex((p) => p.n === which)),
  estado: () => ({ sel, provincia: D[sel].n, phi: phi / RAD, flow, touring }),
};
say();
`;

const num = (v, d) => v.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
const signed = (v, d) => (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), d);
const M = (eur, d = 2) => num(eur / 1e6, d);
const suma = INICIO.flujo_eur * FACTOR;
const flujos = ASC.map((p) => p.flujo_eur);
const frio = DESC[0];
const calido = ASC[0];
const altas = DESC.filter((p) => p.clase === "alta");
const coruniaPrimeraAlta = altas[0]?.provincia === INICIO.provincia;
const negativos = ASC.filter((p) => p.van_eur <= 0).length;
const readout0 = `${INICIO.provincia} · ${num(INICIO.temp_c, 1)} °C · ${M(INICIO.flujo_eur)} M€/yr → NPV ${signed(INICIO.van_eur / 1e6, 2)} M€`;

const body = k.plateHtml({
  fig: "Fig 2",
  title: "Net present value",
  hint: "hover or ← → to change province",
  readout: readout0,
  keys: [
    { mark: "lit", label: `Needle: NPV on the arc scale, a tick per 1 M€ and a long tick every 5 M€ (beam tilt exaggerated, ${num(GANANCIA, 1)}° per M€)` },
    { mark: "raised", label: `Left pan: the ${M(INVERSION, 0)} M€ investment. Right pan: one coin stack per year, years 1–${ANOS} from the back row to the front` },
  ],
  caption:
    `Pay ${M(INVERSION, 0)} M€ today for a ${DATOS.potencia_ti_mw} MW colocation data centre, then receive its yearly cash flow for ${ANOS} years. ` +
    `Each coin stack is one year's flow discounted at ${num(TASA * 100, 0)} % (flow ÷ ${num(1 + TASA, 2)}^t), so later years weigh less, and the ${ANOS} stacks add up to the flow times ${num(FACTOR, 3)}. ` +
    `Block and coins are drawn at the same density, so the pans really hold ${M(INVERSION, 0)} M€ against ${M(suma)} M€ for ${INICIO.provincia}: NPV ${signed(INICIO.van_eur / 1e6, 2)} M€` +
    `${coruniaPrimeraAlta ? ", the highest of the provinces rated High" : ""}, only ${num((100 * INICIO.van_eur) / INVERSION, 1)} % of the investment. ` +
    `Climate moves the flow: a cooler province has a lower PUE and a smaller power bill, from PUE ${num(frio.pue, 3)} in ${frio.provincia} (${num(frio.temp_c, 1)} °C) to ${num(calido.pue, 3)} in ${calido.provincia} (${num(calido.temp_c, 1)} °C). ` +
    `Across the ${N} provinces the flow only ranges from ${M(Math.min(...flujos))} to ${M(Math.max(...flujos))} M€ a year, too little to see in the stacks, and the NPV from ${signed(calido.van_eur / 1e6, 2)} to ${signed(frio.van_eur / 1e6, 2)} M€` +
    `${negativos ? "" : "; no province falls below zero"}. The beam's tilt is exaggerated so that a few M€ show. The map lists the provinces in this order.`,
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="Net present value balance: left and right arrows change the province, ordered by NPV" aria-valuemin="1" aria-valuemax="${N}" aria-valuenow="${CORUNA + 1}">${svg}</div>`,
});

const nombre = theme === "light" ? "balanza-van-light.html" : "balanza-van.html";
const MOVIL = `@media (max-width:560px){.iso-plate-corner[data-corner="hint"]{display:none}.iso-plate-corner[data-corner="readout"]{white-space:normal;max-width:calc(100% - 48px);text-align:right}}`;
const html = k
  .pageHtml({ title: "Net present value", theme, body, script: kitScript() + latheScript + live, width: 820 })
  .replace("</style>", MOVIL + "</style>");
if (!html.includes('<html lang="en">')) throw new Error("la página no declara lang=en");
writeFileSync(join(HERE, nombre), html);
console.log("escrito", nombre, "·", readout0);
