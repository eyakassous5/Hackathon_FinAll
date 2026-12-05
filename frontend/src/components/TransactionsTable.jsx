import { useState } from "react";
import { useLang } from "../i18n.jsx";

const CLES_FILTRES = ["all", "Income", "Expense", "pending"];

export default function TransactionsTable({ rows, period }) {
  const { t, money, lib, dateFr, num, moisLong } = useLang();
  const [filtre, setFiltre] = useState("all");
  const libellesFiltres = t("tx.f");
  const h = t("tx.h");
  const visibles = rows.filter((x) =>
    filtre === "all" ? true : filtre === "pending" ? !x.confirmee : x.type === filtre
  );
  return (
    <div>
      <h2>{t("tx.title")}</h2>
      <p className="sub">
        {t("tx.count", { n: num(visibles.length), p: period === "all" ? t("app.periodAll") : moisLong(period) })}
      </p>
      <div className="filters">
        {CLES_FILTRES.map((key, i) => (
          <button key={key} type="button" aria-pressed={filtre === key} onClick={() => setFiltre(key)}>
            {libellesFiltres[i]}
          </button>
        ))}
      </div>
      <div className="scroll tbox">
        <table>
          <thead>
            <tr>{h.map((label, i) => <th key={label} className={i === 2 ? "n" : ""}>{label}</th>)}</tr>
          </thead>
          <tbody>
            {visibles.map((x) => (
              <tr key={x.id}>
                <td>{dateFr(x.date)}</td>
                <td>{lib(x.categorie)}{!x.confirmee && <span className="pill warn"> {t("tx.pending")}</span>}</td>
                <td className={`n ${x.type === "Income" ? "pos" : ""}`}>
                  {money(x.montant, x.type === "Income" ? "+" : "−")}
                </td>
                <td>{lib(x.saisie)}</td>
                <td>{x.justificatif ? t("tx.yes") : "—"}</td>
                <td>{lib(x.paiement)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
