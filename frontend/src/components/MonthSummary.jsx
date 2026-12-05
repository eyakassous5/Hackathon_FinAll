import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";

// Lecture à voix haute avec la synthèse vocale du navigateur
function lire(texte, lang) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const voix = new SpeechSynthesisUtterance(texte);
  voix.lang = lang === "ar" ? "ar-TN" : "fr-FR";
  voix.rate = 0.95;
  window.speechSynthesis.speak(voix);
}

// "Ton mois en bref" : 3 phrases générées par l'IA à partir des chiffres calculés,
// dans la langue choisie pour le site. `refresh` change à chaque rechargement du dashboard.
export default function MonthSummary({ userId, period, refresh }) {
  const { t, lang } = useLang();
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
        <span>{t("sum.title")}</span>
      </div>
      <p>{resume ?? t("sum.loading")}</p>
      {resume && (
        <button type="button" className="listen" onClick={() => lire(resume, lang)}>
          {t("sum.listen")}
        </button>
      )}
    </div>
  );
}
