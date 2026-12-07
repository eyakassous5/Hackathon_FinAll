
import { useState, useEffect, useRef } from "react";
import { confirmOcrTransaction, scanDocument } from "./ocrApi";
import { FinanceReview, financePayments, financeText } from "../components/FinanceReview";
import VoiceFinance from "../components/VoiceFinance";
import "./ocr.css";

// ==========================================
// TRADUCTIONS
// ==========================================

const translations = {
  fr: {
    title: "Mon espace factures",
    subtitle: "Comprendre et suivre mes achats et mes ventes",
    upload: "Ajouter une facture",
    photo: "Choisissez une photo de votre facture ou de votre reçu",
    documentLanguage: "Langue de la facture",
    scan: "Lire ma facture",
    loading: "Nous lisons votre facture...",
    loadingMessage: "Vous pourrez vérifier les informations ensuite.",
    original: "Ma facture originale",
    ready: "Votre facture a été lue !",
    amount: "Montant total",
    supplier: "Fournisseur",
    seller: "Vendeur indiqué",
    date: "Date",
    operation: "Type d'opération",
    income: "Entrée d'argent / Vente",
    expense: "Dépense / Achat",
    payment: "Paiement",
    paid: "Entièrement payé",
    partial: "Payé en partie",
    pending: "Pas encore payé",
    category: "Catégorie",
    unknown: "À vérifier",
    verifyAmount: "Pouvez-vous vérifier ce montant ?",
    suggested: "Montant trouvé sur votre facture",
    useAmount: "Utiliser ce montant",
    listen: "Écouter le résultat",
    correct: "Je veux corriger",
    confirm: "Oui, c'est correct",
    question: "Ces informations sont-elles correctes ?",
    verified: "Opération enregistrée !",
    newDocument: "Ajouter une autre facture",
    developer: "Mode développeur",
    finish: "Terminer la correction",
    selectImage: "Choisissez d'abord une facture.",
    error: "Nous n'avons pas pu lire votre facture.",
    required: "Vérifiez les informations avant de continuer.",
    business: "Cette facture concerne-t-elle votre activité ?",
    yes: "Oui",
    no: "Non",
    review: "Certaines informations doivent être vérifiées.",
    unsupported: "Pour le moment, seules les factures peuvent être enregistrées.",
    unsupportedV2: "Un devis, bon de livraison ou justificatif seul ne crée pas une nouvelle opération.",
    quoteCannotRegister: "Ce devis n’est pas une dépense réelle. Il ne peut pas être enregistré comme transaction.",
    foreign: "La devise de cette facture doit être vérifiée.",
    currencyField: "Devise indiquée sur le document",
    missingFields: "Pour continuer, vérifiez ces champs",
    fullPaidOnly: "Pour le moment, seules les factures entièrement payées peuvent être enregistrées.",
    saveInvalid: "Vérifiez le montant, la date et la catégorie, puis réessayez.",
    saveError: "L’opération n’a pas été enregistrée. Vérifiez votre connexion puis réessayez. Vos informations sont conservées.",
    saving: "Enregistrement de votre opération…",
    savedAmount: "Montant enregistré",
    savedType: "Nature de l’opération",
    viewMoney: "Voir mon argent",
    voiceUnavailable: "La lecture vocale n'est pas disponible sur cet appareil.",
    paidAmount: "Déjà payé",
    receivedAmount: "Déjà reçu",
    remainingPayment: "Reste à payer",
    remainingReceipt: "Reste à recevoir",
    insight: "Ce que cela signifie pour votre activité",
    progress: "Progression du paiement",
    description: "Détails de l'opération",
    reference: "Numéro de facture",
    partialError: "Vérifiez le montant déjà payé ou reçu.",
    paymentCheck: "Confirmez la situation du paiement.",
    personal: "Cette facture ne concerne pas votre activité.",
    receiptNature: "Que représente ce ticket ?",
    receiptTransaction: "Un ticket commercial pour un achat ou une vente",
    receiptPayment: "Un versement sur une opération déjà enregistrée",
    receiptPaymentAmount: "Montant du versement indiqué sur le justificatif",
    receiptPaymentHint: "Vérifiez le montant, puis choisissez l’opération déjà enregistrée à régler. Aucune nouvelle opération ne sera créée.",
    receiptPaymentSaved: "Versement enregistré sur l’opération existante.",
    missingReceiptPayment: "Le montant du versement n’est pas connu. Saisissez-le seulement s’il est lisible sur le document.",
    currency: "DT",
    proposed: "Informations proposées, à vérifier"
  },

  ar: {
    title: "الفواتير متاعي",
    subtitle: "تابع الشراء والبيع متاع خدمتك",
    upload: "زيد فاتورة",
    photo: "صوّر الفاتورة ولا اختار تصويرة",
    documentLanguage: "لغة الفاتورة",
    scan: "اقرالي الفاتورة",
    loading: "قاعدين نقراو في الفاتورة...",
    loadingMessage: "بعد تنجم تتثبت من المعلومات",
    original: "الفاتورة الأصلية",
    ready: "قرينا الفاتورة متاعك!",
    amount: "المبلغ الجملي",
    supplier: "المزوّد",
    seller: "البائع في الفاتورة",
    date: "التاريخ",
    operation: "نوع العملية",
    income: "مدخول / بيع",
    expense: "مصروف / شراء",
    payment: "الخلاص",
    paid: "خالص الكل",
    partial: "خالص جزء",
    pending: "مازال ما تخلّصش",
    category: "نوع المصروف ولا المدخول",
    unknown: "يلزم نتثبتو",
    verifyAmount: "تنجم تتثبت من المبلغ؟",
    suggested: "المبلغ اللي لقيناه في الفاتورة",
    useAmount: "استعمل المبلغ هذا",
    listen: "اسمع النتيجة",
    correct: "نحب نصلّح",
    confirm: "إي، صحيح",
    question: "المعلومات هاذي صحيحة؟",
    verified: "تسجّلت العملية!",
    newDocument: "نزيد فاتورة أخرى",
    developer: "المعلومات التقنية",
    finish: "كمّلت التصليح",
    selectImage: "اختار فاتورة قبل",
    error: "ما نجمناش نقراو الفاتورة",
    required: "تثبت من المعلومات قبل ما تكمل",
    business: "الفاتورة هاذي تخص خدمتك؟",
    yes: "إي",
    no: "لا",
    review: "فما معلومات يلزم تتثبت منها",
    unsupported: "في الوقت الحالي، نسجّلوا كان الفواتير",
    unsupportedV2: "التقدير ولا وصل التسليم ولا إثبات الخلاص وحدو ما يعملش عملية جديدة.",
    quoteCannotRegister: "التقدير موش مصروف حقيقي، وما ينجمش يتسجّل كعملية مالية.",
    foreign: "يلزم تتثبت من العملة",
    currencyField: "العملة المكتوبة في الوثيقة",
    missingFields: "باش تكمل، ثبّت في المعلومات هاذي",
    fullPaidOnly: "في الوقت الحالي، نسجّلوا كان الفاتورة اللي تخلّصت كاملة.",
    saveInvalid: "ثبّت في المبلغ والتاريخ والصنف، وعاود جرّب.",
    saveError: "ما تسجّلتش العملية. ثبّت في الاتصال وعاود جرّب. معلوماتك مازالت موجودة.",
    saving: "قاعدين نسجّلوا العملية…",
    savedAmount: "المبلغ اللي تسجّل",
    savedType: "نوع العملية",
    viewMoney: "نشوف فلوسي",
    voiceUnavailable: "الصوت موش متوفر في الجهاز هذا",
    paidAmount: "اللي خلّصتو",
    receivedAmount: "الفلوس اللي قبضتها",
    remainingPayment: "مازال عليك",
    remainingReceipt: "مازال عند الحريف",
    insight: "شنوة معناها لخدمتك؟",
    progress: "قداش تخلّص من المبلغ",
    description: "تفاصيل العملية",
    reference: "رقم الفاتورة",
    partialError: "تثبت من المبلغ اللي تخلّص",
    paymentCheck: "تثبت من حالة الخلاص",
    personal: "الفاتورة هاذي ما تخصش خدمتك",
    receiptNature: "شنوة يمثّل التذكرة هاذي؟",
    receiptTransaction: "تذكرة شراء ولا بيع متاع الخدمة",
    receiptPayment: "خلاص لعملية مسجّلة قبل",
    receiptPaymentAmount: "مبلغ الخلاص المكتوب في الوصل",
    receiptPaymentHint: "ثبّت في المبلغ، وبعد اختار العملية المسجّلة. ما باش نعملوش عملية جديدة.",
    receiptPaymentSaved: "تسجّل الخلاص للعملية المسجّلة.",
    missingReceiptPayment: "مبلغ الخلاص موش معروف. اكتب كان المبلغ اللي ظاهر في الوثيقة.",
    currency: "دينار",
    proposed: "معلومات مقترحة، يلزم تتثبت منها"
  }
};

// ==========================================
// CATEGORIES FINANCIERES
// ==========================================

const categories = {
  Income: [
    ["Ventes produits", "Vente de produits", "بيع المنتوجات"],
    ["Prestations", "Services", "خدمات"]
  ],

  Expense: [
    ["Matières premières", "Matières et fournitures", "مواد أولية"],
    ["Transport", "Transport", "نقل"],
    ["Loyer", "Loyer", "كراء"],
    ["Électricité et eau", "Eau et électricité", "ضو وماء"],
    ["Main-d'œuvre", "Main-d'œuvre", "خلاص الخدمة"],
    ["Emballage", "Emballage", "تغليف"],
    ["Marketing", "Publicité", "إشهار"],
    ["Autres charges", "Autres dépenses", "مصاريف أخرى"]
  ]
};

function createSubmissionId() {
  const bytes = new Uint8Array(16);
  window.crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function fitsDatabaseAmount(value) {
  const cents = value * 100;
  const roundedCents = Math.round(cents);
  return (
    Number.isSafeInteger(roundedCents) &&
    Math.abs(cents - roundedCents) < 1e-7 &&
    value <= 99_999_999.99
  );
}

export default function OCRScanner({
  userId = 1,
  databaseMode,
  onNavigate,
  onNavigateTo,
  onLanguageChange,
} = {}) {

  // ==========================================
  // ETATS REACT
  // ==========================================

  const [language, setLanguage] = useState("fr");
  const [lang, setLang] = useState("fr");

  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [financial, setFinancial] = useState(null);

  const [editing, setEditing] = useState(false);
  const [validated, setValidated] = useState(false);

  const [amountReviewed, setAmountReviewed] = useState(false);
  const [paymentReviewed, setPaymentReviewed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedTransaction, setSavedTransaction] = useState(null);
  const [financeDraft, setFinanceDraft] = useState(null);
  const [receiptRole, setReceiptRole] = useState("");
  const [receiptPaymentAmount, setReceiptPaymentAmount] = useState("");
  const [paymentSaved, setPaymentSaved] = useState(null);
  const [reused, setReused] = useState(false);
  const [paymentDate, setPaymentDate] = useState("");
  const submissionId = useRef(null);
  const savingRef = useRef(false);

  const [error, setError] = useState("");
  const [technicalError, setTechnicalError] = useState("");
  const [fileKey, setFileKey] = useState(0);

  const t = translations[language];
  const v2 = databaseMode === "local_v2";
  const ft = (fr, tn) => financeText(language, fr, tn);

  // ==========================================
  // PREVISUALISATION
  // ==========================================

  useEffect(() => {

    if (!file) {
      setPreview("");
      return;
    }

    const url = URL.createObjectURL(file);

    setPreview(url);

    return () => URL.revokeObjectURL(url);

  }, [file]);

  useEffect(() => {

    return () => {

      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }

    };

  }, []);

  function stopSpeech() {

    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }

  }

  function changeLanguage(nextLanguage) {

    stopSpeech();
    setLanguage(nextLanguage);
    onLanguageChange?.(nextLanguage);
    if (!onLanguageChange) {
      try {
        localStorage.setItem("riz9i-lang", nextLanguage);
      } catch {
        // The standalone OCR page can be used with storage disabled.
      }
    }
    setError("");

  }

  // ==========================================
  // IMPORTATION DU DOCUMENT
  // ==========================================

  function handleFile(event) {

    const selected = event.target.files[0];

    if (!selected) return;

    stopSpeech();

    setFile(selected);
    setResult(null);
    setFinancial(null);
    setError("");
    setTechnicalError("");
    setValidated(false);
    setSavedTransaction(null);
    setFinanceDraft(null);
    setReceiptRole("");
    setReceiptPaymentAmount("");
    setPaymentSaved(null);
    savingRef.current = false;
    submissionId.current = null;
    setEditing(false);
    setAmountReviewed(false);
    setPaymentReviewed(false);

  }

  // ==========================================
  // APPEL API OCR
  // ==========================================

  async function handleScan() {

    if (!file) {
      setError(t.selectImage);
      return;
    }

    stopSpeech();

    setLoading(true);
    setFinanceDraft(null);
    setReceiptRole("");
    setReceiptPaymentAmount("");
    setPaymentSaved(null);
    savingRef.current = false;
    setPaymentDate("");
    setReused(false);
    setError("");
    setTechnicalError("");
    setResult(null);
    setFinancial(null);
    setValidated(false);
    setEditing(false);
    setAmountReviewed(false);
    setPaymentReviewed(false);

    try {

      const data = await scanDocument(file, lang);

      const extracted = {
        ...data.financial_data,
        due_date: data.financial_data.due_date ?? data.deterministic_checks?.detected_due_date,
      };

      const detected =
        data.deterministic_checks?.detected_total_tnd;

      const mismatch =
        detected != null &&
        detected !== extracted.amount_tnd;

      // Ne pas modifier le JSON original.
      // Proposer le montant Python dans le formulaire.

      if (mismatch) {
        extracted.amount_tnd = detected;
      }

      // Baya doit confirmer explicitement le paiement
      // et le caractere professionnel.

      extracted.is_business_transaction = null;

      setResult(data);
      setFinancial(extracted);
      const documentCanBeRecorded = extracted.document_type === "Invoice";
      const categoryIsValid = (categories[extracted.transaction_type] || [])
        .some(item => item[0] === extracted.category);
      const extractedAmount = Number(extracted.amount_tnd);
      const needsCorrection = v2 && documentCanBeRecorded && (
        !Number.isFinite(extractedAmount) ||
        extractedAmount <= 0 ||
        !extracted.transaction_date ||
        !["Income", "Expense"].includes(extracted.transaction_type) ||
        !categoryIsValid ||
        !extracted.currency
      );
      setEditing(needsCorrection);

    } catch (err) {

      setError(t.error);
      setTechnicalError(err.message);

    } finally {

      setLoading(false);

    }

  }

  // ==========================================
  // MODIFICATION DES INFORMATIONS
  // ==========================================

  function updateField(field, value) {

    stopSpeech();
    submissionId.current = null;
    setSavedTransaction(null);

    setFinancial(previous => ({
      ...previous,
      [field]: value
    }));

    setValidated(false);
    setError("");

    if (field === "amount_tnd") {

      setAmountReviewed(false);
      setPaymentReviewed(false);

    }

    if (field === "paid_amount_tnd") {
      setPaymentReviewed(false);
    }

    if (field === "payment_status") {
      setPaymentReviewed(false);
    }

  }

  // ==========================================
  // VALIDATION ET LIBELLES
  // ==========================================

  const detectedTotal =
    result?.deterministic_checks?.detected_total_tnd;

  const originalLLMAmount =
    result?.financial_data?.amount_tnd;

  const amountMismatch =
    detectedTotal != null &&
    detectedTotal !== originalLLMAmount;

  const supportedDocument =
    financial?.document_type === "Invoice" ||
    (v2 && financial?.document_type === "Receipt" && receiptRole === "transaction");

  const isReceiptPayment =
    v2 && financial?.document_type === "Receipt" && receiptRole === "payment";

  const needsReceiptClarification =
    v2 && financial?.document_type === "Receipt" && !receiptRole;

  const availableCategories =
    categories[financial?.transaction_type] || [];

  const categoryLabel =
    availableCategories.find(
      item => item[0] === financial?.category
    )?.[language === "ar" ? 2 : 1] || t.unknown;

  const isIncome =
    financial?.transaction_type === "Income";

  const knownDirection =
    ["Income", "Expense"].includes(
      financial?.transaction_type
    );

  const operationLabel =
    financial?.transaction_type === "Income"
      ? t.income
      : financial?.transaction_type === "Expense"
        ? t.expense
        : t.unknown;

  const missingCorrectionFields = [];
  if (v2 && supportedDocument) {
    const amountValue = Number(financial?.amount_tnd);
    if (!Number.isFinite(amountValue) || amountValue <= 0) missingCorrectionFields.push(t.amount);
    if (!financial?.transaction_date) missingCorrectionFields.push(t.date);
    if (!knownDirection) missingCorrectionFields.push(t.operation);
    if (!availableCategories.some(item => item[0] === financial?.category)) {
        missingCorrectionFields.push(t.category);
    }
    if (!financial?.currency) missingCorrectionFields.push(t.currencyField);
  }

  const paymentLabels = {
    Paid: t.paid,
    Partial: t.partial,
    Pending: t.pending
  };

  const paymentLabel =
    paymentLabels[financial?.payment_status]
      || t.unknown;

  // ==========================================
  // FORMATAGE DES MONTANTS
  // ==========================================

  function formatAmount(value) {

    if (
      value == null ||
      value === "" ||
      !Number.isFinite(Number(value))
    ) {
      return t.unknown;
    }

    return Number(value).toLocaleString(
      language === "ar" ? "ar-TN" : "fr-TN",
      {
        minimumFractionDigits: 0,
        maximumFractionDigits: 3
      }
    );

  }

  function money(value) {

    if (value == null) {
      return t.unknown;
    }

    return `${formatAmount(value)} ${t.currency}`;

  }

  function formatDate(value) {

    if (!value) return t.unknown;

    const parts = value.split("-");

    if (parts.length !== 3) return value;

    return `${parts[2]}/${parts[1]}/${parts[0]}`;

  }

  // ==========================================
  // CALCULS FINANCIERS
  // ==========================================

  const total =
    financial?.amount_tnd == null
      ? null
      : Number(financial.amount_tnd);

  const usableTotal =
    total != null &&
    Number.isFinite(total) &&
    total > 0 &&
    financial?.currency === "TND" &&
    supportedDocument &&
    knownDirection &&
    amountReviewed;

  let proposedPaidAmount = null;

  if (usableTotal) {

    if (financial.payment_status === "Paid") {

      proposedPaidAmount = total;

    } else if (
      financial.payment_status === "Pending"
    ) {

      proposedPaidAmount = 0;

    } else if (
      financial.payment_status === "Partial" &&
      financial.paid_amount_tnd != null
    ) {

      const partial = Number(
        financial.paid_amount_tnd
      );

      if (
        Number.isFinite(partial) &&
        partial > 0 &&
        partial < total
      ) {
        proposedPaidAmount = partial;
      }

    }

  }

  const paidAmount =
    paymentReviewed
      ? proposedPaidAmount
      : null;

  const remainingAmount =
    paidAmount != null && usableTotal
      ? Math.round(
          (total - paidAmount) * 1000
        ) / 1000
      : null;

  const paymentProgress =
    paidAmount != null && total > 0
      ? Math.min(
          100,
          Math.max(0, paidAmount / total * 100)
        )
      : null;

  const paidLabel =
    isIncome
      ? t.receivedAmount
      : t.paidAmount;

  const remainingLabel =
    isIncome
      ? t.remainingReceipt
      : t.remainingPayment;

  // ==========================================
  // PROPOSITION PYTHON
  // ==========================================

  function useSuggestedAmount() {

    stopSpeech();
    submissionId.current = null;
    setSavedTransaction(null);

    if (detectedTotal == null) return;

    setFinancial(previous => ({
      ...previous,
      amount_tnd: detectedTotal
    }));

    setAmountReviewed(true);
    setPaymentReviewed(false);
    setValidated(false);
    setError("");

  }

  // ==========================================
  // EXPLICATION FINANCIERE
  // ==========================================

  function getFinancialInsight() {

    if (
      !usableTotal ||
      paidAmount == null ||
      remainingAmount == null
    ) {
      return t.review;
    }

    if (language === "ar") {

      if (isIncome) {

        return `العملية هاذي قيمتها ${money(total)}.
        قبضت ${money(paidAmount)}
        ومازال عند الحريف ${money(remainingAmount)}.`;

      }

      return `العملية هاذي كلّفتك ${money(total)}.
      خلّصت ${money(paidAmount)}
      ومازال عليك ${money(remainingAmount)}.`;

    }

    if (isIncome) {

      return `Cette opération représente ${money(total)}.
      Vous avez reçu ${money(paidAmount)}.
      Il vous reste ${money(remainingAmount)} à recevoir.`;

    }

    return `Cette opération représente une dépense de
    ${money(total)}. Vous avez payé ${money(paidAmount)}.
    Il vous reste ${money(remainingAmount)} à payer.`;

  }

  // ==========================================
  // ASSISTANCE VOCALE
  // ==========================================

  function listenResult() {

    if (!financial) return;

    if (!("speechSynthesis" in window)) {

      setError(t.voiceUnavailable);
      return;

    }

    stopSpeech();

    let message;

    if (
      !supportedDocument ||
      financial.currency !== "TND"
    ) {

      message = t.review;

    } else if (!amountReviewed) {

      message = language === "ar"
        ? `تثبت من المبلغ متاع الفاتورة.
           المبلغ المقترح ${money(total)}.`
        : `Vérifiez le montant de la facture.
           Le montant proposé est ${money(total)}.`;

    } else if (!paymentReviewed) {

      message = language === "ar"
        ? `المبلغ الجملي ${money(total)}.
           تثبت من حالة الخلاص.`
        : `Le montant total est de ${money(total)}.
           Vérifiez la situation du paiement.`;

    } else {

      message = getFinancialInsight();

      message += language === "ar"
        ? ` نوع العملية ${operationLabel}.
            ${t.question}`
        : ` Type d'opération : ${operationLabel}.
            ${t.question}`;

    }

    const speech =
      new SpeechSynthesisUtterance(message);

    speech.lang =
      language === "ar" ? "ar-TN" : "fr-FR";

    speech.rate = 0.85;

    const voices =
      window.speechSynthesis.getVoices();

    const voice =
      voices.find(v => v.lang === speech.lang) ||
      voices.find(v =>
        v.lang.toLowerCase().startsWith(language)
      );

    if (voice) {
      speech.voice = voice;
    }

    speech.onerror = event => {

      if (
        event.error !== "interrupted" &&
        event.error !== "canceled"
      ) {
        setError(t.voiceUnavailable);
      }

    };

    window.speechSynthesis.speak(speech);

  }

  // ==========================================
  // CONFIRMATION ET ENREGISTREMENT
  // ==========================================

  async function confirmResult() {

    if (savingRef.current) return;
    if (!v2 && databaseMode !== "supabase_v1") {
      setError(ft("Base de données indisponible.", "قاعدة البيانات موش متاحة."));
      return;
    }

    const categoryValid =
      availableCategories.some(
        item => item[0] === financial.category
      );

    if (!supportedDocument) {

      setError(v2 && financial.document_type === "Quote" ? t.quoteCannotRegister : t.unsupported);
      return;

    }

    if (financial.currency !== "TND") {

      setError(t.foreign);
      return;

    }

    if (
      total == null ||
      !Number.isFinite(total) ||
      total <= 0 ||
      !financial.transaction_date ||
      !knownDirection ||
      !categoryValid
    ) {

      setError(t.required);
      setEditing(true);
      return;

    }

    if (financial.is_business_transaction !== true) {

      setError(
        financial.is_business_transaction === false
          ? t.personal
          : t.business
      );

      return;

    }

    if (!v2 && financial.payment_status !== "Paid") {

      setError(t.fullPaidOnly);
      setEditing(true);
      return;

    }

    if (!amountReviewed) {

      setError(t.verifyAmount);
      return;

    }

    if (
      (!v2 && !financial.payment_status) ||
      (financial.payment_status && !paymentReviewed)
    ) {

      setError(t.paymentCheck);
      return;

    }

    if (paidAmount == null && (!v2 || (
      financial.payment_status === "Partial" && financial.paid_amount_tnd != null
    ))) {

      setError(t.partialError);
      setEditing(true);
      return;

    }

    if (!v2 && !fitsDatabaseAmount(total)) {

      setError(t.saveInvalid);
      setEditing(true);
      return;

    }

    if (!v2 && (paidAmount == null || paidAmount !== total)) {

      setError(t.fullPaidOnly);
      setEditing(true);
      return;

    }

    if (v2) {
      if (paidAmount > 0 && !paymentDate) {
        setError(ft("Indique la date du paiement.", "حطّ نهار الخلاص."));
        return;
      }
      savingRef.current = true;
      const supplier = financial.supplier_name?.trim();
      setError("");
      setFinanceDraft({
        request_key: createSubmissionId(),
        user_id: userId,
        transaction_type: financial.transaction_type,
        transaction_date: financial.transaction_date,
        category: financial.category,
        input_source: "OCR",
        amount_tnd: String(total),
        invoice_reference: financial.document_number?.trim() || null,
        counterparty_name: (isIncome ? financial.customer_name?.trim() : supplier) || null,
        description: [financial.description, isIncome && supplier ? `${t.seller} ${supplier}` : null].filter(Boolean).join("\n") || null,
        due_date: financial.due_date || null,
        payments: financePayments(paidAmount, paymentDate, financial.payment_status === "Partial" ? "Advance" : "Settlement"),
      });
      return;
    }

    savingRef.current = true;
    setSaving(true);
    setFinancial(previous => ({
      ...previous,
      amount: total,
      paid_amount_tnd: paidAmount
    }));

    setError("");
    setEditing(false);

    try {

      if (!submissionId.current) {
        submissionId.current = createSubmissionId();
      }

      const saved = await confirmOcrTransaction({
        submission_id: submissionId.current,
        user_id: userId,
        document_type: financial.document_type,
        currency: financial.currency,
        transaction_date: financial.transaction_date,
        transaction_type: financial.transaction_type,
        category: financial.category,
        amount_tnd: total,
        paid_amount_tnd: paidAmount,
        payment_status: financial.payment_status,
        is_business_transaction: financial.is_business_transaction
      }, databaseMode);

      setSavedTransaction(saved);
      setValidated(true);

    } catch (saveError) {

      setError(saveError.status === 422 ? t.saveInvalid : t.saveError);

    } finally {

      savingRef.current = false;
      setSaving(false);

    }

  }

  // ==========================================
  // NOUVELLE FACTURE
  // ==========================================

  function resetDocument() {

    stopSpeech();

    setFile(null);
    setPreview("");
    setResult(null);
    setFinancial(null);
    setValidated(false);
    setSavedTransaction(null);
    setFinanceDraft(null);
    setReceiptRole("");
    setReceiptPaymentAmount("");
    setPaymentSaved(null);
    setPaymentDate("");
    setReused(false);
    submissionId.current = null;
    savingRef.current = false;
    setSaving(false);
    setEditing(false);
    setAmountReviewed(false);
    setPaymentReviewed(false);
    setError("");
    setTechnicalError("");
    setFileKey(previous => previous + 1);

  }

  // ==========================================
  // INTERFACE WEB
  // ==========================================

  return (

    <section
      className="baya-card"
      dir={language === "ar" ? "rtl" : "ltr"}
      lang={language === "ar" ? "ar" : "fr"}
    >

      {/* HEADER */}

      <header className="baya-header">

        <div className="baya-brand">

          <div className="baya-logo">RIZ9I</div>

          <span className="baya-brand-subtitle">
            {language === "ar"
              ? "خدمتك بين يديك"
              : "Votre activité, plus simplement"}
          </span>

        </div>

        <div className="baya-language">

          <button
            className={language === "fr" ? "active" : ""}
            onClick={() => changeLanguage("fr")}
          >
            Français
          </button>

          <button
            className={language === "ar" ? "active" : ""}
            onClick={() => changeLanguage("ar")}
          >
            تونسي
          </button>

        </div>

      </header>

      <div className="baya-page-title">

        <h1>{t.title}</h1>

        <p className="baya-subtitle">
          {t.subtitle}
        </p>

      </div>

      {/* IMPORTATION */}

      {!result && (

        <div className="baya-start-layout">

          <div className="baya-start-panel">

            <label className="baya-upload">

              <span className="baya-big-icon">📷</span>

              <strong>{t.upload}</strong>

              <span>{t.photo}</span>

              <input
                key={fileKey}
                type="file"
                accept="image/jpeg,image/png"
                onChange={handleFile}
                disabled={loading}
              />

            </label>

            <label className="baya-field">

              <span>{t.documentLanguage}</span>

              <select
                value={lang}
                disabled={loading}
                onChange={e => setLang(e.target.value)}
              >
                <option value="fr">Français</option>
                <option value="ar">العربية</option>
              </select>

            </label>

            <button
              className="baya-primary"
              disabled={loading || !file}
              onClick={handleScan}
            >
              {loading ? t.loading : `📄 ${t.scan}`}
            </button>

            {loading && (

              <div className="baya-loading">

                <div className="baya-spinner" />

                <h3>{t.loading}</h3>

                <p>{t.loadingMessage}</p>

              </div>

            )}

          </div>

          {/* APERCU AVANT ANALYSE */}

          <div className="baya-document-panel">

            <h2>{t.original}</h2>

            {preview ? (

              <>

                <img
                  src={preview}
                  className="baya-web-preview"
                  alt={t.original}
                />

                <p>{file?.name}</p>

              </>

            ) : (

              <div className="baya-placeholder">

                <span>📄</span>

                <p>{t.photo}</p>

              </div>

            )}

          </div>

        </div>

      )}

      {/* RESULTATS */}

      {result && financial && (

        <div className="baya-web-layout">

          {/* COLONNE DOCUMENT */}

          <aside className="baya-document-panel">

            <h2>{t.original}</h2>

            {preview && (

              <img
                src={preview}
                className="baya-web-preview"
                alt={t.original}
              />

            )}

            <p>{file?.name}</p>

            {financial.document_number && (

              <div className="baya-document-reference">

                <span>{v2 ? ft("Référence du document", "مرجع الوثيقة") : t.reference}</span>

                <strong>
                  {financial.document_number}
                </strong>

              </div>

            )}

            <button
              className="baya-secondary"
              onClick={resetDocument}
            >
              + {t.newDocument}
            </button>

          </aside>

          {/* COLONNE INFORMATIONS */}

          <div className="baya-information-panel">

            <div className="baya-success">

              <span className="baya-big-icon">📄</span>

              <h2>{t.ready}</h2>

              <span>
                {financial.supplier_name || t.unknown}
              </span>

            </div>

            {/* MONTANT TOTAL */}

            <div className="baya-amount">

              <span>{isReceiptPayment ? t.receiptPaymentAmount : t.amount}</span>

              <strong>

                {isReceiptPayment
                  ? money(receiptPaymentAmount.trim() ? Number(receiptPaymentAmount) : null)
                  : financial.currency === "TND" ? money(total) : t.unknown}

              </strong>

              {!isReceiptPayment && <span>{categoryLabel}</span>}

              {!validated && (

                <small>{t.proposed}</small>

              )}

            </div>

            {/* CONTROLE DU MONTANT */}

            {!amountReviewed &&
              financial.currency === "TND" &&
              supportedDocument && (

              <div className="baya-warning">

                <strong>⚠️ {t.verifyAmount}</strong>

                {amountMismatch && (

                  <p>
                    {t.suggested} :
                    {" "}{money(detectedTotal)}
                  </p>

                )}

                <div className="baya-action-grid">

                  {amountMismatch ? (

                    <button
                      className="baya-primary"
                      onClick={useSuggestedAmount}
                    >
                      {t.useAmount}
                    </button>

                  ) : (

                    <button
                      className="baya-primary"
                      disabled={
                        total == null ||
                        !Number.isFinite(total) ||
                        total <= 0
                      }
                      onClick={() => {
                        setAmountReviewed(true);
                        setError("");
                      }}
                    >
                      {t.confirm}
                    </button>

                  )}

                  <button
                    className="baya-secondary"
                    onClick={() => setEditing(true)}
                  >
                    {t.correct}
                  </button>

                </div>

              </div>

            )}

            {/* DOCUMENT NON SUPPORTE */}

            {!supportedDocument && !needsReceiptClarification && !isReceiptPayment && (

              <div className="baya-warning">
                {v2 && financial.document_type === "Quote"
                  ? t.quoteCannotRegister
                  : v2 ? t.unsupportedV2 : t.unsupported}
              </div>

            )}

            {needsReceiptClarification && (
              <div className="baya-warning" role="group" aria-labelledby="receipt-nature-title">
                <strong id="receipt-nature-title">{t.receiptNature}</strong>
                <div className="baya-action-grid">
                  <button className="baya-primary" type="button" onClick={() => {
                    setReceiptRole("transaction");
                    setEditing(true);
                    setError("");
                  }}>{t.receiptTransaction}</button>
                  <button className="baya-secondary" type="button" onClick={() => {
                    setReceiptRole("payment");
                    setReceiptPaymentAmount(financial.paid_amount_tnd == null ? "" : String(financial.paid_amount_tnd));
                    setPaymentSaved(null);
                    setError("");
                  }}>{t.receiptPayment}</button>
                </div>
              </div>
            )}

            {isReceiptPayment && !validated && (
              <div className="baya-payment-check">
                <h3>{t.receiptPayment}</h3>
                <p>{t.receiptPaymentHint}</p>
                {!receiptPaymentAmount.trim() && <p role="status">{t.missingReceiptPayment}</p>}
                <VoiceFinance
                  operation={{ user_id: userId, amount_tnd: receiptPaymentAmount }}
                  lang={language}
                  initialMode="payment"
                  paymentOnly
                  onPaymentAmountChange={setReceiptPaymentAmount}
                  onCancel={() => {
                    setReceiptRole("");
                    setReceiptPaymentAmount("");
                    setError("");
                  }}
                  onSaved={(_, result) => {
                    setPaymentSaved(result);
                    setValidated(true);
                  }}
                />
              </div>
            )}

            {/* DEVISE ETRANGERE */}

            {financial.currency !== "TND" && (

              <div className="baya-warning">
                {t.foreign}
              </div>

            )}

            {/* INFORMATIONS PRINCIPALES */}

            <div className="baya-summary">

              <div>

                <span>🛍️ {t.operation}</span>

                <strong>{operationLabel}</strong>

              </div>

              <div>

                <span>
                  🏪 {isIncome ? t.seller : t.supplier}
                </span>

                <strong>
                  {financial.supplier_name || t.unknown}
                </strong>

              </div>

              <div>

                <span>📅 {t.date}</span>

                <strong>
                  {formatDate(financial.transaction_date)}
                </strong>

              </div>

              <div>

                <span>📦 {t.category}</span>

                <strong>{categoryLabel}</strong>

              </div>

              <div>

                <span>💳 {t.payment}</span>

                <strong>{paymentLabel}</strong>

              </div>

            </div>

            {/* VALIDATION DU PAIEMENT */}

            {supportedDocument &&
              financial.currency === "TND" &&
              amountReviewed &&
              !paymentReviewed && (

              <div className="baya-payment-check">

                <h3>{t.paymentCheck}</h3>

                <label className="baya-field">

                  <span>{t.payment}</span>

                  <select
                    value={financial.payment_status ?? ""}
                    onChange={e =>
                      updateField(
                        "payment_status",
                        e.target.value
                      )
                    }
                  >

                    <option value="">
                      {t.unknown}
                    </option>

                    <option value="Paid">
                      {t.paid}
                    </option>

                    <option value="Partial">
                      {t.partial}
                    </option>

                    <option value="Pending">
                      {t.pending}
                    </option>

                  </select>

                </label>

                {financial.payment_status === "Partial" && (

                  <label className="baya-field">

                    <span>{paidLabel}</span>

                    <input
                      type="number"
                      min="0"
                      step="0.001"
                      value={financial.paid_amount_tnd ?? ""}
                      onChange={e =>
                        updateField(
                          "paid_amount_tnd",
                          e.target.value === ""
                            ? null
                            : Number(e.target.value)
                        )
                      }
                    />

                  </label>

                )}

                <button
                  className="baya-secondary"
                  disabled={proposedPaidAmount == null && !(v2 && financial.payment_status === "Partial" && financial.paid_amount_tnd == null)}
                  onClick={() => {

                    setPaymentReviewed(true);
                    setValidated(false);
                    setError("");

                  }}
                >
                  ✓ {t.confirm}
                </button>

              </div>

            )}

            {/* INDICATEURS FINANCIERS */}

            {supportedDocument &&
              financial.currency === "TND" &&
              knownDirection && (

              <div className="baya-financial-grid">

                <div className="baya-financial-box">

                  <span>💵 {paidLabel}</span>

                  <strong>
                    {money(paidAmount)}
                  </strong>

                </div>

                <div className="baya-financial-box remaining">

                  <span>⏳ {remainingLabel}</span>

                  <strong>
                    {money(remainingAmount)}
                  </strong>

                </div>

              </div>

            )}

            {/* PROGRESSION DU PAIEMENT */}

            {paymentProgress != null && (

              <div className="baya-progress-section">

                <div className="baya-progress-label">

                  <span>{t.progress}</span>

                  <strong>
                    {paymentProgress.toFixed(1)} %
                  </strong>

                </div>

                <div
                  className="baya-progress-track"
                  role="progressbar"
                  aria-label={t.progress}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={paymentProgress}
                >

                  <div
                    className="baya-progress-fill"
                    style={{
                      width: `${paymentProgress}%`
                    }}
                  />

                </div>

              </div>

            )}

            {/* DESCRIPTION */}

            {financial.description && (

              <div className="baya-details">

                <strong>📋 {t.description}</strong>

                <p>{financial.description}</p>

              </div>

            )}

            {/* EXPLICATION FINANCIERE */}

            {usableTotal && paidAmount != null && (

              <div className="baya-insight">

                <strong>💡 {t.insight}</strong>

                <p>{getFinancialInsight()}</p>

              </div>

            )}

            {/* ASSISTANCE VOCALE */}

            <button
              className="baya-listen"
              onClick={listenResult}
            >
              🔊 {t.listen}
            </button>

            {/* ALERTES SIMPLIFIEES */}

            {!validated &&
              result.financial_data.warnings?.length > 0 && (

              <p className="baya-review">
                {t.review}
              </p>

            )}

            {/* CARACTERE PROFESSIONNEL */}

            {!isReceiptPayment && <div className="baya-business">

              <strong>{t.business}</strong>

              <div className="baya-choice">

                <button
                  className={
                    financial.is_business_transaction === true
                      ? "selected"
                      : ""
                  }
                  onClick={() => {
                    updateField("is_business_transaction", true);
                    setEditing(true);
                  }}
                >
                  {t.yes}
                </button>

                <button
                  className={
                    financial.is_business_transaction === false
                      ? "selected"
                      : ""
                  }
                  onClick={() =>
                    updateField(
                      "is_business_transaction",
                      false
                    )
                  }
                >
                  {t.no}
                </button>

              </div>

            </div>}

            {/* FORMULAIRE DE CORRECTION */}

            {editing && (

              <div className="baya-edit">

                <h3>{t.correct}</h3>
                {missingCorrectionFields.length > 0 && (
                  <p className="baya-review" role="status">
                    {t.missingFields}: {missingCorrectionFields.join(", ")}
                  </p>
                )}

                <label className="baya-field">

                  <span>{t.amount}</span>

                  <input
                    type="number"
                    min="0.001"
                    step="0.001"
                    value={financial.amount_tnd ?? ""}
                    onChange={e =>
                      updateField(
                        "amount_tnd",
                        e.target.value === ""
                          ? null
                          : Number(e.target.value)
                      )
                    }
                  />

                </label>

                <label className="baya-field">

                  <span>{isIncome ? t.seller : t.supplier}</span>

                  <input
                    value={financial.supplier_name ?? ""}
                    onChange={e =>
                      updateField(
                        "supplier_name",
                        e.target.value
                      )
                    }
                  />

                </label>

                {v2 && <>
                  {!financial.currency && <label className="baya-field">
                    <span>{t.currencyField}</span>
                    <input
                      value={financial.currency ?? ""}
                      placeholder="TND"
                      onChange={e => updateField("currency", e.target.value.trim().toUpperCase())}
                    />
                  </label>}
                  <label className="baya-field">
                    {ft("Référence du document", "مرجع الوثيقة")}
                    <input value={financial.document_number ?? ""} onChange={e => updateField("document_number", e.target.value)} />
                  </label>
                  {isIncome && <label className="baya-field">
                    {ft("Client", "الحريف")}
                    <input value={financial.customer_name ?? ""} onChange={e => updateField("customer_name", e.target.value)} />
                  </label>}
                  <label className="baya-field">
                    {ft("Date d’échéance", "آخر أجل للخلاص")}
                    <input type="date" value={financial.due_date ?? ""} onChange={e => updateField("due_date", e.target.value)} />
                  </label>
                </>}
                <label className="baya-field">

                  <span>{t.date}</span>

                  <input
                    type="date"
                    value={financial.transaction_date ?? ""}
                    onChange={e =>
                      updateField(
                        "transaction_date",
                        e.target.value
                      )
                    }
                  />

                </label>

                <label className="baya-field">

                  <span>{v2 ? ft("Ton rôle pour ce document", "دورك في الوثيقة هاذي") : t.operation}</span>

                  <select
                    value={financial.transaction_type ?? ""}
                    onChange={e => {

                      submissionId.current = null;
                      setSavedTransaction(null);
                      setFinancial(previous => ({
                        ...previous,
                        transaction_type: e.target.value,
                        category: null
                      }));

                      setValidated(false);
                      setPaymentReviewed(false);
                      setError("");

                    }}
                  >

                    <option value="">
                      {t.unknown}
                    </option>

                    <option value="Expense">
                      {t.expense}
                    </option>

                    <option value="Income">
                      {t.income}
                    </option>

                  </select>

                </label>

                <label className="baya-field">

                  <span>{t.category}</span>

                  <select
                    value={financial.category ?? ""}
                    onChange={e =>
                      updateField(
                        "category",
                        e.target.value
                      )
                    }
                  >

                    <option value="">
                      {t.unknown}
                    </option>

                    {availableCategories.map(item => (

                      <option
                        key={item[0]}
                        value={item[0]}
                      >

                        {item[language === "ar" ? 2 : 1]}

                      </option>

                    ))}

                  </select>

                </label>

                <label className="baya-field">

                  <span>{t.payment}</span>

                  <select
                    value={financial.payment_status ?? ""}
                    onChange={e =>
                      updateField(
                        "payment_status",
                        e.target.value
                      )
                    }
                  >

                    <option value="">
                      {t.unknown}
                    </option>

                    <option value="Paid">
                      {t.paid}
                    </option>

                    <option value="Partial">
                      {t.partial}
                    </option>

                    <option value="Pending">
                      {t.pending}
                    </option>

                  </select>

                </label>

                {financial.payment_status === "Partial" && (

                  <label className="baya-field">

                    <span>{paidLabel}</span>

                    <input
                      type="number"
                      min="0"
                      step="0.001"
                      value={financial.paid_amount_tnd ?? ""}
                      onChange={e =>
                        updateField(
                          "paid_amount_tnd",
                          e.target.value === ""
                            ? null
                            : Number(e.target.value)
                        )
                      }
                    />

                  </label>

                )}

                <label className="baya-field">

                  <span>{t.description}</span>

                  <textarea
                    rows={3}
                    value={financial.description ?? ""}
                    onChange={e =>
                      updateField(
                        "description",
                        e.target.value
                      )
                    }
                  />

                </label>

                <button
                  className="baya-primary"
                  disabled={
                    total == null ||
                    !Number.isFinite(total) ||
                    total <= 0
                  }
                  onClick={() => {

                    setAmountReviewed(true);
                    setEditing(false);
                    setError("");

                  }}
                >
                  ✓ {t.finish}
                </button>

              </div>

            )}

            {/* CONFIRMATION FINALE */}

            {financeDraft && <FinanceReview operation={financeDraft} lang={language}
              confirmLabel={ft("Confirmer et enregistrer", "أكّد وسجّل")}
              showBackendErrors
              onCancel={() => { savingRef.current = false; setFinanceDraft(null); setEditing(true); }}
              onSaved={(row, existing) => {
                savingRef.current = false;
                setFinanceDraft(null);
                setSavedTransaction(row);
                setReused(existing);
                setValidated(true);
                onLanguageChange?.(language);
                onNavigateTo?.(`/mon-argent${row?.transaction_id == null ? "" : `?transaction_id=${encodeURIComponent(row.transaction_id)}`}`);
              }} />}

            {!financeDraft && !editing &&
              !validated &&
              supportedDocument &&
              financial.currency === "TND" && (

              <div className="baya-confirm">

                <h3>{t.question}</h3>
                {v2 && paidAmount > 0 && <label className="baya-field">
                  {ft("Date du paiement", "نهار الخلاص")}
                  <input type="date" value={paymentDate} onChange={e => setPaymentDate(e.target.value)} />
                </label>}

                {saving && (
                  <div className="baya-saving" role="status">
                    <span className="baya-spinner" aria-hidden="true" />
                    {t.saving}
                  </div>
                )}

                <div className="baya-action-grid">

                  <button
                    className="baya-primary"
                    disabled={saving}
                    aria-busy={saving}
                    onClick={confirmResult}
                  >
                    {saving ? t.saving : v2 ? ft("Vérifier avant d’enregistrer", "ثبّت قبل التسجيل") : `✓ ${t.confirm}`}
                  </button>

                  <button
                    className="baya-secondary"
                    disabled={saving}
                    onClick={() => setEditing(true)}
                  >
                    ✎ {t.correct}
                  </button>

                </div>

              </div>

            )}

            {/* CONFIRMATION REUSSIE */}

            {validated && (

              <div className="baya-success">

                <span className="baya-big-icon">✓</span>

                <h2>{paymentSaved ? t.receiptPaymentSaved : reused ? ft("Opération existante utilisée", "استعملنا العملية المسجّلة") : t.verified}</h2>
                {v2 && <p>{ft("Le fichier du justificatif reste sur ton appareil.", "ملفّ الفاتورة يبقى في جهازك.")}</p>}

                {paymentSaved ? (
                  <>
                    <p><strong>{t.savedAmount} :</strong> {money(paymentSaved.payment?.amount_tnd)}</p>
                    <p>{ft("Reste sur l’opération", "الباقي في العملية")}: {money(paymentSaved.remaining_tnd)}</p>
                  </>
                ) : (
                  <>
                    <p>
                      <strong>{t.savedType} :</strong>{" "}
                      {savedTransaction?.transaction_type === "Income" ? t.income : t.expense}
                    </p>
                    <p>
                      <strong>{t.savedAmount} :</strong>{" "}
                      {money(savedTransaction?.amount_tnd)}
                    </p>
                  </>
                )}

                <div className="baya-success-actions">
                  <a
                    className="baya-primary"
                    href="/mon-argent"
                    onClick={(event) => {
                      if (onNavigate) {
                        onLanguageChange?.(language);
                        onNavigate(event, "/mon-argent");
                      }
                    }}
                  >
                    {t.viewMoney}
                  </a>
                  <button className="baya-secondary" onClick={resetDocument}>
                    {t.newDocument}
                  </button>
                </div>

              </div>

            )}

            {error && (

              <div className="baya-warning">
                {error}
              </div>

            )}

          </div>

        </div>

      )}

      {/* ERREUR AVANT ANALYSE */}

      {!result && error && (

        <div className="baya-warning">
          {error}
        </div>

      )}

      {/* MODE DEVELOPPEUR */}

      {(result || technicalError) && (

        <details className="baya-developer">

          <summary>⚙️ {t.developer}</summary>

          <div dir="ltr">

            {technicalError && (

              <pre>{technicalError}</pre>

            )}

            {result && (

              <>

                <div className="baya-dev-metrics">

                  <div>

                    <span>Confiance OCR</span>

                    <strong>
                      {(
                        result.ocr.average_confidence * 100
                      ).toFixed(1)} %
                    </strong>

                  </div>

                  <div>

                    <span>Temps LLM</span>

                    <strong>
                      {result.llm_time_seconds} s
                    </strong>

                  </div>

                  <div>

                    <span>Temps total</span>

                    <strong>
                      {result.total_time_seconds} s
                    </strong>

                  </div>

                </div>

                <h4>Contrôle déterministe Python</h4>

                <pre>

                  {JSON.stringify(
                    result.deterministic_checks,
                    null,
                    2
                  )}

                </pre>

                <h4>Alertes techniques</h4>

                <ul>

                  {result.financial_data.warnings?.map(
                    (warning, index) => (

                      <li key={index}>{warning}</li>

                    )
                  )}

                </ul>

                <h4>Texte OCR</h4>

                <pre>{result.ocr.raw_text}</pre>

                <h4>JSON original</h4>

                <pre>

                  {JSON.stringify(result, null, 2)}

                </pre>

                <h4>Données corrigées</h4>

                <pre>

                  {JSON.stringify(financial, null, 2)}

                </pre>

                <h4>Indicateurs financiers calculés</h4>

                <pre>

                  {JSON.stringify({
                    total_tnd: total,
                    paid_amount_tnd: paidAmount,
                    remaining_amount_tnd: remainingAmount,
                    payment_progress: paymentProgress,
                    amount_reviewed: amountReviewed,
                    payment_reviewed: paymentReviewed,
                    locally_validated: validated
                  }, null, 2)}

                </pre>

              </>

            )}

          </div>

        </details>

      )}

      <footer className="baya-footer">
        RIZ9I — {language === "ar"
          ? "باش تسهّل عليك خدمتك"
          : "Votre partenaire financier"}
      </footer>

    </section>

  );

}
