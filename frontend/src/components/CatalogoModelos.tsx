import { useEffect, useRef, useState } from "react";
import type { Prediccion } from "../data/prediccion";
import type { EvaluacionModelo, Previsiones } from "../data/previsiones";
import { normalizar, num } from "../format";
import { Barra, Flecha } from "./Piezas";

const ACIERTO_MINIMO = 85;

/** Acierto de cada modelo: el peor de validación y prueba, con una línea en el mínimo exigido (85 %). */
function GraficoAcierto({ filas }: { filas: EvaluacionModelo[] }) {
  const conDato = filas
    .map((f) => {
      const valores = [f.aciertoValidacion, f.aciertoTest].filter((v): v is number => v != null);
      return { f, peor: valores.length ? Math.min(...valores) : null };
    })
    .filter((x): x is { f: EvaluacionModelo; peor: number } => x.peor != null)
    .sort((a, b) => b.peor - a.peor);
  if (!conDato.length) return null;
  const cumplen = conDato.filter((x) => x.peor >= ACIERTO_MINIMO).length;
  return (
    <section className="bloque" aria-labelledby="modelos-acierto">
      <h3 id="modelos-acierto">
        Acierto de cada modelo <span className="h-nota">{cumplen} de {conDato.length} llegan al {ACIERTO_MINIMO} %</span>
      </h3>
      <div className="barras">
        {conDato.map(({ f, peor }) => (
          <Barra key={f.modelo} etiqueta={f.modelo} valor={peor} max={100} texto={`${num(peor, 1)} %`}
            umbral={ACIERTO_MINIMO} etiquetaUmbral={`Mínimo ${ACIERTO_MINIMO} %`}
            nota={f.aciertoValidacion != null && f.aciertoTest != null
              ? `Validación ${num(f.aciertoValidacion, 1)} % · prueba ${num(f.aciertoTest, 1)} %` : undefined} />
        ))}
      </div>
      <p className="dato-linea">Cada barra es el peor de los dos aciertos (validación y prueba); la marca vertical es el mínimo exigido. Los que no llegan se usan como orientativos.</p>
    </section>
  );
}

import { EvaluacionesModelos } from "./EvaluacionesModelos";
import { ComoSeDecide, ImportanciaModelos, ListaFichas, tipoActivo } from "./FichasModelos";

function EscenariosCalculados({ previsiones }: { previsiones: Previsiones }) {
  const escenario = previsiones.escenarioDemanda;
  const socio = previsiones.socioeconomico;
  if (!escenario && !socio) return null;
  return (
    <section className="modelos-escenarios" aria-labelledby="otros-calculos">
      <h3 id="otros-calculos">Cálculos por escenario</h3>
      {escenario && (
        <details className="modelo-fila">
          <summary>Demanda adicional por acceso a la red</summary>
          <div className="modelo-detalle">
            <p className="modelo-formula">Energía anual (TWh) = potencia otorgada (MW) × 8.760 h × factor de utilización ÷ 1.000.000</p>
            {escenario.mwOtorgados !== null && escenario.factor !== null && escenario.twhOtorgados !== null && (
              <p className="modelo-formula">{num(escenario.mwOtorgados)} × 8.760 × {num(escenario.factor, 2)} ÷ 1.000.000 ≈ {num(escenario.twhOtorgados, 1)} TWh/año</p>
            )}
            <p>Supuesto de utilización sobre capacidad otorgada. La cifra se añade a la demanda tendencial en los escenarios.</p>
          </div>
        </details>
      )}
      {socio && (
        <details className="modelo-fila">
          <summary>Empleo e impacto económico</summary>
          <div className="modelo-detalle">
            <p className="modelo-formula">Empleo de operación = plantilla directa + empleo indirecto en proveedores</p>
            {socio.empleoDirecto !== null && socio.empleoIndirecto !== null && (
              <p className="modelo-formula">{num(socio.empleoDirecto, 1)} + {num(socio.empleoIndirecto, 1)} ≈ {num(socio.empleoDirecto + socio.empleoIndirecto, 1)} empleos equivalentes a tiempo completo</p>
            )}
            <p>El impacto indirecto se estima con las tablas input-output del INE y el gasto del escenario.</p>
          </div>
        </details>
      )}
    </section>
  );
}

export function CatalogoModelos({ previsiones, prediccion, cargando, zona, volver }: {
  previsiones: Previsiones | null; prediccion?: Prediccion; cargando: boolean; zona?: string; volver: string;
}) {
  const titulo = useRef<HTMLHeadingElement>(null);
  const [busqueda, setBusqueda] = useState("");
  useEffect(() => { titulo.current?.focus({ preventScroll: true }); }, []);
  const control = previsiones?.control ?? [];
  const fichas = previsiones?.fichas ?? [];
  const tipo = tipoActivo(prediccion);
  const consulta = normalizar(busqueda.trim());
  const coincide = (fila: EvaluacionModelo) => normalizar(fila.modelo).includes(consulta);
  const filas = [...control.filter((f) => coincide(f) && f.modelo.startsWith("Precio de la luz")),
    ...control.filter((f) => coincide(f) && !f.modelo.startsWith("Precio de la luz"))];
  const fichasVisibles = fichas.filter((f) => normalizar(f.nombre).includes(consulta) || f.filas.some((x) => normalizar(x).includes(consulta)));
  const hayFichas = fichas.length > 0;
  const total = hayFichas ? fichas.length : control.length;
  const visibles = hayFichas ? fichasVisibles.length : filas.length;
  return (
    <section className="modelos" aria-labelledby="titulo-modelos">
      <a className="volver" href={volver}><Flecha /> {zona ? `Ficha de ${zona}` : "Todas las provincias"}</a>
      <header className="ficha-cab">
        <h2 id="titulo-modelos" tabIndex={-1} ref={titulo}>Modelos y cálculos</h2>
        <p className="sub">Con qué datos trabaja cada modelo, cómo calcula, con qué acierto y cuánto decide en el mapa.</p>
      </header>
      {cargando && <p role="status">Cargando modelos…</p>}
      {!cargando && !control.length && <p role="status">No hay evaluaciones disponibles para esta versión.</p>}
      {previsiones && hayFichas && <ComoSeDecide tipo={tipo} fichas={fichas} control={control} prediccion={prediccion} />}
      <ImportanciaModelos tipo={tipo} fichas={fichas} />
      {control.length > 0 && <GraficoAcierto filas={control} />}
      {previsiones && total > 0 && (
        <section aria-labelledby="modelos-evaluacion">
          <div className="modelos-controles">
            <h3 id="modelos-evaluacion">{hayFichas ? "Ficha de cada modelo" : "Evaluaciones"} <span>({total})</span></h3>
            <label className="buscador modelos-buscador">
              <span className="sr-only">Buscar modelo</span>
              <input type="search" placeholder="Buscar modelo" value={busqueda}
                onChange={(evento) => setBusqueda(evento.target.value)} />
            </label>
          </div>
          {hayFichas && <p className="dato-linea modelos-ayuda">Abre una fila: pregunta, para qué se usa, datos con su periodo, método, cálculo, evaluación, candidatos probados y limitaciones.</p>}
          {visibles === 0 ? <p role="status">Ningún modelo coincide con «{busqueda}».</p> : hayFichas ? (
            <ListaFichas fichas={fichasVisibles} control={control} previsiones={previsiones} prediccion={prediccion} tipo={tipo} />
          ) : (
            <EvaluacionesModelos filas={filas} previsiones={previsiones} prediccion={prediccion} />
          )}
        </section>
      )}
      {previsiones && <EscenariosCalculados previsiones={previsiones} />}
    </section>
  );
}

