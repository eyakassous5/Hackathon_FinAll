import { useLang } from "../i18n.jsx";

// Indicateurs que regardera une institution financière (passeport financier)
export default function Reliability({ kpis, sources, nbMois }) {
  const { t, pct, lib, num } = useLang();
  const saisie = Object.entries(sources)
    .sort((a, b) => b[1] - a[1])
    .map(([s, part]) => `${lib(s)} ${pct(part)}`)
    .join(" · ");
  const lignes = [
    [t("rel.hist"), t("rel.histVal", { n: num(nbMois) }), t("rel.histSub")],
    [t("rel.conf"), pct(kpis.taux_confirmation), t("rel.confSub", { n: num(kpis.nb_transactions) })],
    [t("rel.doc"), pct(kpis.taux_justificatif), t("rel.docSub")],
    [t("rel.src"), saisie, t("rel.srcSub")],
  ];
  return (
    <div>
      <h2>{t("rel.title")}</h2>
      <p className="sub">{t("rel.sub")}</p>
      <div className="rel">
        {lignes.map(([label, value, sub]) => (
          <div key={label}>
            <span>{label}<small>{sub}</small></span>
            <b>{value}</b>
          </div>
        ))}
      </div>
    </div>
  );
}
