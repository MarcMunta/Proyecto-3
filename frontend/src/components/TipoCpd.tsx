import type { Prediccion, ProvinciaPrediccion, TipoCpd } from "../data/prediccion";
import { millones, num } from "../format";
import { Comparativa } from "./Piezas";

/** Nombre legible de cada bloque del score (claves de pesos en settings.yaml). */
export const NOMBRE_BLOQUE: Record<string, string> = {
  energia: "Energía",
  agua_refrigeracion: "Agua y refrigeración",
  conectividad: "Conectividad",
  riesgos_naturales: "Riesgos naturales",
  suelo_regulatorio: "Suelo y regulación",
  costes: "Costes",
  mercado_talento: "Mercado y mano de obra",
  impacto: "Impacto",
};

/** Botones para elegir el tipo de CPD (escala). Cambian el mapa, la lista y la ficha. */
export function SelectorTipo({ tipos, activo, onTipo, compacto = false }: {
  tipos: TipoCpd[]; activo: string | null | undefined; onTipo: (tipo: string) => void; compacto?: boolean;
}) {
  return (
    <div className={`tipo-cpd${compacto ? " tipo-cpd-compacto" : ""}`} role="radiogroup" aria-label="Tipo de CPD">
      <span className="tipo-cpd-et">Tipo de CPD</span>
      <div className="tipo-cpd-botones">
        {tipos.map((t) => (
          <button key={t.id} type="button" role="radio" aria-checked={t.id === activo}
            className={t.id === activo ? "activo" : undefined} onClick={() => onTipo(t.id)}>
            {t.nombre}
            {t.potencia_ti_mw != null && <small>{num(t.potencia_ti_mw)} MW</small>}
          </button>
        ))}
      </div>
    </div>
  );
}

/** Qué supone el tipo elegido y qué tiene en cuenta: supuestos, peso de cada bloque y modelos activos. */
export function InfoTipo({ tipo, prediccion }: { tipo: TipoCpd; prediccion: Prediccion }) {
  const filas = [...prediccion.provincias.values()];
  const rentables = filas.filter((d) => d.clase && d.clase !== "no_rentable").length;
  const descartes = filas.filter((d) => d.estado === "No viable").length;
  const pesos = Object.entries(tipo.pesos).sort((a, b) => b[1] - a[1]);
  return (
    <details className="tipo-info">
      <summary>
        <span>Qué tiene en cuenta un CPD <strong>{tipo.nombre}</strong></span>
        <small>{rentables} de {filas.length} provincias aptas · {descartes} descartes técnicos</small>
      </summary>
      <div className="tipo-info-cuerpo">
        <p className="sub">{tipo.descripcion}</p>
        <dl className="pares">
          {tipo.potencia_ti_mw != null && <div><dt>Potencia de TI</dt><dd>{num(tipo.potencia_ti_mw)} MW</dd></div>}
          {tipo.inversion_eur != null && <div><dt>Inversión</dt><dd>{millones(tipo.inversion_eur)}</dd></div>}
          {tipo.personal != null && <div><dt>Personal fijo</dt><dd>{num(tipo.personal)} personas</dd></div>}
          {tipo.trabajadores_obra_pico != null && <div><dt>Obra (pico)</dt><dd>{num(tipo.trabajadores_obra_pico)} trabajadores</dd></div>}
          {tipo.latencia_max_ms != null && <div><dt>Latencia máxima</dt><dd>{num(tipo.latencia_max_ms)} ms</dd></div>}
          {tipo.racks != null && tipo.densidad_kw_rack != null && (
            <div><dt>Racks</dt><dd>{num(tipo.racks)}<span className="h-nota">a {num(tipo.densidad_kw_rack, 1)} kW por rack</span></dd></div>
          )}
          {tipo.superficie_sala_m2 != null && tipo.m2_sala_por_rack != null && (
            <div><dt>Sala de TI</dt><dd>{num(tipo.superficie_sala_m2)} m²<span className="h-nota">{num(tipo.m2_sala_por_rack, 1)} m² por rack con pasillos</span></dd></div>
          )}
        </dl>
        {tipo.racks != null && (
          <p className="dato-linea">
            Racks = potencia de TI ÷ potencia media por rack ({tipo.densidad_kw_rack != null && tipo.densidad_kw_rack >= 50
              ? "rack de IA de unos 120 kW, documentación de NVIDIA DGX GB200"
              : "media de 7,5 kW, Uptime Institute 2025"}); sala = racks × m² por rack (supuesto a calibrar). El número de
            servidores, el almacenamiento, la capacidad de proceso y el tráfico dependen del hardware del cliente y no se estiman.
          </p>
        )}
        <h4 className="datos-h4">Cómo se ordena</h4>
        <p className="dato-linea">
          {tipo.peso_demanda
            ? <>Idoneidad = <strong>{num(tipo.peso_demanda * 100)} %</strong> demanda (población de la provincia) + <strong>{num((1 - tipo.peso_demanda) * 100)} %</strong> viabilidad técnica. La demanda es lo que mejor explica dónde hay centros de datos hoy.</>
            : tipo.peso_red_otorgada
              ? <>Idoneidad = <strong>{num(tipo.peso_red_otorgada * 100)} %</strong> red ya otorgada a grandes consumos en la provincia (nudos de REE asignados a cada provincia; donde los campus están reservando la red) + <strong>{num((1 - tipo.peso_red_otorgada) * 100)} %</strong> viabilidad técnica (red libre, energía, agua, suelo y riesgos).</>
              : <>Idoneidad = viabilidad técnica (red, energía, agua, suelo y riesgos). Un campus de este tamaño no busca clientes cerca: busca red y energía.</>}
          {" "}Descartada si no es viable o pierde dinero; como mucho «baja» si no llega la red o la mano de obra.
        </p>
        {tipo.validacion?.spearman_idoneidad != null && (
          <p className="dato-linea">
            Contraste con la realidad: correlación con los <strong>{num(tipo.cpd_existentes_total ?? 0)}</strong> CPD que existen hoy
            (PeeringDB) de <strong>{num(tipo.validacion.spearman_idoneidad, 2)}</strong>
            {tipo.validacion.spearman_solo_tecnica != null && <> (solo con la viabilidad técnica: {num(tipo.validacion.spearman_solo_tecnica, 2)})</>}.
            {" "}1 sería coincidir del todo; 0, no tener relación.
            {!tipo.peso_demanda && " Los CPD de hoy son casi todos colocation en ciudades; un campus de este tamaño va donde hay red, energía y suelo, así que esta cifra no mide su acierto: la referencia son los grandes proyectos anunciados (Aragón y Badajoz, con los que se fijó el peso de la red otorgada, y Toledo, Guadalajara y Ciudad Real, que sirven de comprobación fuera de muestra)."}
          </p>
        )}
        {tipo.proyectos_anunciados && tipo.proyectos_anunciados.length > 0 && !tipo.peso_demanda && (
          <>
            <h4 className="datos-h4">Contraste con grandes campus anunciados</h4>
            <ul className="tipo-modelos">
              {tipo.proyectos_anunciados.map((p) => (
                <li key={p.provincia}>
                  <strong>{p.provincia}</strong>: puesto {num(p.puesto)} de 52{p.clase ? ` (${p.clase === "no_rentable" ? "descartada" : p.clase})` : ""} · {p.proyectos}
                </li>
              ))}
            </ul>
          </>
        )}
        <h4 className="datos-h4">Peso de cada bloque en la viabilidad técnica</h4>
        <Comparativa items={pesos.map(([bloque, peso]) => ({ etiqueta: NOMBRE_BLOQUE[bloque] ?? bloque, valor: peso * 100 }))}
          unidad="%" />
        <h4 className="datos-h4">Modelos activos</h4>
        <ul className="tipo-modelos">
          {tipo.modelos.map((m) => <li key={m.id}>{m.nombre}</li>)}
        </ul>
        <p className="dato-linea">
          Mismo coste por MW y mismo alquiler por kW que el CPD de referencia: cambian la escala, la latencia exigida, el
          personal, la obra y los pesos. Son supuestos a calibrar.
        </p>
      </div>
    </details>
  );
}

/** Mano de obra de la provincia para el tipo elegido: obra (construcción e industria) y operación (estudios superiores). */
export function BloqueManoObra({ d, tipo }: { d: ProvinciaPrediccion; tipo: TipoCpd | undefined }) {
  const m = d.mano_obra;
  if (!m) return null;
  const necesarios = d.trabajadores_obra_pico ?? tipo?.trabajadores_obra_pico ?? null;
  const disponibles = d.parados_construccion_industria
    ?? (m.paro_construccion != null || m.paro_industria != null ? (m.paro_construccion ?? 0) + (m.paro_industria ?? 0) : null);
  const cobertura = d.cobertura_mano_obra_obra ?? (necesarios && disponibles != null ? disponibles / necesarios : null);
  const corta = cobertura != null && cobertura < 1;
  return (
    <section className="bloque" aria-labelledby="b-mano-obra">
      <h3 id="b-mano-obra">
        Mano de obra <span className="h-nota">paro {m.paro_desde ?? "—"} a {m.paro_hasta ?? "—"} · estudios {m.anio_estudios ?? "—"}</span>
      </h3>
      {necesarios != null && disponibles != null && (
        <>
          <Comparativa items={[
            { etiqueta: `Obra de un CPD ${tipo?.nombre ?? ""} (pico)`.trim(), valor: necesarios },
            { etiqueta: "Parados en construcción e industria", valor: disponibles },
          ]} unidad="personas" />
          <p className={corta ? "aviso-verificacion" : "dato-linea"}>
            {corta
              ? <>Solo hay <strong>{num(disponibles)}</strong> parados para <strong>{num(necesarios)}</strong> puestos en el pico de la obra: habrá que traer trabajadores de fuera.</>
              : <>La provincia tiene <strong>{num(cobertura, 1)}</strong> veces los trabajadores que pide la obra en su pico.</>}
          </p>
        </>
      )}
      <dl className="pares">
        {m.pct_estudios_superiores_15_mas != null && (
          <div><dt>Con estudios superiores</dt><dd>{num(m.pct_estudios_superiores_15_mas, 1)} % ({num(m.estudios_superiores_15_mas)} personas)</dd></div>
        )}
        {tipo?.personal != null && <div><dt>Personal fijo que necesita</dt><dd>{num(tipo.personal)} personas</dd></div>}
        {m.paro_servicios != null && <div><dt>Parados en servicios</dt><dd>{num(m.paro_servicios)}</dd></div>}
      </dl>
      <p className="dato-linea">
        Fuentes: SEPE (paro registrado por sector, media de 12 meses; «&lt;5» cuenta como 0) e INE (población de 15 años o más
        por nivel de estudios). Los trabajadores de la obra son un supuesto a calibrar.
      </p>
    </section>
  );
}
