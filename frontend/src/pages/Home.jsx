import { useLang } from "../i18n.jsx";

import "./home.css";

const DESTINATIONS = [
  { key: "collect", path: "/enregistrer-operation", icon: "camera" },
  { key: "money", path: "/mon-argent", icon: "wallet" },
  { key: "passport", path: "/passeport-financier", icon: "passport" },
  { key: "twin", path: "/tester-une-idee", icon: "twin" },
  { key: "scoring", path: "/dossier-financement", icon: "passport" },
];

function CardIcon({ name }) {
  if (name === "camera") {
    return (
      <svg viewBox="0 0 48 48" aria-hidden="true">
        <path d="M8 16h7l3-5h12l3 5h7v22H8z" />
        <circle cx="24" cy="26" r="8" />
        <path d="M35 21h.01" />
      </svg>
    );
  }
  if (name === "wallet") {
    return (
      <svg viewBox="0 0 48 48" aria-hidden="true">
        <path d="M8 13h29a3 3 0 0 1 3 3v22H11a4 4 0 0 1-4-4V15a2 2 0 0 1 2-2Z" />
        <path d="M7 17h30a3 3 0 0 1 3 3v7H28a5 5 0 0 1 0-10" />
        <path d="M31 23h.01" />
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
  if (name === "twin") {
    return (
      <svg viewBox="0 0 48 48" aria-hidden="true">
        <path d="M24 5v8m0 22v8M5 24h8m22 0h8M10.6 10.6l5.7 5.7m15.4 15.4 5.7 5.7m0-26.8-5.7 5.7m-15.4 15.4-5.7 5.7" />
        <circle cx="24" cy="24" r="8" />
        <path d="m21 24 2 2 4-5" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      <path d="M10 8h20l8 8v24H10z" />
      <path d="M30 8v9h8M17 25h14M17 31h14" />
      <circle cx="24" cy="19" r="3" />
    </svg>
  );
}

export default function Home({ onNavigate }) {
  const { t, lang, setLang } = useLang();

  return (
    <main className="home-page">
      <section className="home-hero">
        <div className="home-wrap home-hero-inner">
          <div>
            <p className="home-eyebrow">RIZ9I</p>
            <h1>{t("home.greeting")}</h1>
            <p className="home-welcome">{t("home.welcome")}</p>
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

      <section className="home-wrap home-actions" aria-label={t("home.welcome")}>
        <div className="home-grid">
          {DESTINATIONS.map(({ key, path, icon }) => (
            <a
              className="home-card"
              data-primary={key === "collect" || undefined}
              href={path}
              key={key}
              onClick={(event) => onNavigate(event, path)}
            >
              <span className="home-card-icon">
                <CardIcon name={icon} />
              </span>
              <span className="home-card-title">{t(`home.card.${key}`)}</span>
              <span className="home-card-arrow" aria-hidden="true">→</span>
            </a>
          ))}
        </div>
      </section>
    </main>
  );
}
