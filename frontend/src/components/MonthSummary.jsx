import { useEffect, useState } from "react";
import { api } from "../api.js";

// Lecture à voix haute avec la synthèse vocale du navigateur
function lire(texte, lang) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const voix = new SpeechSynthesisUtterance(texte);
  voix.lang = lang === "ar" ? "ar-TN" : "fr-FR";
  voix.rate = 0.95;
  window.speechSynthesis.speak(voix);
}

// "Ton mois en bref" : 3 phrases générées par l'IA à partir des chiffres calculés.
// `refresh` change à chaque rechargement du dashboard (ex. après une confirmation).
export default function MonthSummary({ userId, period, refresh }) {
  const [lang, setLang] = useState("fr");
  const [resume, setResume] = useState(null);

  useEffect(() => {
    let annule = false;
    setResume(null);
    api.resume(userId, period, lang)
      .then((r) => !annule && setResume(r.resume))
      .catch(() => !annule && setResume(""));
    return () => { annule = true; };
  }, [userId, period, lang, refresh]);

  if (resume === "") return null; // backend injoignable : on n'affiche rien plutôt qu'une erreur

  return (
    <div className="summary">
      <div className="summary-head">
        <span>{lang === "ar" ? "شهرك في كلمتين" : "Ton mois en bref"}</span>
        <div className="langs" role="group" aria-label="Langue du résumé">
          <button type="button" aria-pressed={lang === "fr"} onClick={() => setLang("fr")}>Français</button>
          <button type="button" aria-pressed={lang === "ar"} onClick={() => setLang("ar")}>تونسي</button>
        </div>
      </div>
      <p dir={lang === "ar" ? "rtl" : "ltr"}>{resume ?? "Je prépare ton résumé…"}</p>
      {resume && (
        <button type="button" className="listen" onClick={() => lire(resume, lang)}>
          {lang === "ar" ? "اسمع" : "Écouter"}
        </button>
      )}
    </div>
  );
}
