import { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";

import "./microfinance-readiness.css";

const COPY = {
  fr: {
    title: "Mon projet de financement",
    subtitle: "Une simulation simple, puis les informations utiles pour en parler avec un conseiller.",
    bayaTitle: "Je veux développer mon activité",
    language: "Langue / اللغة",
    bayaMode: "Espace Baya",
    adviserMode: "Espace conseiller",
    accessWarning: "Prototype : changer d’espace ne protège pas les données. Il n’y a pas encore de compte conseiller ni de contrôle d’accès.",
    demoData: "Données locales de démonstration (CSV) : ce ne sont pas des données réelles.",
    loading: "Je prépare le dossier…",
    error: "Les informations du dossier ne sont pas disponibles pour le moment.",
    retry: "Réessayer",
    folderTitle: "Ton dossier de financement",
    coverageTitle: "Informations réunies",
    coverageValue: "{value} % des informations utiles peuvent être utilisées",
    coverageExplanation: "Le reste peut manquer ou demander une vérification. Cela ne dit pas si un financement sera accordé.",
    progressTitle: "Les informations du dossier",
    available: "Données consultables",
    notAvailable: "À préciser ou à vérifier",
    adviceTitle: "Quelques conseils simples",
    adviceFallback: "Vérifie que les opérations et les documents rattachés correspondent bien à ton activité.",
    strengthTitle: "Informations déjà présentes",
    noStrengths: "Aucun point ne peut encore être mis en avant avec les informations disponibles.",
    advisorTitle: "Vue de préparation pour le conseiller",
    scoreTitle: "Indicateur indicatif",
    scoreUnavailable: "Pas assez d’éléments évaluables pour afficher un score.",
    scoreNotice: "Cet indicateur ne décide jamais d’un accord ou d’un refus et ne garantit pas un financement.",
    coverage: "Couverture des données",
    criteriaTitle: "Critères et calculs",
    formulaTitle: "Formule",
    criterionData: "Données utilisées",
    unassessed: "Non évalué",
    historyLabel: "Historique financier",
    regularityLabel: "Régularité des revenus",
    balanceLabel: "Équilibre revenus / dépenses enregistrés",
    confirmationLabel: "Transactions confirmées",
    documentsLabel: "Justificatifs : présence dans la base et méthode de vérification",
    historyFormula: "100 × min(mois avec transaction confirmée sur {months} / {months}, 1)",
    regularityFormula: "100 × mois avec revenu confirmé / mois calendaires entre le premier et le dernier mois de revenu; minimum {minimum} mois.",
    balanceFormula: "Limiter à 0–100 : 50 + 50 × (revenus confirmés − dépenses confirmées) / revenus confirmés. Non évalué sans revenus.",
    confirmationFormula: "100 × transactions confirmées / toutes les transactions enregistrées sur {months} mois.",
    documentsFormula: "100 × (50 % × transactions avec une ligne evidence / transactions confirmées + 50 % × transactions avec méthode OCRValidated ou ManualReview / transactions confirmées). Sans ligne evidence : non évalué.",
    historyUsed: "{active} mois actifs sur {total}.",
    regularityUsed: "{active} mois avec revenus sur {span} mois observés.",
    balanceUsed: "Revenus confirmés : {income}. Dépenses confirmées : {expenses}.",
    confirmationUsed: "{confirmed} confirmées sur {total} enregistrées.",
    documentsUsed: "{records} avec enregistrement de justificatif; {verified} avec méthode OCR ou revue manuelle; {flagged} marquées « documentées ».",
    dataPeriod: "Période observée",
    transactionsUsed: "Transactions enregistrées",
    confirmedUsed: "Transactions confirmées",
    incomeUsed: "Revenus confirmés enregistrés",
    expensesUsed: "Dépenses confirmées enregistrées",
    claimedDocs: "Transactions marquées « documentées »",
    evidenceRows: "Transactions avec une ligne dans evidence",
    verifiedDocs: "Méthode OCR ou revue manuelle enregistrée",
    unverifiedDocs: "Enregistrement sans méthode vérifiée",
    noLinkedEvidence: "Marquées documentées sans ligne evidence",
    physicalDocs: "Accès au fichier original",
    unknown: "Inconnu avec le schéma actuel",
    strengths: "Points d’appui observés (seuil descriptif : {threshold}/100)",
    additionalInfo: "Informations à compléter ou à vérifier",
    humanReview: "Vérifications humaines nécessaires",
    limitations: "Limites de l’analyse",
    source: "Source des données",
    sourceSupabase: "Base Supabase",
    sourceCsv: "Fichiers CSV de démonstration",
    dateRange: "Du {start} au {end}",
    adviceReviewTransactions: "Vérifie les opérations en attente et confirme uniquement celles qui sont correctes.",
    adviceIncome: "Ajoute les revenus réels qui manquent, sans estimer les paiements reçus.",
    adviceMoreIncome: "Quelques mois de revenus supplémentaires aideront à mieux décrire leur régularité.",
    adviceEvidence: "Rattache une facture ou un reçu à une opération si tu l’as.",
    adviceCheckLinks: "Demande à un conseiller de vérifier les opérations signalées sans justificatif lié.",
    advicePhysical: "Garde le document original accessible pour qu’une personne puisse le vérifier.",
    adviceCash: "Le calcul utilise les opérations enregistrées; il ne montre pas l’argent réellement disponible.",
    reviewOperations: "Vérifier avec Baya que les opérations enregistrées correspondent à son activité.",
    verifyAccess: "Vérifier l’identité de la personne et ses droits d’accès avant toute consultation.",
    limitationDecision: "Ce score n’est ni une décision de crédit ni une probabilité de défaut.",
    limitationModel: "Aucun modèle de risque ou apprentissage automatique n’est utilisé.",
    limitationCash: "Le solde calculé n’est pas une trésorerie réelle.",
    limitationPartial: "Les montants encaissés sur paiements partiels ne sont pas disponibles et ne sont pas inventés.",
    limitationRepayments: "Aucun historique de remboursements n’est disponible.",
    limitationDocuments: "La base ne contient pas de chemin de fichier; la présence physique du document reste inconnue.",
    limitationDemographics: "Aucune donnée démographique ou caractéristique sensible n’entre dans le calcul.",
    limitationAccess: "L’API et le choix d’espace ne sont pas protégés par rôle; ne pas utiliser avec une institution financière.",
    dataReasonNoIncome: "Pas de revenu confirmé sur la période.",
    dataReasonShort: "Moins de trois mois avec revenus confirmés.",
    dataReasonNoTransactions: "Aucune transaction enregistrée sur la période.",
    dataReasonNoConfirmed: "Aucune transaction confirmée sur la période.",
    dataReasonNoEvidence: "Aucun enregistrement de justificatif disponible pour vérifier ce critère.",
    noScore: "Non calculé",
    scoreUnit: "/ 100",
    stepCounter: "Étape {step} sur 4",
    step1Question: "Pourquoi as-tu besoin d’argent ?",
    step2Question: "Combien d’argent te faut-il ?",
    step3Question: "Sur combien de mois veux-tu rembourser ?",
    step4Question: "Voici un exemple pour t’aider à te repérer",
    purposeMaterials: "Acheter des matières premières",
    purposeMachine: "Acheter une machine",
    purposeOrder: "Préparer une commande",
    purposeWorkshop: "Développer mon atelier",
    amountHelp: "Tu peux choisir un montant ou écrire un autre chiffre. C’est une simulation, pas une demande.",
    amountLabel: "Montant à tester (DT)",
    presetsLabel: "Montants proposés",
    duration6: "6 mois",
    duration12: "12 mois",
    duration24: "24 mois",
    duration36: "36 mois",
    next: "Continuer",
    back: "Retour",
    monthlyEstimate: "À payer chaque mois (estimation)",
    interestEstimate: "Coût estimé en plus",
    feesEstimate: "Frais de l’exemple",
    totalEstimate: "Total à rembourser (estimation)",
    hypothesisHeading: "Changer les hypothèses de l’exemple",
    rateInputLabel: "Pourcentage utilisé pour l’exemple (%)",
    rateHelp: "Choisis ce chiffre avec un conseiller. Ce n’est pas une offre.",
    feesInputLabel: "Frais ajoutés à l’exemple (DT)",
    feesHelp: "Laisse 0 si tu ne connais pas les frais.",
    simulationExplanation: "L’exemple utilise le montant, la durée, le pourcentage et les frais choisis ici. Le montant réel peut être différent.",
    noCreditPromise: "Cette simulation ne crée aucune demande et ne garantit pas l’obtention d’un financement.",
    simulationLoading: "Je calcule ton exemple…",
    simulationError: "Je n’arrive pas à calculer cet exemple. Tes choix sont conservés; réessaie.",
    changeChoices: "Modifier mes choix",
    requestSummary: "Projet simulé par Baya",
    requestNotEntered: "Aucune simulation n’a encore été renseignée. Passe par l’espace Baya pour créer un exemple.",
    reasonLabel: "Motif",
    amountRequestedLabel: "Montant demandé dans l’exemple",
    durationLabel: "Durée souhaitée",
    annualRateSummary: "Pourcentage annuel hypothétique",
    interestMethodSummary: "Calcul de l’exemple",
    simpleInterestMethod: "Intérêt simple calculé sur le montant de départ.",
    monthlyAverageNote: "La mensualité est une moyenne arrondie. Un vrai échéancier peut être différent.",
    sourceNote: "Les opérations réelles affichées ci-dessous viennent des données disponibles; l’exemple de financement reste séparé et n’est pas enregistré.",
    financialHistory: "Historique financier enregistré",
    monthLabel: "Mois",
    monthlyIncome: "Revenus confirmés",
    monthlyExpenses: "Dépenses confirmées",
    noMonthlyHistory: "Aucun historique mensuel disponible pour cette période.",
    repaymentInputs: "Éléments à vérifier pour parler des remboursements",
    repaymentInputsHelp: "Ces montants ne sont pas dans les données disponibles. Laisse vide si tu ne les connais pas. Ce sont des hypothèses à vérifier avec Baya.",
    cashAvailableLabel: "Trésorerie réellement disponible chaque mois, après les dépenses de l’atelier (DT)",
    personalExpensesLabel: "Dépenses personnelles par mois (DT)",
    existingPaymentsLabel: "Remboursements mensuels de toutes les autres dettes (DT)",
    noDoubleCountHelp: "Compte les remboursements existants une seule fois dans la dernière case. Ne remplace pas la trésorerie disponible par le bénéfice ou le solde comptable.",
    capacityIncomplete: "La comparaison n’est pas calculée : renseigne les trois montants si tu les connais. La capacité réelle reste à vérifier.",
    capacityResult: "Comparaison indicative selon les montants saisis",
    capacityBefore: "Reste avant le nouveau financement",
    capacityAfter: "Reste après la mensualité simulée",
    capacityNotDecision: "Ces valeurs sont des hypothèses saisies pour l’exercice; elles ne prouvent pas qu’un remboursement est possible et ne constituent pas une décision.",
    noCashData: "La base ne contient pas la trésorerie réellement disponible, les dépenses personnelles ni les remboursements de dettes.",
    sourceUserAssumptions: "Base : hypothèses saisies, non vérifiées",
    purposeMaterialsShort: "Matières premières",
    purposeMachineShort: "Machine",
    purposeOrderShort: "Commande",
    purposeWorkshopShort: "Atelier",
    verifiedDataTitle: "Données réelles disponibles",
    monthlyCashShort: "Trésorerie mensuelle disponible",
    existingDebtsShort: "Autres mensualités de dettes",
    personalExpensesShort: "Dépenses personnelles",
    demoSimulationWarning: "Les opérations de démonstration sont fictives. Ne les présente pas comme l’historique réel d’une artisane.",
  },
  ar: {
    title: "مشروع التمويل متاعي",
    subtitle: "مثال بسيط، وبعد معلومات تعاونك تحكي مع مستشار.",
    bayaTitle: "نحب نكبّر خدمتي",
    language: "اللغة / Langue",
    bayaMode: "فضاء بيّة",
    adviserMode: "فضاء المستشار",
    accessWarning: "نموذج تجريبي: تبديل الفضاء ما يحميش المعطيات. ما فماش حساب مستشار ولا مراقبة دخول توّا.",
    demoData: "معطيات CSV محلية للتجربة: موش معطيات حقيقية.",
    loading: "نحضّروا الملف…",
    error: "معلومات الملف موش متوفرة توّا.",
    retry: "عاودي جرّبي",
    folderTitle: "ملف التمويل متاعك",
    coverageTitle: "المعلومات اللي تجمّعت",
    coverageValue: "{value} % من المعلومات المفيدة تنجم تتستعمل",
    coverageExplanation: "الباقي ينجم يكون ناقص ولا يستحق تثبّت. هذا ما يقرّرش كان التمويل باش يتقبل.",
    progressTitle: "معلومات الملف",
    available: "المعطيات موجودة",
    notAvailable: "يلزم توضيح ولا تثبّت",
    adviceTitle: "نصائح بسيطة",
    adviceFallback: "ثبّتي اللي العمليات والوثائق المربوطة بيهم صحيحين.",
    strengthTitle: "معلومات موجودة توّا",
    noStrengths: "ما عناش معلومات كافية باش نبيّنوا نقاط موجودة.",
    advisorTitle: "نظرة تحضيرية للمستشار",
    scoreTitle: "مؤشّر تقريبي",
    scoreUnavailable: "ما فماش عناصر كافية باش يتحسب المؤشّر.",
    scoreNotice: "المؤشّر هذا ما يقرّرش قبول ولا رفض وما يضمنش التمويل.",
    coverage: "تغطية المعطيات",
    criteriaTitle: "المعايير وكيفاش تتحسب",
    formulaTitle: "طريقة الحساب",
    criterionData: "المعطيات المستعملة",
    unassessed: "ما تحسبش",
    historyLabel: "التاريخ المالي",
    regularityLabel: "انتظام المداخيل",
    balanceLabel: "توازن المداخيل والمصاريف المسجّلة",
    confirmationLabel: "المعاملات المؤكّدة",
    documentsLabel: "الوثائق: وجود تسجيل وطريقة التثبّت",
    historyFormula: "100 × أقل قيمة بين (شهور فيها معاملة مؤكّدة خلال {months} / {months}) و1",
    regularityFormula: "100 × شهور فيها مداخيل مؤكّدة / الشهور من أول لآخر مدخول; يلزم {minimum} شهور على الأقل.",
    balanceFormula: "بين 0 و100: 50 + 50 × (المداخيل المؤكّدة − المصاريف المؤكّدة) / المداخيل. ما تتحسبش من غير مداخيل.",
    confirmationFormula: "100 × المعاملات المؤكّدة / المعاملات المسجّلة في {months} شهر.",
    documentsFormula: "100 × (50% × معاملات عندها تسجيل في evidence / المعاملات المؤكّدة + 50% × معاملات عندها طريقة OCRValidated ولا ManualReview / المعاملات المؤكّدة). من غير تسجيل evidence: ما تتحسبش.",
    historyUsed: "{active} شهور فيهم معاملات من أصل {total}.",
    regularityUsed: "{active} شهور فيهم مداخيل على مدة {span} شهور.",
    balanceUsed: "المداخيل المؤكّدة: {income}. المصاريف المؤكّدة: {expenses}.",
    confirmationUsed: "{confirmed} مؤكّدة من أصل {total} مسجّلة.",
    documentsUsed: "{records} عندهم تسجيل وثيقة; {verified} عندهم طريقة OCR ولا تثبّت يدوي; {flagged} معلّمين كموثّقين.",
    dataPeriod: "الفترة",
    transactionsUsed: "المعاملات المسجّلة",
    confirmedUsed: "المعاملات المؤكّدة",
    incomeUsed: "المداخيل المؤكّدة المسجّلة",
    expensesUsed: "المصاريف المؤكّدة المسجّلة",
    claimedDocs: "معاملات معلّمة كموثّقة",
    evidenceRows: "معاملات عندها سطر في evidence",
    verifiedDocs: "طريقة OCR ولا تثبّت يدوي مسجّلة",
    unverifiedDocs: "تسجيل من غير طريقة تثبّت",
    noLinkedEvidence: "معلّمة كموثّقة من غير سطر evidence",
    physicalDocs: "الوصول للوثيقة الأصلية",
    unknown: "موش معروف حسب قاعدة البيانات الحالية",
    strengths: "نقاط باهية ملاحظة (عتبة وصفية: {threshold}/100)",
    additionalInfo: "معلومات يلزم تتكمّل ولا تتثبت",
    humanReview: "حاجات يلزم إنسان يتثبت منهم",
    limitations: "حدود التحليل",
    source: "مصدر المعطيات",
    sourceSupabase: "قاعدة Supabase",
    sourceCsv: "ملفات CSV للتجربة",
    dateRange: "من {start} حتى {end}",
    adviceReviewTransactions: "ثبّتي في العمليات المستنّية وأكّدي كان الصحيح منهم.",
    adviceIncome: "زيدي المداخيل الحقيقية اللي ناقصة، من غير ما نقدّروا الدفعات.",
    adviceMoreIncome: "شهور مداخيل أخرى يعاونوا باش نفهموا انتظامها.",
    adviceEvidence: "اربطّي فاتورة ولا وصل بالعملية كان موجود.",
    adviceCheckLinks: "خلي مستشار يتثبت من العمليات اللي معلّمة من غير وثيقة مربوطة.",
    advicePhysical: "خلي الوثيقة الأصلية موجودة باش إنسان ينجم يتثبت منها.",
    adviceCash: "الحساب يستعمل العمليات المسجّلة، وما يوريش الفلوس الموجودة توّا.",
    reviewOperations: "التثبّت مع بيّة اللي العمليات المسجّلة توافق خدمتها.",
    verifyAccess: "التثبّت من هوية الشخص وحقّو في الدخول قبل ما يشوف الملف.",
    limitationDecision: "المؤشّر هذا موش قرار تمويل ولا احتمال عدم الخلاص.",
    limitationModel: "ما استعملناش نموذج مخاطر ولا تعلّم آلي.",
    limitationCash: "الفرق المحسوب موش فلوس حاضرة.",
    limitationPartial: "ما نعرفوش المبلغ اللي تخلّص في الدفعات الجزئية وما خمّناش فيه.",
    limitationRepayments: "ما فماش تاريخ لتسديدات قروض.",
    limitationDocuments: "قاعدة البيانات ما فيهاش مسار للملف؛ ما نعرفوش كان الوثيقة الأصلية موجودة.",
    limitationDemographics: "ما استعملنا حتى معلومة شخصية حسّاسة ولا ديموغرافية.",
    limitationAccess: "الـAPI واختيار الفضاء موش محميين بالصلاحيات; ما تستعملوش مع مؤسسة مالية.",
    dataReasonNoIncome: "ما فماش مداخيل مؤكّدة في الفترة.",
    dataReasonShort: "أقل من 3 شهور فيهم مداخيل مؤكّدة.",
    dataReasonNoTransactions: "ما فماش معاملات مسجّلة في الفترة.",
    dataReasonNoConfirmed: "ما فماش معاملات مؤكّدة في الفترة.",
    dataReasonNoEvidence: "ما فماش تسجيل وثيقة باش نتحققوا من المعيار.",
    noScore: "ما تحسبش",
    scoreUnit: "/ 100",
    stepCounter: "المرحلة {step} من 4",
    step1Question: "علاش تحبّي الفلوس؟",
    step2Question: "قدّاش يلزمك؟",
    step3Question: "على قدّاش من شهر تحبّي ترجّعيهم؟",
    step4Question: "هذا مثال يعاونك تاخذي فكرة",
    purposeMaterials: "نشري مواد أولية",
    purposeMachine: "نشري ماكينة",
    purposeOrder: "نحضّر طلبية",
    purposeWorkshop: "نكبّر الورشة",
    amountHelp: "اختاري مبلغ ولا اكتبي مبلغ آخر. هذا مثال موش مطلب تمويل.",
    amountLabel: "المبلغ اللي باش نجربوه (د.ت)",
    presetsLabel: "مبالغ مقترحة",
    duration6: "6 شهور",
    duration12: "12 شهر",
    duration24: "24 شهر",
    duration36: "36 شهر",
    next: "كمّلي",
    back: "ارجعي",
    monthlyEstimate: "قدّاش تخلّصي كل شهر (تقريب)",
    interestEstimate: "الكلفة الزايدة بالتقريب",
    feesEstimate: "مصاريف المثال",
    totalEstimate: "المجموع اللي باش يرجع (تقريب)",
    hypothesisHeading: "بدّلي فرضيات المثال",
    rateInputLabel: "النسبة المستعملة في المثال (%)",
    rateHelp: "اختاري الرقم مع مستشار. موش عرض تمويل.",
    feesInputLabel: "مصاريف نزيدوها للمثال (د.ت)",
    feesHelp: "خليها 0 كان ما تعرفيش المصاريف.",
    simulationExplanation: "المثال يستعمل المبلغ والمدة والنسبة والمصاريف اللي اخترتيهم. المبلغ الحقيقي ينجم يتبدّل.",
    noCreditPromise: "المثال هذا ما يعمل حتى مطلب وما يضمنش التمويل.",
    simulationLoading: "نحسبوا المثال…",
    simulationError: "ما نجّمناش نحسبوا المثال. اختياراتك محفوظة، عاودي جرّبي.",
    changeChoices: "بدّلي اختياراتي",
    requestSummary: "المثال اللي اختارتو بيّة",
    requestNotEntered: "ما فماش مثال معمول توّا. امشي لفضاء بيّة باش تعملي مثال.",
    reasonLabel: "علاش",
    amountRequestedLabel: "المبلغ في المثال",
    durationLabel: "المدة",
    annualRateSummary: "النسبة السنوية المفترضة",
    interestMethodSummary: "كيفاش تحسب المثال",
    simpleInterestMethod: "الفايدة تتحسب على المبلغ الأصلي.",
    monthlyAverageNote: "الدفعة الشهرية تقريبية ومعدّل؛ جدول الخلاص الحقيقي ينجم يختلف.",
    sourceNote: "العمليات الحقيقية اللي تظهر لتحت جاية من المعطيات الموجودة. مثال التمويل وحدو وما تسجّلش.",
    financialHistory: "التاريخ المالي المسجّل",
    monthLabel: "الشهر",
    monthlyIncome: "مداخيل مؤكّدة",
    monthlyExpenses: "مصاريف مؤكّدة",
    noMonthlyHistory: "ما فماش تاريخ شهري متوفر للفترة هاذي.",
    repaymentInputs: "حاجات يلزم نتثبتوا منهم قبل ما نحكيوا على الخلاص",
    repaymentInputsHelp: "المبالغ هاذم موش موجودين في المعطيات. خلي الخانة فارغة كان ما تعرفيش. يلزم مستشار يتثبت منهم مع بيّة.",
    cashAvailableLabel: "الفلوس المتوفرة كل شهر بعد مصاريف الورشة (د.ت)",
    personalExpensesLabel: "المصاريف الشخصية في الشهر (د.ت)",
    existingPaymentsLabel: "الخلاص الشهري للديون الكل الأخرى (د.ت)",
    noDoubleCountHelp: "حطي خلاصات الديون الموجودة مرة واحدة في الخانة الأخيرة. ما تعوّضيش الفلوس المتوفرة بالربح ولا بالفرق في الحسابات.",
    capacityIncomplete: "ما حسبناش المقارنة: اكتبي المبالغ الثلاثة كان تعرفيهم. القدرة الحقيقية يلزمها تثبّت.",
    capacityResult: "مقارنة تقريبية حسب المبالغ اللي دخلتيهم",
    capacityBefore: "الباقي قبل التمويل الجديد",
    capacityAfter: "الباقي بعد الدفعة الشهرية في المثال",
    capacityNotDecision: "الأرقام هاذي فرضيات دخلتيهم للتجربة؛ ما تثبتش اللي الخلاص ممكن وماهيش قرار تمويل.",
    noCashData: "قاعدة البيانات ما فيهاش الفلوس المتوفرة بالحق، المصاريف الشخصية ولا خلاصات الديون.",
    sourceUserAssumptions: "المصدر: فرضيات مدخلة، موش متثبت منها",
    purposeMaterialsShort: "مواد أولية",
    purposeMachineShort: "ماكينة",
    purposeOrderShort: "طلبية",
    purposeWorkshopShort: "ورشة",
    verifiedDataTitle: "المعطيات الحقيقية الموجودة",
    monthlyCashShort: "الفلوس المتوفرة كل شهر",
    existingDebtsShort: "خلاصات ديون أخرى",
    personalExpensesShort: "مصاريف شخصية",
    demoSimulationWarning: "عمليات العرض تجريبية وموش حقيقية. ما تعتبرهاش تاريخ حرفية حقيقي.",
  },
};

const HUMAN_REVIEW_KEYS = {
  verify_physical_document_access: "advicePhysical",
  review_recorded_financial_operations: "reviewOperations",
  check_identity_and_access_rights: "verifyAccess",
};

const COMPONENTS = [
  ["history", "historyLabel", "historyFormula"],
  ["income_regularity", "regularityLabel", "regularityFormula"],
  ["income_expense_balance", "balanceLabel", "balanceFormula"],
  ["transaction_confirmation", "confirmationLabel", "confirmationFormula"],
  ["supporting_documents", "documentsLabel", "documentsFormula"],
];

const ADDITIONAL_INFO_KEYS = {
  review_confirmed_activity: "adviceReviewTransactions",
  income_information: "adviceIncome",
  more_income_months: "adviceMoreIncome",
  link_supporting_documents: "adviceEvidence",
  check_document_links: "adviceCheckLinks",
  verify_physical_document_access: "advicePhysical",
};

const LIMITATION_KEYS = {
  indicative_not_credit_decision: "limitationDecision",
  no_default_or_credit_probability_prediction: "limitationModel",
  balance_is_not_cash: "limitationCash",
  partial_payment_amounts_unavailable: "limitationPartial",
  repayment_history_unavailable: "limitationRepayments",
  physical_document_storage_unavailable: "limitationDocuments",
  demographic_and_sensitive_attributes_excluded: "limitationDemographics",
  role_access_not_enforced: "limitationAccess",
};

const REASON_KEYS = {
  no_confirmed_income: "dataReasonNoIncome",
  short_income_history: "dataReasonShort",
  no_transactions: "dataReasonNoTransactions",
  no_confirmed_transactions: "dataReasonNoConfirmed",
  no_evidence_records: "dataReasonNoEvidence",
};

const FINANCING_PURPOSES = [
  ["raw_materials", "purposeMaterials", "purposeMaterialsShort", "materials"],
  ["machine", "purposeMachine", "purposeMachineShort", "machine"],
  ["order", "purposeOrder", "purposeOrderShort", "order"],
  ["workshop", "purposeWorkshop", "purposeWorkshopShort", "workshop"],
];

function formatNumber(value, lang, digits = 1) {
  return new Intl.NumberFormat(lang === "ar" ? "ar-TN" : "fr-TN", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  }).format(Number(value));
}

function formatMoney(value, lang) {
  const amount = formatNumber(value, lang, 2);
  return `${amount}\u00a0${lang === "ar" ? "د.ت" : "DT"}`;
}

function componentData(component, report, lang, tr) {
  const data = component.data_used;
  switch (component.key) {
    case "history":
      return tr("historyUsed", {
        active: formatNumber(data.confirmed_active_months, lang, 0),
        total: formatNumber(data.lookback_months, lang, 0),
      });
    case "income_regularity":
      return tr("regularityUsed", {
        active: formatNumber(data.confirmed_income_months, lang, 0),
        span: formatNumber(data.calendar_month_span ?? data.minimum_income_months, lang, 0),
      });
    case "income_expense_balance":
      return tr("balanceUsed", {
        income: formatMoney(data.confirmed_income_tnd, lang),
        expenses: formatMoney(data.confirmed_expenses_tnd, lang),
      });
    case "transaction_confirmation":
      return tr("confirmationUsed", {
        confirmed: formatNumber(data.confirmed_transactions, lang, 0),
        total: formatNumber(data.all_transactions, lang, 0),
      });
    case "supporting_documents":
      return tr("documentsUsed", {
        records: formatNumber(data.transactions_with_evidence_record, lang, 0),
        verified: formatNumber(data.transactions_with_verified_method, lang, 0),
        flagged: formatNumber(data.transactions_flagged_documented, lang, 0),
      });
    default:
      return report.data_source;
  }
}

function PurposeIcon({ name }) {
  const paths = {
    materials: <><path d="M11 33c11 1 19-4 23-19-13 1-22 7-23 19Z" /><path d="M11 36c5-8 11-13 20-18" /></>,
    machine: <><path d="M20 7h8l1 5a13 13 0 0 1 3 2l5-2 4 7-4 3v4l4 3-4 7-5-2a13 13 0 0 1-3 2l-1 5h-8l-1-5a13 13 0 0 1-3-2l-5 2-4-7 4-3v-4l-4-3 4-7 5 2a13 13 0 0 1 3-2z" /><circle cx="24" cy="24" r="5" /></>,
    order: <><path d="m8 16 16-9 16 9-16 9z" /><path d="M8 16v18l16 8 16-8V16M24 25v17m-8-30 16 10" /></>,
    workshop: <><path d="M7 21 24 8l17 13v20H7z" /><path d="M18 41V27h12v14M14 21h.01M34 21h.01" /></>,
  };
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      {paths[name]}
    </svg>
  );
}

function BayaFinancingWizard({
  step,
  setStep,
  purpose,
  setPurpose,
  amount,
  setAmount,
  duration,
  setDuration,
  rate,
  setRate,
  fees,
  setFees,
  simulation,
  simulationLoading,
  simulationError,
  onRetry,
  onStartSimulation,
  lang,
  tr,
}) {
  const amountValue = Number(amount);
  const amountIsValid = Number.isFinite(amountValue) && amountValue >= 100 && amountValue <= 20000;
  const selectedPurpose = FINANCING_PURPOSES.find(([key]) => key === purpose);
  const questionKey = ["step1Question", "step2Question", "step3Question", "step4Question"][step - 1];

  function continueStep() {
    if (step === 3) onStartSimulation();
    if (step < 4) setStep((current) => current + 1);
  }

  return (
    <section className="readiness-panel readiness-wizard" aria-labelledby="readiness-wizard-question">
      <div className="readiness-wizard-progress">
        <span>{tr("stepCounter", { step })}</span>
        <progress value={step} max="4" aria-label={tr("stepCounter", { step })} />
      </div>
      <h2 id="readiness-wizard-question">{tr(questionKey)}</h2>

      {step === 1 && (
        <div className="readiness-purpose-grid" role="group" aria-label={tr("step1Question")}>
          {FINANCING_PURPOSES.map(([key, labelKey, , icon]) => (
            <button
              className="readiness-purpose-button"
              type="button"
              key={key}
              aria-pressed={purpose === key}
              onClick={() => setPurpose(key)}
            >
              <span className="readiness-purpose-icon"><PurposeIcon name={icon} /></span>
              <span>{tr(labelKey)}</span>
            </button>
          ))}
        </div>
      )}

      {step === 2 && (
        <div className="readiness-amount-control">
          <label htmlFor="readiness-amount">{tr("amountLabel")}</label>
          <output htmlFor="readiness-amount">{formatMoney(amountValue || 0, lang)}</output>
          <input
            id="readiness-amount-range"
            type="range"
            min="100"
            max="20000"
            step="100"
            value={amountIsValid ? amountValue : 100}
            aria-label={tr("amountLabel")}
            onChange={(event) => setAmount(event.target.value)}
          />
          <input
            id="readiness-amount"
            type="number"
            min="100"
            max="20000"
            step="1"
            value={amount}
            onChange={(event) => setAmount(event.target.value)}
          />
          <p className="readiness-note">{tr("amountHelp")}</p>
          <div className="readiness-presets" role="group" aria-label={tr("presetsLabel")}>
            {[500, 1000, 2500, 5000].map((preset) => (
              <button
                type="button"
                key={preset}
                aria-pressed={amountValue === preset}
                onClick={() => setAmount(String(preset))}
              >
                {formatMoney(preset, lang)}
              </button>
            ))}
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="readiness-duration-grid" role="group" aria-label={tr("step3Question")}>
          {[6, 12, 24, 36].map((months) => (
            <button
              className="readiness-duration-button"
              type="button"
              key={months}
              aria-pressed={duration === months}
              onClick={() => setDuration(months)}
            >
              {tr(`duration${months}`)}
            </button>
          ))}
        </div>
      )}

      {step === 4 && (
        <div className="readiness-simulation-content">
          <p className="readiness-request-purpose">
            {selectedPurpose ? tr(selectedPurpose[1]) : ""}
          </p>
          {simulationLoading ? (
            <p role="status">{tr("simulationLoading")}</p>
          ) : simulationError ? (
            <div className="readiness-inline-error" role="alert">
              <p>{tr("simulationError")}</p>
              <button type="button" onClick={onRetry}>{tr("retry")}</button>
            </div>
          ) : simulation ? (
            <>
              <dl className="readiness-simulation-results" aria-live="polite">
                <div><dt>{tr("amountRequestedLabel")}</dt><dd>{formatMoney(simulation.principal_tnd, lang)}</dd></div>
                <div className="readiness-simulation-monthly"><dt>{tr("monthlyEstimate")}</dt><dd>{formatMoney(simulation.estimated_monthly_payment_tnd, lang)}</dd></div>
                <div><dt>{tr("interestEstimate")}</dt><dd>{formatMoney(simulation.interest_tnd, lang)}</dd></div>
                <div><dt>{tr("feesEstimate")}</dt><dd>{formatMoney(simulation.fees_tnd, lang)}</dd></div>
                <div><dt>{tr("totalEstimate")}</dt><dd>{formatMoney(simulation.total_repayment_tnd, lang)}</dd></div>
              </dl>
            </>
          ) : null}
          <p className="readiness-note">{tr("simulationExplanation")}</p>
          <div className="readiness-assumptions">
            <h3>{tr("hypothesisHeading")}</h3>
            <label htmlFor="readiness-rate">{tr("rateInputLabel")}</label>
            <input
              id="readiness-rate"
              type="number"
              min="0"
              max="100"
              step="0.25"
              value={rate}
              onChange={(event) => setRate(event.target.value)}
            />
            <small>{tr("rateHelp")}</small>
            <label htmlFor="readiness-fees">{tr("feesInputLabel")}</label>
            <input
              id="readiness-fees"
              type="number"
              min="0"
              max="99999999.99"
              step="0.01"
              value={fees}
              onChange={(event) => setFees(event.target.value)}
            />
            <small>{tr("feesHelp")}</small>
          </div>
          <p className="readiness-disclaimer">{tr("noCreditPromise")}</p>
        </div>
      )}

      <div className="readiness-wizard-actions">
        {step > 1 && (
          <button type="button" className="readiness-secondary-button" onClick={() => setStep((current) => current - 1)}>
            {step === 4 ? tr("changeChoices") : tr("back")}
          </button>
        )}
        {step < 4 && (
          <button
            type="button"
            className="readiness-primary-button"
            disabled={(step === 1 && !purpose) || (step === 2 && !amountIsValid)}
            onClick={continueStep}
          >
            {tr("next")}
          </button>
        )}
      </div>
    </section>
  );
}

function AdviserSimulation({
  started,
  purpose,
  duration,
  simulation,
  loading,
  error,
  amount,
  capacityValues,
  setCapacityValues,
  onEdit,
  onRetry,
  lang,
  tr,
}) {
  const purposeOption = FINANCING_PURPOSES.find(([key]) => key === purpose);
  const capacityMissing = simulation?.capacity_missing ?? [
    "monthly_cash_available_tnd",
    "personal_expenses_monthly_tnd",
    "existing_debt_payments_monthly_tnd",
  ];
  const capacityLabels = {
    monthly_cash_available_tnd: tr("cashAvailableLabel"),
    personal_expenses_monthly_tnd: tr("personalExpensesLabel"),
    existing_debt_payments_monthly_tnd: tr("existingPaymentsLabel"),
  };
  const capacityInputs = [
    ["monthly_cash_available_tnd", "cashAvailableLabel"],
    ["personal_expenses_monthly_tnd", "personalExpensesLabel"],
    ["existing_debt_payments_monthly_tnd", "existingPaymentsLabel"],
  ];

  return (
    <>
      <section className="readiness-panel">
        <h2>{tr("requestSummary")}</h2>
        {!started ? (
          <p>{tr("requestNotEntered")}</p>
        ) : (
          <>
            <dl className="readiness-request-grid">
              <div><dt>{tr("reasonLabel")}</dt><dd>{purposeOption ? tr(purposeOption[2]) : "—"}</dd></div>
              <div><dt>{tr("amountRequestedLabel")}</dt><dd>{formatMoney(amount, lang)}</dd></div>
              <div><dt>{tr("durationLabel")}</dt><dd>{tr(`duration${duration}`)}</dd></div>
            </dl>
            <button type="button" className="readiness-secondary-button" onClick={onEdit}>
              {tr("changeChoices")}
            </button>
            {loading ? (
              <p role="status">{tr("simulationLoading")}</p>
            ) : error ? (
              <div className="readiness-inline-error" role="alert">
                <p>{tr("simulationError")}</p>
                <button type="button" onClick={onRetry}>{tr("retry")}</button>
              </div>
            ) : simulation ? (
              <>
                <dl className="readiness-simulation-results readiness-adviser-results">
                  <div><dt>{tr("monthlyEstimate")}</dt><dd>{formatMoney(simulation.estimated_monthly_payment_tnd, lang)}</dd></div>
                  <div><dt>{tr("interestEstimate")}</dt><dd>{formatMoney(simulation.interest_tnd, lang)}</dd></div>
                  <div><dt>{tr("feesEstimate")}</dt><dd>{formatMoney(simulation.fees_tnd, lang)}</dd></div>
                  <div><dt>{tr("totalEstimate")}</dt><dd>{formatMoney(simulation.total_repayment_tnd, lang)}</dd></div>
                  <div><dt>{tr("annualRateSummary")}</dt><dd>{formatNumber(simulation.annual_interest_rate_pct, lang, 2)} %</dd></div>
                </dl>
                <p className="readiness-note">
                  <b>{tr("interestMethodSummary")}:</b> {tr("simpleInterestMethod")}{" "}
                  {tr("monthlyAverageNote")}
                </p>
                <p className="readiness-note">{tr("noCreditPromise")}</p>
              </>
            ) : (
              <p>{tr("requestNotEntered")}</p>
            )}
          </>
        )}
      </section>

      {started && (
        <section className="readiness-panel" aria-labelledby="readiness-capacity-title">
          <h2 id="readiness-capacity-title">{tr("repaymentInputs")}</h2>
          <p className="readiness-note">{tr("noCashData")}</p>
          <p>{tr("repaymentInputsHelp")}</p>
          <div className="readiness-capacity-fields">
            {capacityInputs.map(([key, labelKey]) => (
              <label key={key} htmlFor={`capacity-${key}`}>
                {tr(labelKey)}
                <input
                  id={`capacity-${key}`}
                  type="number"
                  min="0"
                  max="99999999.99"
                  step="0.01"
                  value={capacityValues[key]}
                  onChange={(event) =>
                    setCapacityValues((current) => ({
                      ...current,
                      [key]: event.target.value,
                    }))
                  }
                />
              </label>
            ))}
          </div>
          <p className="readiness-note">{tr("noDoubleCountHelp")}</p>
          {!simulation?.capacity_analysis ? (
            <p className="readiness-capacity-incomplete">
              {tr("capacityIncomplete")}
              {capacityMissing.length > 0 && (
                <span> {capacityMissing.map((key) => capacityLabels[key]).filter(Boolean).join(" · ")}</span>
              )}
            </p>
          ) : (
            <>
              <dl className="readiness-capacity-result">
                <div>
                  <dt>{tr("capacityBefore")}</dt>
                  <dd>{formatMoney(simulation.capacity_analysis.remaining_before_simulation_tnd, lang)}</dd>
                </div>
                <div>
                  <dt>{tr("capacityAfter")}</dt>
                  <dd>{formatMoney(simulation.capacity_analysis.remaining_after_simulation_tnd, lang)}</dd>
                </div>
              </dl>
              <p className="readiness-note">{tr("sourceUserAssumptions")}</p>
            </>
          )}
          <p className="readiness-disclaimer">{tr("capacityNotDecision")}</p>
        </section>
      )}
    </>
  );
}

export default function MicrofinanceReadiness({ userId }) {
  const { lang, setLang } = useLang();
  const copy = COPY[lang] ?? COPY.fr;
  const tr = (key, values = {}) =>
    (copy[key] ?? COPY.fr[key] ?? key).replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
  const [mode, setMode] = useState("baya");
  const [report, setReport] = useState(null);
  const [error, setError] = useState(false);
  const [reload, setReload] = useState(0);
  const [step, setStep] = useState(1);
  const [purpose, setPurpose] = useState(null);
  const [amount, setAmount] = useState("1000");
  const [duration, setDuration] = useState(12);
  const [rate, setRate] = useState("0");
  const [fees, setFees] = useState("0");
  const [simulationStarted, setSimulationStarted] = useState(false);
  const [simulation, setSimulation] = useState(null);
  const [simulationLoading, setSimulationLoading] = useState(false);
  const [simulationError, setSimulationError] = useState(false);
  const [simulationRetry, setSimulationRetry] = useState(0);
  const [capacityValues, setCapacityValues] = useState({
    monthly_cash_available_tnd: "",
    personal_expenses_monthly_tnd: "",
    existing_debt_payments_monthly_tnd: "",
  });

  useEffect(() => {
    let active = true;
    setReport(null);
    setError(false);
    api.scoringReadiness(userId)
      .then((result) => {
        if (active) setReport(result);
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => { active = false; };
  }, [userId, reload]);

  useEffect(() => {
    if (!simulationStarted || !purpose) return undefined;
    let active = true;
    setSimulation(null);
    setSimulationLoading(true);
    setSimulationError(false);
    const timer = setTimeout(() => {
      const request = {
        purpose,
        amount_tnd: Number(amount),
        duration_months: duration,
        annual_interest_rate_pct: Number(rate),
        fees_tnd: Number(fees),
      };
      if (mode === "adviser") {
        for (const [key, value] of Object.entries(capacityValues)) {
          if (value !== "" && Number.isFinite(Number(value))) {
            request[key] = Number(value);
          }
        }
      }
      api.simulateFinancing(request)
        .then((result) => {
          if (active) setSimulation(result);
        })
        .catch(() => {
          if (active) setSimulationError(true);
        })
        .finally(() => {
          if (active) setSimulationLoading(false);
        });
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [
    amount,
    capacityValues,
    duration,
    fees,
    mode,
    purpose,
    rate,
    simulationRetry,
    simulationStarted,
  ]);

  const percent = useMemo(
    () => new Intl.NumberFormat(lang === "ar" ? "ar-TN" : "fr-TN", {
      maximumFractionDigits: 1,
      minimumFractionDigits: 0,
    }),
    [lang],
  );
  const progress = report ? Number(report.coverage_percent) : 0;
  const componentLabels = Object.fromEntries(
    COMPONENTS.map(([key, labelKey]) => [key, tr(labelKey)]),
  );
  const missingAdvice = report
    ? [...new Set(report.additional_information_needed)]
        .map((key) => ADDITIONAL_INFO_KEYS[key])
        .filter(Boolean)
    : [];
  const strengths = report
    ? report.strengths.map((key) => componentLabels[key]).filter(Boolean)
    : [];
  const amountValue = Number(amount);

  function showBayaSimulation() {
    setStep(1);
    setMode("baya");
  }

  function usedDataLabel(key) {
    const data = report.data_used;
    const labels = {
      transaction_count: tr("transactionsUsed"),
      confirmed_transaction_count: tr("confirmedUsed"),
      confirmed_active_months: tr("historyLabel"),
      confirmed_income_months: tr("regularityLabel"),
      confirmed_income_tnd: tr("incomeUsed"),
      confirmed_expenses_tnd: tr("expensesUsed"),
      transactions_flagged_documented: tr("claimedDocs"),
      transactions_with_evidence_record: tr("evidenceRows"),
      transactions_with_verified_method: tr("verifiedDocs"),
      transactions_with_unverified_method: tr("unverifiedDocs"),
      flagged_without_evidence_record: tr("noLinkedEvidence"),
      physical_file_availability: tr("physicalDocs"),
    };
    const value = data[key];
    if (key === "confirmed_income_tnd" || key === "confirmed_expenses_tnd") {
      return `${labels[key]}: ${formatMoney(value, lang)}`;
    }
    if (key === "physical_file_availability") {
      return `${labels[key]}: ${tr("unknown")}`;
    }
    if (typeof value === "boolean") return `${labels[key]}: ${value ? "Oui" : "Non"}`;
    return labels[key]
      ? `${labels[key]}: ${percent.format(Number(value))}`
      : null;
  }

  return (
    <main className="readiness-page">
      <div className="readiness-wrap">
        <section className="readiness-hero">
          <div>
            <p className="readiness-eyebrow">RIZ9I</p>
            <h1>{mode === "baya" ? tr("bayaTitle") : tr("advisorTitle")}</h1>
            <p>{tr("subtitle")}</p>
          </div>
          <div className="langs" role="group" aria-label={tr("language")}>
            <button type="button" aria-pressed={lang === "fr"} onClick={() => setLang("fr")}>Français</button>
            <button type="button" aria-pressed={lang === "ar"} onClick={() => setLang("ar")}>تونسي</button>
          </div>
        </section>

        <div className="readiness-modes" role="group" aria-label={tr("title")}>
          <button type="button" aria-pressed={mode === "baya"} onClick={() => setMode("baya")}>
            {tr("bayaMode")}
          </button>
          <button type="button" aria-pressed={mode === "adviser"} onClick={() => setMode("adviser")}>
            {tr("adviserMode")}
          </button>
        </div>
        <p className="readiness-access-warning" role="note">{tr("accessWarning")}</p>

        {mode === "baya" ? (
          <BayaFinancingWizard
            step={step}
            setStep={setStep}
            purpose={purpose}
            setPurpose={setPurpose}
            amount={amount}
            setAmount={setAmount}
            duration={duration}
            setDuration={setDuration}
            rate={rate}
            setRate={setRate}
            fees={fees}
            setFees={setFees}
            simulation={simulation}
            simulationLoading={simulationLoading}
            simulationError={simulationError}
            onRetry={() => setSimulationRetry((value) => value + 1)}
            onStartSimulation={() => setSimulationStarted(true)}
            lang={lang}
            tr={tr}
          />
        ) : (
          <>
            <AdviserSimulation
              started={simulationStarted}
              purpose={purpose}
              duration={duration}
              simulation={simulation}
              loading={simulationLoading}
              error={simulationError}
              amount={amountValue}
              capacityValues={capacityValues}
              setCapacityValues={setCapacityValues}
              onEdit={showBayaSimulation}
              onRetry={() => setSimulationRetry((value) => value + 1)}
              lang={lang}
              tr={tr}
            />
            {error ? (
              <div className="readiness-state" role="alert">
                <p>{tr("error")}</p>
                <button type="button" onClick={() => setReload((value) => value + 1)}>{tr("retry")}</button>
              </div>
            ) : !report ? (
              <p className="readiness-state" role="status">{tr("loading")}</p>
            ) : (
              <>
                {report.data_source === "csv-demo" && (
                  <p className="readiness-demo" role="note">
                    {tr("demoData")} {tr("demoSimulationWarning")}
                  </p>
                )}
                <section className="readiness-adviser">
                  <div className="readiness-panel">
                    <h2>{tr("verifiedDataTitle")}</h2>
                    <p>{tr("sourceNote")}</p>
                    <div className="readiness-score-summary">
                      <div>
                        <span>{tr("scoreTitle")}</span>
                        {report.score == null ? (
                          <strong>{tr("scoreUnavailable")}</strong>
                        ) : (
                          <strong>{percent.format(Number(report.score))} {tr("scoreUnit")}</strong>
                        )}
                      </div>
                      <div>
                        <span>{tr("coverage")}</span>
                        <strong>{percent.format(progress)} %</strong>
                      </div>
                    </div>
                    <progress max="100" value={progress} aria-label={tr("coverage")} />
                    <p className="readiness-note">{tr("scoreNotice")}</p>
                  </div>

                  <section className="readiness-panel" aria-labelledby="readiness-history-title">
                    <h2 id="readiness-history-title">{tr("financialHistory")}</h2>
                    <p>{tr("dateRange", {
                      start: report.period_start,
                      end: report.period_end,
                    })}</p>
                    {report.monthly_history.length > 0 ? (
                      <div className="readiness-history-scroll">
                        <table className="readiness-history">
                          <thead>
                            <tr>
                              <th scope="col">{tr("monthLabel")}</th>
                              <th scope="col">{tr("monthlyIncome")}</th>
                              <th scope="col">{tr("monthlyExpenses")}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {report.monthly_history.map((month) => (
                              <tr key={month.month}>
                                <th scope="row">{month.month}</th>
                                <td>{formatMoney(month.income_tnd, lang)}</td>
                                <td>{formatMoney(month.expense_tnd, lang)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <p className="readiness-note">{tr("noMonthlyHistory")}</p>
                    )}
                  </section>

                  <section className="readiness-panel" aria-labelledby="readiness-components-title">
                    <h2 id="readiness-components-title">{tr("criteriaTitle")}</h2>
                    <div className="readiness-components">
                      {report.components.map((component) => (
                        <article className="readiness-component" key={component.key}>
                          <div className="readiness-component-heading">
                            <h3>{componentLabels[component.key]}</h3>
                            <span>{component.weight} %</span>
                          </div>
                          <strong className="readiness-component-score">
                            {component.evaluable
                              ? `${percent.format(Number(component.score))} / 100`
                              : tr("unassessed")}
                          </strong>
                          <p>
                            <b>{tr("formulaTitle")}:</b>{" "}
                            {tr(COMPONENTS.find(([key]) => key === component.key)?.[2], {
                              months: report.thresholds.lookback_months,
                              minimum: report.thresholds.minimum_income_months_for_regularity,
                            })}
                          </p>
                          {component.evaluable ? (
                            <p><b>{tr("criterionData")}:</b> {componentData(component, report, lang, tr)}</p>
                          ) : (
                            <p><b>{tr("criterionData")}:</b> {tr(REASON_KEYS[component.reason] ?? "unassessed")}</p>
                          )}
                        </article>
                      ))}
                    </div>
                  </section>

                  <section className="readiness-panel" aria-labelledby="readiness-data-title">
                    <h2 id="readiness-data-title">{tr("criterionData")}</h2>
                    <ul className="readiness-metrics">
                      {[
                        "transaction_count",
                        "confirmed_transaction_count",
                        "confirmed_active_months",
                        "confirmed_income_months",
                        "confirmed_income_tnd",
                        "confirmed_expenses_tnd",
                        "transactions_flagged_documented",
                        "transactions_with_evidence_record",
                        "transactions_with_verified_method",
                        "transactions_with_unverified_method",
                        "flagged_without_evidence_record",
                        "physical_file_availability",
                      ].map((key) => (
                        <li key={key}>{usedDataLabel(key)}</li>
                      ))}
                    </ul>
                  </section>

                  <section className="readiness-panel readiness-two-column">
                    <div>
                      <h2>{tr("strengths", {
                        threshold: report.thresholds.strength_point_threshold,
                      })}</h2>
                      {strengths.length > 0
                        ? <ul>{strengths.map((item) => <li key={item}>{item}</li>)}</ul>
                        : <p>{tr("noStrengths")}</p>}
                      <h3>{tr("additionalInfo")}</h3>
                      <ul>{missingAdvice.map((key) => <li key={key}>{tr(key)}</li>)}</ul>
                    </div>
                    <div>
                      <h2>{tr("humanReview")}</h2>
                      <ul>
                        {report.human_review_required.map((key) => (
                          <li key={key}>{tr(HUMAN_REVIEW_KEYS[key] ?? "reviewOperations")}</li>
                        ))}
                      </ul>
                    </div>
                  </section>

                  <section className="readiness-panel">
                    <h2>{tr("limitations")}</h2>
                    <ul className="readiness-limitations">
                      {report.limitations.map((key) => (
                        <li key={key}>{tr(LIMITATION_KEYS[key] ?? key)}</li>
                      ))}
                    </ul>
                    <p className="readiness-note">
                      {tr("source")}: {tr(report.data_source === "csv-demo" ? "sourceCsv" : "sourceSupabase")}
                    </p>
                  </section>
                </section>
              </>
            )}
          </>
        )}
      </div>
    </main>
  );
}
