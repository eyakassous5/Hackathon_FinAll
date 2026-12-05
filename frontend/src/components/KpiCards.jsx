import { dt, pct } from "../format.js";

// Évolution par rapport au mois précédent, ex. "+8 % vs mois préc."
function variation(actuel, precedent) {
  if (precedent == null || !precedent) return "";
  const d = (actuel - precedent) / Math.abs(precedent);
  return `${d >= 0 ? "+" : "−"}${Math.abs(Math.round(d * 100))} % vs mois préc.`;
}

export default function KpiCards({ kpis, previous }) {
  const p = previous || {};
  const cards = [
    ["Revenus confirmés", dt(kpis.revenus_confirmes), variation(kpis.revenus_confirmes, p.revenus_confirmes)],
    ["Dépenses confirmées", dt(kpis.depenses_confirmees), variation(kpis.depenses_confirmees, p.depenses_confirmees)],
    ["Solde net enregistré", dt(kpis.solde_net), `Marge ${pct(kpis.marge_nette)}`],
    ["Revenus encaissés", dt(kpis.revenus_encaisses),
      `${pct(kpis.revenus_confirmes ? kpis.revenus_encaisses / kpis.revenus_confirmes : 0)} des revenus`],
    ["Créances à encaisser", dt(kpis.creances), "Paiements partiels ou en attente"],
  ];
  return (
    <div className="kpis">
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
