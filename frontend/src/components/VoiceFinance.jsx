import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { FinanceReview, financePayments, financeText, localDate } from "./FinanceReview";
import { translateLabel } from "../i18n";

export default function VoiceFinance({
  operation, lang, onSaved, onCancel, initialMode = null, paymentOnly = false,
  allowPaymentAmountEdit = true, onPaymentAmountChange, initialTargetTransactionId = null,
}) {
  const [mode, setMode] = useState(initialMode);
  const [draft, setDraft] = useState(null);
  const [paymentState, setPaymentState] = useState(operation.payment_status || "");
  const [date, setDate] = useState("");
  const [paid, setPaid] = useState("");
  const [paymentAmount, setPaymentAmount] = useState(String(operation.amount_tnd ?? ""));
  const [open, setOpen] = useState(null);
  const [reloadOpen, setReloadOpen] = useState(0);
  const [target, setTarget] = useState("");
  const [error, setError] = useState(false);
  const [saving, setSaving] = useState(false);
  const lock = useRef(false);
  const prepareLock = useRef(false);
  const paymentKey = useRef(null);
  const tr = (fr, tn) => financeText(lang, fr, tn);
  useEffect(() => {
    setPaymentAmount(String(operation.amount_tnd ?? ""));
    paymentKey.current = null;
  }, [operation.amount_tnd]);

  useEffect(() => {
    if (mode !== "payment") return;
    let active = true;
    setOpen(null);
    setTarget("");
    api.financeOpen(operation.user_id).then((rows) => {
      if (active) {
        setOpen(rows);
        if (initialTargetTransactionId !== null) {
          const matching = rows.find((row) => String(row.transaction_id) === String(initialTargetTransactionId));
          if (matching) setTarget(String(matching.transaction_id));
        }
      }
    })
      .catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [mode, operation.user_id, reloadOpen, initialTargetTransactionId]);

  function prepare(event) {
    event.preventDefault();
    if (prepareLock.current) return;
    prepareLock.current = true;
    const value = paid.trim().replace(",", ".");
    const { payment_status: _status, ...fields } = operation;
    const knownPaid = paymentState === "Paid" ? String(operation.amount_tnd)
      : paymentState === "Pending" ? "0" : paymentState === "Partial" ? value || null : null;
    setDraft({
      ...fields, amount_tnd: String(fields.amount_tnd), transaction_date: fields.transaction_date || localDate(),
      request_key: crypto.randomUUID(), payments: financePayments(knownPaid, date),
    });
  }

  async function settle(event) {
    event.preventDefault();
    if (lock.current || !target || !date || !Number.isFinite(Number(paymentAmount)) || Number(paymentAmount) <= 0) return;
    lock.current = true;
    setSaving(true);
    setError(false);
    try {
      const payment = financePayments(paymentAmount.trim().replace(",", "."), date)[0];
      paymentKey.current ??= payment.request_key;
      const result = await api.financePayment(target, operation.user_id, { ...payment, request_key: paymentKey.current });
      onSaved("payment", result);
    } catch {
      setError(true);
    } finally {
      setSaving(false);
      lock.current = false;
    }
  }

  if (draft) return <FinanceReview operation={draft} lang={lang} onCancel={() => {
    prepareLock.current = false;
    setDraft(null);
  }}
    onSaved={(_, reused) => onSaved(reused ? "existing" : "new")} />;

  const paymentOptions = initialTargetTransactionId === null
    ? open
    : open?.filter((row) => String(row.transaction_id) === String(initialTargetTransactionId));

  return (
    <div className="finance-review" dir={lang === "ar" ? "rtl" : "ltr"}>
      {!paymentOnly && <>
        <p>{tr("Nouvelle opération ou règlement d’une opération déjà enregistrée ?", "عملية جديدة وإلا خلاص لعملية مسجّلة؟")}</p>
        <p>{operation.amount_tnd} {tr("DT", "د.ت")}</p>
        <div className="finance-actions">
          <button className="finance-button finance-button-primary" type="button" disabled={saving} onClick={() => { setMode("new"); setError(false); }}>{tr("Nouvelle opération", "عملية جديدة")}</button>
          <button className="finance-button finance-button-secondary" type="button" disabled={saving} onClick={() => {
            setMode("payment");
            setError(false);
            paymentKey.current = null;
          }}>{tr("Régler une opération existante", "نخلّص عملية مسجّلة")}</button>
          <button className="finance-button finance-button-secondary" type="button" disabled={saving} onClick={onCancel}>{tr("Annuler", "ألغِ")}</button>
        </div>
      </>}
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
        <button className="finance-button finance-button-primary" type="submit" disabled={prepareLock.current}>{tr("Vérifier avant d’enregistrer", "ثبّت قبل التسجيل")}</button>
      </form>}
      {mode === "payment" && <form onSubmit={settle}>
        {open === null && !error && <p role="status">{tr("Chargement…", "نحضّروا…")}</p>}
        {error && open === null && <button className="finance-button finance-button-secondary" type="button" onClick={() => {
          setError(false);
          setReloadOpen((count) => count + 1);
        }}>{tr("Réessayer le chargement", "عاود حمّل العمليات")}</button>}
        {paymentOptions?.length === 0 && <p>{tr(
          initialTargetTransactionId === null
            ? "Aucune opération avec un solde connu à régler."
            : "Cette opération n’a plus de solde connu à régler.",
          initialTargetTransactionId === null
            ? "ما فماش عملية بباقي معروف للخلاص."
            : "العملية هاذي ما عادش عندها باقي معروف للخلاص.",
        )}</p>}
        {paymentOptions?.length > 0 && <>
          {allowPaymentAmountEdit && <label>{tr("Montant du versement", "مبلغ الخلاص")}
            <input inputMode="decimal" pattern="[0-9]+([.,][0-9]{1,3})?" required disabled={saving}
              value={paymentAmount} onChange={(event) => {
                paymentKey.current = null;
                setPaymentAmount(event.target.value);
                onPaymentAmountChange?.(event.target.value);
              }} />
          </label>}
          <label>{tr("Opération à régler", "العملية اللي باش تخلّصها")}
            <select required value={target} onChange={(event) => {
              paymentKey.current = null;
              setTarget(event.target.value);
            }} disabled={saving || initialTargetTransactionId !== null}>
              <option value="">{tr("Choisir", "اختار")}</option>
              {paymentOptions.map((row) => <option value={row.transaction_id} key={row.transaction_id}>
                #{row.transaction_id} · {row.transaction_date} · {translateLabel(row.category_name, lang)} · {row.remaining_tnd} DT
              </option>)}
            </select>
          </label>
          <label>{tr("Date du paiement", "نهار الخلاص")}
            <input type="date" required disabled={saving} value={date} onChange={(event) => {
              paymentKey.current = null;
              setDate(event.target.value);
            }} />
          </label>
          <button className="finance-button finance-button-primary" type="submit"
            disabled={saving || !target || !date || !Number.isFinite(Number(paymentAmount)) || Number(paymentAmount) <= 0}>
            {tr("Confirmer le versement", "ثبّت الخلاص")}
          </button>
        </>}
        {paymentOnly && <button className="finance-button finance-button-secondary" type="button" disabled={saving}
          onClick={onCancel}>{tr("Annuler", "ألغِ")}</button>}
      </form>}
      {error && <p role="alert">{tr("Vérifie le solde et la connexion locale.", "ثبّت في الباقي والاتصال.")}</p>}
    </div>
  );
}
