import type { ProvinciaPrediccion } from "../data/prediccion";
import { num } from "../format";
import { idiomaActivo, t } from "../i18n";

/** Signo explícito para variaciones: «+1,4 %», «−3,1 %». */
function conSigno(valor: number, decimales: number, unidad: string): string {
  const texto = num(Math.abs(valor), decimales);
  return `${valor > 0 ? "+" : valor < 0 ? "−" : ""}${texto}${unidad === "%" && idiomaActivo() === "en" ? "" : " "}${unidad}`;
}

/** Signo de porcentaje según el idioma: «12 %» en español, «12%» en inglés. */
const pc = () => (idiomaActivo() === "en" ? "%" : " %");

/** Población y territorio de la provincia (E2, E3, E4, E10, E18, E35): datos oficiales, no modelados. */
export function BloqueTerritorio({ d }: { d: ProvinciaPrediccion }) {
  const ter = d.territorio;
  if (!ter) return null;
  return (
    <section className="bloque" aria-labelledby="b-territorio">
      <h3 id="b-territorio">
        {t("Población y territorio", "Population and territory")} <span className="h-nota">INE {ter.anio_poblacion ?? "—"} · GISCO 2024 · OpenStreetMap · Catastro · MITECO</span>
      </h3>
      <dl className="pares">
        {ter.densidad_hab_km2 != null && (
          <div><dt>{t("Densidad", "Density")}</dt><dd>{num(ter.densidad_hab_km2, ter.densidad_hab_km2 < 100 ? 1 : 0)} {t("hab/km²", "inhabitants/km²")}
            {ter.superficie_km2 != null && <span className="h-nota">{num(ter.superficie_km2)} km²</span>}</dd></div>
        )}
        {ter.poblacion != null && (
          <div><dt>{t("Población", "Population")} {ter.anio_poblacion ?? ""}</dt><dd>{num(ter.poblacion)}
            {ter.variacion_poblacion_10_anios_pct != null && (
              <span className="h-nota">{conSigno(ter.variacion_poblacion_10_anios_pct, 1, "%")} {t("en 10 años", "in 10 years")}
                {ter.variacion_poblacion_1_anio_pct != null && <> · {conSigno(ter.variacion_poblacion_1_anio_pct, 1, "%")} {t("en 1 año", "in 1 year")}</>}</span>
            )}</dd></div>
        )}
        {ter.pct_65_mas != null && (
          <div><dt>{t("65 años o más", "Aged 65 or over")} ({ter.anio_demografia ?? "—"})</dt><dd>{num(ter.pct_65_mas, 1)}{pc()}
            <span className="h-nota">
              {ter.cambio_pct_65_mas_pp != null && <>{conSigno(ter.cambio_pct_65_mas_pp, 1, t("puntos", "points"))} {t("desde", "since")} {ter.anio_demografia_base}</>}
              {ter.edad_media != null && <> · {t("edad media", "average age")} {num(ter.edad_media, 1)} {t("años", "years")}</>}
            </span></dd></div>
        )}
        {ter.solares_1_ha_o_mas != null && (
          <div><dt>{t("Solares de 1 ha o más", "Plots of 1 ha or more")} (Catastro {ter.anio_catastro ?? ""})</dt><dd>{num(ter.solares_1_ha_o_mas)}
            <span className="h-nota">
              {ter.solares_01_a_1_ha != null && <>{num(ter.solares_01_a_1_ha)} {t("de 0,1 a 1 ha", "from 0.1 to 1 ha")}</>}
              {ter.superficie_solares_ha != null && <> · {num(ter.superficie_solares_ha)} {t("ha de suelo urbano sin edificar", "ha of unbuilt urban land")}</>}
            </span></dd></div>
        )}
        {ter.inmuebles_industriales != null && (
          <div><dt>{t("Inmuebles industriales", "Industrial properties")}</dt><dd>{num(ter.inmuebles_industriales)}
            {ter.valor_catastral_medio_industrial_eur != null && (
              <span className="h-nota">{t("valor catastral medio", "average cadastral value")} {num(ter.valor_catastral_medio_industrial_eur / 1000)} {t("mil €", "thousand €")}</span>
            )}</dd></div>
        )}
        {(ter.pct_masas_superficiales_buen_estado != null || ter.pct_masas_subterraneas_buen_estado != null) && (
          <div><dt>{t("Masas de agua en buen estado (planes 2022-2027)", "Water bodies in good status (2022-2027 plans)")}</dt><dd>
            {ter.pct_masas_superficiales_buen_estado != null
              ? <>{num(ter.pct_masas_superficiales_buen_estado, 0)}{pc()} {t("de las superficiales", "of the surface ones")}</>
              : t("sin masas superficiales evaluadas", "no surface water bodies assessed")}
            <span className="h-nota">
              {ter.masas_superficiales != null && ter.masas_superficiales_buen_estado != null &&
                <>{num(ter.masas_superficiales_buen_estado)} {t("de", "of")} {num(ter.masas_superficiales)} {t("ríos, lagos y aguas costeras", "rivers, lakes and coastal waters")}</>}
              {ter.pct_masas_subterraneas_buen_estado != null && ter.masas_subterraneas != null &&
                ter.masas_subterraneas_buen_estado != null && (
                <> · {t("subterráneas", "groundwater")}: {num(ter.pct_masas_subterraneas_buen_estado, 0)}{pc()}
                  ({num(ter.masas_subterraneas_buen_estado)} {t("de", "of")} {num(ter.masas_subterraneas)})</>
              )}
            </span></dd></div>
        )}
        <div><dt>{t("Subestación de 220-400 kV más cercana", "Nearest 220-400 kV substation")}</dt><dd>
          {ter.dist_subestacion_220_400_km != null ? <>{num(ter.dist_subestacion_220_400_km, 1)} km</> : t("ninguna en la provincia", "none in the province")}
          <span className="h-nota">
            {ter.dist_subestacion_400_km != null ? <>{t("de 400 kV", "400 kV")}: {num(ter.dist_subestacion_400_km, 1)} km</> : t("sin subestaciones de 400 kV", "no 400 kV substations")}
          </span></dd></div>
      </dl>
      <p className="dato-linea">
        {t("Distancias en línea recta desde la capital (subestaciones de OpenStreetMap dentro de España; las islas, Ceuta y Melilla solo cuentan las suyas). Envejecimiento: media de los municipios ponderada por su población (INE, Atlas de Distribución de Renta). Superficie: suma de los municipios de Eurostat GISCO. Solares e inmuebles industriales: estadística del Catastro por municipio (sin País Vasco ni Navarra, que tienen catastro foral). Masas de agua: estado global de los planes hidrológicos 2022-2027 (MITECO, CC BY 4.0); cada masa cuenta en todas las provincias que toca y las que no tienen evaluación no entran en el porcentaje. Son datos, no entran en el score.",
          "Straight-line distances from the provincial capital (OpenStreetMap substations within Spain; the islands, Ceuta and Melilla count only their own). Ageing: average of the municipalities weighted by their population (INE, Atlas de Distribución de Renta). Area: sum of the Eurostat GISCO municipalities. Plots and industrial properties: Catastro statistics by municipality (excluding País Vasco and Navarra, which have their own regional land registry). Water bodies: overall status in the 2022-2027 river basin plans (MITECO, CC BY 4.0); each body counts in every province it touches, and those without an assessment are left out of the percentage. These are data and do not enter the score.")}
      </p>
    </section>
  );
}
