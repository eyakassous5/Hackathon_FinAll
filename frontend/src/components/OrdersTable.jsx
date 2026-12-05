import { useLang } from "../i18n.jsx";

export default function OrdersTable({ orders }) {
  const { t, money, pct, lib, dateFr, num } = useLang();
  const h = t("ord.h");
  // 5 -> "CMD-005" (identifiant entier de la base, affiché lisiblement)
  const numero = (id) =>
    typeof id === "number" ? t("ord.num", { n: num(String(id).padStart(3, "0")) }) : id;
  const NUMERIQUES = new Set([3, 4, 5, 6, 7]);

  return (
    <div>
      <h2>{t("ord.title")}</h2>
      <p className="sub">{t("ord.sub")}</p>
      <div className="scroll">
        <table>
          <thead>
            <tr>{h.map((label, i) => <th key={label} className={NUMERIQUES.has(i) ? "n" : ""}>{label}</th>)}</tr>
          </thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.commande_id}>
                <td>{numero(o.commande_id)}</td>
                <td>{lib(o.client)}</td>
                <td>{dateFr(o.livraison_prevue)}</td>
                <td className="n">{money(o.montant)}</td>
                <td className="n">{money(o.avance_client)}</td>
                <td className="n">{money(o.cout)}{o.cout_estime && <small> {t("ord.est")}</small>}</td>
                <td className="n pos">{money(o.marge)} <small>({pct(o.marge_pct)})</small></td>
                <td className={`n ${o.besoin_financement > 0 ? "neg" : ""}`}>{money(o.besoin_financement)}</td>
                <td><span className={`pill ${o.statut === "Delivered" ? "" : "warn"}`}>{lib(o.statut)}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
