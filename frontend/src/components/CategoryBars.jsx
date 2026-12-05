import { dt, moisLong, pct } from "../format.js";

export default function CategoryBars({ items, period }) {
  const max = items[0]?.montant || 1;
  return (
    <div>
      <h2>Où part l'argent</h2>
      <p className="sub">
        Dépenses confirmées par catégorie · {period === "all" ? "toute la période" : moisLong(period)}.
      </p>
      {items.length === 0 && <p className="sub">Aucune dépense confirmée sur la période.</p>}
      {items.map((c) => (
        <div className="bar" key={c.categorie}>
          <span>{c.categorie}</span>
          <span className="track"><i style={{ width: `${(c.montant / max) * 100}%` }} /></span>
          <span className="val">{dt(c.montant)} <small>{pct(c.part)}</small></span>
        </div>
      ))}
    </div>
  );
}
