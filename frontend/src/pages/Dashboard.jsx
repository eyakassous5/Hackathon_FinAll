import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";
import KpiCards from "../components/KpiCards.jsx";
import MonthlyChart from "../components/MonthlyChart.jsx";
import MonthSummary from "../components/MonthSummary.jsx";
import Assistant from "../components/Assistant.jsx";
import PendingPanel from "../components/PendingPanel.jsx";
import CategoryBars from "../components/CategoryBars.jsx";
import Reliability from "../components/Reliability.jsx";
import OrdersTable from "../components/OrdersTable.jsx";
import TransactionsTable from "../components/TransactionsTable.jsx";

export default function Dashboard({ userId, databaseMode }) {
  const { t, money, moisLong, moisNom, lib, lang, setLang } = useLang();
  const [period, setPeriod] = useState("all");
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [version, setVersion] = useState(0); // +1 à chaque rechargement des données

  // Recharge les données depuis le backend (qui lit Supabase)
  const load = useCallback(() => {
    api
      .dashboard(userId, period)
      .then((d) => {
        if (databaseMode === "local_v2" && d.database_mode !== "local_v2") {
          setData(null);
          setError("mode");
          return;
        }
        setData(d);
        setError(null);
        setVersion((v) => v + 1);
      })
      .catch(() => setError("request"));
  }, [userId, period, databaseMode]);

  useEffect(load, [load]);

  const langSwitch = (
    <div className="langs" role="group" aria-label="Langue / اللغة">
      <button type="button" aria-pressed={lang === "fr"} onClick={() => setLang("fr")}>Français</button>
      <button type="button" aria-pressed={lang === "ar"} onClick={() => setLang("ar")}>العربية</button>
    </div>
  );

  if (error) return <div className="state error">{langSwitch}<p>{t(error === "mode" ? "app.mode.error" : "app.error")}</p></div>;
  if (!data) return <p className="state">{t("app.loading")}</p>;

  const { client, kpis, kpis_mois_precedent, par_mois, mois_disponibles } = data;
  const dernier = par_mois.at(-1);
  const premier = par_mois[0];
  const titre =
    period === "all"
      ? !dernier
        ? t("app.title.empty")
        : dernier.revenus_confirmes >= 2 * premier.revenus_confirmes
        ? t("app.title.doubled", { m1: moisNom(premier.mois), x: money(dernier.revenus_confirmes), m2: moisNom(dernier.mois) })
        : t("app.title.all", { x: money(kpis.revenus_confirmes) })
      : t("app.title.month", {
        m: moisLong(period),
        r: money(kpis.revenus_confirmes),
        s: money(kpis.difference_ventes_depenses ?? kpis.solde_net),
      });

  return (
    <>
      <section className="band hero">
        <div className="wrap">
          <div className="top">
            <div>
              <div className="who">
                {lib(client.entreprise)} · {lib(client.nom)} · {lib(client.secteur)}, {lib(client.gouvernorat)}
              </div>
              <h1>{titre}</h1>
            </div>
            <div className="controls">
              {langSwitch}
              <label className="per">
                {t("app.period")}
                <select value={period} onChange={(e) => setPeriod(e.target.value)}>
                  <option value="all">{t("app.allPeriod")}</option>
                  {mois_disponibles.map((m) => (
                    <option key={m} value={m}>{moisLong(m)}</option>
                  ))}
                </select>
              </label>
            </div>
          </div>
          <MonthSummary userId={userId} period={period} refresh={version} />
          <KpiCards kpis={kpis} previous={kpis_mois_precedent} v2={data.database_mode === "local_v2"} />
          <MonthlyChart
            months={par_mois}
            selected={period}
            onSelect={(m) => setPeriod(period === m ? "all" : m)}
          />
          <p className="note">{t("app.note")}</p>
        </div>
      </section>

      <section className="band soft">
        <div className="wrap two">
          <Assistant userId={userId} />
          <PendingPanel userId={userId} onChange={load} />
        </div>
      </section>

      <section className="band">
        <div className="wrap two">
          <CategoryBars items={data.depenses_par_categorie} period={period} />
          <Reliability kpis={kpis} sources={data.sources_saisie} nbMois={par_mois.length} />
        </div>
      </section>

      <section className="band flush">
        <div className="wrap">
          <OrdersTable orders={data.commandes} />
        </div>
      </section>

      <section className="band flush">
        <div className="wrap">
          <TransactionsTable rows={data.transactions} period={period} />
        </div>
      </section>
    </>
  );
}
