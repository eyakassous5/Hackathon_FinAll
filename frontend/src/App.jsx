import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import Home from "./pages/Home.jsx";
import Money from "./pages/Money.jsx";
import VoiceAssistant from "./pages/VoiceAssistant.jsx";
import FinancialTwin from "./pages/FinancialTwin.jsx";
import MicrofinanceReadiness from "./pages/MicrofinanceReadiness.jsx";
import CollectionModes from "./pages/CollectionModes.jsx";
import OCRScanner from "./ocr/OCRScanner.jsx";
import { useLang } from "./i18n.jsx";
import useDatabaseMode from "./useDatabaseMode";
import "./components/finance-review.css";

export default function App({ userId }) {
  const [pathname, setPathname] = useState(window.location.pathname);
  const { t, lang, setLang } = useLang();
  const databaseMode = useDatabaseMode();
  const waitingForLocal = import.meta.env.VITE_RIZ9I_DB_MODE === "local_v2" && databaseMode !== "local_v2";
  const isHomePage = pathname === "/" || pathname === "/index.html";
  const isDashboardPage = pathname === "/passeport-financier";
  const isVoicePage = pathname === "/assistant-vocal";
  const isMoneyPage = pathname === "/mon-argent";
  const isFinancialTwinPage = pathname === "/tester-une-idee";
  const isScoringPage = pathname === "/dossier-financement";
  const isScannerPage = pathname === "/scanner-facture";
  const isCollectionPage = pathname === "/enregistrer-operation";

  useEffect(() => {
    const updatePath = () => setPathname(window.location.pathname);
    window.addEventListener("popstate", updatePath);
    document.title = isHomePage
      ? `${t("home.greeting")} – RIZ9I`
      : isVoicePage
        ? "RIZ9I – Mon assistant vocal"
        : isCollectionPage
          ? lang === "ar" ? "RIZ9I – نسجّل عملية" : "RIZ9I – Enregistrer une opération"
        : isMoneyPage
          ? lang === "ar" ? "RIZ9I – فلوسي" : "RIZ9I – Mon argent"
          : isFinancialTwinPage
            ? lang === "ar" ? "RIZ9I – نجرّب فكرة" : "RIZ9I – Tester une idée"
            : isScoringPage
              ? lang === "ar" ? "RIZ9I – ملف التمويل" : "RIZ9I – Dossier de financement"
              : isScannerPage
                ? lang === "ar" ? "RIZ9I – الفواتير متاعي" : "RIZ9I – Mon espace factures"
                : isDashboardPage
                  ? lang === "ar" ? "RIZ9I – ملفي المالي" : "RIZ9I – Mon passeport financier"
                  : "RIZ9I";
    return () => window.removeEventListener("popstate", updatePath);
  }, [isDashboardPage, isFinancialTwinPage, isHomePage, isMoneyPage, isScannerPage, isScoringPage, isVoicePage, lang, t]);

  function navigateTo(path) {
    window.history.pushState({}, "", path);
    setPathname(window.location.pathname);
    window.scrollTo(0, 0);
  }

  function navigate(event, path) {
    if (
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    event.preventDefault();
    navigateTo(path);
  }

  return (
    <>
      <header className="site-nav">
        <a
          className="site-brand"
          href="/"
          aria-current={isHomePage ? "page" : undefined}
          onClick={(event) => navigate(event, "/")}
        >
          RIZ9I
        </a>
        <nav aria-label={t("nav.label")}>
          <a
            href="/passeport-financier"
            aria-current={isDashboardPage ? "page" : undefined}
            onClick={(event) => navigate(event, "/passeport-financier")}
          >
            {t("nav.passport")}
          </a>
          <a
            href="/mon-argent"
            aria-current={isMoneyPage ? "page" : undefined}
            onClick={(event) => navigate(event, "/mon-argent")}
          >
            {t("nav.money")}
          </a>
          <a
            href="/assistant-vocal"
            aria-current={isVoicePage ? "page" : undefined}
            onClick={(event) => navigate(event, "/assistant-vocal")}
          >
            {t("nav.voice")}
          </a>
          <a
            href="/dossier-financement"
            aria-current={isScoringPage ? "page" : undefined}
            onClick={(event) => navigate(event, "/dossier-financement")}
          >
            {t("nav.scoring")}
          </a>
        </nav>
      </header>
      <details className="database-mode">
        <summary>{lang === "ar" ? "المعلومات التقنية" : "Mode développeur"}</summary>
        <p>{databaseMode === "local_v2" ? "V2 · PostgreSQL local"
          : databaseMode === "supabase_v1" ? "V1 · Supabase"
          : databaseMode === "error" ? (lang === "ar" ? "الاتصال بقاعدة البيانات موش متاح" : "Base attendue indisponible")
          : "…"}</p>
      </details>
      {waitingForLocal ? (
        <main className="wrap" role="status">
          {databaseMode === "error"
            ? (lang === "ar" ? "قاعدة البيانات المحلية موش متاحة. ثبّت في التشغيل." : "La base locale V2 est indisponible. Vérifie son démarrage puis recharge la page.")
            : (lang === "ar" ? "نثبّتوا في قاعدة البيانات المحلية…" : "Connexion à la base locale V2…")}
        </main>
      ) : isHomePage ? (
        <Home onNavigate={navigate} />
      ) : isCollectionPage ? (
        <CollectionModes onNavigate={navigate} />
      ) : isScannerPage ? (
        <main className="ocr-web-page">
          <OCRScanner
            userId={userId}
            databaseMode={databaseMode}
            onNavigate={navigate}
            onNavigateTo={navigateTo}
            onLanguageChange={setLang}
          />
        </main>
      ) : isVoicePage ? (
        <VoiceAssistant userId={userId} databaseMode={databaseMode} />
      ) : isFinancialTwinPage ? (
        <FinancialTwin userId={userId} />
      ) : isScoringPage ? (
        <MicrofinanceReadiness userId={userId} />
      ) : isMoneyPage ? (
        <Money userId={userId} databaseMode={databaseMode} />
      ) : (
        <Dashboard userId={userId} databaseMode={databaseMode} />
      )}
    </>
  );
}
