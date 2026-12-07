import { useLang } from "../i18n.jsx";
import "./home.css";

const MODES = [
  { key: "scan", path: "/scanner-facture", icon: "camera" },
  { key: "voice", path: "/assistant-vocal", icon: "voice" },
  { key: "manual", path: "/mon-argent#ajouter-operation", icon: "write" },
];

function ModeIcon({ name }) {
  if (name === "camera") {
    return (
      <svg viewBox="0 0 48 48" aria-hidden="true">
        <path d="M8 16h7l3-5h12l3 5h7v22H8z" />
        <circle cx="24" cy="26" r="8" />
      </svg>
    );
  }
  if (name === "voice") {
    return (
      <svg viewBox="0 0 48 48" aria-hidden="true">
        <rect x="18" y="7" width="12" height="24" rx="6" />
        <path d="M11 23a13 13 0 0 0 26 0M24 36v6m-8 0h16" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      <path d="m8 34-2 9 9-2L39 17l-7-7L8 34Z" />
      <path d="m28 14 7 7" />
    </svg>
  );
}

export default function CollectionModes({ onNavigate }) {
  const { t, lang, setLang } = useLang();

  return (
    <main className="home-page collection-page" dir={lang === "ar" ? "rtl" : "ltr"}>
      <section className="home-hero">
        <div className="home-wrap home-hero-inner">
          <div>
            <p className="home-eyebrow">RIZ9I</p>
            <h1>{t("collect.title")}</h1>
            <p className="home-welcome">{t("collect.subtitle")}</p>
          </div>
          <div className="langs" role="group" aria-label="Langue / اللغة">
            <button type="button" aria-pressed={lang === "fr"} onClick={() => setLang("fr")}>
              Français
            </button>
            <button type="button" aria-pressed={lang === "ar"} onClick={() => setLang("ar")}>
              العربية
            </button>
          </div>
        </div>
      </section>

      <section className="home-wrap home-actions collection-actions">
        <a
          className="collection-back"
          href="/"
          onClick={(event) => onNavigate(event, "/")}
        >
          {t("collect.back")}
        </a>
        <div className="home-grid collection-grid">
          {MODES.map(({ key, path, icon }) => (
            <a
              className="home-card collection-card"
              href={path}
              key={key}
              onClick={(event) => onNavigate(event, path)}
            >
              <span className="home-card-icon"><ModeIcon name={icon} /></span>
              <span className="home-card-title">{t(`collect.mode.${key}`)}</span>
              <span className="home-card-description">{t(`collect.hint.${key}`)}</span>
              <span className="home-card-arrow" aria-hidden="true">→</span>
            </a>
          ))}
        </div>
      </section>
    </main>
  );
}
