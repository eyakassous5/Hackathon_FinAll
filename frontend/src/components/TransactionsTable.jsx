import { useState } from "react";
import { dateFr, dt, LIBELLES, moisLong } from "../format.js";

const FILTRES = [["all", "Toutes"], ["Income", "Revenus"], ["Expense", "Dépenses"], ["pending", "À confirmer"]];

export default function TransactionsTable({ rows, period }) {
  const [filtre, setFiltre] = useState("all");
  const visibles = rows.filter((t) =>
    filtre === "all" ? true : filtre === "pending" ? !t.confirmee : t.type === filtre
  );
  return (
    <div>
      <h2>Transactions</h2>
      <p className="sub">
        {visibles.length} transaction{visibles.length > 1 ? "s" : ""} ·{" "}
        {period === "all" ? "toute la période" : moisLong(period)}
      </p>
      <div className="filters">
        {FILTRES.map(([key, label]) => (
          <button key={key} type="button" aria-pressed={filtre === key} onClick={() => setFiltre(key)}>
            {label}
          </button>
        ))}
      </div>
      <div className="scroll tbox">
        <table>
          <thead>
            <tr>
              <th>Date</th><th>Catégorie</th><th className="n">Montant</th>
              <th>Saisie</th><th>Justificatif</th><th>Paiement</th>
            </tr>
          </thead>
          <tbody>
            {visibles.map((t) => (
              <tr key={t.id}>
                <td>{dateFr(t.date)}</td>
                <td>{t.categorie}{!t.confirmee && <span className="pill warn"> à confirmer</span>}</td>
                <td className={`n ${t.type === "Income" ? "pos" : ""}`}>
                  {t.type === "Income" ? "+" : "−"}{dt(t.montant)}
                </td>
                <td>{LIBELLES[t.saisie] || t.saisie}</td>
                <td>{t.justificatif ? "Oui" : "—"}</td>
                <td>{LIBELLES[t.paiement] || t.paiement}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
