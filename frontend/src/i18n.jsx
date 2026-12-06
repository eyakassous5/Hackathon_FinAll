// Traductions français / arabe de tout le site.
// Utilisation dans un composant :  const { t, money, pct, lang } = useLang();
//                                   t("kpi.revenus")   t("tx.count", { n: 12, p: "..." })
import { createContext, useContext, useEffect, useMemo, useState } from "react";

const MOIS = {
  fr: ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
  ar: ["جانفي", "فيفري", "مارس", "أفريل", "ماي", "جوان", "جويلية", "أوت", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
};
const MOIS_COURT = {
  fr: ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
  ar: MOIS.ar,
};

const TEXTES = {
  fr: {
    "nav.label": "Navigation principale",
    "nav.passport": "Mon passeport",
    "nav.money": "Mon argent",
    "nav.voice": "Assistant vocal",
    "nav.scoring": "Dossier de financement",

    "home.greeting": "Bonjour Baya",
    "home.welcome": "Bienvenue dans ton espace. Que veux-tu faire aujourd’hui ?",
    "home.card.scanner": "Scanner une facture",
    "home.card.money": "Voir mon argent",
    "home.card.voice": "Parler à mon assistant",
    "home.card.passport": "Mon passeport financier",
    "home.card.twin": "Tester une idée",
    "home.card.scoring": "Préparer mon dossier",

    "app.loading": "Chargement des chiffres…",
    "app.error": "Impossible de joindre le backend. Est-il lancé sur le port 8000 ?",
    "app.period": "Période",
    "app.allPeriod": "Toute la période",
    "app.note": "Données fictives de démonstration, en dinars tunisiens. Seules les transactions confirmées entrent dans les totaux.",
    "app.title.doubled": "Les revenus ont plus que doublé depuis {m1} : {x} en {m2}",
    "app.title.all": "{x} de revenus confirmés sur la période",
    "app.title.month": "{m} : {r} de revenus, {s} de solde net",
    "app.periodAll": "toute la période",

    "kpi.revenus": "Revenus confirmés",
    "kpi.depenses": "Dépenses confirmées",
    "kpi.solde": "Solde net enregistré",
    "kpi.encaisses": "Revenus encaissés",
    "kpi.creances": "Créances à encaisser",
    "kpi.vsPrev": "{x} vs mois préc.",
    "kpi.marge": "Marge {x}",
    "kpi.partRevenus": "{x} des revenus",
    "kpi.creancesSub": "Paiements partiels ou en attente",

    "chart.revenus": "Revenus confirmés",
    "chart.depenses": "Dépenses confirmées",
    "chart.tipRevenus": "Revenus",
    "chart.tipDepenses": "Dépenses",

    "sum.title": "Ton mois en bref",
    "sum.loading": "Je prépare ton résumé…",
    "sum.listen": "Écouter",

    "ai.title": "Pose une question sur tes chiffres",
    "ai.sub": "L'assistant répond à partir de tes transactions et commandes, en français ou en tunisien.",
    "ai.placeholder": "Ex. : combien j'ai dépensé en tissu cette année ?",
    "ai.aria": "Ta question",
    "ai.ask": "Demander",
    "ai.thinking": "Je regarde tes chiffres…",
    "ai.error": "La réponse n'a pas pu être obtenue. Réessaie dans un moment.",
    "ai.listen": "Écouter la réponse",

    "pend.title": "À confirmer",
    "pend.sub": "Ce que l'application a compris. Vérifie avant que ça compte dans tes revenus.",
    "pend.offline": "Disponible quand le backend est relié à la base Supabase.",
    "pend.none": "Tout est confirmé.",
    "pend.confirm": "Confirmer",
    "pend.reject": "Refuser",
    "pend.more": "Voir les {n} autres",
    "pend.less": "Réduire",

    "cat.title": "Où part l'argent",
    "cat.sub": "Dépenses confirmées par catégorie · {p}.",
    "cat.empty": "Aucune dépense confirmée sur la période.",

    "rel.title": "Fiabilité du profil",
    "rel.sub": "Ce qu'une institution regardera dans le passeport financier.",
    "rel.hist": "Historique",
    "rel.histVal": "{n} mois",
    "rel.histSub": "Mois avec des opérations enregistrées",
    "rel.conf": "Transactions confirmées",
    "rel.confSub": "{n} transactions sur la période",
    "rel.doc": "Avec justificatif",
    "rel.docSub": "Facture, reçu ou photo rattachés",
    "rel.src": "Mode de saisie",
    "rel.srcSub": "Part des saisies par canal",

    "ord.title": "Commandes",
    "ord.sub": "Marge sur le coût réel, ou estimé si la commande n'est pas terminée. Besoin de financement = coût − avance du client − apport de l'artisane.",
    "ord.h": ["Commande", "Client", "Livraison", "Montant", "Avance", "Coût", "Marge", "Besoin de financement", "Statut"],
    "ord.est": "est.",
    "ord.num": "CMD-{n}",

    "tx.title": "Transactions",
    "tx.count": "{n} transaction(s) · {p}",
    "tx.f": ["Toutes", "Revenus", "Dépenses", "À confirmer"],
    "tx.h": ["Date", "Catégorie", "Montant", "Saisie", "Justificatif", "Paiement"],
    "tx.pending": "à confirmer",
    "tx.yes": "Oui",

    "money.title": "Mon argent",
    "money.subtitle": "Tes achats et tes ventes, simplement.",
    "money.filters": ["Tout", "Achats", "Ventes"],
    "money.summary": "En un coup d’œil",
    "money.sales": "Ventes confirmées",
    "money.purchases": "Achats confirmés",
    "money.difference": "Différence enregistrée",
    "money.summary.note": "Seules les opérations confirmées sont comptées. Pour un paiement partiel, le montant affiché est celui enregistré : aucun montant déjà reçu n’est estimé.",
    "money.listen": "Écouter le résumé",
    "money.loading": "Je charge tes opérations…",
    "money.error": "Je n’arrive pas à charger tes opérations. Vérifie ta connexion puis réessaie.",
    "money.retry": "Réessayer",
    "money.empty": "Aucune opération enregistrée pour le moment.",
    "money.count": "{n} opération(s)",
    "money.purchase": "Achat",
    "money.sale": "Vente",
    "money.category": "Catégorie",
    "money.date": "Date",
    "money.payment": "Paiement",
    "money.source": "Ajouté par",
    "money.source.voice": "Voix",
    "money.source.ocr": "Scanner",
    "money.source.manual": "Saisie manuelle",
    "money.confirmation.pending": "À confirmer",
    "money.summary.speech": "Tes ventes confirmées sont de {sales}. Tes achats confirmés sont de {purchases}. La différence enregistrée est de {difference}.",
  },

  ar: {
    "nav.label": "التنقّل الرئيسي",
    "nav.passport": "ملفي المالي",
    "nav.money": "فلوسي",
    "nav.voice": "المساعد الصوتي",
    "nav.scoring": "ملف التمويل",

    "home.greeting": "عسلامة يا بيّة",
    "home.welcome": "مرحبا بيك. شنوة تحبّي تعمل اليوم؟",
    "home.card.scanner": "نصوّر فاتورة",
    "home.card.money": "نشوف فلوسي",
    "home.card.voice": "نحكي مع المساعد",
    "home.card.passport": "ملفي المالي",
    "home.card.twin": "نجرّب فكرة",
    "home.card.scoring": "نحضّر ملف التمويل",

    "app.loading": "جاري تحميل الأرقام…",
    "app.error": "ما نجّمناش نتّصلو بالخادم. ثبّت إلّي هو خدّام على المنفذ 8000.",
    "app.period": "الفترة",
    "app.allPeriod": "كامل الفترة",
    "app.note": "معطيات وهمية للعرض، بالدينار التونسي. ما يتحسبوا في المجاميع كان المعاملات المؤكّدة.",
    "app.title.doubled": "مداخيلك تضاعفت من {m1}: {x} في {m2}",
    "app.title.all": "{x} مداخيل مؤكّدة على كامل الفترة",
    "app.title.month": "{m}: {r} مداخيل، {s} صافي",
    "app.periodAll": "كامل الفترة",

    "kpi.revenus": "المداخيل المؤكّدة",
    "kpi.depenses": "المصاريف المؤكّدة",
    "kpi.solde": "الصافي المسجّل",
    "kpi.encaisses": "المداخيل المقبوضة",
    "kpi.creances": "فلوس باقية للقبض",
    "kpi.vsPrev": "{x} مقارنة بالشهر اللي قبلو",
    "kpi.marge": "الهامش {x}",
    "kpi.partRevenus": "{x} من المداخيل",
    "kpi.creancesSub": "دفعات جزئية ولا مستنية",

    "chart.revenus": "المداخيل المؤكّدة",
    "chart.depenses": "المصاريف المؤكّدة",
    "chart.tipRevenus": "المداخيل",
    "chart.tipDepenses": "المصاريف",

    "sum.title": "شهرك في كلمتين",
    "sum.loading": "نحضّرلك الملخّص…",
    "sum.listen": "اسمع",

    "ai.title": "اسأل على أرقامك",
    "ai.sub": "المساعد يجاوبك من معاملاتك وطلبياتك، بالتونسي ولا بالفرنسية.",
    "ai.placeholder": "مثلاً: قدّاش صرفت على القماش هالعام؟",
    "ai.aria": "سؤالك",
    "ai.ask": "اسأل",
    "ai.thinking": "نشوف في أرقامك…",
    "ai.error": "ما نجّمناش نجيبو الإجابة. عاود جرّب بعد شويّة.",
    "ai.listen": "اسمع الإجابة",

    "pend.title": "للتأكيد",
    "pend.sub": "هذا اللي فهمو التطبيق. ثبّت قبل ما يتحسب في مداخيلك.",
    "pend.offline": "متوفّر كي يكون الخادم مربوط بقاعدة Supabase.",
    "pend.none": "الكل مؤكّد.",
    "pend.confirm": "أكّد",
    "pend.reject": "ارفض",
    "pend.more": "شوف الـ{n} لخرين",
    "pend.less": "قلّل",

    "cat.title": "وين تمشي الفلوس",
    "cat.sub": "المصاريف المؤكّدة حسب الصنف · {p}.",
    "cat.empty": "ما فماش مصاريف مؤكّدة في الفترة هاذي.",

    "rel.title": "مصداقية الملف",
    "rel.sub": "اللي باش تشوفو المؤسسة المالية في الجواز المالي.",
    "rel.hist": "التاريخ",
    "rel.histVal": "{n} شهر",
    "rel.histSub": "شهور فيها عمليات مسجّلة",
    "rel.conf": "المعاملات المؤكّدة",
    "rel.confSub": "{n} معاملة في الفترة",
    "rel.doc": "بوثيقة إثبات",
    "rel.docSub": "فاتورة، وصل ولا تصويرة مرفوقة",
    "rel.src": "طريقة الإدخال",
    "rel.srcSub": "نسبة كل طريقة إدخال",

    "ord.title": "الطلبيات",
    "ord.sub": "الهامش على الكلفة الحقيقية، ولا التقديرية كان الطلبية ما كملتش. حاجة التمويل = الكلفة − تسبقة الحريف − مساهمة الحرفية.",
    "ord.h": ["الطلبية", "الحريف", "التسليم", "المبلغ", "التسبقة", "الكلفة", "الهامش", "حاجة التمويل", "الحالة"],
    "ord.est": "تقديري",
    "ord.num": "طلبية {n}",

    "tx.title": "المعاملات",
    "tx.count": "{n} معاملة · {p}",
    "tx.f": ["الكل", "المداخيل", "المصاريف", "للتأكيد"],
    "tx.h": ["التاريخ", "الصنف", "المبلغ", "الإدخال", "وثيقة", "الدفع"],
    "tx.pending": "للتأكيد",
    "tx.yes": "نعم",

    "money.title": "فلوسي",
    "money.subtitle": "مصروفك وبيوعاتك، بكل بساطة.",
    "money.filters": ["الكل", "المصاريف", "البيوعات"],
    "money.summary": "نظرة سريعة",
    "money.sales": "البيوعات المؤكّدة",
    "money.purchases": "المصاريف المؤكّدة",
    "money.difference": "الفرق المسجّل",
    "money.summary.note": "نحسبوا كان العمليات المؤكّدة. في الدفع الجزئي، المبلغ هو اللي تسجّل: ما نقدّروش الفلوس اللي تخلّصت.",
    "money.listen": "اسمع الملخّص",
    "money.loading": "نحمّلولك عملياتك…",
    "money.error": "ما نجّمناش نحمّلوا عملياتك. ثبّت في الاتصال وعاود جرّب.",
    "money.retry": "عاود جرّب",
    "money.empty": "ما فما حتى عملية مسجّلة توّا.",
    "money.count": "{n} عملية",
    "money.purchase": "مصروف",
    "money.sale": "بيعة",
    "money.category": "الصنف",
    "money.date": "التاريخ",
    "money.payment": "الدفع",
    "money.source": "تسجّلت بـ",
    "money.source.voice": "الصوت",
    "money.source.ocr": "السكانار",
    "money.source.manual": "إدخال يدوي",
    "money.confirmation.pending": "للتأكيد",
    "money.summary.speech": "البيوعات المؤكّدة {sales}. المصاريف المؤكّدة {purchases}. الفرق المسجّل {difference}.",
  },
};

// Valeurs qui arrivent du backend en français : on les traduit à l'affichage
const LIBELLES = {
  fr: {
    Voice: "Vocal", OCR: "Photo (OCR)", Manual: "Manuel",
    Paid: "Payé", Partial: "Partiel", Pending: "En attente",
    Delivered: "Livrée", InProgress: "En cours", Confirmed: "Confirmée", Cancelled: "Annulée",
  },
  ar: {
    Voice: "صوتي", OCR: "تصويرة (OCR)", Manual: "يدوي",
    Paid: "مدفوع", Partial: "جزئي", Pending: "مستنّي",
    Delivered: "مسلّمة", InProgress: "في الخدمة", Confirmed: "مؤكّدة", Cancelled: "ملغاة",
    "Ventes produits": "بيع السلعة", Prestations: "الخدمات", "Matières premières": "المواد الأولية",
    Transport: "النقل", Loyer: "الكراء", "Électricité et eau": "الضو والماء",
    "Main-d'œuvre": "اليد العاملة", Emballage: "التغليف", Marketing: "الإشهار", "Autres charges": "مصاريف أخرى",
    Artisanat: "الصناعات التقليدية", Tunis: "تونس", "Atelier Baya": "ورشة بيّة", "Baya Ben Salem": "بيّة بن سالم",
    "Boutique artisanale": "بوتيك الصناعات التقليدية", "Société événementielle": "شركة تنظيم الحفلات",
    "Concept Store Tunis": "كونسبت ستور تونس",
  },
};

export const SUGGESTIONS_AR = [
  "قدّاش ربحت في أكتوبر؟",
  "شنوّة أكبر مصروف عندي؟",
  "الطلبية اللي نخدم فيها توّا فيها ربح؟",
  "لخّصلي نشاطي للبنك",
  "شنوة الشهر اللي خدمت فيه أكثر؟",
];

// ⁦ … ⁩ isolent un nombre : il reste lisible de gauche à droite dans un texte arabe
const isoler = (s) => `⁦${s}⁩`;
const nf = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });

const LangContext = createContext(null);

export function LangProvider({ children }) {
  const [lang, setLang] = useState(() => {
    try { return localStorage.getItem("riz9i-lang") || "fr"; } catch { return "fr"; }
  });

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    try { localStorage.setItem("riz9i-lang", lang); } catch { /* navigation privée : on ignore */ }
  }, [lang]);

  const value = useMemo(() => {
    const t = (key, vars = {}) => {
      const s = TEXTES[lang][key] ?? TEXTES.fr[key] ?? key;
      return typeof s === "string" ? s.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "") : s;
    };
    // money(1250) -> "1 250 DT" ; money(150, "+") -> "+150 DT" (signe compris dans le nombre isolé)
    const money = (v, sign = "") => {
      const n = `${sign}${nf.format(Math.round(v || 0))}`.replace(/\s/g, " ");
      return lang === "ar" ? `${isoler(n)} د.ت` : `${n} DT`;
    };
    const pct = (v) => {
      const s = `${Math.round((v || 0) * 100)} %`;
      return lang === "ar" ? isoler(s) : s;
    };
    const num = (n) => (lang === "ar" ? isoler(String(n)) : String(n));
    const moisLong = (m) => `${MOIS[lang][+m.slice(5) - 1]} ${num(m.slice(0, 4))}`;
    const moisNom = (m) => MOIS[lang][+m.slice(5) - 1];
    const moisCourt = (m) => MOIS_COURT[lang][+m.slice(5) - 1];
    const lib = (v) => {
      if (lang === "ar" && /^Client particulier \d+$/.test(v)) return `حريف ${num(v.slice(-2))}`;
      return LIBELLES[lang][v] ?? LIBELLES.fr[v] ?? v;
    };
    const dateFr = (d) => (d ? num(d.split("-").reverse().join("/")) : "—");
    return { lang, setLang, t, money, pct, num, moisLong, moisNom, moisCourt, lib, dateFr };
  }, [lang]);

  return <LangContext.Provider value={value}>{children}</LangContext.Provider>;
}

export const useLang = () => useContext(LangContext);
