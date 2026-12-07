import { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";
import ManualFinance from "../components/ManualFinance.jsx";
import VoiceFinance from "../components/VoiceFinance.jsx";

import "./money.css";

const FILTERS = ["all", "Expense", "Income"];

function speak(text, lang) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang === "ar" ? "ar-TN" : "fr-FR";
  utterance.rate = 0.95;
  window.speechSynthesis.speak(utterance);
}

function SourceIcon({ source }) {
  if (source === "Voice") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <rect x="9" y="3" width="6" height="12" rx="3" />
        <path d="M5 11a7 7 0 0 0 14 0M12 18v3m-4 0h8" />
      </svg>
    );
  }
  if (source === "OCR") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 8V5a1 1 0 0 1 1-1h3m8 0h3a1 1 0 0 1 1 1v3m0 8v3a1 1 0 0 1-1 1h-3m-8 0H5a1 1 0 0 1-1-1v-3" />
        <circle cx="12" cy="12" r="3" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="m4 16-.8 4.8L8 20l11-11-4-4L4 16Z" />
      <path d="m13.5 6.5 4 4" />
    </svg>
  );
}

function TransactionIcon({ type }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      {type === "Income"
        ? <path d="M12 19V5m-6 6 6-6 6 6" />
        : <path d="M12 5v14m-6-6 6 6 6-6" />}
    </svg>
  );
}

export default function Money({ userId, databaseMode }) {
  const { t, lang, setLang, lib, dateFr, num } = useLang();
  const [transactions, setTransactions] = useState(null);
  const [v2Kpis, setV2Kpis] = useState(null);
  const [filter, setFilter] = useState("all");
  const [reload, setReload] = useState(0);
  const [paymentFor, setPaymentFor] = useState(null);
  const highlightedTransactionId = new URLSearchParams(window.location.search).get("transaction_id");

  useEffect(() => {
    let active = true;
    setTransactions(null);
    setV2Kpis(null);
    const request = databaseMode === "local_v2"
      ? api.dashboard(userId).then((dashboard) => {
        const requiredMetrics = [
          "difference_ventes_depenses",
          "depenses_decaissees",
          "dettes",
          "paiements_historiques_inconnus",
        ];
        if (dashboard.database_mode !== "local_v2"
          || requiredMetrics.some((key) => !(key in (dashboard.kpis || {})))) {
          const error = new Error("Le backend n'expose pas les indicateurs financiers V2.");
          error.code = "V2_METRICS_MISSING";
          throw error;
        }
        if (active) setV2Kpis(dashboard.kpis);
        return dashboard.transactions.map((item) => ({
          transaction_id: item.id,
          transaction_date: item.date,
          transaction_type: item.type,
          category: item.categorie,
          amount_tnd: item.montant,
          input_source: item.saisie,
          confirmation_status: item.confirmee ? "Confirmed" : "Pending",
          payment_status: item.paiement,
          known_paid_tnd: item.montant_regle,
          remaining_tnd: item.montant_restant,
          payment_history_verified: item.historique_paiement_verifie,
        }))
      })
      : api.transactions(userId);
    request
      .then((rows) => {
        if (!Array.isArray(rows)) throw new Error("Réponse transactions invalide");
        if (active) setTransactions(rows);
      })
      .catch((error) => {
        if (active) setTransactions(error.code === "V2_METRICS_MISSING" ? "mode_error" : "error");
      });
    return () => { active = false; };
  }, [databaseMode, userId, reload]);

  useEffect(() => () => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }, []);

  useEffect(() => {
    if (!highlightedTransactionId || !Array.isArray(transactions)) return;
    const exists = transactions.some(
      (item) => String(item.transaction_id) === highlightedTransactionId,
    );
    if (!exists) return;
    document.getElementById(`money-transaction-${highlightedTransactionId}`)
      ?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [highlightedTransactionId, transactions]);

  const amountFormatter = useMemo(
    () => new Intl.NumberFormat(lang === "ar" ? "ar-TN" : "fr-TN", { maximumFractionDigits: 3 }),
    [lang],
  );
  const formatAmount = (amount) =>
    `${amountFormatter.format(Number(amount))}\u00a0${lang === "ar" ? "د.ت" : "DT"}`;

  const confirmed = Array.isArray(transactions)
    ? transactions.filter((item) => item.confirmation_status === "Confirmed")
    : [];
  const transactionTotals = {
    sales: confirmed
      .filter((item) => item.transaction_type === "Income")
      .reduce((sum, item) => sum + Number(item.amount_tnd), 0),
    purchases: confirmed
      .filter((item) => item.transaction_type === "Expense")
      .reduce((sum, item) => sum + Number(item.amount_tnd), 0),
  };
  const totals = v2Kpis
    ? {
      sales: Number(v2Kpis.revenus_confirmes),
      purchases: Number(v2Kpis.depenses_confirmees),
    }
    : transactionTotals;
  const isV2 = databaseMode === "local_v2";
  const visible = Array.isArray(transactions)
    ? transactions.filter((item) => filter === "all" || item.transaction_type === filter)
    : [];
  const summarySpeech = t("money.summary.speech", {
    sales: formatAmount(totals.sales),
    purchases: formatAmount(totals.purchases),
    difference: formatAmount(totals.sales - totals.purchases),
  });

  return (
    <main className="money-page">
      <section className="money-hero">
        <div className="money-wrap">
          <div className="money-heading">
            <div>
              <p className="money-eyebrow">RIZ9I</p>
              <h1>{t("money.title")}</h1>
              <p className="money-subtitle">{t("money.subtitle")}</p>
            </div>
            <div className="langs" role="group" aria-label="Langue / اللغة">
              <button type="button" aria-pressed={lang === "fr"} onClick={() => setLang("fr")}>Français</button>
              <button type="button" aria-pressed={lang === "ar"} onClick={() => setLang("ar")}>العربية</button>
            </div>
          </div>

          <section className="money-overview" aria-labelledby="money-overview-title">
            <h2 id="money-overview-title">{t("money.summary")}</h2>
            {Array.isArray(transactions) ? (
              <>
                <div className={`money-totals${isV2 ? " money-totals-v2" : ""}`}>
                  <div>
                    <span>{t("money.sales")}</span>
                    <strong className="money-positive" dir="auto">{formatAmount(totals.sales)}</strong>
                  </div>
                  <div>
                    <span>{t("money.purchases")}</span>
                    <strong dir="auto">{formatAmount(totals.purchases)}</strong>
                  </div>
                  <div>
                    <span>{t("money.difference")}</span>
                    <strong className={totals.sales >= totals.purchases ? "money-positive" : "money-negative"} dir="auto">
                      {formatAmount(totals.sales - totals.purchases)}
                    </strong>
                  </div>
                  {isV2 && v2Kpis && <>
                    <div><span>{t("money.cash.received")}</span><strong dir="auto">{formatAmount(v2Kpis.revenus_encaisses)}</strong></div>
                    <div><span>{t("money.cash.paid")}</span><strong dir="auto">{formatAmount(v2Kpis.depenses_decaissees)}</strong></div>
                    <div><span>{t("money.receivables")}</span><strong dir="auto">{formatAmount(v2Kpis.creances)}</strong></div>
                    <div><span>{t("money.payables")}</span><strong dir="auto">{formatAmount(v2Kpis.dettes)}</strong></div>
                    <div><span>{t("money.unknown.history")}</span><strong>{num(v2Kpis.paiements_historiques_inconnus)}</strong></div>
                  </>}
                </div>
                <p className="money-note">{t(isV2 ? "money.summary.v2.note" : "money.summary.note")}</p>
                <button type="button" className="money-listen" onClick={() => speak(summarySpeech, lang)}>
                  <span aria-hidden="true">◖)))</span>
                  {t("money.listen")}
                </button>
              </>
            ) : (
              <p className="money-note" role="status">
                  {transactions === null ? t("money.loading")
                    : t(transactions === "mode_error" ? "money.v2.error" : "money.error")}
              </p>
            )}
          </section>
        </div>
      </section>

      <section className="money-content money-wrap" aria-labelledby="money-history-title">
        {databaseMode === "local_v2" && (
          <ManualFinance
            userId={userId}
            lang={lang}
            initialOpen={window.location.hash === "#ajouter-operation"}
            onSaved={() => setReload((n) => n + 1)}
          />
        )}
        <div className="money-history-heading">
          <div>
            <h2 id="money-history-title">{t("tx.title")}</h2>
            {Array.isArray(transactions) && (
              <p className="money-count">{t("money.count", { n: num(visible.length) })}</p>
            )}
          </div>
          <div className="money-filters" role="group" aria-label={t("tx.title")}>
            {FILTERS.map((key, index) => (
              <button
                key={key}
                type="button"
                aria-pressed={filter === key}
                onClick={() => setFilter(key)}
              >
                {t("money.filters")[index]}
              </button>
            ))}
          </div>
        </div>

        {transactions === null ? (
          <p className="money-state" role="status">{t("money.loading")}</p>
        ) : transactions === "error" || transactions === "mode_error" ? (
          <div className="money-state money-state-error" role="alert">
            <p>{t(transactions === "mode_error" ? "money.v2.error" : "money.error")}</p>
            <button type="button" onClick={() => setReload((value) => value + 1)}>{t("money.retry")}</button>
          </div>
        ) : visible.length === 0 ? (
          <p className="money-state">{t("money.empty")}</p>
        ) : (
          <div className="money-cards">
            {visible.map((item) => {
              const isSale = item.transaction_type === "Income";
              return (
                <article
                  className={`money-card${String(item.transaction_id) === highlightedTransactionId ? " money-card--highlighted" : ""}`}
                  id={`money-transaction-${item.transaction_id}`}
                  key={item.transaction_id}
                >
                  <div className={`money-kind-icon ${isSale ? "is-sale" : "is-purchase"}`} aria-hidden="true">
                    <TransactionIcon type={item.transaction_type} />
                  </div>
                  <div className="money-card-main">
                    <div className="money-card-title">
                      <h3>{t(isSale ? "money.sale" : "money.purchase")}</h3>
                      <strong className={isSale ? "money-positive" : ""} dir="auto">
                        {formatAmount(item.amount_tnd)}
                      </strong>
                    </div>
                    <div className="money-card-details">
                      <span><b>{t("money.category")}:</b> {lib(item.category)}</span>
                      <span><b>{t("money.date")}:</b> {dateFr(item.transaction_date)}</span>
                    </div>
                    <div className="money-card-badges">
                      <span className={`money-status payment-${item.payment_status.toLowerCase()}`}>
                        {t("money.payment")}: {item.payment_status === "Unknown"
                          ? t("money.payment.unknown") : lib(item.payment_status)}
                      </span>
                      {item.confirmation_status !== "Confirmed" && (
                        <span className="money-status money-pending">{t("money.confirmation.pending")}</span>
                      )}
                      <span className="money-source">
                        <SourceIcon source={item.input_source} />
                        {t(`money.source.${item.input_source.toLowerCase()}`)}
                      </span>
                    </div>
                    {isV2 && (
                      <div className="money-settlement">
                        <strong>{t("money.settlement.details")}</strong>
                        <span>{t("money.settlement.total")}: {formatAmount(item.amount_tnd)}</span>
                        <span>{t("money.settlement.paid")}: {item.known_paid_tnd == null
                          ? t("money.value.unknown") : formatAmount(item.known_paid_tnd)}</span>
                        <span>{t("money.settlement.remaining")}: {item.remaining_tnd == null
                          ? t("money.value.unknown") : formatAmount(item.remaining_tnd)}</span>
                        {item.confirmation_status === "Confirmed" && item.remaining_tnd != null
                          && Number(item.remaining_tnd) > 0 && (
                            paymentFor === item.transaction_id ? (
                              <VoiceFinance
                                operation={{
                                  user_id: userId,
                                  amount_tnd: String(item.remaining_tnd),
                                  transaction_date: item.transaction_date,
                                }}
                                lang={lang}
                                paymentOnly
                                initialMode="payment"
                                initialTargetTransactionId={item.transaction_id}
                                onSaved={() => {
                                  setPaymentFor(null);
                                  setReload((count) => count + 1);
                                }}
                                onCancel={() => setPaymentFor(null)}
                              />
                            ) : (
                              <button
                                type="button"
                                className="money-add-payment"
                                onClick={() => setPaymentFor(item.transaction_id)}
                              >
                                {t("money.add.payment")}
                              </button>
                            )
                          )}
                      </div>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}
