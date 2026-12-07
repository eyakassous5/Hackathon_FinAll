import { useLang } from "../i18n.jsx";

export default function KpiCards({ kpis, previous, v2 = false }) {
  const { t, money, pct } = useLang();
  const p = previous || {};

  // Évolution par rapport au mois précédent, ex. "+8 % vs mois préc."
  const variation = (actuel, precedent) => {
    if (!precedent) return "";
    const d = (actuel - precedent) / Math.abs(precedent);
    return t("kpi.vsPrev", { x: (d >= 0 ? "+" : "−") + pct(Math.abs(d)) });
  };

  const cards = [
    [t("kpi.revenus"), money(kpis.revenus_confirmes), variation(kpis.revenus_confirmes, p.revenus_confirmes)],
    [t("kpi.depenses"), money(kpis.depenses_confirmees), variation(kpis.depenses_confirmees, p.depenses_confirmees)],
    [t("kpi.solde"), money(kpis.difference_ventes_depenses ?? kpis.solde_net), t("kpi.marge", { x: pct(kpis.marge_nette) })],
    [t(v2 ? "kpi.encaisses" : "kpi.encaisses.v1"), money(kpis.revenus_encaisses),
      t("kpi.partRevenus", { x: pct(kpis.revenus_confirmes ? kpis.revenus_encaisses / kpis.revenus_confirmes : 0) })],
    ...(v2 ? [
      [t("kpi.decaissements"), money(kpis.depenses_decaissees), t("kpi.decaissementsSub")],
      [t("kpi.creances.v1"), money(kpis.creances), t("kpi.creancesSub.v1")],
      [t("kpi.dettes"), money(kpis.dettes), t("kpi.dettesSub")],
      [t("kpi.unknown"), kpis.paiements_historiques_inconnus, t("kpi.unknownSub")],
    ] : [
      [t("kpi.creances"), money(kpis.creances), t("kpi.creancesSub")],
    ]),
  ];
  return (
    <div className={`kpis${v2 ? " kpis-v2" : ""}`}>
      {cards.map(([label, value, sub]) => (
        <div className="kpi" key={label}>
          <span>{label}</span>
          <b>{value}</b>
          <i>{sub}</i>
        </div>
      ))}
    </div>
  );
}
