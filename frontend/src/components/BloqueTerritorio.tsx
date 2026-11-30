import type { ProvinciaPrediccion } from "../data/prediccion";
import { num } from "../format";

/** Signo explícito para variaciones: «+1,4 %», «−3,1 %». */
function conSigno(valor: number, decimales: number, unidad: string): string {
  const texto = num(Math.abs(valor), decimales);
  return `${valor > 0 ? "+" : valor < 0 ? "−" : ""}${texto} ${unidad}`;
}

/** Población y territorio de la provincia (E2, E3, E4, E10): datos oficiales, no modelados. */
export function BloqueTerritorio({ d }: { d: ProvinciaPrediccion }) {
  const t = d.territorio;
  if (!t) return null;
  return (
    <section className="bloque" aria-labelledby="b-territorio">
      <h3 id="b-territorio">
        Población y territorio <span className="h-nota">INE {t.anio_poblacion ?? "—"} · GISCO 2024 · OpenStreetMap</span>
      </h3>
      <dl className="pares">
        {t.densidad_hab_km2 != null && (
          <div><dt>Densidad</dt><dd>{num(t.densidad_hab_km2, t.densidad_hab_km2 < 100 ? 1 : 0)} hab/km²
            {t.superficie_km2 != null && <span className="h-nota">{num(t.superficie_km2)} km²</span>}</dd></div>
        )}
        {t.poblacion != null && (
          <div><dt>Población {t.anio_poblacion ?? ""}</dt><dd>{num(t.poblacion)}
            {t.variacion_poblacion_10_anios_pct != null && (
              <span className="h-nota">{conSigno(t.variacion_poblacion_10_anios_pct, 1, "%")} en 10 años
                {t.variacion_poblacion_1_anio_pct != null && <> · {conSigno(t.variacion_poblacion_1_anio_pct, 1, "%")} en 1 año</>}</span>
            )}</dd></div>
        )}
        {t.pct_65_mas != null && (
          <div><dt>65 años o más ({t.anio_demografia ?? "—"})</dt><dd>{num(t.pct_65_mas, 1)} %
            <span className="h-nota">
              {t.cambio_pct_65_mas_pp != null && <>{conSigno(t.cambio_pct_65_mas_pp, 1, "puntos")} desde {t.anio_demografia_base}</>}
              {t.edad_media != null && <> · edad media {num(t.edad_media, 1)} años</>}
            </span></dd></div>
        )}
        <div><dt>Subestación de 220-400 kV más cercana</dt><dd>
          {t.dist_subestacion_220_400_km != null ? <>{num(t.dist_subestacion_220_400_km, 1)} km</> : "ninguna en la provincia"}
          <span className="h-nota">
            {t.dist_subestacion_400_km != null ? <>de 400 kV: {num(t.dist_subestacion_400_km, 1)} km</> : "sin subestaciones de 400 kV"}
          </span></dd></div>
      </dl>
      <p className="dato-linea">
        Distancias en línea recta desde la capital (subestaciones de OpenStreetMap dentro de España; las islas, Ceuta y Melilla
        solo cuentan las suyas). Envejecimiento: media de los municipios ponderada por su población (INE, Atlas de
        Distribución de Renta). Superficie: suma de los municipios de Eurostat GISCO. Son datos, no entran en el score.
      </p>
    </section>
  );
}
