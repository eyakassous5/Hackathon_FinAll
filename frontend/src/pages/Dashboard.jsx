import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { dt, moisLong } from "../format.js";
import KpiCards from "../components/KpiCards.jsx";
import MonthlyChart from "../components/MonthlyChart.jsx";
import Assistant from "../components/Assistant.jsx";
import MonthSummary from "../components/MonthSummary.jsx";
import PendingPanel from "../components/PendingPanel.jsx";
import CategoryBars from "../components/CategoryBars.jsx";
import Reliability from "../components/Reliability.jsx";
import OrdersTable from "../components/OrdersTable.jsx";
import TransactionsTable from "../components/TransactionsTable.jsx";

export default function Dashboard({ userId }) {
  const [period, setPeriod] = useState("all");
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [version, setVersion] = useState(0); // +1 à chaque rechargement des données

  // Recharge les données depuis le backend (qui lit Supabase)
  const load = useCallback(() => {
    api
      .dashboard(userId, period)
      .then((d) => { setData(d); setError(null); setVersion((v) => v + 1); })
      .catch(() => setError("Impossible de joindre le backend. Est-il lancé sur le port 8000 ?"));
  }, [userId, period]);

  useEffect(load, [load]);

  if (error) return <p className="state error">{error}</p>;
  if (!data) return <p className="state">Chargement des chiffres…</p>;

  const { client, kpis, kpis_mois_precedent, par_mois, mois_disponibles } = data;
  const dernier = par_mois.at(-1);
  const premier = par_mois[0];
  const titre =
    period === "all"
      ? dernier.revenus_confirmes >= 2 * premier.revenus_confirmes
        ? `Les revenus ont plus que doublé depuis ${moisLong(premier.mois).split(" ")[0]} : ${dt(dernier.revenus_confirmes)} en ${moisLong(dernier.mois).split(" ")[0]}`
        : `${dt(kpis.revenus_confirmes)} de revenus confirmés sur la période`
      : `${moisLong(period)} : ${dt(kpis.revenus_confirmes)} de revenus, ${dt(kpis.solde_net)} de solde net`;

  return (
    <>
      <section className="band hero">
        <div className="wrap">
          <div className="top">
            <div>
              <div className="who">
                {client.entreprise} · {client.nom} · {client.secteur}, {client.gouvernorat}
              </div>
              <h1>{titre}</h1>
            </div>
            <label className="per">
              Période
              <select value={period} onChange={(e) => setPeriod(e.target.value)}>
                <option value="all">Toute la période</option>
                {mois_disponibles.map((m) => (
                  <option key={m} value={m}>{moisLong(m)}</option>
                ))}
              </select>
            </label>
          </div>
          <MonthSummary userId={userId} period={period} refresh={version} />
          <KpiCards kpis={kpis} previous={kpis_mois_precedent} />
          <MonthlyChart
            months={par_mois}
            selected={period}
            onSelect={(m) => setPeriod(period === m ? "all" : m)}
          />
          <p className="note">
            Données fictives de démonstration, en dinars tunisiens. Seules les transactions
            confirmées entrent dans les totaux.
          </p>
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
