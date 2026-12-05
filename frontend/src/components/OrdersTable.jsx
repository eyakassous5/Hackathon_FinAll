import { dateFr, dt, LIBELLES, pct } from "../format.js";

// 5 -> "CMD-005" (identifiant entier de la base, affiché lisiblement)
const numero = (id) => (typeof id === "number" ? `CMD-${String(id).padStart(3, "0")}` : id);

export default function OrdersTable({ orders }) {
  return (
    <div>
      <h2>Commandes</h2>
      <p className="sub">
        Marge sur le coût réel, ou estimé si la commande n'est pas terminée. Besoin de financement =
        coût − avance du client − apport de l'artisane.
      </p>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Commande</th><th>Client</th><th>Livraison</th><th className="n">Montant</th>
              <th className="n">Avance</th><th className="n">Coût</th><th className="n">Marge</th>
              <th className="n">Besoin de financement</th><th>Statut</th>
            </tr>
          </thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.commande_id}>
                <td>{numero(o.commande_id)}</td>
                <td>{o.client}</td>
                <td>{dateFr(o.livraison_prevue)}</td>
                <td className="n">{dt(o.montant)}</td>
                <td className="n">{dt(o.avance_client)}</td>
                <td className="n">{dt(o.cout)}{o.cout_estime && <small> est.</small>}</td>
                <td className="n pos">{dt(o.marge)} <small>({pct(o.marge_pct)})</small></td>
                <td className={`n ${o.besoin_financement > 0 ? "neg" : ""}`}>{dt(o.besoin_financement)}</td>
                <td><span className={`pill ${o.statut === "Delivered" ? "" : "warn"}`}>{LIBELLES[o.statut] || o.statut}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
