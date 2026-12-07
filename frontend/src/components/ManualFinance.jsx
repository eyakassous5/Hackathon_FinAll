import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { FinanceReview, financePayments, financeText, localDate } from "./FinanceReview";
import { translateLabel } from "../i18n";

export default function ManualFinance({ userId, lang, onSaved, initialOpen = false }) {
  const [type, setType] = useState("Expense");
  const [categories, setCategories] = useState(null);
  const [draft, setDraft] = useState(null);
  const [isOpen, setIsOpen] = useState(initialOpen);
  const [message, setMessage] = useState(null);
  const prepareLock = useRef(false);
  const tr = (fr, tn) => financeText(lang, fr, tn);

  useEffect(() => {
    let active = true;
    setCategories(null);
    api.categories(type).then((rows) => { if (active) setCategories(rows); })
      .catch(() => { if (active) setCategories(false); });
    return () => { active = false; };
  }, [type]);

  function prepare(event) {
    event.preventDefault();
    if (prepareLock.current) return;
    prepareLock.current = true;
    const values = new FormData(event.currentTarget);
    const paid = values.get("paid").trim().replace(",", ".");
    if (Number(paid) > 0 && !values.get("paymentDate")) {
      prepareLock.current = false;
      setMessage("date");
      return;
    }
    setMessage(null);
    setDraft({
      user_id: userId, request_key: crypto.randomUUID(), input_source: "Manual",
      transaction_type: type, category: values.get("category"), transaction_date: values.get("date"),
      amount_tnd: values.get("amount").replace(",", "."), invoice_reference: values.get("reference").trim() || null,
      counterparty_name: values.get("party").trim() || null, description: values.get("description").trim() || null,
      due_date: values.get("due") || null,
      payments: financePayments(paid === "" ? null : paid, values.get("paymentDate")),
    });
  }

  return (
    <details
      id="ajouter-operation"
      className="finance-review"
      dir={lang === "ar" ? "rtl" : "ltr"}
      open={isOpen}
      onToggle={(event) => setIsOpen(event.currentTarget.open)}
    >
      <summary>{tr("Ajouter une opération", "زيد عملية")}</summary>
      <form hidden={Boolean(draft)} onSubmit={prepare}>
        <label>{tr("Type", "النوع")}
          <select value={type} onChange={(event) => setType(event.target.value)}>
            <option value="Expense">{tr("Achat", "شراء")}</option>
            <option value="Income">{tr("Vente", "بيع")}</option>
          </select>
        </label>
        <label>{tr("Catégorie", "الصنف")}
          <select required name="category" key={type}>
            <option value="">{tr("Choisir", "اختار")}</option>
            {categories && categories.map((row) => (
              <option key={row.category_id} value={row.category_name}>{translateLabel(row.category_name, lang)}</option>
            ))}
          </select>
        </label>
        {categories === false && <p role="alert">{tr("Catégories indisponibles.", "الأصناف موش متاحة.")}</p>}
        <label>{tr("Date de l’opération", "نهار العملية")}<input required type="date" name="date" defaultValue={localDate()} /></label>
        <label>{tr("Montant total (DT)", "المبلغ الكلّ (د.ت)")}<input required inputMode="decimal" pattern="[0-9]+([.,][0-9]{1,3})?" name="amount" /></label>
        <label>{tr("Déjà payé (0 si aucun paiement)", "قدّاش تخلّص (صفر كان ما تخلّص شي)")}<input inputMode="decimal" pattern="[0-9]+([.,][0-9]{1,3})?" name="paid" /></label>
        <label>{tr("Date du paiement", "نهار الخلاص")}<input type="date" name="paymentDate" /></label>
        <label>{tr("Référence", "المرجع")}<input name="reference" maxLength={160} /></label>
        <label>{type === "Income" ? tr("Client", "الحريف") : tr("Fournisseur", "المزوّد")}<input name="party" maxLength={200} /></label>
        <label>{tr("Description", "التفاصيل")}<input name="description" /></label>
        <label>{tr("Échéance", "آخر أجل للخلاص")}<input name="due" type="date" /></label>
        {message === "date" && <p role="alert">{tr("Indique la date du paiement.", "حطّ نهار الخلاص.")}</p>}
        <button className="finance-button finance-button-primary" type="submit" disabled={!categories || prepareLock.current}>{tr("Vérifier avant d’enregistrer", "ثبّت قبل التسجيل")}</button>
      </form>
      {draft && <FinanceReview operation={draft} lang={lang} onCancel={() => {
        prepareLock.current = false;
        setDraft(null);
      }}
        onSaved={(_, reused) => {
          prepareLock.current = false;
          setDraft(null);
          setMessage(reused ? "existing" : "saved");
          onSaved();
        }} />}
      {message === "saved" && <p role="status">{tr("Opération enregistrée.", "تسجّلت العملية.")}</p>}
      {message === "existing" && <p role="status">{tr("Opération existante utilisée.", "استعملنا العملية المسجّلة.")}</p>}
    </details>
  );
}
