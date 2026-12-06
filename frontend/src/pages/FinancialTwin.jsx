import { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";

import "./financial-twin.css";

const INITIAL_VALUES = {
  quantity: "",
  salePrice: "",
  materialsCost: "",
  otherCosts: "",
  customerAdvance: "",
  ownContribution: "",
};

const COPY = {
  fr: {
    title: "Tester une idée",
    subtitle: "Change quelques montants pour voir ce que ça pourrait changer. Rien ne sera enregistré.",
    language: "Langue / اللغة",
    scenarioHeading: "Qu’est-ce que tu veux essayer ?",
    scenarioMaterials: "Matières plus chères",
    scenarioPrice: "Changer le prix de vente",
    scenarioNew: "Nouvelle commande",
    scenarioFunding: "Besoin pour une commande",
    scenarioMaterialsHelp: "Regarde l’effet d’une hausse du coût des matières.",
    scenarioPriceHelp: "Regarde l’effet d’un autre prix de vente.",
    scenarioNewHelp: "Entre les montants d’une commande à préparer.",
    scenarioFundingHelp: "Estime ce qu’il manquerait après l’avance et ton apport.",
    pickOrder: "Partir d’une commande existante (facultatif)",
    newOrderOption: "Saisir une nouvelle idée",
    ordersLoading: "Je cherche tes commandes…",
    ordersError: "Je n’arrive pas à charger tes commandes.",
    retry: "Réessayer",
    noOrders: "Aucune commande enregistrée. Tu peux saisir une nouvelle idée.",
    orderLabel: "Commande {id} · {customer}",
    orderAmount: "Montant enregistré",
    orderCost: "Coût total indiqué",
    estimatedCost: "estimé",
    actualCost: "réel",
    noKnownCost: "Le coût n’est pas indiqué.",
    ambiguousCost: "Plusieurs lignes de coût existent pour cette commande. Aucun coût n’a été repris automatiquement.",
    linkedTransactionOne: "1 opération déjà liée à cette commande. Elle n’est pas ajoutée au calcul.",
    linkedTransactionsMany: "{n} opérations déjà liées à cette commande. Elles ne sont pas ajoutées au calcul.",
    existingOrderHelp: "La base ne donne ni la quantité ni le détail matières/autres frais. Demande à Baya de saisir ce qu’elle connaît; ne complète pas au hasard.",
    fieldsHeading: "Les montants à essayer",
    quantity: "Nombre de pièces",
    salePrice: "Prix de vente par pièce (DT)",
    materialsCost: "Coût des matières aujourd’hui (DT)",
    otherCosts: "Autres frais (DT)",
    customerAdvance: "Avance du client (DT)",
    ownContribution: "Ce que tu peux apporter (DT)",
    required: "Renseigne chaque montant, même 0 si tu n’as rien à indiquer.",
    materialsSlider: "Hausse du coût des matières",
    priceSlider: "Changement du prix de vente",
    current: "actuel",
    assumptionsHeading: "Essayer un remboursement (facultatif)",
    microfinanceHint: "Remplis les conditions connues. Le calcul n’est pas une offre de financement.",
    principal: "Somme prêtée (DT)",
    annualRate: "Taux annuel indiqué (%)",
    duration: "Durée (mois)",
    fees: "Frais indiqués (DT)",
    repaymentMissing: "Pour estimer les remboursements, renseigne le montant, le taux, la durée et les frais. N’utilise que des conditions que tu connais.",
    resultHeading: "Avant et après",
    before: "Avant le changement",
    after: "Avec ton idée",
    revenue: "Ventes prévues",
    totalCost: "Frais au total",
    gain: "Gain estimé",
    need: "Argent qui manquerait",
    calculating: "Je calcule…",
    calculationError: "Je n’arrive pas à calculer avec ces montants. Vérifie-les puis réessaie.",
    explainLoss: "Avec ces montants, les frais dépasseraient les ventes prévues. Vérifie les prix et les frais.",
    explainNeed: "Selon les montants saisis, il manquerait {amount} après l’avance et ton apport.",
    explainCovered: "Selon ces montants, l’avance et ton apport couvriraient les frais indiqués. Cela ne garantit pas un gain.",
    microfinanceResult: "Remboursement estimé",
    capital: "Capital (somme prêtée)",
    interest: "Intérêts estimés",
    repaymentFees: "Frais",
    totalRepayment: "Total à rembourser",
    monthlyAverage: "Moyenne par mois",
    repaymentAssumption: "Estimation à intérêts simples, au taux annuel saisi, sans intérêts composés. Le montant mensuel est une moyenne; les frais sont ajoutés séparément.",
    disclaimer: "Simulation indicative basée uniquement sur les montants saisis. Ce n’est ni une promesse de gain, ni une garantie de financement.",
    listen: "Écouter l’explication",
  },
  ar: {
    title: "نجرّب فكرة",
    subtitle: "بدّل شوية أرقام باش تشوف شنوة ينجم يتبدّل. حتى شي ما يتسجّلش.",
    language: "اللغة / Langue",
    scenarioHeading: "شنوة تحبّي تجرّبي؟",
    scenarioMaterials: "المواد تغلى",
    scenarioPrice: "نبدّل سوم البيع",
    scenarioNew: "طلبية جديدة",
    scenarioFunding: "قدّاش يلزم للطلبية",
    scenarioMaterialsHelp: "شوفي تأثير غلاء المواد على المصاريف.",
    scenarioPriceHelp: "شوفي تأثير سوم بيع آخر.",
    scenarioNewHelp: "دخّلي أرقام طلبية تحبّي تحضّريها.",
    scenarioFundingHelp: "قدّري شنوّة ينقص بعد تسبقة الحريف ومساهمتك.",
    pickOrder: "نبدأو بطلبية موجودة (اختياري)",
    newOrderOption: "ندخّل فكرة جديدة",
    ordersLoading: "نقلّب على الطلبيات…",
    ordersError: "ما نجّمتش نحمّل الطلبيات.",
    retry: "عاودي جرّبي",
    noOrders: "ما فماش طلبيات مسجّلة. تنجّمي تدخّلي فكرة جديدة.",
    orderLabel: "طلبية {id} · {customer}",
    orderAmount: "المبلغ المسجّل",
    orderCost: "الكلفة الكلّية المسجّلة",
    estimatedCost: "تقديرية",
    actualCost: "حقيقية",
    noKnownCost: "الكلفة موش مسجّلة.",
    ambiguousCost: "فمّا أكثر من سطر كلفة للطلبية. ما خذيناش حتى كلفة وحدنا.",
    linkedTransactionOne: "فمّا معاملة مربوطة بالطلبية. ما زدناهاش للحساب.",
    linkedTransactionsMany: "فمّا {n} معاملات مربوطة بالطلبية. ما زدناهمش للحساب.",
    existingOrderHelp: "قاعدة البيانات ما فيهاش عدد القطع ولا تفصيل المواد والمصاريف الأخرى. دخّلي كان اللي تعرفيه، وما تخمّنيش.",
    fieldsHeading: "الأرقام اللي باش تجرّبيهم",
    quantity: "عدد القطع",
    salePrice: "سوم بيع القطعة (د.ت)",
    materialsCost: "كلفة المواد توّا (د.ت)",
    otherCosts: "مصاريف أخرى (د.ت)",
    customerAdvance: "تسبقة الحريف (د.ت)",
    ownContribution: "قدّاش تنجّمي تساهمي (د.ت)",
    required: "دخّلي كل مبلغ، حتى 0 كان ما عندك شي.",
    materialsSlider: "قدّاش تزيد كلفة المواد",
    priceSlider: "تغيير سوم البيع",
    current: "توّا",
    assumptionsHeading: "نجرّبوا تسديد تمويل (اختياري)",
    microfinanceHint: "دخّلي الشروط اللي تعرفيهم. الحساب موش عرض تمويل.",
    principal: "رأس المال / المبلغ المتسلف (د.ت)",
    annualRate: "النسبة السنوية المكتوبة (%)",
    duration: "المدة (بالشهور)",
    fees: "المصاريف المكتوبة (د.ت)",
    repaymentMissing: "باش نقدّروا التسديد، دخّلي المبلغ والنسبة والمدة والمصاريف. استعملي كان شروط تعرفيهم.",
    resultHeading: "قبل وبعد",
    before: "قبل التغيير",
    after: "مع فكرتك",
    revenue: "البيوعات المتوقعة",
    totalCost: "المصاريف الكلّ",
    gain: "الربح المقدّر",
    need: "الفلوس اللي تنقص",
    calculating: "نحسب…",
    calculationError: "ما نجّمتش نحسب بالأرقام هاذم. ثبّتي فيهم وعاودي جرّبي.",
    explainLoss: "بالأرقام هاذم، المصاريف أكثر من البيوعات المتوقعة. ثبّتي في السوم والمصاريف.",
    explainNeed: "حسب الأرقام اللي دخلتيهم، ينقص {amount} بعد التسبقة ومساهمتك.",
    explainCovered: "حسب الأرقام هاذم، التسبقة ومساهمتك يغطّيو المصاريف المسجّلة. هذا ما يضمنش الربح.",
    microfinanceResult: "تقدير التسديد",
    capital: "أصل المبلغ",
    interest: "الفايدة المقدّرة",
    repaymentFees: "المصاريف",
    totalRepayment: "المبلغ الكلّي للتسديد",
    monthlyAverage: "المتوسط في الشهر",
    repaymentAssumption: "حساب تقريبي بفائدة بسيطة وبالنسبة السنوية اللي دخلتيها، من غير فائدة مركّبة. القسط الشهري متوسط، والمصاريف محسوبة وحدها.",
    disclaimer: "تقدير مبني كان على الأرقام اللي دخلتيهم. موش وعد بالربح ولا ضمان لتمويل.",
    listen: "اسمعي التفسير",
  },
};

function isMoney(value, positive = false) {
  if (value.trim() === "" || !/^\d+(\.\d{1,2})?$/.test(value)) return false;
  const amount = Number(value);
  return Number.isFinite(amount) && (positive ? amount > 0 : amount >= 0);
}

function speechAvailable(lang) {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return false;
  const prefix = lang === "ar" ? "ar" : "fr";
  return window.speechSynthesis.getVoices().some((voice) =>
    voice.lang.toLowerCase().startsWith(prefix),
  );
}

function speak(text, lang) {
  if (!speechAvailable(lang) || !text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = lang === "ar" ? "ar-TN" : "fr-FR";
  utterance.rate = 0.92;
  window.speechSynthesis.speak(utterance);
}

function NumberField({ id, label, value, onChange, min = "0", max, step = "0.01" }) {
  return (
    <label className="twin-field" htmlFor={id}>
      <span>{label}</span>
      <input
        id={id}
        type="number"
        min={min}
        max={max}
        step={step}
        inputMode="decimal"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        required
      />
    </label>
  );
}

export default function FinancialTwin({ userId }) {
  const { lang, setLang } = useLang();
  const copy = COPY[lang] ?? COPY.fr;
  const tr = (key, values = {}) =>
    (copy[key] ?? COPY.fr[key] ?? key).replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
  const [orders, setOrders] = useState(null);
  const [ordersError, setOrdersError] = useState(false);
  const [reloadOrders, setReloadOrders] = useState(0);
  const [selectedOrderId, setSelectedOrderId] = useState("");
  const [scenario, setScenario] = useState("new");
  const [values, setValues] = useState(INITIAL_VALUES);
  const [materialsIncrease, setMaterialsIncrease] = useState(0);
  const [salePriceChange, setSalePriceChange] = useState(0);
  const [includeMicrofinance, setIncludeMicrofinance] = useState(false);
  const [microfinance, setMicrofinance] = useState({
    principal: "",
    annualRate: "",
    duration: "",
    fees: "",
  });
  const [result, setResult] = useState(null);
  const [calculationError, setCalculationError] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [canSpeak, setCanSpeak] = useState(false);

  useEffect(() => {
    let active = true;
    setOrders(null);
    setOrdersError(false);
    api.financialTwinOrders(userId)
      .then((rows) => {
        if (!Array.isArray(rows)) throw new Error("Réponse commandes invalide");
        if (active) setOrders(rows);
      })
      .catch(() => {
        if (active) setOrdersError(true);
      });
    return () => { active = false; };
  }, [userId, reloadOrders]);

  useEffect(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setCanSpeak(false);
      return undefined;
    }
    const updateVoices = () => setCanSpeak(speechAvailable(lang));
    updateVoices();
    window.speechSynthesis.addEventListener("voiceschanged", updateVoices);
    return () => {
      window.speechSynthesis.removeEventListener("voiceschanged", updateVoices);
      window.speechSynthesis.cancel();
    };
  }, [lang]);

  const selectedOrder = orders?.find((order) => String(order.order_id) === selectedOrderId);
  const validInputs =
    /^\d+$/.test(values.quantity) &&
    Number(values.quantity) > 0 &&
    isMoney(values.salePrice, true) &&
    isMoney(values.materialsCost) &&
    isMoney(values.otherCosts) &&
    isMoney(values.customerAdvance) &&
    isMoney(values.ownContribution);

  const repaymentValid =
    isMoney(microfinance.principal, true) &&
    isMoney(microfinance.annualRate) &&
    /^\d+$/.test(microfinance.duration) &&
    Number(microfinance.duration) >= 1 &&
    Number(microfinance.duration) <= 120 &&
    isMoney(microfinance.fees);

  const payload = useMemo(() => {
    if (!validInputs) return null;
    const changeMaterials =
      scenario === "materials" || scenario === "new" || scenario === "funding";
    const changePrice =
      scenario === "price" || scenario === "new" || scenario === "funding";
    return {
      quantity: Number(values.quantity),
      sale_price_tnd: values.salePrice,
      materials_cost_tnd: values.materialsCost,
      other_costs_tnd: values.otherCosts,
      customer_advance_tnd: values.customerAdvance,
      own_contribution_tnd: values.ownContribution,
      material_increase_pct: changeMaterials ? String(materialsIncrease) : "0",
      sale_price_change_pct: changePrice ? String(salePriceChange) : "0",
      ...(includeMicrofinance && repaymentValid
        ? {
            microfinance: {
              principal_tnd: microfinance.principal,
              annual_interest_rate_pct: microfinance.annualRate,
              duration_months: Number(microfinance.duration),
              fees_tnd: microfinance.fees,
            },
          }
        : {}),
    };
  }, [
    includeMicrofinance,
    materialsIncrease,
    microfinance,
    repaymentValid,
    salePriceChange,
    scenario,
    validInputs,
    values,
  ]);
  const payloadJson = payload ? JSON.stringify(payload) : "";

  useEffect(() => {
    if (!payloadJson) {
      setResult(null);
      setCalculationError(false);
      setCalculating(false);
      return undefined;
    }
    setResult(null);
    setCalculationError(false);
    setCalculating(true);
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      api.calculateFinancialTwin(JSON.parse(payloadJson), { signal: controller.signal })
        .then((calculation) => setResult(calculation))
        .catch((error) => {
          if (error.name !== "AbortError") {
            setResult(null);
            setCalculationError(true);
          }
        })
        .finally(() => {
          if (!controller.signal.aborted) setCalculating(false);
        });
    }, 180);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [payloadJson]);

  const formatter = useMemo(
    () => new Intl.NumberFormat(lang === "ar" ? "ar-TN" : "fr-TN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }),
    [lang],
  );
  const money = (value) =>
    `${formatter.format(Number(value))}\u00a0${lang === "ar" ? "د.ت" : "DT"}`;

  function updateValue(key, value) {
    setValues((current) => ({ ...current, [key]: value }));
  }

  function chooseScenario(key) {
    setScenario(key);
    if (key === "new") {
      setSelectedOrderId("");
      setValues(INITIAL_VALUES);
    }
  }

  function chooseOrder(id) {
    setSelectedOrderId(id);
    const order = orders?.find((item) => String(item.order_id) === id);
    setValues({
      ...INITIAL_VALUES,
      customerAdvance: order ? Number(order.customer_advance_tnd).toFixed(2) : "",
      ownContribution:
        order?.own_contribution_tnd == null
          ? ""
          : Number(order.own_contribution_tnd).toFixed(2),
    });
  }

  const scenarioKeys = ["materials", "price", "new", "funding"];
  const scenarioTitle = {
    materials: "scenarioMaterials",
    price: "scenarioPrice",
    new: "scenarioNew",
    funding: "scenarioFunding",
  };
  const scenarioHelp = {
    materials: "scenarioMaterialsHelp",
    price: "scenarioPriceHelp",
    new: "scenarioNewHelp",
    funding: "scenarioFundingHelp",
  };
  const explanation = result
    ? Number(result.after.estimated_gain_tnd) < 0
      ? tr("explainLoss")
      : Number(result.after.financing_need_tnd) > 0
        ? tr("explainNeed", { amount: money(result.after.financing_need_tnd) })
        : tr("explainCovered")
    : "";
  const listen = () => speak(explanation, lang);

  return (
    <main className="twin-page">
      <div className="twin-wrap">
        <section className="twin-hero">
          <div>
            <p className="twin-eyebrow">RIZ9I</p>
            <h1>{tr("title")}</h1>
            <p>{tr("subtitle")}</p>
          </div>
          <div className="langs" role="group" aria-label={tr("language")}>
            <button type="button" aria-pressed={lang === "fr"} onClick={() => setLang("fr")}>Français</button>
            <button type="button" aria-pressed={lang === "ar"} onClick={() => setLang("ar")}>تونسي</button>
          </div>
        </section>

        <section className="twin-section" aria-labelledby="twin-scenarios-title">
          <h2 id="twin-scenarios-title">{tr("scenarioHeading")}</h2>
          <div className="twin-scenarios">
            {scenarioKeys.map((key) => (
              <button
                className="twin-scenario"
                type="button"
                key={key}
                aria-pressed={scenario === key}
                onClick={() => chooseScenario(key)}
              >
                <strong>{tr(scenarioTitle[key])}</strong>
                <span>{tr(scenarioHelp[key])}</span>
              </button>
            ))}
          </div>
        </section>

        {scenario !== "new" && (
          <section className="twin-section twin-order-section">
            <label htmlFor="twin-order">{tr("pickOrder")}</label>
            {orders === null ? (
              <>
                <p role={ordersError ? "alert" : "status"}>
                  {ordersError ? tr("ordersError") : tr("ordersLoading")}
                </p>
                {ordersError && (
                  <button className="twin-retry" type="button" onClick={() => setReloadOrders((count) => count + 1)}>
                    {tr("retry")}
                  </button>
                )}
              </>
            ) : (
              <>
                <select
                  id="twin-order"
                  value={selectedOrderId}
                  onChange={(event) => chooseOrder(event.target.value)}
                >
                  <option value="">{tr("newOrderOption")}</option>
                  {orders.map((order) => (
                    <option key={order.order_id} value={order.order_id}>
                      {tr("orderLabel", {
                        id: order.order_id,
                        customer: order.customer || "—",
                      })}
                    </option>
                  ))}
                </select>
                {ordersError && (
                  <button className="twin-retry" type="button" onClick={() => setReloadOrders((count) => count + 1)}>
                    {tr("retry")}
                  </button>
                )}
                {orders.length === 0 && <p>{tr("noOrders")}</p>}
              </>
            )}
            {selectedOrder && (
              <div className="twin-order-facts">
                <p>
                  <span>{tr("orderAmount")}</span>
                  <strong>{money(selectedOrder.order_amount_tnd)}</strong>
                </p>
                <p>
                  <span>{tr("orderCost")}</span>
                  <strong>
                    {selectedOrder.known_cost_tnd == null
                      ? tr("noKnownCost")
                      : `${money(selectedOrder.known_cost_tnd)} · ${
                          selectedOrder.cost_is_estimated ? tr("estimatedCost") : tr("actualCost")
                        }`}
                  </strong>
                </p>
                {selectedOrder.cost_data_ambiguous && <p role="note">{tr("ambiguousCost")}</p>}
                {selectedOrder.linked_transactions > 0 && (
                  <p role="note">
                    {selectedOrder.linked_transactions === 1
                      ? tr("linkedTransactionOne")
                      : tr("linkedTransactionsMany", { n: selectedOrder.linked_transactions })}
                  </p>
                )}
                <p className="twin-order-help">{tr("existingOrderHelp")}</p>
              </div>
            )}
          </section>
        )}

        <section className="twin-section" aria-labelledby="twin-inputs-title">
          <h2 id="twin-inputs-title">{tr("fieldsHeading")}</h2>
          <p className="twin-muted">{tr("required")}</p>
          <div className="twin-fields">
            <NumberField
              id="twin-quantity"
              label={tr("quantity")}
              value={values.quantity}
              min="1"
              step="1"
              onChange={(value) => updateValue("quantity", value)}
            />
            <NumberField
              id="twin-sale-price"
              label={tr("salePrice")}
              value={values.salePrice}
              min="0.01"
              onChange={(value) => updateValue("salePrice", value)}
            />
            <NumberField
              id="twin-materials"
              label={tr("materialsCost")}
              value={values.materialsCost}
              onChange={(value) => updateValue("materialsCost", value)}
            />
            <NumberField
              id="twin-other-costs"
              label={tr("otherCosts")}
              value={values.otherCosts}
              onChange={(value) => updateValue("otherCosts", value)}
            />
            <NumberField
              id="twin-advance"
              label={tr("customerAdvance")}
              value={values.customerAdvance}
              onChange={(value) => updateValue("customerAdvance", value)}
            />
            <NumberField
              id="twin-contribution"
              label={tr("ownContribution")}
              value={values.ownContribution}
              onChange={(value) => updateValue("ownContribution", value)}
            />
          </div>

          {(scenario === "materials" || scenario === "new" || scenario === "funding") && (
            <label className="twin-slider" htmlFor="twin-material-change">
              <span>{tr("materialsSlider")}</span>
              <output>{materialsIncrease}%</output>
              <input
                id="twin-material-change"
                type="range"
                min="0"
                max="200"
                step="1"
                value={materialsIncrease}
                onChange={(event) => setMaterialsIncrease(Number(event.target.value))}
              />
            </label>
          )}
          {(scenario === "price" || scenario === "new" || scenario === "funding") && (
            <label className="twin-slider" htmlFor="twin-price-change">
              <span>{tr("priceSlider")}</span>
              <output>{salePriceChange > 0 ? "+" : ""}{salePriceChange}%</output>
              <input
                id="twin-price-change"
                type="range"
                min="-100"
                max="100"
                step="1"
                value={salePriceChange}
                onChange={(event) => setSalePriceChange(Number(event.target.value))}
              />
            </label>
          )}
        </section>

        <section className="twin-section twin-repayment" aria-labelledby="twin-repayment-title">
          <label className="twin-check" htmlFor="twin-include-repayment">
            <input
              id="twin-include-repayment"
              type="checkbox"
              checked={includeMicrofinance}
              onChange={(event) => setIncludeMicrofinance(event.target.checked)}
            />
            <span id="twin-repayment-title">{tr("assumptionsHeading")}</span>
          </label>
          {includeMicrofinance && (
            <>
              <p className="twin-muted">{tr("microfinanceHint")}</p>
              <div className="twin-fields twin-repayment-fields">
                <NumberField
                  id="twin-principal"
                  label={tr("principal")}
                  value={microfinance.principal}
                  min="0.01"
                  onChange={(principal) => setMicrofinance((current) => ({ ...current, principal }))}
                />
                <NumberField
                  id="twin-rate"
                  label={tr("annualRate")}
                  value={microfinance.annualRate}
                  max="100"
                  onChange={(annualRate) => setMicrofinance((current) => ({ ...current, annualRate }))}
                />
                <NumberField
                  id="twin-duration"
                  label={tr("duration")}
                  value={microfinance.duration}
                  min="1"
                  max="120"
                  step="1"
                  onChange={(duration) => setMicrofinance((current) => ({ ...current, duration }))}
                />
                <NumberField
                  id="twin-fees"
                  label={tr("fees")}
                  value={microfinance.fees}
                  onChange={(fees) => setMicrofinance((current) => ({ ...current, fees }))}
                />
              </div>
              {!repaymentValid && <p className="twin-muted">{tr("repaymentMissing")}</p>}
            </>
          )}
        </section>

        {calculating && <p className="twin-calculating" role="status">{tr("calculating")}</p>}
        {calculationError && <p className="twin-error" role="alert">{tr("calculationError")}</p>}
        {result && (
          <section className="twin-section twin-results" aria-labelledby="twin-results-title" aria-live="polite">
            <h2 id="twin-results-title">{tr("resultHeading")}</h2>
            <div className="twin-result-headings">
              <span />
              <strong>{tr("before")}</strong>
              <strong>{tr("after")}</strong>
            </div>
            {[
              ["revenue", "revenue_tnd"],
              ["totalCost", "total_cost_tnd"],
              ["gain", "estimated_gain_tnd"],
              ["need", "financing_need_tnd"],
            ].map(([label, key]) => (
              <div className="twin-result-row" key={key}>
                <strong>{tr(label)}</strong>
                <span>{money(result.before[key])}</span>
                <span>{money(result.after[key])}</span>
              </div>
            ))}
            <p className="twin-explanation">{explanation}</p>
            {canSpeak && (
              <button className="twin-listen" type="button" onClick={listen}>
                <span aria-hidden="true">◖)))</span>
                {tr("listen")}
              </button>
            )}
            {result.repayment && (
              <div className="twin-repayment-result">
                <h3>{tr("microfinanceResult")}</h3>
                <dl>
                  <div><dt>{tr("capital")}</dt><dd>{money(result.repayment.principal_tnd)}</dd></div>
                  <div><dt>{tr("interest")}</dt><dd>{money(result.repayment.interest_tnd)}</dd></div>
                  <div><dt>{tr("repaymentFees")}</dt><dd>{money(result.repayment.fees_tnd)}</dd></div>
                  <div><dt>{tr("totalRepayment")}</dt><dd>{money(result.repayment.total_repayment_tnd)}</dd></div>
                  <div><dt>{tr("monthlyAverage")}</dt><dd>{money(result.repayment.average_monthly_payment_tnd)}</dd></div>
                </dl>
                <p>{tr("repaymentAssumption")}</p>
              </div>
            )}
            <p className="twin-disclaimer">{tr("disclaimer")}</p>
          </section>
        )}
      </div>
    </main>
  );
}
