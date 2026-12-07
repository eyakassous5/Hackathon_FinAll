import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { translateLabel } from "../i18n";

export const localDate = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
  .toISOString().slice(0, 10);

export function financeText(lang, fr, tn) {
  return lang === "ar" ? tn : fr;
}

function amount(value, lang) {
  if (value == null) return financeText(lang, "Inconnu", "موش معروف");
  return new Intl.NumberFormat(lang === "ar" ? "ar-TN" : "fr-TN", {
    maximumFractionDigits: 3,
  }).format(Number(value)) + (lang === "ar" ? " د.ت" : " DT");
}

function backendMessage(failure) {
  if (typeof failure.detail === "string") return failure.detail;
  if (typeof failure.detail?.message === "string") return failure.detail.message;
  return failure.message;
}

export function financePayments(paid, date, kind = "Settlement") {
  if (paid == null) return null;
  if (Number(paid) === 0) return [];
  return [{ request_key: crypto.randomUUID(), amount_tnd: String(paid), payment_date: date, payment_kind: kind }];
}

export function FinanceReview({
  operation,
  lang,
  onCancel,
  onSaved,
  confirmLabel,
  showBackendErrors = false,
}) {
  const [matches, setMatches] = useState(null);
  const [error, setError] = useState("");
  const [backendError, setBackendError] = useState("");
  const [saving, setSaving] = useState(false);
  const [reload, setReload] = useState(0);
  const lock = useRef(false);
  const tr = (fr, tn) => financeText(lang, fr, tn);
  useEffect(() => {
    let active = true;
    setMatches(null);
    setError("");
    setBackendError("");
    api.financePreview(operation).then((result) => {
      if (active) setMatches(result.duplicate_candidates);
    }).catch((failure) => {
      if (active) {
        setError("preview");
        setBackendError(backendMessage(failure));
      }
    });
    return () => { active = false; };
  }, [operation, reload]);

  async function confirm() {
    if (lock.current || !matches) return;
    lock.current = true;
    setSaving(true);
    setError("");
    setBackendError("");
    try {
      const row = await api.financeConfirm(operation, matches.map((match) => match.transaction_id));
      onSaved(row, false);
    } catch (failure) {
      if (Array.isArray(failure.detail?.duplicate_candidates)) {
        setMatches(failure.detail.duplicate_candidates);
      } else {
        setError("save");
        setBackendError(backendMessage(failure));
      }
    } finally {
      lock.current = false;
      setSaving(false);
    }
  }

  const paymentTotal = operation.payments?.reduce((sum, item) => sum + Math.round(Number(item.amount_tnd) * 1000), 0);
  const remaining = paymentTotal == null ? null : (Math.round(Number(operation.amount_tnd) * 1000) - paymentTotal) / 1000;
  function summary(row) {
    return [
      row.transaction_type === "Income" ? tr("Vente", "بيع") : tr("Achat", "شراء"),
      amount(row.amount_tnd, lang), row.transaction_date, translateLabel(row.category_name || row.category, lang),
      row.invoice_reference, row.counterparty_name,
    ].filter(Boolean).join(" · ");
  }

  return (
    <section className="finance-review" dir={lang === "ar" ? "rtl" : "ltr"}>
      <strong>{tr("Nouvelle opération", "عملية جديدة")}</strong>
      <p>{summary(operation)}</p>
      <p>{tr("Payé", "اللي تخلّص")} {amount(paymentTotal == null ? null : paymentTotal / 1000, lang)}
        {" · "}{operation.transaction_type === "Income" ? tr("Reste à recevoir", "الباقي باش تقبضو") : tr("Reste à payer", "الباقي باش تخلّصو")}
        {" "}{amount(remaining, lang)}</p>
      {matches === null && !error && <p role="status">{tr("Recherche des doublons…", "نلوجوا كان تسجّلت قبل…")}</p>}
      {matches?.length > 0 && (
        <div role="alert">
          <strong>{tr("As-tu déjà enregistré cette opération ?", "باية، العملية هاذي سجّلناها قبل؟")}</strong>
          {matches.map((match) => (
            <div key={match.transaction_id}>
              <p>{summary(match)}</p>
              <button className="finance-button finance-button-secondary" type="button" disabled={saving} onClick={() => {
                if (!lock.current) {
                  lock.current = true;
                  setSaving(true);
                  onSaved(match, true);
                }
              }}>{tr("Utiliser l’opération existante", "نستعمل العملية المسجّلة")}</button>
            </div>
          ))}
        </div>
      )}
      {error && <p role="alert">{showBackendErrors && backendError
        ? backendError
        : tr("Impossible de vérifier ou d’enregistrer. Vérifie les champs et la connexion locale.", "ما نجّمناش نثبّتوا ولا نسجّلوا. ثبّت في المعلومات والاتصال.")}</p>}
      <div className="finance-actions">
        {matches !== null && <button className="finance-button finance-button-primary" type="button" disabled={saving} onClick={confirm}>
          {matches.length ? tr("C’est une autre opération", "هاذي عملية أخرى") : confirmLabel || tr("Confirmer l’enregistrement", "إي، سجّل")}
        </button>}
        {error === "preview" && <button className="finance-button finance-button-secondary" type="button" onClick={() => setReload((n) => n + 1)}>{tr("Réessayer", "عاود جرّب")}</button>}
        <button className="finance-button finance-button-secondary" type="button" disabled={saving} onClick={onCancel}>{tr("Annuler", "ألغِ")}</button>
      </div>
    </section>
  );
}
