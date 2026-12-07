import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useLang } from "../i18n.jsx";
import VoiceFinance from "../components/VoiceFinance.jsx";

const EXAMPLES = [
  "Aujourd'hui, j'ai dépensé 80 dinars pour acheter du bois.",
  "J'ai reçu 500 dinars grâce à une vente de meubles.",
  "J'ai payé 40 dinars pour le transport.",
];

const INPUT_LANGUAGES = [
  { value: "TUNISIAN_ARABIC", label: "Tunisien", ar: "تونسي" },
  { value: "FRENCH", label: "Français", ar: "فرنسي" },
  { value: "ENGLISH", label: "Anglais", ar: "إنقليزي" },
];

const WELCOME_MESSAGE =
  "عسلامة! شنوّة حاجتك اليوم؟ تنجم تحكي بالتونسي، بالفرنسية ولا بالإنجليزية.";

const STATUS_LABELS = {
  requesting: "Autorisation du microphone",
  recording: "Enregistrement en cours",
  uploading: "Envoi de l'audio",
  transcribing: "Transcription en cours",
  reviewing: "Phrase à vérifier",
  analyzing: "Analyse en cours",
  awaiting_details: "Une précision est nécessaire",
  awaiting_payment: "Paiement à préciser",
  waiting_confirmation: "En attente de confirmation",
  finance_review: "Vérification avant enregistrement",
  cancelling: "Annulation en cours",
  saving: "Enregistrement de la transaction",
  saved: "Transaction enregistrée",
  cancelled: "Transaction annulée",
  error: "Une erreur est survenue",
  ready: "Prêt à écouter",
};

const VOICE_MESSAGES = {
  databaseOffline: ["Base de données indisponible.", "قاعدة البيانات موش متاحة."],
  "micDenied": [
    "Autorise le microphone dans ton navigateur, puis réessaie.",
    "اسمح باستعمال الميكرو في المتصفّح وعاود جرّب."
  ],
  "micMissing": [
    "Aucun micro détecté. Tu peux écrire ci-dessous.",
    "ما لقيناش ميكرو. تنجم تكتب لتحت."
  ],
  "micError": [
    "Le micro n’a pas démarré. Vérifie-le ou écris ci-dessous.",
    "الميكرو ما خدمش. تفقّدو ولا اكتب لتحت."
  ],
  moneyPrecision: ["Ce montant ne peut pas être enregistré avec sa précision actuelle.", "المبلغ بالدقّة هاذي ما ينجمش يتسجّل."],
  "saveError": [
    "L’enregistrement a échoué. Vérifie avant de réessayer.",
    "التسجيل ما كملش. تثبّت قبل ما تعاود."
  ],
  "expired": [
    "La conversation a expiré. Commence une nouvelle conversation.",
    "الحكاية وفات. ابدأ حكاية جديدة."
  ],
  "audioTooLarge": [
    "Parle moins longtemps puis réessaie.",
    "احكي مدّة أقصر وعاود جرّب."
  ],
  "audioFormat": [
    "Ce navigateur a produit un audio illisible. Tu peux écrire ci-dessous.",
    "ما نجمناش نقراو التسجيل. تنجم تكتب لتحت."
  ],
  "audioUnclear": [
    "Je n’ai pas compris l’enregistrement. Réessaie au calme ou écris.",
    "ما فهمتش التسجيل. عاود في بلاصة هادئة ولا اكتب."
  ],
  "transcriptionUnavailable": [
    "La transcription est indisponible. Tu peux écrire ci-dessous.",
    "تفريغ الكلام موش متاح توّا. تنجم تكتب لتحت."
  ],
  "assistantUnavailable": [
    "L’assistant est indisponible pour le moment.",
    "المساعد موش متاح توّا."
  ],
  "assistantBusy": [
    "L’assistant met trop de temps. Réessaie dans un instant.",
    "المساعد تأخّر. عاود جرّب بعد شوية."
  ],
  "assistantError": [
    "L’assistant n’a pas compris. Reformule ta phrase.",
    "المساعد ما فهمش. جرّب قولها بطريقة أخرى."
  ],
  "requestError": [
    "Le service ne répond pas. Réessaie dans un instant.",
    "الخدمة ما تجاوبش. عاود جرّب بعد شوية."
  ],
  "speechUnavailable": [
    "La lecture audio est indisponible. La réponse est affichée.",
    "الصوت موش متاح. الجواب مكتوب."
  ],
  "arabicSpeech": [
    "La lecture en arabe est indisponible. La réponse est affichée.",
    "القراءة بالعربي موش متاحة. الجواب مكتوب."
  ]
};

const STATUS_AR = {
  "requesting": "نستناو إذن الميكرو",
  "recording": "نسجّلوا",
  "uploading": "نبعثوا التسجيل",
  "transcribing": "نكتبوا الكلام",
  reviewing: "تثبّت من الكلام",
  "analyzing": "نفهموا العملية",
  "awaiting_details": "ناقصتنا معلومة",
  awaiting_payment: "حالة الخلاص",
  "waiting_confirmation": "نستناو التأكيد",
  finance_review: "نثبّتوا قبل التسجيل",
  "cancelling": "نلغيو",
  "saving": "نسجّلوا العملية",
  "saved": "تسجّلت",
  "cancelled": "تلغات",
  "error": "صارت مشكلة",
  "ready": "حاضر نسمع"
};

const CATEGORY_LABELS = {
  materials: "Matières premières",
  material: "Matières premières",
  sales: "Ventes produits",
  sale: "Ventes produits",
  transport: "Transport",
  rent: "Loyer",
  utilities: "Électricité et eau",
  labor: "Main-d'œuvre",
  packaging: "Emballage",
  marketing: "Marketing",
};

const PAYMENT_STATUS = { paid: "Paid", partially_paid: "Partial", unpaid: "Pending" };

const DB_CATEGORY_NAMES = {
  ...CATEGORY_LABELS,
  materials: "Matières premières",
  sales: "Ventes produits",
};

const AUDIO_FORMATS = [
  ["audio/webm;codecs=opus", "webm"],
  ["audio/webm", "webm"],
  ["audio/ogg;codecs=opus", "ogg"],
  ["audio/ogg", "ogg"],
  ["audio/mp4", "mp4"],
];

function audioExtension(mimeType) {
  return AUDIO_FORMATS.find(([type]) => type.split(";")[0] === mimeType.split(";")[0])?.[1];
}

function formatDuration(seconds) {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const remainder = (seconds % 60).toString().padStart(2, "0");
  return `${minutes}:${remainder}`;
}

function formatAmount(amount, ar) {
  if (amount === null || amount === undefined || amount === "") return ar ? "يلزم توضيح" : "À préciser";
  return `${new Intl.NumberFormat(ar ? "ar-TN" : "fr-TN", {
    maximumFractionDigits: 3,
  }).format(Number(amount))} ${ar ? "د.ت" : "DT"}`;
}

function formatDate(value, ar) {
  const unknown = ar ? "ما تحدّدش" : "Non précisée";
  if (!value) return unknown;
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.valueOf())
    ? unknown
    : new Intl.DateTimeFormat(ar ? "ar-TN" : "fr-TN", { dateStyle: "long" }).format(date);
}

function categoryLabel(value) {
  const key = value?.toLowerCase();
  return CATEGORY_LABELS[key] ||
    Object.values(CATEGORY_LABELS).find((label) => label.toLowerCase() === key);
}

function errorMessage(error, context) {
  const status = error?.status;
  if (context === "microphone") {
    if (error?.name === "NotAllowedError" || error?.name === "SecurityError") return "micDenied";
    if (error?.name === "NotFoundError") return "micMissing";
    return "micError";
  }
  if (context === "persistence") return "saveError";
  if (status === 404) return "expired";
  if (status === 413) return "audioTooLarge";
  if (status === 415) return "audioFormat";
  if (status === 422 && context === "transcription") return "audioUnclear";
  if (status === 503) return context === "transcription" ? "transcriptionUnavailable" : "assistantUnavailable";
  if (status === 504 || status === 429) return "assistantBusy";
  if (status === 502) return "assistantError";
  return "requestError";
}

function speechLanguage(text, language) {
  return /[\u0600-\u06ff]/.test(text) ? "TUNISIAN_ARABIC" : language;
}

function speak(text, language) {
  if (!("speechSynthesis" in window) || !text) return false;
  const preferred = { TUNISIAN_ARABIC: "ar-tn", FRENCH: "fr-fr", ENGLISH: "en-us", MIXED: "fr-fr" }[language];
  if (!preferred) return false;
  const voices = window.speechSynthesis.getVoices();
  const voice = voices.find((item) => item.lang.toLowerCase() === preferred) ||
    voices.find((item) => item.lang.toLowerCase().split("-")[0] === preferred.split("-")[0]);
  if (!voice) return false;

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.voice = voice;
  utterance.lang = voice.lang;
  window.speechSynthesis.speak(utterance);
  return true;
}

function savedMessage(language, count) {
  if (language === "TUNISIAN_ARABIC") {
    return count === 1
      ? "تسجّلت العملية بنجاح في حسابك."
      : `تسجّلوا ${count} عمليات بنجاح في حسابك.`;
  }
  if (language === "ENGLISH") {
    return count === 1
      ? "Your transaction has been saved and confirmed."
      : `${count} transactions have been saved and confirmed.`;
  }
  return count === 1
    ? "La transaction est enregistrée et confirmée dans votre tableau de bord."
    : `${count} transactions sont enregistrées et confirmées dans votre tableau de bord.`;
}

function MicrophoneIcon() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <path d="M16 20a5 5 0 0 0 5-5V8a5 5 0 0 0-10 0v7a5 5 0 0 0 5 5Z" />
      <path d="M7.5 14.5a8.5 8.5 0 0 0 17 0M16 23v5m-5 0h10" />
    </svg>
  );
}

function transactionPayload(draft, userId) {
  const normalizedCategory = draft.category_name?.trim().toLowerCase();
  return {
    user_id: userId,
    transaction_type: draft.transaction_type === "income" ? "Income" : "Expense",
    category: DB_CATEGORY_NAMES[normalizedCategory] || draft.category_name,
    amount_tnd: Number(draft.amount_tnd),
    input_source: "Voice",
    transaction_date: draft.transaction_date || null,
    payment_status: PAYMENT_STATUS[draft.payment_status],
  };
}

function progressIndex(phase) {
  return {
    recording: 0,
    uploading: 1,
    transcribing: 2,
    reviewing: 2,
    analyzing: 3,
    awaiting_details: 4,
    awaiting_payment: 4,
    waiting_confirmation: 4,
    finance_review: 4,
    saving: 5,
    saved: 5,
  }[phase] ?? -1;
}

export default function VoiceAssistant({ userId, databaseMode }) {
  const { lang, setLang, lib } = useLang();
  const ar = lang === "ar";
  const replyLanguage = ar ? "TUNISIAN_ARABIC" : "FRENCH";
  const welcome = ar ? WELCOME_MESSAGE : "Bonjour Baya. Dis-moi ce que tu as acheté ou vendu.";
  const tr = (fr, tunisian) => ar ? tunisian : fr;
  const [textInput, setTextInput] = useState("");
  const [phase, setPhase] = useState("ready");
  const [inputLanguage, setInputLanguage] = useState(ar ? "TUNISIAN_ARABIC" : "FRENCH");
  const [elapsed, setElapsed] = useState(0);
  const [level, setLevel] = useState(0);
  const [transcription, setTranscription] = useState(null);
  const [conversationId, setConversationId] = useState(null);
  const [conversationExpired, setConversationExpired] = useState(false);
  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([
    { role: "welcome", text: WELCOME_MESSAGE },
  ]);
  const [error, setError] = useState("");
  const [speechWarning, setSpeechWarning] = useState("");
  const [savedTransactions, setSavedTransactions] = useState([]);
  const [pendingPayment, setPendingPayment] = useState(null);
  const [pendingDatabaseConfirmation, setPendingDatabaseConfirmation] = useState(null);
  const [financeQueue, setFinanceQueue] = useState(null);
  const [financeOutcome, setFinanceOutcome] = useState(null);
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const audioContextRef = useRef(null);
  const animationRef = useRef(null);
  const timerRef = useRef(null);
  const recordingStartedRef = useRef(0);
  const chunksRef = useRef([]);
  const discardRecordingRef = useRef(false);
  const saveLockRef = useRef(false);
  const createdTransactionIdsRef = useRef(new Map());
  const speechAudioRef = useRef(null);
  const draftTransactions =
    conversation?.pending_transactions?.length > 0
      ? conversation.pending_transactions
      : conversation?.confirmed_transactions || [];
  const isBusy = [
    "requesting",
    "uploading",
    "transcribing",
    "analyzing",
    "cancelling",
    "finance_review",
    "saving",
  ].includes(phase);

  function releaseSpeechAudio(playback = speechAudioRef.current) {
    if (!playback) return;
    playback.audio.pause();
    playback.audio.removeAttribute("src");
    playback.audio.load();
    URL.revokeObjectURL(playback.url);
    if (speechAudioRef.current === playback) speechAudioRef.current = null;
  }

  async function readAloud(text, language) {
    releaseSpeechAudio();
    language = speechLanguage(text, language);
    if (speak(text, language)) {
      setSpeechWarning("");
      return;
    }

    let playback = null;
    try {
      const audioBlob = await api.voiceSpeech(text, language || "UNKNOWN");
      if (!audioBlob.size) {
        throw new Error("Le moteur vocal local a renvoyé un fichier vide.");
      }
      const url = URL.createObjectURL(audioBlob);
      const audio = new Audio(url);
      playback = { audio, url };
      speechAudioRef.current = playback;
      audio.addEventListener(
        "ended",
        () => releaseSpeechAudio(playback),
        { once: true },
      );
      audio.addEventListener(
        "error",
        () => {
          if (speechAudioRef.current !== playback) return;
          releaseSpeechAudio(playback);
          setSpeechWarning("speechUnavailable");
        },
        { once: true },
      );
      await audio.play();
      setSpeechWarning("");
    } catch {
      releaseSpeechAudio(playback);
      setSpeechWarning(language === "TUNISIAN_ARABIC" ? "arabicSpeech" : "speechUnavailable");
    }
  }

  function releaseAudioResources() {
    if (animationRef.current !== null) {
      cancelAnimationFrame(animationRef.current);
      animationRef.current = null;
    }
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (audioContextRef.current) {
      const context = audioContextRef.current;
      audioContextRef.current = null;
      void context.close().catch((closeError) => {
        console.error("Impossible de fermer le contexte audio.", closeError);
      });
    }
  }

  useEffect(() => {
    const greetingTimer = window.setTimeout(
      () => readAloud(welcome, replyLanguage),
      500,
    );
    return () => {
      window.clearTimeout(greetingTimer);
      releaseAudioResources();
      releaseSpeechAudio();
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    };
  }, []);

  function startLevelMeter(stream) {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;

    const context = new AudioContextClass();
    const analyser = context.createAnalyser();
    analyser.fftSize = 256;
    context.createMediaStreamSource(stream).connect(analyser);
    audioContextRef.current = context;
    const samples = new Uint8Array(analyser.fftSize);
    let lastUpdate = 0;

    function measure() {
      analyser.getByteTimeDomainData(samples);
      let sum = 0;
      for (const sample of samples) {
        const normalized = (sample - 128) / 128;
        sum += normalized * normalized;
      }
      const volume = Math.sqrt(sum / samples.length);
      if (Date.now() - lastUpdate > 80) {
        setLevel(Math.min(1, volume * 5));
        lastUpdate = Date.now();
      }
      animationRef.current = requestAnimationFrame(measure);
    }
    measure();
  }

  async function startRecording() {
    if (isBusy || conversationExpired || phase === "awaiting_payment" || phase === "recording") return;
    setError("");
    setPhase("requesting");
    setElapsed(0);

    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        setPhase("error");
        setError("audioFormat");
        return;
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = AUDIO_FORMATS.find(([type]) => MediaRecorder.isTypeSupported?.(type))?.[0];
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      chunksRef.current = [];
      discardRecordingRef.current = false;
      recordingStartedRef.current = Date.now();
      recorderRef.current = recorder;
      recorder.addEventListener("dataavailable", (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      });
      let failed = false;
      recorder.addEventListener("error", () => {
        failed = true;
        releaseAudioResources();
        recorderRef.current = null;
        setPhase("error");
        setError("micError");
      });
      recorder.addEventListener("stop", () => {
        const shouldDiscard = discardRecordingRef.current;
        const audioType = recorder.mimeType || chunksRef.current[0]?.type || mimeType || "";
        const blob = new Blob(chunksRef.current, { type: audioType });
        releaseAudioResources();
        recorderRef.current = null;
        setLevel(0);

        if (failed) return;
        if (shouldDiscard) {
          chunksRef.current = [];
          setElapsed(0);
          setPhase("ready");
          return;
        }
        if (!blob.size) {
          setPhase("error");
          setError("audioUnclear");
          return;
        }
        const extension = audioExtension(audioType);
        if (!extension) {
          setPhase("error");
          setError("audioFormat");
          return;
        }
        void submitAudio(blob, extension);
      });
      recorder.start(250);
      startLevelMeter(stream);
      timerRef.current = window.setInterval(() => {
        setElapsed(Math.floor((Date.now() - recordingStartedRef.current) / 1000));
      }, 250);
      setPhase("recording");
    } catch (recordingError) {
      releaseAudioResources();
      recorderRef.current = null;
      setPhase("error");
      setError(errorMessage(recordingError, "microphone"));
    }
  }

  function stopRecording(discard = false) {
    const recorder = recorderRef.current;
    if (!recorder || recorder.state === "inactive") return;
    discardRecordingRef.current = discard;
    recorder.stop();
  }

  async function submitAudio(blob, extension) {
    setError("");
    setTranscription(null);
    setPhase("uploading");
    const formData = new FormData();
    formData.append("audio", blob, `commande.${extension}`);
    formData.append("language", inputLanguage);

    let result;
    try {
      result = await api.voiceTranscribe(formData, () => setPhase("transcribing"));
    } catch (requestError) {
      setPhase("error");
      setError(errorMessage(requestError, "transcription"));
      return;
    }
    setTranscription(result);
    setTextInput(result.text);
    setPhase("reviewing");
    document.getElementById("voice-text")?.focus();
  }

  async function submitText(event) {
    event.preventDefault();
    if (isBusy || phase === "recording" || phase === "awaiting_payment" || conversationExpired || pendingDatabaseConfirmation || !textInput.trim()) return;
    const source = phase === "reviewing" ? "voice" : "text";
    if (await sendTurn(textInput.trim(), textInput.trim(), source)) setTextInput("");
  }

  async function applyTurn(turn) {
    const id = turn.state.conversation_id;
    setConversationId(id);
    setConversation(turn.state);
    setError("");
    setMessages((previous) => [
      ...previous,
      { role: "assistant", text: turn.assistant_message },
    ]);
    void readAloud(turn.assistant_message, turn.state.language);

    if (turn.ready_to_persist) {
      await completeConfirmedTurn(turn, id);
      return;
    }
    if (turn.state.status === "CANCELLED") {
      setPhase("cancelled");
      return;
    }
    if (turn.state.status === "WAITING_CONFIRMATION") {
      setPhase("waiting_confirmation");
      return;
    }
    if (turn.state.pending_transactions.length > 0) {
      setPhase("awaiting_details");
      return;
    }
    setPhase("ready");
  }

  async function completeConfirmedTurn(turn, id) {
    const drafts = turn.newly_confirmed_transactions;
    if (databaseMode === "local_v2") {
      setFinanceOutcome(null);
      setFinanceQueue({ drafts, index: 0 });
      setPhase("finance_review");
      return;
    }
    if (databaseMode !== "supabase_v1") {
      setError("databaseOffline");
      setPhase("error");
      return;
    }
    const index = drafts.findIndex((draft) => !PAYMENT_STATUS[draft.payment_status]);
    if (index !== -1) {
      setPendingPayment({ turn, id, index });
      setPhase("awaiting_payment");
      return;
    }
    setPendingPayment(null);
    await persistConfirmedTransactions(turn, id);
  }

  async function selectPayment(paymentStatus) {
    if (!pendingPayment || saveLockRef.current) return;
    const { turn, id, index } = pendingPayment;
    const drafts = turn.newly_confirmed_transactions.map((draft, position) =>
      position === index ? { ...draft, payment_status: paymentStatus } : draft,
    );
    await completeConfirmedTurn({ ...turn, newly_confirmed_transactions: drafts }, id);
  }

  async function persistConfirmedTransactions(turn, id) {
    if (saveLockRef.current) return;
    if (!turn.newly_confirmed_transactions?.length) {
      setPhase("error");
      setError("saveError");
      return;
    }

    if (turn.newly_confirmed_transactions.some((draft) =>
      !/^\d{1,8}(?:\.\d{1,2}0*|\.0+)?$/.test(String(draft.amount_tnd)),
    )) {
      setPhase("error");
      setError("moneyPrecision");
      return;
    }
    saveLockRef.current = true;
    setPhase("saving");
    setError("");
    try {
      for (const [index, draft] of turn.newly_confirmed_transactions.entries()) {
        const key = `${id}:${index}`;
        let transactionId = createdTransactionIdsRef.current.get(key);
        if (!transactionId) {
          const created = await api.createVoiceTransaction(
            transactionPayload(draft, userId),
          );
          transactionId = created.transaction_id;
          if (!transactionId) {
            throw new Error("Le backend n'a pas renvoyé l'identifiant de la transaction.");
          }
          createdTransactionIdsRef.current.set(key, transactionId);
        }

        try {
          const confirmed = await api.confirm(transactionId);
          setSavedTransactions((previous) =>
            previous.some((item) => item.transaction_id === confirmed.transaction_id)
              ? previous
              : [...previous, confirmed],
          );
          createdTransactionIdsRef.current.delete(key);
          setPendingDatabaseConfirmation(null);
        } catch (confirmationError) {
          setPendingDatabaseConfirmation({ transactionId, draft });
          throw confirmationError;
        }
      }
      const message = savedMessage(
        turn.state.language,
        turn.newly_confirmed_transactions.length,
      );
      setMessages((previous) => [
        ...previous,
        { role: "confirmation", text: message },
      ]);
      readAloud(message, turn.state.language);
      setPhase("saved");
    } catch (saveError) {
      setPhase("error");
      setError(errorMessage(saveError, "persistence"));
    } finally {
      saveLockRef.current = false;
    }
  }

  async function retryDatabaseConfirmation() {
    if (!pendingDatabaseConfirmation || isBusy) return;
    setPhase("saving");
    setError("");
    try {
      const confirmed = await api.confirm(pendingDatabaseConfirmation.transactionId);
      setSavedTransactions((previous) =>
        previous.some((item) => item.transaction_id === confirmed.transaction_id)
          ? previous
          : [...previous, confirmed],
      );
      setPendingDatabaseConfirmation(null);
      setPhase("saved");
    } catch (confirmationError) {
      setPhase("error");
      setError(errorMessage(confirmationError, "persistence"));
    }
  }

  async function sendTurn(message, actionLabel, source, nextPhase = "analyzing") {
    setError("");
    setPhase(nextPhase);
    setMessages((previous) => [
      ...previous,
      { role: "user", source, text: actionLabel },
    ]);
    try {
      const turn = await api.voiceChat(message, conversationId, lang);
      await applyTurn(turn);
      return true;
    } catch (requestError) {
      if (requestError?.status === 404) {
        setConversationExpired(true);
        setConversationId(null);
        setConversation(null);
      }
      setPhase("error");
      setError(errorMessage(requestError, "conversation"));
      return false;
    }
  }

  function requestModification() {
    if (isBusy) return;
    setError("");
    setPhase("ready");
    document.getElementById("voice-text")?.focus();
  }

  function startNewCommand() {
    setPhase("ready");
    setElapsed(0);
    setLevel(0);
    setTranscription(null);
    setTextInput("");
    setPendingPayment(null);
    setFinanceQueue(null);
    setFinanceOutcome(null);
    setConversationId(null);
    setConversationExpired(false);
    setConversation(null);
    setError("");
    setSavedTransactions([]);
    setPendingDatabaseConfirmation(null);
  }

  const currentStep = progressIndex(phase);
  const progressSteps = ar ? ["سماع", "بعث", "تفريغ", "فهم", "تأكيد", "تسجيل"] : ["Écoute", "Envoi", "Transcription", "Analyse", "Confirmation", "Enregistrement"];

  return (
    <main className="voice-page">
      <section className="band voice-hero">
        <div className="wrap">

          <h1>{tr("Mon assistant vocal", "مساعدي بالصوت")}</h1>
          <div className="langs">
            <button type="button" aria-pressed={!ar} disabled={isBusy || phase === "recording"} onClick={() => { setLang("fr"); }}>Français</button>
            <button type="button" aria-pressed={ar} disabled={isBusy || phase === "recording"} onClick={() => { setLang("ar"); }}>تونسي</button>
          </div>
          <p className="voice-subtitle">
            {tr("Gérez vos revenus et vos dépenses simplement en parlant.", "احكي على الفلوس اللي قبضتها واللي صرفتها.")}
          </p>
          <div className="voice-welcome">
            <p lang={ar ? "ar-TN" : "fr"} dir={ar ? "rtl" : "ltr"}>{welcome}</p>
            <button
              type="button"
              onClick={() => readAloud(welcome, replyLanguage)}
              aria-label={tr("Réécouter le message d’accueil", "اسمع الترحيب مرّة أخرى")}
            >
              {tr("Réécouter", "اسمع مرّة أخرى")}
            </button>
          </div>
          {speechWarning && (
            <p className="voice-speech-warning" role="status">
              {VOICE_MESSAGES[speechWarning]?.[ar ? 1 : 0]}
            </p>
          )}
        </div>
      </section>

      <section className="band voice-content">
        <div className="wrap">
          <div className="voice-layout">
            <section className="voice-card voice-recorder" aria-labelledby="record-title">
              <div className="voice-card-heading">
                <div>

                  <h2 id="record-title">{tr("Votre commande vocale", "احكي ولا اكتب")}</h2>
                </div>
                <span className={`voice-status voice-status-${phase}`} role="status" aria-live="polite">
                  <i aria-hidden="true" />
                  {(ar ? STATUS_AR : STATUS_LABELS)[phase]}
                </span>
              </div>

              <label className="voice-language-selector">
                <span>{tr("Langue parlée", "لغة الكلام")}</span>
                <select
                  value={inputLanguage}
                  onChange={(event) => setInputLanguage(event.target.value)}
                  disabled={isBusy || phase === "recording"}
                >
                  {INPUT_LANGUAGES.map((language) => (
                    <option key={language.value} value={language.value}>
                      {ar ? language.ar : language.label}
                    </option>
                  ))}
                </select>
              </label>

              <div className={`mic-stage ${phase === "recording" ? "is-recording" : ""}`}>
                <div
                  className="sound-waves"
                  aria-hidden="true"
                  style={{ "--sound-level": `${Math.round(level * 100)}%` }}
                >
                  {Array.from({ length: 25 }, (_, index) => (
                    <span
                      key={index}
                      style={{
                        "--bar-index": index,
                        height: `${6 + level * (10 + ((index * 7) % 13))}px`,
                      }}
                    />
                  ))}
                </div>
                <button
                  className={`mic-button ${phase === "recording" ? "mic-recording" : ""}`}
                  type="button"
                  onClick={phase === "recording" ? () => stopRecording() : startRecording}
                  disabled={isBusy || phase === "awaiting_payment" || conversationExpired}
                  aria-label={
                    phase === "recording"
                      ? tr("Arrêter l'enregistrement", "وقّف التسجيل")
                      : tr("Démarrer l'enregistrement vocal", "ابدأ التسجيل")
                  }
                  aria-pressed={phase === "recording"}
                >
                  <span className="mic-halo" />
                  <MicrophoneIcon />
                </button>
                <div className="recording-clock" aria-live="off">
                  {formatDuration(elapsed)}
                </div>
                <p className="mic-help">
                  {phase === "recording"
                    ? tr("Parlez maintenant, puis arrêtez l'enregistrement.", "احكي توّا، وبعد وقّف التسجيل.")
                    : phase === "requesting"
                      ? tr("Autorisez l'accès au microphone pour commencer.", "اسمح للمتصفّح يستعمل الميكرو.")
                      : tr("Appuyez sur le microphone et dites ce que vous souhaitez noter.", "اضغط على الميكرو واحكي شنوة تحب تسجّل.")}
                </p>
              </div>

              {phase === "recording" && (
                <div className="recording-actions">
                  <button className="voice-button voice-button-primary" type="button" onClick={() => stopRecording()}>
                    {tr("Arrêter et traiter", "وقّف وحلّل")}
                  </button>
                  <button className="voice-button voice-button-secondary" type="button" onClick={() => stopRecording(true)}>
                    {tr("Recommencer", "عاود")}
                  </button>
                </div>
              )}

              <ol className="voice-progress" aria-label={tr("Étapes de traitement", "مراحل الخدمة")}>
                {progressSteps.map((step, index) => (
                  <li
                    className={
                      index < currentStep
                        ? "is-complete"
                        : index === currentStep
                          ? "is-current"
                          : ""
                    }
                    key={step}
                  >
                    <span>{index < currentStep ? "✓" : index + 1}</span>
                    {step}
                  </li>
                ))}
              </ol>

              <form className="voice-text-form" onSubmit={submitText}>
                <label htmlFor="voice-text">
                  {phase === "reviewing"
                    ? tr("Vérifie la phrase et le montant avant l’envoi.", "تثبّت من الكلام والمبلغ قبل ما تبعث.")
                    : tr("Écrire à la place", "اكتب عوض ما تحكي")}
                </label>
                <textarea
                  id="voice-text"
                  dir="auto"
                  rows={2}
                  maxLength={2000}
                  value={textInput}
                  onChange={(event) => setTextInput(event.target.value)}
                  disabled={isBusy || phase === "recording" || phase === "awaiting_payment" || conversationExpired || !!pendingDatabaseConfirmation}
                />
                <button className="voice-button voice-button-primary" disabled={isBusy || phase === "recording" || phase === "awaiting_payment" || conversationExpired || pendingDatabaseConfirmation || !textInput.trim()}>
                  {tr("Analyser", "حلّل")}
                </button>
              </form>

              {error && (
                <div className="voice-alert" role="alert">
                  <strong>{tr("Nous n'avons pas pu terminer cette étape.", "ما كمّلناش المرحلة هاذي.")}</strong>
                  <span>{VOICE_MESSAGES[error]?.[ar ? 1 : 0]}</span>
                  {pendingDatabaseConfirmation && (
                    <button className="voice-button voice-button-primary" type="button" onClick={retryDatabaseConfirmation}>
                      {tr("Retenter la validation en base", "عاود ثبّت العملية")}
                    </button>
                  )}
                  {conversationExpired && (
                    <button className="voice-button voice-button-secondary" type="button" onClick={startNewCommand}>
                      {tr("Démarrer une nouvelle conversation", "ابدأ حكاية جديدة")}
                    </button>
                  )}
                  {!conversationExpired && !pendingDatabaseConfirmation && phase === "error" && (
                    <button className="voice-button voice-button-secondary" type="button" onClick={() => setPhase("ready")}>
                      {tr("Réessayer", "عاود جرّب")}
                    </button>
                  )}
                </div>
              )}

              {phase === "awaiting_details" && (
                <p className="voice-hint" role="status">
                  {tr("Il manque une information. Répondez à l'assistant avec le microphone.", "ناقصتنا معلومة. جاوب بالميكرو ولا بالكتابة.")}
                </p>
              )}

              {phase === "waiting_confirmation" && (
                <div className="voice-confirm">
                  <p>{tr("Voici la transaction comprise. Vérifie-la avant la validation financière.", "هاذي العملية اللي فهمتها. تثبّت فيها قبل التثبيت المالي.")}</p>
                  <div className="voice-actions">
                    <button
                      className="voice-button voice-button-primary"
                      type="button"
                      onClick={() =>
                        sendTurn(
                          "Oui, je confirme explicitement cette transaction.",
                          tr("Confirmation avec le bouton", "تأكيد"),
                          "button",
                          "analyzing",
                        )
                      }
                    >
                      {tr("Continuer vers la vérification", "كمّل للتثبّت")}
                    </button>
                    <button className="voice-button voice-button-secondary" type="button" onClick={requestModification}>
                      {tr("Modifier", "صلّح")}
                    </button>
                    <button
                      className="voice-button voice-button-danger"
                      type="button"
                      onClick={() =>
                        sendTurn(
                          "Annule toutes les opérations en attente.",
                          tr("Annulation avec le bouton", "إلغاء"),
                          "button",
                          "cancelling",
                        )
                      }
                    >
                      {tr("Annuler", "ألغِ")}
                    </button>
                  </div>
                </div>
              )}

              {financeQueue && phase === "finance_review" && (
                <VoiceFinance key={financeQueue.index} lang={lang}
                  operation={{ ...transactionPayload(financeQueue.drafts[financeQueue.index], userId),
                    description: financeQueue.drafts[financeQueue.index].description || null }}
                  onCancel={startNewCommand}
                  onSaved={(outcome) => {
                    if (financeQueue.index + 1 < financeQueue.drafts.length) {
                      setFinanceQueue({ ...financeQueue, index: financeQueue.index + 1 });
                    } else {
                      setFinanceOutcome(outcome);
                      setFinanceQueue(null);
                      setPhase("saved");
                    }
                  }} />
              )}
              {pendingPayment && phase === "awaiting_payment" && (
                <div className="voice-confirm">
                  <p>
                    {tr("Quel paiement pour cette opération ?", "شنوة حالة الخلاص؟")}{" "}
                    {formatAmount(pendingPayment.turn.newly_confirmed_transactions[pendingPayment.index].amount_tnd, ar)}
                  </p>
                  <div className="voice-actions">
                    <button className="voice-button voice-button-primary" type="button" onClick={() => selectPayment("paid")}>{tr("Tout payé", "تخلّص الكل")}</button>
                    <button className="voice-button voice-button-secondary" type="button" onClick={() => selectPayment("partially_paid")}>{tr("Payé en partie", "تخلّص جزء")}</button>
                    <button className="voice-button voice-button-secondary" type="button" onClick={() => selectPayment("unpaid")}>{tr("En attente", "ما تخلّصش")}</button>
                    <button className="voice-button voice-button-danger" type="button" onClick={startNewCommand}>{tr("Annuler", "إلغاء")}</button>
                  </div>
                </div>
              )}

              {(phase === "saved" || phase === "cancelled") && (
                <div className={`voice-result-notice ${phase === "saved" ? "is-saved" : ""}`} role="status">
                  <strong>
                    {phase === "saved"
                      ? financeOutcome === "existing" ? tr("Opération existante utilisée.", "استعملنا العملية المسجّلة.")
                        : financeOutcome === "payment" ? tr("Versement enregistré.", "تسجّل الخلاص.")
                        : tr("C'est enregistré.", "تسجّلت.")
                      : tr("La transaction a été annulée.", "العملية تلغات.")}
                  </strong>
                  <span>
                    {phase === "saved"
                      ? financeOutcome === "payment"
                        ? tr("Le versement est confirmé et le solde de l’opération a été actualisé.", "تأكّد الخلاص وتبدّل باقي العملية.")
                        : tr("Votre transaction est confirmée et visible dans votre tableau de bord.", "العملية تثبّتت وتلقاها في فلوسي.")
                      : tr("Aucune transaction n'a été envoyée à la base de données.", "ما تسجّلت حتى عملية.")}
                  </span>
                  <button className="voice-button voice-button-secondary" type="button" onClick={startNewCommand}>
                    {tr("Nouvelle commande", "عملية جديدة")}
                  </button>
                </div>
              )}
            </section>

            <div className="voice-results">
              <section className="voice-card result-card" aria-labelledby="transcription-title">

                <h2 id="transcription-title">{tr("Ce que j'ai compris", "شنوة فهمت")}</h2>
                {transcription ? (
                  <blockquote dir="auto">{transcription.text}</blockquote>
                ) : (
                  <p className="voice-placeholder">
                    {tr("Votre phrase s'affichera ici après la transcription de l'enregistrement.", "الكلام اللي تسجّلو يظهر هنا.")}
                  </p>
                )}
                {transcription?.model_name && (
                  <details>
                    <summary>{tr("Mode développeur", "وضع المطوّر")}</summary>
                    <dl>
                      <div><dt>{tr("Modèle", "الموديل")}</dt><dd dir="ltr">{transcription.model_name}</dd></div>
                      <div><dt>{tr("Temps de traitement", "وقت المعالجة")}</dt><dd>{transcription.processing_seconds} s</dd></div>
                      <div><dt>{tr("Transcription originale", "الكلام الأصلي")}</dt><dd dir="auto">{transcription.text}</dd></div>
                    </dl>
                  </details>
                )}
              </section>

              {draftTransactions.length > 0 && (
                <section className="voice-card result-card" aria-labelledby="analysis-title">

                  <h2 id="analysis-title">{tr("Analyse de votre transaction", "تفاصيل العملية")}</h2>
                  <div className="transaction-list">
                    {draftTransactions.map((transaction, index) => (
                      <article className="transaction-summary" key={`${index}-${transaction.category_name || "transaction"}`}>
                        <div className="transaction-amount">
                          <span>
                            {transaction.transaction_type === "income" ? tr("Revenu", "فلوس داخلة") : tr("Dépense", "فلوس خارجة")}
                          </span>
                          <strong>{formatAmount(transaction.amount_tnd, ar)}</strong>
                        </div>
                        <dl>
                          <div><dt>{tr("Devise", "العملة")}</dt><dd>{ar ? "د.ت" : "TND"}</dd></div>
                          <div><dt>{tr("Catégorie", "الصنف")}</dt><dd>{lib(categoryLabel(transaction.category_name) ?? tr("À préciser", "يلزم توضيح"))}</dd></div>
                          <div><dt>{tr("Date", "النهار")}</dt><dd>{formatDate(transaction.transaction_date, ar)}</dd></div>
                        </dl>
                      </article>
                    ))}
                  </div>
                </section>
              )}

              {savedTransactions.length > 0 && (
                <p className="saved-count" role="status">{savedMessage(ar ? "TUNISIAN_ARABIC" : "FRENCH", savedTransactions.length)}</p>
              )}
            </div>
          </div>

          <section className="voice-card voice-examples" aria-labelledby="examples-title">
            <div>

              <h2 id="examples-title">{tr("Vous pouvez dire", "تنجم تقول")}</h2>
            </div>
            <ul>
              {(ar ? ["اليوم صرفت 80 دينار على الخشب.", "قبضت 500 دينار من بيع الأثاث."] : EXAMPLES).map((example) => <li key={example}>« {example} »</li>)}
            </ul>
          </section>

          <section className="voice-card conversation-card" aria-labelledby="conversation-title">
            <div className="voice-card-heading">
              <div>

                <h2 id="conversation-title">{tr("Historique de la conversation", "الحكاية الكل")}</h2>
              </div>
              {messages.length > 0 && (
                <button
                  className="voice-button voice-button-secondary"
                  type="button"
                  onClick={() => {
                    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
                    setMessages([]);
                  }}
                >
                  {tr("Effacer l'historique", "فسّخ الحكاية")}
                </button>
              )}
            </div>
            {messages.length === 0 ? (
              <p className="voice-placeholder">{tr("Vos paroles et les réponses de l'assistant apparaîtront ici.", "كلامك والجواب يظهروا هنا.")}</p>
            ) : (
              <ol className="conversation-list" aria-live="polite">
                {messages.map((message, index) => (
                  <li className={`conversation-message message-${message.role}`} key={`${index}-${message.text.slice(0, 20)}`}>
                    <span>
                      {message.role === "assistant"
                        ? tr("Assistant", "المساعد")
                        : message.role === "welcome"
                          ? tr("Accueil", "الترحيب")
                          : message.role === "confirmation"
                            ? tr("Confirmation d'enregistrement", "العملية تسجّلت")
                            : message.role === "system"
                              ? tr("Information", "معلومة")
                              : message.source === "voice"
                                ? tr("Vous · transcription Whisper", "إنت · بالصوت")
                                : tr("Vous · bouton", "إنت")}
                    </span>
                    <p dir="auto">{message.role === "welcome" ? welcome : message.text}</p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      </section>
    </main>
  );
}
