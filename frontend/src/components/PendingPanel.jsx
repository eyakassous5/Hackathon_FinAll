import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";

// Opérations enregistrées par la voix ou l'OCR, en attente de validation par l'artisane.
// Une fois confirmées, elles entrent dans les totaux du dashboard.
export default function PendingPanel({ userId, onChange }) {
  const { t, money, lib, dateFr, num } = useLang();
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
      <h2>{t("pend.title")}{rows?.length ? ` (${num(rows.length)})` : ""}</h2>
      <p className="sub">{t("pend.sub")}</p>
      {offline && <p className="sub">{t("pend.offline")}</p>}
      {rows && rows.length === 0 && <p className="sub">{t("pend.none")}</p>}
      <ul className="pending">
        {rows?.slice(0, toutVoir ? rows.length : 4).map((x) => (
          <li key={x.transaction_id}>
            <div>
              <b className={x.transaction_type === "Income" ? "pos" : ""}>
                {money(x.amount_tnd, x.transaction_type === "Income" ? "+" : "−")}
              </b>
              <span>{lib(x.category)} · {dateFr(x.transaction_date)} · {lib(x.input_source)}</span>
            </div>
            <div className="acts">
              <button type="button" className="ok" onClick={() => agir("confirm", x.transaction_id)}>{t("pend.confirm")}</button>
              <button type="button" onClick={() => agir("reject", x.transaction_id)}>{t("pend.reject")}</button>
            </div>
          </li>
        ))}
      </ul>
      {rows && rows.length > 4 && (
        <div className="row">
          <button type="button" onClick={() => setToutVoir(!toutVoir)}>
            {toutVoir ? t("pend.less") : t("pend.more", { n: num(rows.length - 4) })}
          </button>
        </div>
      )}
    </div>
  );
}
