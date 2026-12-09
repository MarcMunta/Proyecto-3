// Fig 2 de la presentación: la idoneidad como media ponderada mecánica (una viga de pesar).
//
// Dos émbolos suben en sus guías hasta el score de demanda (izquierda) y el técnico (derecha) de la provincia, cada uno
// junto a su regla 0-100. Una barra rígida descansa sobre los dos; un pasador en la barra, al 30 % del camino desde el
// émbolo de la demanda hacia el técnico, queda exactamente a 0,7 · demanda + 0,3 · técnica (la idoneidad del CPD tipo
// colocation) y empuja el émbolo central, cuya aguja lee la idoneidad en la regla del medio. En esa regla van grabados
// los cortes de clase (tercios de la idoneidad entre las provincias que pasan los filtros) y una tira escalonada con las
// bandas alta, media y baja. Una bandera sube si la provincia está descartada.
//
// Datos: idoneidad_por_provincia.json (lo escribe idoneidad_por_provincia.py con la versión publicada del mapa).
// Kit: skill «anatomy» (https://github.com/wheresryan22/anatomy, MIT), instalada en ~/.claude/skills/anatomy;
// otra ruta con ANATOMY_DIR. Uso: node build.mjs [--light]. Los textos de la figura van en inglés (presentación).
import { readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ANATOMY = process.env.ANATOMY_DIR ?? join(homedir(), ".claude", "skills", "anatomy");
const k = await import(pathToFileURL(join(ANATOMY, "kit", "iso-kit.mjs")).href);
const { kitScript } = await import(pathToFileURL(join(ANATOMY, "scripts", "inline-kit.mjs")).href);
const theme = process.argv.includes("--light") ? "light" : "dark";
const { cameraOf, iso, pathOf } = k; // nombres libres de prism(), que también corre en la página

const DATOS = JSON.parse(readFileSync(join(HERE, "idoneidad_por_provincia.json"), "utf8"));
const PROV = DATOS.provincias; // ya ordenadas de mayor a menor idoneidad
const N = PROV.length;
const CORTES = DATOS.cortes;
if (Math.abs(DATOS.peso_demanda - 0.7) > 1e-9 || Math.abs(DATOS.peso_tecnica - 0.3) > 1e-9) throw new Error("pesos inesperados");

const WIDTH = 760;
const HEIGHT = 440;

// Mundo: x a lo largo de la viga, y hacia el espectador, z arriba. Un punto de score = K unidades de altura.
const G = {
  XD: -84, // émbolo de la demanda
  XT: 84, // émbolo técnico
  W: DATOS.peso_tecnica, // el pasador está al 30 % del camino de la demanda a la técnica
  ZB: 44, // altura de los pasadores con score 0
  K: 1,
  OFF: 18, // la aguja de cada émbolo va 18 por debajo de su pasador (bajo la barra)
  BY: [3, 7], // la barra, de y = 3 a y = 7
  BH: 4, // media altura de la barra (y radio de sus extremos)
  S: [-7, 196], // largo de la barra medido desde el pivote izquierdo
  SLOTS: [[47, 60], [165, 191]], // ranuras del pasador central y del derecho (centros de sus extremos)
  SLOT_R: 1.7,
};
G.L = G.XT - G.XD;
G.XP = G.XD + G.W * G.L;
const ZR0 = G.ZB - G.OFF; // altura del 0 de las tres reglas

const PLATE = { x: -124, y: -22, w: 244, d: 52, r: 8 };
const PLATE_H = 12;
const FOOT_H = 5;
const GUIDE_H = 17;
const ZG = 21; // cara superior del casquillo de cada guía
const ROD_R = 2.2;
const RULER_Y = [-4, -1];
const RULER_Z = [4, 134];
const RULERS = [
  { x: -110, w: 10 },
  { x: -58, w: 13, zones: true },
  { x: 56, w: 10 },
];
RULERS.forEach((r) => (r.datum = r.x + r.w - 2));
const POSTS = [
  { id: "d", x: G.XD, ruler: RULERS[0], rod: "mid", arm: "hi" },
  { id: "s", x: G.XP, ruler: RULERS[1], rod: "hi", arm: "lit" },
  { id: "t", x: G.XT, ruler: RULERS[2], rod: "mid", arm: "hi" },
];
const FLAG_BOX = { x: -14, y: 13, w: 18, d: 11 };
const FLAG_Z = 9;
const FLAG_SLOT = [18, 19.4];
const FLAG_RISE = 8;
const LABEL = { x: -112, y: 13, w: 38, d: 12, r: 1.2 };
const LEVEL = [-56, 19];
const ARREST = { x: 60, y: 13, w: 16, d: 11, r: 2 };

const P = k.fitProjection(
  [
    ...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0),
    ...RULERS.flatMap((r) => [[r.x - 1, -5, RULER_Z[1] + 2.5], [r.x + r.w + 1, -1, RULER_Z[1] + 2.5]]),
    [G.XD, 0, G.ZB + 100 + 3], [G.XT, 0, G.ZB + 100 + 3], [G.XD + G.S[1], G.BY[1], G.ZB + 100 + 4],
  ],
  WIDTH,
  HEIGHT,
  { pad: 24, azimuth: 62 },
);

const at = (point) => iso(point, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const byDepth = (points) => [...points].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));
const segment = (a, b) => pathOf([at(a), at(b)]);

// Envolvente convexa en pantalla (cadena monótona).
function hull2(points) {
  const pts = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (const p of pts.reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

// Prisma de un polígono convexo del plano (u, v) extruido a lo largo de a, de s0 a s1, con los tonos del kit:
// caras con normal hacia arriba (nz ≥ 0,72) como «top», el resto sombreadas por su normal horizontal (igual que extrude).
function prism(o, a, u, v, poly, s0, s1, P) {
  let area = 0;
  for (let i = 0; i < poly.length; i++) { const p = poly[i], q = poly[(i + 1) % poly.length]; area += p[0] * q[1] - q[0] * p[1]; }
  const ring = area < 0 ? [...poly].reverse() : poly;
  const n = ring.length;
  const cam = cameraOf(P);
  const V = [cam.cosA * cam.cosE, cam.sinA * cam.cosE, cam.sinE];
  const lx = -cam.sinA, ly = cam.cosA;
  const at3 = (s, [pu, pv]) => [o[0] + a[0] * s + u[0] * pu + v[0] * pv, o[1] + a[1] * s + u[1] * pu + v[1] * pv, o[2] + a[2] * s + u[2] * pu + v[2] * pv];
  const low = ring.map((p) => iso(at3(s0, p), P));
  const high = ring.map((p) => iso(at3(s1, p), P));
  const buckets = [[], [], [], [], []];
  const bucketOf = (nrm) => {
    if (nrm[2] >= 0.72) return 4;
    const h = Math.hypot(nrm[0], nrm[1]) || 1;
    return Math.min(3, Math.max(0, Math.floor((((nrm[0] * lx + nrm[1] * ly) / h + 1) / 2) * 4)));
  };
  const dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
  const seen = [];
  for (let j = 0; j < n; j++) {
    const [x0, y0] = ring[j];
    const [x1, y1] = ring[(j + 1) % n];
    const raw = [u[0] * (y1 - y0) - v[0] * (x1 - x0), u[1] * (y1 - y0) - v[1] * (x1 - x0), u[2] * (y1 - y0) - v[2] * (x1 - x0)];
    const len = Math.hypot(raw[0], raw[1], raw[2]) || 1;
    const normal = [raw[0] / len, raw[1] / len, raw[2] / len];
    const visible = dot(normal, V) > 1e-6;
    seen.push(visible);
    if (visible) buckets[bucketOf(normal)].push(pathOf([low[j], low[(j + 1) % n], high[(j + 1) % n], high[j]], true));
  }
  const ends = [[low, [-a[0], -a[1], -a[2]]], [high, a]];
  const capSeen = ends.map(([, normal]) => dot(normal, V) > 1e-6);
  ends.forEach(([points, normal], index) => capSeen[index] && buckets[bucketOf(normal)].push(pathOf(points, true)));
  const hull = pathOf(hull2([...low, ...high]), true);
  const creases = [];
  for (let j = 0; j < n; j++) {
    const prev = (j - 1 + n) % n;
    const da = [ring[j][0] - ring[prev][0], ring[j][1] - ring[prev][1]];
    const db = [ring[(j + 1) % n][0] - ring[j][0], ring[(j + 1) % n][1] - ring[j][1]];
    const sharp = (da[0] * db[0] + da[1] * db[1]) / (Math.hypot(da[0], da[1]) * Math.hypot(db[0], db[1]) || 1) < Math.cos(0.35);
    if (sharp && seen[j] && seen[prev]) creases.push(pathOf([low[j], high[j]]));
    ends.forEach(([points], index) => capSeen[index] && seen[j] && creases.push(pathOf([points[j], points[(j + 1) % n]])));
  }
  return { fill: hull, outline: hull, crease: creases.join(""), top: buckets[4].join(""), shades: buckets.slice(0, 4).map((list) => list.join("")) };
}

// Contorno de una ranura o de la barra: dos semicírculos unidos, en el plano (s, w) de la barra, sentido antihorario.
function stadiumPts(sa, sb, r, steps) {
  const out = [];
  for (let i = 0; i <= steps; i++) { const t = -Math.PI / 2 + (Math.PI * i) / steps; out.push([sb + r * Math.cos(t), r * Math.sin(t)]); }
  for (let i = 0; i <= steps; i++) { const t = Math.PI / 2 + (Math.PI * i) / steps; out.push([sa + r * Math.cos(t), r * Math.sin(t)]); }
  return out;
}

// La barra con los émbolos a d y t (scores 0-100): pivota en el pasador izquierdo y desliza sobre los otros dos.
function barOf(d, t, P) {
  const zd = G.ZB + G.K * d, zt = G.ZB + G.K * t;
  const len = Math.hypot(G.L, zt - zd);
  const u = [G.L / len, 0, (zt - zd) / len], v = [-(zt - zd) / len, 0, G.L / len];
  const body = prism([G.XD, G.BY[0], zd], [0, 1, 0], u, v, stadiumPts(G.S[0] + G.BH, G.S[1] - G.BH, G.BH, 12), 0, G.BY[1] - G.BY[0], P);
  const face = ([s, w]) => iso([G.XD + u[0] * s + v[0] * w, G.BY[1], zd + u[2] * s + v[2] * w], P);
  const slots = G.SLOTS.map(([sa, sb]) => pathOf(stadiumPts(sa, sb, G.SLOT_R, 8).map(face), true));
  return { body, slots };
}

// Pasador visto de frente: arandela y tuerca hexagonal sobre la cara delantera de la barra, a la altura de reposo.
function pinNose(x, lit) {
  const circle = (r, steps, phase = 0) => Array.from({ length: steps }, (_, i) => [r * Math.cos(phase + (i / steps) * Math.PI * 2), r * Math.sin(phase + (i / steps) * Math.PI * 2)]);
  const o = [x, 0, G.ZB];
  const out = [];
  out.push(S(prism(o, [0, 1, 0], [1, 0, 0], [0, 0, 1], circle(3, 24), G.BY[1], G.BY[1] + 0.9, P), { tone: lit ? "hi" : "mid", lit, crease: "none" }));
  out.push(S(prism(o, [0, 1, 0], [1, 0, 0], [0, 0, 1], circle(2.2, 6, Math.PI / 6), G.BY[1] + 0.9, G.BY[1] + 2.3, P), { tone: lit ? "hi" : "mid", lit, crease: lit ? "lo" : "faint" }));
  out.push(D([at([x, G.BY[1] + 2.3, G.ZB])], { size: 0.55, tone: lit ? "hi" : "mid" }));
  return out.join("");
}

function plate() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(PLATE, 18))) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    // Pata de nivelación: rueda moleteada.
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
    out.push(L(k.knurl(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, -PLATE_H, 30, P), { tone: "lo" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 10);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  return out.join("");
}

// Regla vertical 0-100 sobre su pie: línea de referencia de borde a borde, marcas cada 2 y largas cada 10.
function ruler(r) {
  const out = [];
  const foot = { x: r.x - 3, y: -7.5, w: r.w + 6, d: 8, r: 1.2 };
  out.push(S(k.slabOf(foot, 0, 4, P, 4, 0.5), { tone: "mid" }));
  out.push(D([at([foot.x + 1.5, -4.5, 4]), at([foot.x + foot.w - 1.5, -4.5, 4])], { size: 0.45 }));
  const plan = { x: r.x, y: RULER_Y[0], w: r.w, d: RULER_Y[1] - RULER_Y[0], r: 0.6 };
  out.push(S(k.slabOf(plan, RULER_Z[0], RULER_Z[1] - RULER_Z[0], P, 3, 0.3), { tone: "mid" }));
  const y = RULER_Y[1];
  const zOf = (v) => ZR0 + G.K * v;
  out.push(L(segment([r.datum, y, RULER_Z[0]], [r.datum, y, RULER_Z[1]]), { tone: "lo" }));
  const minor = [], major = [];
  for (let v = 0; v <= 100; v += 2) {
    const len = v % 50 === 0 ? 3.6 : v % 10 === 0 ? 2.8 : 1.6; // marcas cortas (< 7 px): una punta en la línea de referencia
    (v % 10 === 0 ? major : minor).push(segment([r.datum, y, zOf(v)], [r.datum - len, y, zOf(v)]));
  }
  out.push(L(minor.join(""), { tone: "lo" }), L(major.slice(1).join(""), { tone: "mid" }), L(major[0], { tone: "hi" }));
  if (r.zones) {
    // Cortes de clase grabados de la línea de referencia a la tira escalonada (que tapa su extremo).
    out.push(L([CORTES.alta_media, CORTES.media_baja].map((v) => segment([r.datum, y, zOf(v)], [r.x + 1, y, zOf(v)])).join(""), { tone: "hi" }));
    // Tira escalonada: banda baja estrecha, media mayor, alta la más ancha.
    const bands = [[0, CORTES.media_baja, 1.4], [CORTES.media_baja, CORTES.alta_media, 2.4], [CORTES.alta_media, 100, 3.4]];
    for (const [v0, v1, w] of bands) {
      out.push(S(k.slabOf({ x: r.x, y, w, d: 0.8, r: 0.2 }, zOf(v0), zOf(v1) - zOf(v0), P, 2), { tone: "mid" }));
    }
  }
  const cap = { x: r.x - 0.8, y: RULER_Y[0] - 0.8, w: r.w + 1.6, d: RULER_Y[1] - RULER_Y[0] + 1.6, r: 0.8 };
  out.push(S(k.slabOf(cap, RULER_Z[1], 2.5, P, 3, 0.4), { tone: "mid" }));
  out.push(D([at([r.x + r.w / 2, (RULER_Y[0] + RULER_Y[1]) / 2, RULER_Z[1] + 2.5])], { size: 0.45 }));
  return out.join("");
}

function guide(x) {
  const out = [];
  const box = { x: x - 7, y: -6, w: 14, d: 12, r: 1.6 };
  // Cuerpo de la guía con la junta de su tapa (rodea las esquinas y acaba en el contorno).
  out.push(S(k.slabOf(box, 0, GUIDE_H, P, 4, 0.6), { tone: "mid", inner: L(k.sideSeam(box, GUIDE_H - 4, P, 4), { tone: "faint" }) }));
  out.push(D(k.corners(box, 2.2).map(([sx, sy]) => at([sx, sy, GUIDE_H])), { size: 0.45 }));
  out.push(S(k.cylinder(x, 0, 4.4, GUIDE_H, ZG - GUIDE_H, P, 32, 0.4), { tone: "mid" }));
  out.push(L(k.ring(x, 0, ROD_R + 0.5, ZG, P, 24), { tone: "lo" }));
  return out.join("");
}

// El émbolo: varilla larga que sale del casquillo (recortada en su cara), collar, aguja y cabezal del pasador.
const posePart = (id) => `<g data-part="${id}">`;
function rodClip(p) {
  const { sinA, cosA } = cameraOf(P);
  const A = Math.atan2(sinA, cosA);
  const pt = (phi, r, z) => at([p.x + r * Math.cos(phi), r * Math.sin(phi), z]);
  const arc = Array.from({ length: 25 }, (_, i) => pt(A - Math.PI / 2 + (Math.PI * i) / 24, ROD_R, ZG));
  const top = ZG + 260;
  const poly = [pt(A - Math.PI / 2, ROD_R + 1.4, ZG), ...arc, pt(A + Math.PI / 2, ROD_R + 1.4, ZG), pt(A + Math.PI / 2, ROD_R + 1.4, top), pt(A - Math.PI / 2, ROD_R + 1.4, top)];
  return `<clipPath id="viga-rod-${p.id}"><path d="${pathOf(poly, true)}"/></clipPath>`;
}
function rod(p) {
  const zTop = G.ZB - 7;
  return S(k.cylinder(p.x, 0, ROD_R, zTop - 112, 112, P, 24), { tone: p.rod, crease: "none" }) + L(k.sideArc(p.x, 0, ROD_R, zTop - 3, P, 16), { tone: "faint" });
}
function carriage(p) {
  const out = [];
  const zi = ZR0; // índice de la aguja en reposo (score 0)
  const lit = p.arm === "lit";
  const arm = { x: p.ruler.datum, y: RULER_Y[1], w: p.x - 2 - p.ruler.datum, d: 2.4, r: 0.4 };
  out.push(S(k.slabOf(arm, zi - 1.2, 1.2, P, 2), { tone: lit ? "hi" : p.arm, lit, crease: lit ? "lo" : "faint" }));
  out.push(S(k.cylinder(p.x, 0, 3.4, zi - 2.8, 3.6, P, 28, 0.4), { tone: p.rod }));
  out.push(D([at([p.x - 1.6, 1.6, zi + 0.8])], { size: 0.45, tone: "lo" }));
  const head = { x: p.x - 4, y: -3.5, w: 8, d: 6, r: 1 };
  out.push(S(k.slabOf(head, G.ZB - 7, 9.5, P, 3, 0.4), { tone: "mid" }));
  out.push(D([at([p.x - 2, -2, G.ZB + 2.5]), at([p.x + 2, -2, G.ZB + 2.5])], { size: 0.4 }));
  return out.join("");
}
const cutEdge = (p) => L(k.sideArc(p.x, 0, ROD_R, ZG, P, 16), { tone: p.rod });

function barSvg(d, t) {
  const { body, slots } = barOf(d, t, P);
  const shades = body.shades.map((s, i) => `<path class="iso-shade" data-shade="${i}" data-k="s${i}" d="${s}"/>`).join("");
  const slotSvg = slots.map((s, i) => `<path class="iso-shade" data-shade="0" data-k="slot${i}" d="${s}"/><path class="iso-line" data-tone="lo" data-k="slotEdge${i}" d="${s}"/>`).join("");
  return `<g data-part="bar" class="iso-solid"><path class="iso-fill" data-k="fill" d="${body.fill}"/>${shades}<path class="iso-top" data-k="top" d="${body.top}"/><path class="iso-line iso-crease" data-tone="lo" data-k="crease" d="${body.crease}"/>${slotSvg}<path class="iso-line iso-edge" data-tone="hi" data-k="outline" d="${body.outline}"/></g>`;
}

function front() {
  const out = [];
  // Placa de características con la única inscripción: la fórmula.
  out.push(S(k.slabOf(LABEL, 0, 0.8, P, 4), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(LABEL, 1.6), 0.8, P), { tone: "faint" }));
  out.push(k.faceTextSvg(k.topMatrix([LABEL.x + 5, LABEL.y + 6.2], 0.8, P, "x"), "0.7 d + 0.3 t", { size: 3.4, tone: "mid" }));
  out.push(L(k.lineOnTop([LABEL.x + 5, LABEL.y + 8.6], [LABEL.x + 26, LABEL.y + 8.6], 0.8, P), { tone: "lo", free: true }));
  out.push(D([at([LABEL.x + 2.6, LABEL.y + 2.6, 0.8]), at([LABEL.x + LABEL.w - 2.6, LABEL.y + LABEL.d - 2.6, 0.8])], { size: 0.45 }));
  // Nivel de burbuja para nivelar la bancada con las patas moleteadas.
  const [lx, ly] = LEVEL;
  out.push(S(k.cylinder(lx, ly, 6, 0, 2.4, P, 40, 0.4), { tone: "mid" }));
  out.push(L(k.ring(lx, ly, 4.4, 2.4, P, 40), { tone: "lo" }));
  out.push(L(k.ring(lx, ly, 1.6, 2.4, P, 20), { tone: "mid" }));
  out.push(D([at([lx, ly, 2.4])], { size: 0.9, tone: "hi" }));
  // Freno de la barra para el transporte: botón moleteado sobre su peana.
  out.push(S(k.slabOf(ARREST, 0, 4, P, 4, 0.5), { tone: "mid" }));
  out.push(D([at([ARREST.x + 2, ARREST.y + 2, 4]), at([ARREST.x + ARREST.w - 2, ARREST.y + ARREST.d - 2, 4])], { size: 0.4 }));
  const [kx, ky] = [ARREST.x + ARREST.w / 2, ARREST.y + ARREST.d / 2];
  out.push(S(k.cylinder(kx, ky, 4.6, 4, 4.4, P, 32), { tone: "mid" }));
  out.push(L(k.knurl(kx, ky, 4.6, 4, 8.4, 30, P), { tone: "lo" }));
  out.push(L(k.lineOnTop([kx, ky], [kx + 3.8, ky], 8.4, P), { tone: "hi", free: "end" }));
  out.push(D([at([kx, ky, 8.4])], { size: 0.5, tone: "mid" }));
  return out.join("");
}

// Bandera de descarte: sube por una ranura de su caja (mitad trasera, bandera, mitad delantera).
function flagBack() {
  const back = { x: FLAG_BOX.x, y: FLAG_BOX.y, w: FLAG_BOX.w, d: FLAG_SLOT[0] - FLAG_BOX.y, r: 0.6 };
  return S(k.slabOf(back, 0, FLAG_Z, P, 2, 0.4), { tone: "mid" }) + D([at([back.x + 2, back.y + 2, FLAG_Z]), at([back.x + back.w - 2, back.y + 2, FLAG_Z])], { size: 0.4 });
}
function flag() {
  const plate = { x: FLAG_BOX.x + 2.5, y: FLAG_SLOT[0] + 0.3, w: FLAG_BOX.w - 5, d: FLAG_SLOT[1] - FLAG_SLOT[0] - 0.6, r: 0.2 };
  return S(k.slabOf(plate, 0.4, FLAG_Z - 0.2, P, 2), { tone: "hi", crease: "lo" }) + D([at([plate.x + plate.w / 2, plate.y + plate.d, FLAG_Z - 3.4])], { size: 0.9, tone: "hi" });
}
function flagFront() {
  const front = { x: FLAG_BOX.x, y: FLAG_SLOT[1], w: FLAG_BOX.w, d: FLAG_BOX.y + FLAG_BOX.d - FLAG_SLOT[1], r: 0.6 };
  return S(k.slabOf(front, 0, FLAG_Z, P, 2, 0.4), { tone: "mid" }) + D([at([front.x + 2, front.y + front.d - 2, FLAG_Z]), at([front.x + front.w - 2, front.y + front.d - 2, FLAG_Z])], { size: 0.4 });
}

const CLASS = (f) => (f.limitada ? `${f.clase_en} (grid-capped)` : f.clase_en);
const ROWS = PROV.map((f) => ({ n: f.provincia, d: f.demanda, t: f.tecnica, s: f.idoneidad, c: CLASS(f), x: f.descartada ? 1 : 0 }));
const first = ROWS[0];
const textOf = (p) => `${p.n} · demand ${p.d.toFixed(1)} · technical ${p.t.toFixed(1)} → ${p.s.toFixed(1)} · ${p.c}`;
const move = (dz) => k.translateAlong(P, [0, 0, dz]);
const zPin = (d, t) => G.K * (d + G.W * (t - d));

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label:
    "A weighing beam on a levelled base. Two plungers rise in their guides to a province's demand score (left) and technical score (right), each beside a 0 to 100 ruler. A rigid slotted bar rests across them; a pin 30 percent of the way from the demand plunger drives a third plunger whose pointer reads the suitability, 0.7 times demand plus 0.3 times technical, on the middle ruler, where the class cut points are engraved beside a stepped strip for High, Medium and Low. A small flag rises when the province is discarded.",
  body: [
    `<defs>${POSTS.map(rodClip).join("")}</defs>`,
    plate(),
    ...RULERS.map(ruler),
    ...POSTS.map((p) => guide(p.x)),
    ...POSTS.map((p) => {
      const dz = p.id === "d" ? G.K * first.d : p.id === "t" ? G.K * first.t : zPin(first.d, first.t);
      return `<g clip-path="url(#viga-rod-${p.id})"><g data-part="rod-${p.id}" transform="${move(dz)}">${rod(p)}</g></g>${cutEdge(p)}<g data-part="post-${p.id}" transform="${move(dz)}">${carriage(p)}</g>`;
    }),
    barSvg(first.d, first.t),
    ...POSTS.map((p) => {
      const dz = p.id === "d" ? G.K * first.d : p.id === "t" ? G.K * first.t : zPin(first.d, first.t);
      return `<g data-part="pin-${p.id}" transform="${move(dz)}">${pinNose(p.x, p.id === "s")}</g>`;
    }),
    front(),
    flagBack(),
    `<g data-part="flag" transform="${move(first.x * FLAG_RISE)}">${flag()}</g>`,
    flagFront(),
  ],
});

const live = `
const P = ${JSON.stringify(P)};
const G = ${JSON.stringify(G)};
const ROWS = ${JSON.stringify(ROWS)};
const N = ROWS.length, FLAG_RISE = ${FLAG_RISE};
${hull2.toString()}
${prism.toString()}
${stadiumPts.toString()}
${barOf.toString()}
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const $ = (name) => svg.querySelector('[data-part="' + name + '"]');
const rods = ["d", "s", "t"].map((id) => [$("rod-" + id), $("post-" + id), $("pin-" + id)]);
const flagEl = $("flag");
const barEls = {};
$("bar").querySelectorAll("[data-k]").forEach((el) => (barEls[el.dataset.k] = el));
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const STEP = 1.2, HOLD_END = 2.4;
const textOf = ${textOf.toString()};
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
let index = 0, frame = 0, last = 0, clock = 0, touring = !still.matches, visible = false, idleTimer = 0;
const dS = { x: ROWS[0].d, v: 0 }, tS = { x: ROWS[0].t, v: 0 };
let flag = ROWS[0].x;
function spring(st, want, dt, calm) {
  if (calm) { st.x = want; st.v = 0; return; }
  const stiff = 150, drag = 22;
  for (let i = 0; i < 4; i++) { st.v += ((want - st.x) * stiff - st.v * drag) * dt / 4; st.x += st.v * dt / 4; }
  if (Math.abs(want - st.x) < 0.005 && Math.abs(st.v) < 0.005) { st.x = want; st.v = 0; }
}
const move = (dz) => translateAlong(P, [0, 0, dz]);
function draw() {
  const d = dS.x, t = tS.x;
  const lifts = [G.K * d, G.K * (d + G.W * (t - d)), G.K * t];
  rods.forEach((els, i) => els.forEach((el) => el.setAttribute("transform", move(lifts[i]))));
  const bar = barOf(d, t, P);
  barEls.fill.setAttribute("d", bar.body.fill);
  barEls.outline.setAttribute("d", bar.body.outline);
  barEls.top.setAttribute("d", bar.body.top);
  barEls.crease.setAttribute("d", bar.body.crease);
  bar.body.shades.forEach((s, i) => barEls["s" + i].setAttribute("d", s));
  bar.slots.forEach((s, i) => { barEls["slot" + i].setAttribute("d", s); barEls["slotEdge" + i].setAttribute("d", s); });
  flagEl.setAttribute("transform", move(flag * FLAG_RISE));
}
function select(i) {
  index = i;
  const text = textOf(ROWS[i]);
  if (readout.textContent !== text) readout.textContent = text;
  stage.setAttribute("aria-valuenow", String(i + 1));
  stage.setAttribute("aria-valuetext", "Rank " + (i + 1) + " of " + N + ": " + text);
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (touring) {
    clock += dt;
    if (clock >= (index === N - 1 ? HOLD_END : STEP)) { clock = 0; select((index + 1) % N); }
  }
  const row = ROWS[index];
  spring(dS, row.d, dt, calm);
  spring(tS, row.t, dt, calm);
  flag = calm ? row.x : flag + (row.x - flag) * (1 - Math.exp(-dt / 0.18));
  if (Math.abs(row.x - flag) < 0.002) flag = row.x;
  draw();
  const settled = !touring && dS.v === 0 && tS.v === 0 && dS.x === row.d && tS.x === row.t && flag === row.x;
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (next) => {
  touring = false;
  const to = clamp(Math.round(next), 0, N - 1);
  if (to !== index) select(to);
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => { touring = !still.matches; clock = 0; run(); }, 3600);
  run();
};
new IntersectionObserver((entries) => { visible = entries[entries.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
stage.addEventListener("pointermove", (event) => {
  const box = svg.getBoundingClientRect();
  const share = clamp(((event.clientX - box.left) / box.width - 0.1) / 0.8, 0, 1);
  steer(share * (N - 1));
});
stage.addEventListener("keydown", (event) => {
  let to = null;
  if (event.key === "ArrowRight" || event.key === "ArrowDown") to = index + 1;
  if (event.key === "ArrowLeft" || event.key === "ArrowUp") to = index - 1;
  if (event.key === "Home") to = 0;
  if (event.key === "End") to = N - 1;
  if (to === null) return;
  event.preventDefault();
  steer(to);
});
window.__viga = { ir: (i) => steer(i), estado: () => ({ index, d: dS.x, t: tS.x, flag }) };
select(0);
draw();
`;

const fmt = (v) => v.toFixed(1);
const cap = DATOS.descartadas;
const body = k.plateHtml({
  fig: "Fig 1",
  title: "Suitability",
  hint: "hover or ← → to change province",
  readout: textOf(first),
  keys: [
    { mark: "lit", label: "Pin and pointer: suitability = 0.7 · demand + 0.3 · technical" },
    { mark: "raised", label: "Plungers: demand score (left) and technical score (right), 0–100" },
    { mark: "flat", label: "Stepped strip and engraved marks: High, Medium and Low bands" },
  ],
  caption:
    `Each plunger rises to one of the province's two scores for a Colocation data centre: demand (from population) on the left, technical viability on the right. ` +
    `The bar rests on both, and the lit pin sits 30 % of the way from the demand plunger, so it stands at exactly 0.7 · demand + 0.3 · technical: the suitability score that colours the map. Demand moves it more than twice as much as the technical score. ` +
    `The engraved marks on the middle ruler are the class cut points, thirds of suitability among the ${CORTES.n_pasan} provinces that pass the filters: High from ${fmt(CORTES.alta_min)} (${CORTES.n_alta} provinces), Medium from ${fmt(CORTES.media_min)} (${CORTES.n_media}), Low below (${CORTES.n_baja}). ` +
    `The flag rises for the ${cap.length} that fail a no-go filter (${cap.join(", ")}): Discarded, whatever their score. ` +
    `${DATOS.limitadas.join(", ")} would be Medium but is capped at Low because no grid node has the capacity it needs. ` +
    `Tour: all ${N} provinces from highest to lowest suitability. Data: published version ${DATOS.version.slice(0, 8)}; the published suitability matches 0.7 · d + 0.3 · t to within ${DATOS.max_diferencia.toFixed(2)} points (rounding).`,
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="Suitability beam: arrow keys move from province to province, highest suitability first" aria-valuemin="1" aria-valuemax="${N}" aria-valuenow="1" aria-valuetext="${textOf(first)}">${svg}</div>`,
});

const nombre = theme === "light" ? "viga-idoneidad-light.html" : "viga-idoneidad.html";
const MOVIL = `@media (max-width:560px){.iso-plate-corner[data-corner="hint"]{display:none}.iso-plate-corner[data-corner="readout"]{white-space:normal;max-width:calc(100% - 48px);text-align:right}}`;
const html = k
  .pageHtml({ title: "Fig 1 · Suitability", theme, body, script: kitScript() + live, width: 800 })
  .replace('<html lang="es">', '<html lang="en">')
  .replace("</style>", MOVIL + "</style>");
writeFileSync(join(HERE, nombre), html);
console.log("written", nombre);
