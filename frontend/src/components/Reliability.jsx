import { LIBELLES, pct } from "../format.js";

// Indicateurs que regardera une institution financière (passeport financier)
export default function Reliability({ kpis, sources, nbMois }) {
  const saisie = Object.entries(sources)
    .sort((a, b) => b[1] - a[1])
    .map(([s, part]) => `${LIBELLES[s] || s} ${pct(part)}`)
    .join(" · ");
  const lignes = [
    ["Historique", `${nbMois} mois`, "Mois avec des opérations enregistrées"],
    ["Transactions confirmées", pct(kpis.taux_confirmation), `${kpis.nb_transactions} transactions sur la période`],
    ["Avec justificatif", pct(kpis.taux_justificatif), "Facture, reçu ou photo rattachés"],
    ["Mode de saisie", saisie, "Part des saisies par canal"],
  ];
  return (
    <div>
      <h2>Fiabilité du profil</h2>
      <p className="sub">Ce qu'une institution regardera dans le passeport financier.</p>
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
