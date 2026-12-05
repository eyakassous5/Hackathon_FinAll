import { useLang } from "../i18n.jsx";

export default function CategoryBars({ items, period }) {
  const { t, money, pct, lib, moisLong } = useLang();
  const max = items[0]?.montant || 1;
  return (
    <div>
      <h2>{t("cat.title")}</h2>
      <p className="sub">{t("cat.sub", { p: period === "all" ? t("app.periodAll") : moisLong(period) })}</p>
      {items.length === 0 && <p className="sub">{t("cat.empty")}</p>}
      {items.map((c) => (
        <div className="bar" key={c.categorie}>
          <span>{lib(c.categorie)}</span>
          <span className="track"><i style={{ width: `${(c.montant / max) * 100}%` }} /></span>
          <span className="val">{money(c.montant)} <small>{pct(c.part)}</small></span>
        </div>
      ))}
    </div>
  );
}
