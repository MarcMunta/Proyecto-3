import { useMemo, useState } from "react";
import type { ProvinciaMeta } from "../data/types";
import { rangoVanClasificadas, type ClaseRentabilidad, type Prediccion, type ProvinciaPrediccion } from "../data/prediccion";
import { diaHora, millones, normalizar } from "../format";
import { COLOR_CLASE, nombreClaseDe, ORDEN_CLASE } from "../model/colores";
import { IconoClase } from "./IconoClase";
import { InfoTipo, SelectorTipo } from "./TipoCpd";

interface Props {
  meta: ProvinciaMeta[];
  prediccion: Prediccion;
  onProvincia: (codigo: string) => void;
  onResaltar: (codigo: string | null) => void;
  /** Cambia el tipo de CPD (escala); sin él, no se enseña el selector. */
  onTipo?: (tipo: string) => void;
}

interface Fila {
  meta: ProvinciaMeta;
  d: ProvinciaPrediccion | undefined;
}

const porValor = (a: Fila, b: Fila) =>
  (b.d?.van_eur ?? -Infinity) - (a.d?.van_eur ?? -Infinity) ||
  (b.d?.score ?? -1) - (a.d?.score ?? -1) ||
  a.meta.nombre.localeCompare(b.meta.nombre, "es");

/** Vista nacional: reparto por clase (una barra) y las provincias agrupadas por rentabilidad. */
export function Ranking({ meta, prediccion, onProvincia, onResaltar, onTipo }: Props) {
  const tipoInfo = prediccion.tipos?.find((t) => t.id === prediccion.tipoActivo);
  const [busca, setBusca] = useState("");
  const filas = useMemo(() => meta.map((m) => ({ meta: m, d: prediccion.provincias.get(m.codigo) })), [meta, prediccion]);
  const q = normalizar(busca.trim());
  const coincide = (f: Fila) => !q || normalizar(f.meta.nombre).includes(q) || normalizar(f.meta.capital).includes(q);

  const rango = useMemo(() => rangoVanClasificadas(prediccion), [prediccion]);
  const grupos = ORDEN_CLASE.map((c) => ({ clase: c, filas: filas.filter((f) => f.d?.clase === c).sort(porValor) }));
  const sinDatos = filas.filter((f) => !f.d?.clase).sort((a, b) => a.meta.nombre.localeCompare(b.meta.nombre, "es"));
  const total = filas.length;
  const legado = prediccion.origen === "legado" || prediccion.tipo === "demo";
  const nombreClase = (clase: ClaseRentabilidad) => nombreClaseDe(clase, null, legado);
  const descartes = filas.filter((f) => f.d?.estado === "No viable").length;
  const pendientes = filas.filter((f) => f.d?.estado === "Pendiente de verificar").length;

  const fila = (f: Fila) => (
    <li key={f.meta.codigo}>
      <button
        type="button"
        className="fila"
        onClick={() => onProvincia(f.meta.codigo)}
        onMouseEnter={() => onResaltar(f.meta.codigo)}
        onMouseLeave={() => onResaltar(null)}
        onFocus={() => onResaltar(f.meta.codigo)}
        onBlur={() => onResaltar(null)}
        aria-label={`${f.meta.nombre}: idoneidad ${f.d?.clase ? nombreClase(f.d.clase).toLowerCase() : "sin datos"}${f.d?.van_eur != null ? `, VAN ${millones(f.d.van_eur)}` : ""}${f.d?.estado ? ", " + f.d.estado.toLowerCase() : ""}`}
      >
        <span className="fila-nombre">{f.meta.nombre}</span>
        {f.d?.van_eur != null && <span className="fila-valor">{millones(f.d.van_eur)}</span>}
      </button>
    </li>
  );

  return (
    <section className="ranking" aria-labelledby="r-titulo">
      <header className="ranking-cab">
        <h2 id="r-titulo">Idoneidad de un CPD por provincia</h2>
        <p className="sub">
          {prediccion.tipo === "real"
            ? `Predicción del modelo${prediccion.generado ? ` · ${diaHora(Date.parse(prediccion.generado))}` : ""}`
            : prediccion.tipo === "simulacion"
              ? `Simulación con datos reales${prediccion.actualizado ? ` · actualizados el ${diaHora(Date.parse(prediccion.actualizado))}` : ""}`
              : `Demostración con datos sintéticos · ${prediccion.provincias.size} de ${total} provincias`}
        </p>
        {prediccion.tipos && onTipo && (
          <SelectorTipo tipos={prediccion.tipos} activo={prediccion.tipoActivo} onTipo={onTipo} />
        )}
        {tipoInfo && <InfoTipo tipo={tipoInfo} prediccion={prediccion} />}
        <div className="reparto" role="img" aria-label={`${grupos.map((g) => `${g.filas.length} ${nombreClase(g.clase).toLowerCase()}`).join(", ")}, ${sinDatos.length} sin datos`}>
          {grupos.map((g) =>
            g.filas.length ? <span key={g.clase} style={{ flexGrow: g.filas.length, background: COLOR_CLASE[g.clase] }} /> : null,
          )}
          {sinDatos.length > 0 && <span className="reparto-sin" style={{ flexGrow: sinDatos.length }} />}
        </div>
        <ul className="reparto-ley">
          {grupos.map((g) => (
            <li key={g.clase}>
              <IconoClase clase={g.clase} tam={13} />
              <strong>{g.filas.length}</strong> {nombreClase(g.clase).toLowerCase()}
            </li>
          ))}
          {sinDatos.length > 0 && (
            <li>
              <span className="muestra-rayado" aria-hidden="true" />
              <strong>{sinDatos.length}</strong> sin datos
            </li>
          )}
        </ul>
        {prediccion.tipo !== "real" && (
          <p className="nota-clase">
            {legado
              ? "Las clases son los tercios del VAN simulado. La última clase agrupa descartes de esta copia y casos con VAN ≤ 0."
              : "Las clases son los tercios de la idoneidad del tipo de CPD elegido: para edge y colocation pesa sobre todo la demanda (donde están los clientes, como en la realidad), y para hiperescala y campus de IA la red y la energía. Si la red de la comunidad o los trabajadores de la provincia no llegan, como mucho «baja». «Descartada»: no viable o VAN ≤ 0. Más detalle en «Qué tiene en cuenta»."}
            {rango ? ` VAN de las clasificadas: de ${millones(rango.min)} a ${millones(rango.max)}.` : ""}
          </p>
        )}
        {(pendientes > 0 || descartes > 0) && (
          <p className="nota-clase">
            Verificación territorial · {pendientes} pendientes · {descartes} descartes técnicos
          </p>
        )}
        <label className="buscador">
          <span className="sr-only">Buscar provincia</span>
          <input type="search" value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Buscar provincia" autoComplete="off" spellCheck={false} />
        </label>
      </header>

      {grupos.map((g) => {
        const visibles = g.filas.filter(coincide);
        if (!visibles.length) return null;
        return (
          <section key={g.clase} className="grupo" aria-labelledby={`g-${g.clase}`}>
            <h3 id={`g-${g.clase}`}>
              <IconoClase clase={g.clase as ClaseRentabilidad} tam={15} />
              {nombreClase(g.clase)}
              <span className="grupo-n">{g.filas.length}</span>
            </h3>
            <ol>{visibles.map(fila)}</ol>
          </section>
        );
      })}

      {sinDatos.some(coincide) && (
        <details className="grupo grupo-sin" open={Boolean(q)}>
          <summary>
            <span className="muestra-rayado" aria-hidden="true" />
            Sin datos todavía
            <span className="grupo-n">{sinDatos.length}</span>
          </summary>
          <ol>{sinDatos.filter(coincide).map(fila)}</ol>
        </details>
      )}
      {!filas.some(coincide) && <p className="vacio">Ninguna provincia coincide con «{busca}».</p>}
    </section>
  );
}
