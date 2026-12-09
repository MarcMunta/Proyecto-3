import { useRef, type KeyboardEvent } from "react";
import type { Prediccion, ProvinciaPrediccion, TipoCpd } from "../data/prediccion";
import { millones, num } from "../format";
import { t, td } from "../i18n";
import { NOMBRE_CLASE } from "../model/colores";
import { moverCiclico } from "./listas";
import { Comparativa } from "./Piezas";

/** Nombre legible de cada bloque del score (claves de pesos en settings.yaml). */
export const NOMBRE_BLOQUE: Record<string, string> = {
  get energia() { return t("Energía", "Energy"); },
  get agua_refrigeracion() { return t("Agua y refrigeración", "Water and cooling"); },
  get conectividad() { return t("Conectividad", "Connectivity"); },
  get riesgos_naturales() { return t("Riesgos naturales", "Natural risks"); },
  get suelo_regulatorio() { return t("Suelo y regulación", "Land and regulation"); },
  get costes() { return t("Costes", "Costs"); },
  get mercado_talento() { return t("Mercado y mano de obra", "Market and workforce"); },
  get impacto() { return t("Impacto", "Impact"); },
};

/** Botones para elegir el tipo de CPD (escala). Cambian el mapa, la lista y la ficha. */
export function SelectorTipo({ tipos, activo, onTipo, compacto = false }: {
  tipos: TipoCpd[]; activo: string | null | undefined; onTipo: (tipo: string) => void; compacto?: boolean;
}) {
  const botones = useRef<(HTMLButtonElement | null)[]>([]);
  const indice = tipos.findIndex((x) => x.id === activo);
  /** Flechas: pasan al tipo siguiente o anterior (dando la vuelta) y lo eligen, como un grupo de radio nativo. */
  const tecla = (e: KeyboardEvent<HTMLDivElement>) => {
    const nuevo = moverCiclico(indice, tipos.length, e.key);
    if (nuevo == null) return;
    e.preventDefault();
    onTipo(tipos[nuevo]!.id);
    botones.current[nuevo]?.focus();
  };
  return (
    <div className={`tipo-cpd${compacto ? " tipo-cpd-compacto" : ""}`} role="radiogroup" aria-label={t("Tipo de CPD", "Data-centre type")}>
      <span className="tipo-cpd-et">{t("Tipo de CPD", "Data-centre type")}</span>
      <div className="tipo-cpd-botones" onKeyDown={tecla}>
        {tipos.map((x, i) => (
          <button key={x.id} ref={(el) => { botones.current[i] = el; }} type="button" role="radio" aria-checked={x.id === activo}
            tabIndex={i === Math.max(indice, 0) ? 0 : -1}
            className={x.id === activo ? "activo" : undefined} onClick={() => onTipo(x.id)}>
            {td(x.nombre)}
            {x.potencia_ti_mw != null && <small>{num(x.potencia_ti_mw)} MW</small>}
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
        <span>{t("Qué tiene en cuenta un CPD", "What a data centre of type")} <strong>{td(tipo.nombre)}</strong>{t("", " takes into account")}</span>
        <small>{rentables} {t("de", "of")} {filas.length} {t("provincias aptas", "suitable provinces")} · {descartes} {t("descartes técnicos", "technical rejections")}</small>
      </summary>
      <div className="tipo-info-cuerpo">
        <p className="sub">{td(tipo.descripcion)}</p>
        <dl className="pares">
          {tipo.potencia_ti_mw != null && <div><dt>{t("Potencia de TI", "IT power")}</dt><dd>{num(tipo.potencia_ti_mw)} MW</dd></div>}
          {tipo.inversion_eur != null && <div><dt>{t("Inversión", "Investment")}</dt><dd>{millones(tipo.inversion_eur)}</dd></div>}
          {tipo.personal != null && <div><dt>{t("Personal fijo", "Permanent staff")}</dt><dd>{num(tipo.personal)} {t("personas", "people")}</dd></div>}
          {tipo.trabajadores_obra_pico != null && <div><dt>{t("Obra (pico)", "Construction (peak)")}</dt><dd>{num(tipo.trabajadores_obra_pico)} {t("trabajadores", "workers")}</dd></div>}
          {tipo.latencia_max_ms != null && <div><dt>{t("Latencia máxima", "Maximum latency")}</dt><dd>{num(tipo.latencia_max_ms)} ms</dd></div>}
          {tipo.racks != null && tipo.densidad_kw_rack != null && (
            <div><dt>Racks</dt><dd>{num(tipo.racks)}<span className="h-nota">{t("a", "at")} {num(tipo.densidad_kw_rack, 1)} {t("kW por rack", "kW per rack")}</span></dd></div>
          )}
          {tipo.superficie_sala_m2 != null && tipo.m2_sala_por_rack != null && (
            <div><dt>{t("Sala de TI", "IT room")}</dt><dd>{num(tipo.superficie_sala_m2)} m²<span className="h-nota">{num(tipo.m2_sala_por_rack, 1)} {t("m² por rack con pasillos", "m² per rack including aisles")}</span></dd></div>
          )}
        </dl>
        {tipo.racks != null && (
          <p className="dato-linea">
            {t("Racks = potencia de TI ÷ potencia media por rack", "Racks = IT power ÷ average power per rack")} ({tipo.densidad_kw_rack != null && tipo.densidad_kw_rack >= 50
              ? t("rack de IA de unos 120 kW, documentación de NVIDIA DGX GB200", "AI rack of about 120 kW, NVIDIA DGX GB200 documentation")
              : t("media de 7,5 kW, Uptime Institute 2025", "average of 7.5 kW, Uptime Institute 2025")}){t("; sala = racks × m² por rack (supuesto a calibrar). El número de servidores, el almacenamiento, la capacidad de proceso y el tráfico dependen del hardware del cliente y no se estiman.",
              "; room = racks × m² per rack (assumption to calibrate). The number of servers, the storage, the processing capacity and the traffic depend on the customer's hardware and are not estimated.")}
          </p>
        )}
        <h4 className="datos-h4">{t("Cómo se ordena", "How they are ranked")}</h4>
        <p className="dato-linea">
          {tipo.peso_demanda
            ? <>{t("Idoneidad", "Suitability")} = <strong>{num(tipo.peso_demanda * 100)} %</strong> {t("demanda (población de la provincia) +", "demand (population of the province) +")} <strong>{num((1 - tipo.peso_demanda) * 100)} %</strong> {t("viabilidad técnica. La demanda es lo que mejor explica dónde hay centros de datos hoy.", "technical score. Demand is what best explains where data centres are today.")}</>
            : tipo.peso_red_otorgada
              ? <>{t("Idoneidad", "Suitability")} = <strong>{num(tipo.peso_red_otorgada * 100)} %</strong> {t("red ya otorgada a grandes consumos en la provincia (nudos de REE asignados a cada provincia; donde los campus están reservando la red) +", "grid capacity already granted to large loads in the province (REE nodes assigned to each province; where campuses are reserving grid capacity) +")} <strong>{num((1 - tipo.peso_red_otorgada) * 100)} %</strong> {t("viabilidad técnica (red libre, energía, agua, suelo y riesgos).", "technical score (free grid capacity, energy, water, land and risks).")}</>
              : <>{t("Idoneidad = viabilidad técnica (red, energía, agua, suelo y riesgos). Un campus de este tamaño no busca clientes cerca: busca red y energía.", "Suitability = technical score (grid, energy, water, land and risks). A campus of this size does not look for customers nearby: it looks for grid capacity and energy.")}</>}
          {" "}{t("Descartada si no es viable o pierde dinero; como mucho «baja» si no llega la red o la mano de obra.", "Discarded if not viable or loss-making; “low” at best if the grid or the workforce fall short.")}
        </p>
        {tipo.validacion?.spearman_idoneidad != null && (
          <p className="dato-linea">
            {t("Contraste con la realidad: correlación con los", "Check against reality: correlation with the")} <strong>{num(tipo.cpd_existentes_total ?? 0)}</strong> {t("CPD que existen hoy", "data centres that exist today")}
            (PeeringDB) {t("de", "is")} <strong>{num(tipo.validacion.spearman_idoneidad, 2)}</strong>
            {tipo.validacion.spearman_solo_tecnica != null && <> ({t("solo con la viabilidad técnica:", "with the technical score alone:")} {num(tipo.validacion.spearman_solo_tecnica, 2)})</>}.
            {" "}{t("1 sería coincidir del todo; 0, no tener relación.", "1 would be a perfect match; 0, no relationship.")}
            {!tipo.peso_demanda && ` ${t("Los CPD de hoy son casi todos colocation en ciudades; un campus de este tamaño va donde hay red, energía y suelo, así que esta cifra no mide su acierto: la referencia son los grandes proyectos anunciados (Aragón y Badajoz, con los que se fijó el peso de la red otorgada, y Toledo, Guadalajara y Ciudad Real, que sirven de comprobación fuera de muestra).",
              "Today's data centres are almost all colocation in cities; a campus of this size goes where there is grid capacity, energy and land, so this figure does not measure its accuracy: the reference is the large announced projects (Aragón and Badajoz, with which the weight of granted grid capacity was set, and Toledo, Guadalajara and Ciudad Real, which serve as an out-of-sample check).")}`}
          </p>
        )}
        {tipo.proyectos_anunciados && tipo.proyectos_anunciados.length > 0 && !tipo.peso_demanda && (
          <>
            <h4 className="datos-h4">{t("Contraste con grandes campus anunciados", "Check against large announced campuses")}</h4>
            <ul className="tipo-modelos">
              {tipo.proyectos_anunciados.map((p) => (
                <li key={p.provincia}>
                  <strong>{p.provincia}</strong>: {t("puesto", "rank")} {num(p.puesto)} {t("de", "of")} 52{p.clase ? ` (${p.clase === "no_rentable" ? t("descartada", "discarded") : ((NOMBRE_CLASE as Record<string, string>)[p.clase]?.toLowerCase() ?? p.clase)})` : ""} · {td(p.proyectos)}
                </li>
              ))}
            </ul>
          </>
        )}
        <h4 className="datos-h4">{t("Peso de cada bloque en la viabilidad técnica", "Weight of each block in the technical score")}</h4>
        <Comparativa items={pesos.map(([bloque, peso]) => ({ etiqueta: NOMBRE_BLOQUE[bloque] ?? bloque, valor: peso * 100 }))}
          unidad="%" />
        <h4 className="datos-h4">{t("Modelos activos", "Active models")}</h4>
        <ul className="tipo-modelos">
          {tipo.modelos.map((m) => <li key={m.id}>{td(m.nombre)}</li>)}
        </ul>
        <p className="dato-linea">
          {t("Mismo coste por MW y mismo alquiler por kW que el CPD de referencia: cambian la escala, la latencia exigida, el personal, la obra y los pesos. Son supuestos a calibrar.",
            "Same cost per MW and same rent per kW as the reference data centre: what changes is the scale, the required latency, the staff, the construction and the weights. These are assumptions to calibrate.")}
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
        {t("Mano de obra", "Workforce")} <span className="h-nota">{t("paro", "unemployment")} {m.paro_desde ?? "—"} {t("a", "to")} {m.paro_hasta ?? "—"} · {t("estudios", "education")} {m.anio_estudios ?? "—"}</span>
      </h3>
      {necesarios != null && disponibles != null && (
        <>
          <Comparativa items={[
            { etiqueta: t(`Obra de un CPD ${tipo?.nombre ?? ""} (pico)`, `Construction of a ${tipo?.nombre ? td(tipo.nombre) + " " : ""}data centre (peak)`).trim(), valor: necesarios },
            { etiqueta: t("Parados en construcción e industria", "Unemployed in construction and industry"), valor: disponibles },
          ]} unidad={t("personas", "people")} />
          <p className={corta ? "aviso-verificacion" : "dato-linea"}>
            {corta
              ? <>{t("Solo hay", "There are only")} <strong>{num(disponibles)}</strong> {t("parados para", "unemployed for")} <strong>{num(necesarios)}</strong> {t("puestos en el pico de la obra: habrá que traer trabajadores de fuera.", "jobs at the peak of construction: workers will have to be brought in from outside.")}</>
              : <>{t("La provincia tiene", "The province has")} <strong>{num(cobertura, 1)}</strong> {t("veces los trabajadores que pide la obra en su pico.", "times the workers that construction needs at its peak.")}</>}
          </p>
        </>
      )}
      <dl className="pares">
        {m.pct_estudios_superiores_15_mas != null && (
          <div><dt>{t("Con estudios superiores", "With higher education")}</dt><dd>{num(m.pct_estudios_superiores_15_mas, 1)} % ({num(m.estudios_superiores_15_mas)} {t("personas", "people")})</dd></div>
        )}
        {tipo?.personal != null && <div><dt>{t("Personal fijo que necesita", "Permanent staff needed")}</dt><dd>{num(tipo.personal)} {t("personas", "people")}</dd></div>}
        {m.paro_servicios != null && <div><dt>{t("Parados en servicios", "Unemployed in services")}</dt><dd>{num(m.paro_servicios)}</dd></div>}
      </dl>
      <p className="dato-linea">
        {t("Fuentes: SEPE (paro registrado por sector, media de 12 meses; «<5» cuenta como 0) e INE (población de 15 años o más por nivel de estudios). Los trabajadores de la obra son un supuesto a calibrar.",
          "Sources: SEPE (registered unemployment by sector, 12-month average; “<5” counts as 0) and INE (population aged 15 or over by level of education). The construction workers are an assumption to calibrate.")}
      </p>
    </section>
  );
}
