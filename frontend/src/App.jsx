import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import Home from "./pages/Home.jsx";
import Money from "./pages/Money.jsx";
import VoiceAssistant from "./pages/VoiceAssistant.jsx";
import FinancialTwin from "./pages/FinancialTwin.jsx";
import OCRScanner from "./ocr/OCRScanner.jsx";
import { useLang } from "./i18n.jsx";

export default function App({ userId }) {
  const [pathname, setPathname] = useState(window.location.pathname);
  const { t, lang, setLang } = useLang();
  const isHomePage = pathname === "/" || pathname === "/index.html";
  const isDashboardPage = pathname === "/passeport-financier";
  const isVoicePage = pathname === "/assistant-vocal";
  const isMoneyPage = pathname === "/mon-argent";
  const isFinancialTwinPage = pathname === "/tester-une-idee";
  const isScannerPage = pathname === "/scanner-facture";

  useEffect(() => {
    const updatePath = () => setPathname(window.location.pathname);
    window.addEventListener("popstate", updatePath);
    document.title = isHomePage
      ? `${t("home.greeting")} – RIZ9I`
      : isVoicePage
        ? "RIZ9I – Mon assistant vocal"
        : isMoneyPage
          ? lang === "ar" ? "RIZ9I – فلوسي" : "RIZ9I – Mon argent"
          : isFinancialTwinPage
            ? lang === "ar" ? "RIZ9I – نجرّب فكرة" : "RIZ9I – Tester une idée"
          : isScannerPage
            ? lang === "ar" ? "RIZ9I – الفواتير متاعي" : "RIZ9I – Mon espace factures"
            : isDashboardPage
              ? lang === "ar" ? "RIZ9I – ملفي المالي" : "RIZ9I – Mon passeport financier"
              : "RIZ9I";
    return () => window.removeEventListener("popstate", updatePath);
  }, [isDashboardPage, isFinancialTwinPage, isHomePage, isMoneyPage, isScannerPage, isVoicePage, lang, t]);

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
    window.history.pushState({}, "", path);
    setPathname(path);
    window.scrollTo(0, 0);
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
        </nav>
      </header>
      {isHomePage ? (
        <Home onNavigate={navigate} />
      ) : isScannerPage ? (
        <main className="ocr-web-page">
          <OCRScanner
            userId={userId}
            onNavigate={navigate}
            onLanguageChange={setLang}
          />
        </main>
      ) : isVoicePage ? (
        <VoiceAssistant userId={userId} />
      ) : isFinancialTwinPage ? (
        <FinancialTwin userId={userId} />
      ) : isMoneyPage ? (
        <Money userId={userId} />
      ) : (
        <Dashboard userId={userId} />
      )}
    </>
  );
}
