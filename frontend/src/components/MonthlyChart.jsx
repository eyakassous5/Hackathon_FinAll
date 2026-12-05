import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useLang } from "../i18n.jsx";

const REVENU = "#e6f5c8";
const DEPENSE = "#7fb3a3";

// Colonnes revenus / dépenses par mois. Cliquer sur un mois le sélectionne.
// Le graphique reste de gauche à droite (janvier -> novembre) même en arabe : le temps se lit ainsi.
export default function MonthlyChart({ months, selected, onSelect }) {
  const { t, money, moisCourt, moisLong } = useLang();
  const data = months.map((m) => ({
    mois: m.mois,
    revenus: m.revenus_confirmes,
    depenses: m.depenses_confirmees,
  }));
  const actif = (m) => selected === "all" || selected === m;

  return (
    <>
      <div className="legend">
        <span style={{ "--c": REVENU }}>{t("chart.revenus")}</span>
        <span style={{ "--c": DEPENSE }}>{t("chart.depenses")}</span>
      </div>
      <div className="chart" dir="ltr">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            barGap={2}
            onClick={(e) => e?.activeLabel && onSelect(e.activeLabel)}
            style={{ cursor: "pointer" }}
          >
            <CartesianGrid vertical={false} stroke="#ffffff22" />
            <XAxis dataKey="mois" tickFormatter={moisCourt} tick={{ fill: "#d7e6df", fontSize: 12 }}
              axisLine={false} tickLine={false} />
            <YAxis tickFormatter={(v) => (v ? `${v / 1000}k` : "0")} tick={{ fill: "#b9cfc6", fontSize: 12 }}
              axisLine={false} tickLine={false} width={40} />
            <Tooltip
              cursor={{ fill: "#ffffff14" }}
              formatter={(v, name) => [money(v), name === "revenus" ? t("chart.tipRevenus") : t("chart.tipDepenses")]}
              labelFormatter={moisLong}
            />
            <Bar dataKey="revenus" radius={[3, 3, 0, 0]} maxBarSize={20}>
              {data.map((d) => <Cell key={d.mois} fill={REVENU} fillOpacity={actif(d.mois) ? 1 : 0.35} />)}
            </Bar>
            <Bar dataKey="depenses" radius={[3, 3, 0, 0]} maxBarSize={20}>
              {data.map((d) => <Cell key={d.mois} fill={DEPENSE} fillOpacity={actif(d.mois) ? 1 : 0.35} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </>
  );
}
