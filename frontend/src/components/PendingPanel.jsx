import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { dateFr, dt, LIBELLES } from "../format.js";

// Opérations enregistrées par la voix ou l'OCR, en attente de validation par Baya.
// Une fois confirmées, elles entrent dans les totaux du dashboard.
export default function PendingPanel({ userId, onChange }) {
  const [rows, setRows] = useState(null);
  const [offline, setOffline] = useState(false);
  const [toutVoir, setToutVoir] = useState(false);

  const load = useCallback(() => {
    api.pending(userId)
      .then((r) => { setRows(r); setOffline(false); })
      .catch(() => setOffline(true)); // 503 : backend en mode CSV, sans Supabase
  }, [userId]);

  useEffect(load, [load]);

  async function agir(action, id) {
    await (action === "confirm" ? api.confirm(id) : api.reject(id));
    load();
    onChange(); // recharge les KPI et les graphiques
  }

  return (
    <div>
      <h2>À confirmer{rows?.length ? ` (${rows.length})` : ""}</h2>
      <p className="sub">Ce que l'application a compris. Vérifie avant que ça compte dans tes revenus.</p>
      {offline && <p className="sub">Disponible quand le backend est relié à la base Supabase.</p>}
      {rows && rows.length === 0 && <p className="sub">Tout est confirmé.</p>}
      <ul className="pending">
        {rows?.slice(0, toutVoir ? rows.length : 4).map((t) => (
          <li key={t.transaction_id}>
            <div>
              <b className={t.transaction_type === "Income" ? "pos" : ""}>
                {t.transaction_type === "Income" ? "+" : "−"}{dt(t.amount_tnd)}
              </b>
              <span>{t.category} · {dateFr(t.transaction_date)} · {LIBELLES[t.input_source]}</span>
            </div>
            <div className="acts">
              <button type="button" className="ok" onClick={() => agir("confirm", t.transaction_id)}>Confirmer</button>
              <button type="button" onClick={() => agir("reject", t.transaction_id)}>Refuser</button>
            </div>
          </li>
        ))}
      </ul>
      {rows && rows.length > 4 && (
        <div className="row">
          <button type="button" onClick={() => setToutVoir(!toutVoir)}>
            {toutVoir ? "Réduire" : `Voir les ${rows.length - 4} autres`}
          </button>
        </div>
      )}
    </div>
  );
}
