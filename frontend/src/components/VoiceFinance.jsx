import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { FinanceReview, financePayments, financeText, localDate } from "./FinanceReview";

export default function VoiceFinance({ operation, lang, onSaved, onCancel }) {
  const [mode, setMode] = useState(null);
  const [draft, setDraft] = useState(null);
  const [paymentState, setPaymentState] = useState(operation.payment_status || "");
  const [date, setDate] = useState("");
  const [paid, setPaid] = useState("");
  const [open, setOpen] = useState(null);
  const [target, setTarget] = useState("");
  const [error, setError] = useState(false);
  const [saving, setSaving] = useState(false);
  const lock = useRef(false);
  const paymentKey = useRef(null);
  const tr = (fr, tn) => financeText(lang, fr, tn);
  useEffect(() => {
    if (mode !== "payment") return;
    let active = true;
    api.financeOpen(operation.user_id).then((rows) => { if (active) setOpen(rows); })
      .catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [mode, operation.user_id]);

  function prepare(event) {
    event.preventDefault();
    const value = paid.trim().replace(",", ".");
    const { payment_status: status, ...fields } = operation;
    const knownPaid = paymentState === "Paid" ? String(operation.amount_tnd)
      : paymentState === "Pending" ? "0" : paymentState === "Partial" ? value || null : null;
    setDraft({
      ...fields, amount_tnd: String(fields.amount_tnd), transaction_date: fields.transaction_date || localDate(),
      request_key: crypto.randomUUID(), payments: financePayments(knownPaid, date),
    });
  }

  async function settle(event) {
    event.preventDefault();
    if (lock.current) return;
    lock.current = true;
    setSaving(true);
    setError(false);
    try {
      const payment = financePayments(operation.amount_tnd, date)[0];
      paymentKey.current ??= payment.request_key;
      await api.financePayment(target, operation.user_id, { ...payment, request_key: paymentKey.current });
      onSaved("payment");
    } catch {
      setError(true);
    } finally {
      setSaving(false);
      lock.current = false;
    }
  }

  if (draft) return <FinanceReview operation={draft} lang={lang} onCancel={() => setDraft(null)}
    onSaved={(_, reused) => onSaved(reused ? "existing" : "new")} />;

  return (
    <div className="finance-review">
      <p>{tr("Nouvelle opération ou règlement d’une opération déjà enregistrée ?", "عملية جديدة وإلا خلاص لعملية مسجّلة؟")}</p>
      <p>{operation.amount_tnd} {tr("DT", "د.ت")}</p>
      <div className="finance-actions">
        <button type="button" disabled={saving} onClick={() => { setMode("new"); setError(false); }}>{tr("Nouvelle opération", "عملية جديدة")}</button>
        <button type="button" disabled={saving} onClick={() => { setMode("payment"); setError(false); }}>{tr("Régler une opération existante", "نخلّص عملية مسجّلة")}</button>
        <button type="button" disabled={saving} onClick={onCancel}>{tr("Annuler", "ألغِ")}</button>
      </div>
      {mode === "new" && <form onSubmit={prepare}>
        <label>{tr("Paiement", "الخلاص")}
          <select value={paymentState} onChange={(event) => setPaymentState(event.target.value)}>
            <option value="">{tr("Inconnu", "موش معروف")}</option>
            <option value="Paid">{tr("Tout payé", "تخلّص الكل")}</option>
            <option value="Partial">{tr("Payé en partie", "تخلّص جزء")}</option>
            <option value="Pending">{tr("En attente", "ما تخلّصش")}</option>
          </select>
        </label>
        {paymentState === "Partial" && <label>{tr("Montant déjà payé, si connu", "قدّاش تخلّص، كان تعرف")}
          <input inputMode="decimal" pattern="[0-9]+([.,][0-9]{1,3})?" value={paid} onChange={(event) => setPaid(event.target.value)} />
        </label>}
        {(paymentState === "Paid" || (paymentState === "Partial" && Number(paid.replace(",", ".")) > 0)) && <label>{tr("Date du paiement", "نهار الخلاص")}
          <input type="date" required value={date} onChange={(event) => setDate(event.target.value)} />
        </label>}
        <button type="submit">{tr("Vérifier avant d’enregistrer", "ثبّت قبل التسجيل")}</button>
      </form>}
      {mode === "payment" && <form onSubmit={settle}>
        {open === null && !error && <p role="status">{tr("Chargement…", "نحضّروا…")}</p>}
        {open?.length === 0 && <p>{tr("Aucune opération avec un solde connu à régler.", "ما فماش عملية بباقي معروف للخلاص.")}</p>}
        {open?.length > 0 && <>
          <label>{tr("Opération à régler", "العملية اللي باش تخلّصها")}
            <select required disabled={saving} value={target} onChange={(event) => {
              paymentKey.current = null;
              setTarget(event.target.value);
            }}>
              <option value="">{tr("Choisir", "اختار")}</option>
              {open.map((row) => <option value={row.transaction_id} key={row.transaction_id}>
                #{row.transaction_id} · {row.transaction_date} · {row.category_name} · {row.remaining_tnd} DT
              </option>)}
            </select>
          </label>
          <label>{tr("Date du paiement", "نهار الخلاص")}
            <input type="date" required disabled={saving} value={date} onChange={(event) => {
              paymentKey.current = null;
              setDate(event.target.value);
            }} />
          </label>
          <button type="submit" disabled={saving}>{tr("Confirmer le versement", "ثبّت الخلاص")}</button>
        </>}
      </form>}
      {error && <p role="alert">{tr("Vérifie le solde et la connexion locale.", "ثبّت في الباقي والاتصال.")}</p>}
    </div>
  );
}
