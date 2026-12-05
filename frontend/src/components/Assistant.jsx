import { useEffect, useState } from "react";
import { api } from "../api.js";

// Lecture à voix haute avec la synthèse vocale du navigateur
function lire(texte) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const voix = new SpeechSynthesisUtterance(texte);
  voix.lang = /[؀-ۿ]/.test(texte) ? "ar-TN" : "fr-FR";
  window.speechSynthesis.speak(voix);
}

export default function Assistant({ userId }) {
  const [suggestions, setSuggestions] = useState([]);
  const [question, setQuestion] = useState("");
  const [echanges, setEchanges] = useState([]); // [{question, reponse, source}]
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.suggestions().then((d) => setSuggestions(d.suggestions)).catch(() => {});
  }, []);

  async function poser(q) {
    const texte = (q ?? question).trim();
    if (!texte || busy) return;
    setBusy(true);
    setQuestion("");
    try {
      // On envoie les 3 derniers échanges pour que l'IA suive la conversation
      const historique = echanges.slice(0, 3).reverse()
        .map(({ question, reponse }) => ({ question, reponse }));
      const r = await api.ask(userId, texte, historique);
      setEchanges((prev) => [{ question: texte, reponse: r.reponse, source: r.source }, ...prev]);
    } catch {
      setEchanges((prev) => [{ question: texte, reponse: "La réponse n'a pas pu être obtenue. Réessaie dans un moment.", source: "erreur" }, ...prev]);
    }
    setBusy(false);
  }

  return (
    <div>
      <h2>Pose une question sur tes chiffres</h2>
      <p className="sub">L'assistant répond à partir de tes transactions et commandes, en français ou en tunisien.</p>
      <div className="chips">
        {suggestions.map((s) => (
          <button key={s} type="button" onClick={() => poser(s)} disabled={busy}>{s}</button>
        ))}
      </div>
      <form className="ask" onSubmit={(e) => { e.preventDefault(); poser(); }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ex. : combien j'ai dépensé en tissu cette année ?"
          aria-label="Ta question"
        />
        <button className="btn" disabled={busy}>{busy ? "…" : "Demander"}</button>
      </form>
      <div className="answers">
        {busy && <div className="msg">Je regarde tes chiffres…</div>}
        {echanges.map((e, i) => (
          <div key={echanges.length - i}>
            <div className="q">{e.question}</div>
            <div className={`msg ${e.source !== "llm" ? "warn" : ""}`}>
              {e.reponse}
              <div className="row">
                <button type="button" onClick={() => lire(e.reponse)}>Écouter la réponse</button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
