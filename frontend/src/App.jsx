import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard.jsx";
import VoiceAssistant from "./pages/VoiceAssistant.jsx";

export default function App({ userId }) {
  const [pathname, setPathname] = useState(window.location.pathname);
  const isVoicePage = pathname === "/assistant-vocal";

  useEffect(() => {
    const updatePath = () => setPathname(window.location.pathname);
    window.addEventListener("popstate", updatePath);
    document.title = isVoicePage
      ? "RIZ9I – Mon assistant vocal"
      : "RIZ9I – Tableau de bord";
    return () => window.removeEventListener("popstate", updatePath);
  }, [isVoicePage]);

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
        <a className="site-brand" href="/" onClick={(event) => navigate(event, "/")}>
          RIZ9I
        </a>
        <nav aria-label="Navigation principale">
          <a
            href="/"
            aria-current={!isVoicePage ? "page" : undefined}
            onClick={(event) => navigate(event, "/")}
          >
            Tableau de bord
          </a>
          <a
            href="/assistant-vocal"
            aria-current={isVoicePage ? "page" : undefined}
            onClick={(event) => navigate(event, "/assistant-vocal")}
          >
            Mon assistant vocal
          </a>
        </nav>
      </header>
      {isVoicePage ? <VoiceAssistant userId={userId} /> : <Dashboard userId={userId} />}
    </>
  );
}
