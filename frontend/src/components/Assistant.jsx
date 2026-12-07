import { useEffect, useState } from "react";
import { api } from "../api.js";
import { SUGGESTIONS_AR, useLang } from "../i18n.jsx";

// Lecture à voix haute avec la synthèse vocale du navigateur
function lire(texte) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const voix = new SpeechSynthesisUtterance(texte);
  voix.lang = /[؀-ۿ]/.test(texte) ? "ar-TN" : "fr-FR";
  window.speechSynthesis.speak(voix);
}

export default function Assistant({ userId }) {
  const { t, lang } = useLang();
  const [suggestionsFr, setSuggestionsFr] = useState([]);
  const [question, setQuestion] = useState("");
  const [echanges, setEchanges] = useState([]); // [{question, reponse, source}]
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.suggestions().then((d) => setSuggestionsFr(d.suggestions)).catch(() => {});
  }, []);

  const suggestions = lang === "ar" ? SUGGESTIONS_AR : suggestionsFr;

  async function poser(q) {
    const texte = (q ?? question).trim();
    if (!texte || busy) return;
    setBusy(true);
    setQuestion("");
    try {
      // On envoie les 3 derniers échanges pour que l'IA suive la conversation
      const historique = echanges.slice(0, 3).reverse()
        .map(({ question, reponse }) => ({ question, reponse }));
      const r = await api.ask(userId, texte, historique, lang);
      setEchanges((prev) => [{ question: texte, reponse: r.reponse, source: r.source }, ...prev]);
    } catch {
      setEchanges((prev) => [{ question: texte, reponse: t("ai.error"), source: "erreur" }, ...prev]);
    }
    setBusy(false);
  }

  return (
    <div>
      <h2>{t("ai.title")}</h2>
      <p className="sub">{t("ai.sub")}</p>
      <div className="chips">
        {suggestions.map((s) => (
          <button key={s} type="button" onClick={() => poser(s)} disabled={busy}>{s}</button>
        ))}
      </div>
      <form className="ask" onSubmit={(e) => { e.preventDefault(); poser(); }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={t("ai.placeholder")}
          aria-label={t("ai.aria")}
          dir="auto"
        />
        <button className="btn" disabled={busy}>{busy ? "…" : t("ai.ask")}</button>
      </form>
      <div className="answers">
        {busy && <div className="msg">{t("ai.thinking")}</div>}
        {echanges.map((e, i) => (
          <div key={echanges.length - i}>
            <div className="q" dir="auto">{e.question}</div>
            <div className={`msg ${e.source === "secours" || e.source === "erreur" ? "warn" : ""}`} dir="auto">
              {e.reponse}
              <div className="row">
                <button type="button" onClick={() => lire(e.reponse)}>{t("ai.listen")}</button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
