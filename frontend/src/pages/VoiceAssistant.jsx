import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const EXAMPLES = [
  "Aujourd'hui, j'ai dépensé 80 dinars pour acheter du bois.",
  "J'ai reçu 500 dinars grâce à une vente de meubles.",
  "J'ai payé 40 dinars pour le transport.",
];

const INPUT_LANGUAGES = [
  { value: "TUNISIAN_ARABIC", label: "Tunisien" },
  { value: "FRENCH", label: "Français" },
  { value: "ENGLISH", label: "Anglais" },
];

const TRANSCRIPTION_LANGUAGE_LABELS = {
  ar: "arabe / tunisien",
  fr: "français",
  en: "anglais",
};

const ARABIC_SPEECH_WARNING =
  "Aucune voix arabe n'est installée dans le navigateur ou le moteur vocal local. Installez une voix arabe dans Windows pour entendre les réponses.";

const WELCOME_MESSAGE =
  "عسلامة! شنوّة حاجتك اليوم؟ تنجم تحكي بالتونسي، بالفرنسية ولا بالإنجليزية.";

const STATUS_LABELS = {
  requesting: "Autorisation du microphone",
  recording: "Enregistrement en cours",
  uploading: "Envoi de l'audio",
  transcribing: "Transcription Whisper en cours",
  analyzing: "Analyse par l'IA en cours",
  awaiting_details: "Une précision est nécessaire",
  waiting_confirmation: "En attente de confirmation",
  cancelling: "Annulation en cours",
  saving: "Enregistrement de la transaction",
  saved: "Transaction enregistrée",
  cancelled: "Transaction annulée",
  error: "Une erreur est survenue",
  ready: "Prêt à écouter",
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

const DB_CATEGORY_NAMES = {
  ...CATEGORY_LABELS,
  materials: "Matières premières",
  sales: "Ventes produits",
};

const LANGUAGES = {
  FRENCH: "fr-FR",
  ENGLISH: "en-US",
  TUNISIAN_ARABIC: "ar-TN",
  MIXED: "fr-FR",
};

function chooseAudioType() {
  if (!window.MediaRecorder?.isTypeSupported) return "";
  return [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/ogg;codecs=opus",
    "audio/mp4",
  ].find((type) => window.MediaRecorder.isTypeSupported(type)) || "";
}

function audioExtension(mimeType) {
  if (mimeType.includes("ogg")) return "ogg";
  if (mimeType.includes("mp4")) return "mp4";
  if (mimeType.includes("aac")) return "aac";
  return "webm";
}

function formatDuration(seconds) {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const remainder = (seconds % 60).toString().padStart(2, "0");
  return `${minutes}:${remainder}`;
}

function formatAmount(amount) {
  if (amount === null || amount === undefined || amount === "") return "À préciser";
  return `${new Intl.NumberFormat("fr-TN", {
    maximumFractionDigits: 2,
  }).format(Number(amount))} TND`;
}

function formatDate(value) {
  if (!value) return "Non précisée";
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.valueOf())
    ? "Non précisée"
    : new Intl.DateTimeFormat("fr-TN", { dateStyle: "long" }).format(date);
}

function categoryLabel(value) {
  if (!value) return "À préciser";
  return CATEGORY_LABELS[value.toLowerCase()] || value;
}

function errorMessage(error, context) {
  const message = error?.message || "";
  const lower = message.toLowerCase();

  if (error?.status === 404 && context === "conversation") {
    return "Cette conversation est introuvable ou a expiré. Démarrez-en une nouvelle pour continuer.";
  }
  if (context === "microphone") {
    if (error?.name === "NotAllowedError" || error?.name === "SecurityError") {
      return "L'accès au microphone est bloqué. Autorise-le dans les réglages du navigateur, puis réessaie.";
    }
    if (error?.name === "NotFoundError") {
      return "Aucun microphone n'a été détecté sur cet appareil.";
    }
    return "Le microphone n'a pas pu démarrer. Vérifie qu'il est connecté et réessaie.";
  }
  if (lower.includes("whisper_model_path") || lower.includes("faster-whisper")) {
    return "Le modèle Whisper local n'est pas prêt. Vérifie WHISPER_MODEL_PATH dans le fichier .env puis relance le backend.";
  }
  if (lower.includes("ollama") || lower.includes("configured model")) {
    return "L'assistant IA est indisponible. Vérifie qu'Ollama est lancé avec le modèle Qwen2.5:1.5b.";
  }
  if (context === "persistence" && (error?.status === 503 || lower.includes("database_url") || lower.includes("supabase"))) {
    return "La base Supabase n'est pas configurée. La transaction n'a pas été enregistrée ; ajoute DATABASE_URL dans .env puis relance le backend.";
  }
  if (error?.status === 413) return "L'enregistrement dépasse la limite de 20 Mo. Fais une prise plus courte.";
  if (error?.status === 415) return "Ce format audio n'est pas pris en charge par le backend.";
  if (error?.status === 422) return "Aucune parole claire n'a été reconnue. Réessaie dans un endroit calme.";
  if (error?.status === 502) return "La réponse de l'IA n'a pas pu être comprise. Réessaie dans un instant.";
  if (error?.status === 504) return "L'analyse prend trop de temps. Vérifie Ollama puis réessaie.";
  if (error?.status === 503) return message || "Un service local est indisponible. Vérifie la configuration du backend.";
  if (lower.includes("joindre le backend") || error instanceof TypeError) {
    return "Le backend ne répond pas. Vérifie qu'il fonctionne sur le port 8000.";
  }
  return message || "Une erreur est survenue. Réessaie ou vérifie la configuration du backend.";
}

function speak(text, language) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  const needsArabicVoice =
    language === "TUNISIAN_ARABIC" || /[\u0600-\u06FF]/.test(text);
  const voices = window.speechSynthesis.getVoices();
  const voice = voices.find((candidate) =>
    needsArabicVoice
      ? /^ar(?:-|$)/i.test(candidate.lang)
      : candidate.lang.toLowerCase() ===
        (LANGUAGES[language] || "fr-FR").toLowerCase(),
  );
  if (needsArabicVoice && !voice) return false;
  if (voice) utterance.voice = voice;
  utterance.lang = voice?.lang || LANGUAGES[language] || "fr-FR";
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
    payment_status:
      draft.payment_status === "partially_paid"
        ? "Partial"
        : draft.payment_status === "unpaid"
          ? "Pending"
          : "Paid",
  };
}

function progressIndex(phase) {
  return {
    recording: 0,
    uploading: 1,
    transcribing: 2,
    analyzing: 3,
    awaiting_details: 4,
    waiting_confirmation: 4,
    saving: 5,
    saved: 5,
  }[phase] ?? -1;
}

export default function VoiceAssistant({ userId }) {
  const [phase, setPhase] = useState("ready");
  const [inputLanguage, setInputLanguage] = useState("TUNISIAN_ARABIC");
  const [elapsed, setElapsed] = useState(0);
  const [level, setLevel] = useState(0);
  const [transcription, setTranscription] = useState("");
  const [transcriptionDetails, setTranscriptionDetails] = useState(null);
  const [conversationId, setConversationId] = useState(null);
  const [conversationExpired, setConversationExpired] = useState(false);
  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([
    { role: "welcome", text: WELCOME_MESSAGE },
  ]);
  const [error, setError] = useState("");
  const [speechWarning, setSpeechWarning] = useState(() => {
    const voices =
      typeof window !== "undefined" && "speechSynthesis" in window
        ? window.speechSynthesis.getVoices()
        : [];
    return voices.some((voice) => /^ar(?:-|$)/i.test(voice.lang))
      ? ""
      : ARABIC_SPEECH_WARNING;
  });
  const [savedTransactions, setSavedTransactions] = useState([]);
  const [pendingDatabaseConfirmation, setPendingDatabaseConfirmation] = useState(null);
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
          setSpeechWarning("Le navigateur n'a pas pu lire la réponse vocale.");
        },
        { once: true },
      );
      await audio.play();
      setSpeechWarning("");
    } catch (speechError) {
      releaseSpeechAudio(playback);
      if (
        language === "TUNISIAN_ARABIC" ||
        /[\u0600-\u06FF]/.test(text)
      ) {
        setSpeechWarning(ARABIC_SPEECH_WARNING);
      } else {
        setSpeechWarning(`Lecture vocale indisponible : ${speechError.message}`);
      }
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
      () => readAloud(WELCOME_MESSAGE, "TUNISIAN_ARABIC"),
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
    if (isBusy || conversationExpired || phase === "recording") return;
    setError("");
    setPhase("requesting");
    setElapsed(0);

    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        throw new Error("Ce navigateur ne permet pas l'enregistrement audio.");
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = chooseAudioType();
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      chunksRef.current = [];
      discardRecordingRef.current = false;
      recordingStartedRef.current = Date.now();
      recorderRef.current = recorder;
      recorder.addEventListener("dataavailable", (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      });
      recorder.addEventListener("error", () => {
        releaseAudioResources();
        recorderRef.current = null;
        setPhase("error");
        setError("L'enregistrement audio a échoué. Vérifie ton microphone et réessaie.");
      });
      recorder.addEventListener("stop", () => {
        const shouldDiscard = discardRecordingRef.current;
        const audioType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type: audioType });
        releaseAudioResources();
        recorderRef.current = null;
        setLevel(0);

        if (shouldDiscard) {
          chunksRef.current = [];
          setElapsed(0);
          setPhase("ready");
          return;
        }
        if (!blob.size) {
          setPhase("error");
          setError("L'enregistrement est vide. Parle près du microphone puis réessaie.");
          return;
        }
        void submitAudio(blob, audioType);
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

  async function submitAudio(blob, mimeType) {
    setError("");
    setPhase("uploading");
    const formData = new FormData();
    formData.append("audio", blob, `commande.${audioExtension(mimeType)}`);
    formData.append("language", inputLanguage);

    try {
      const result = await api.voiceTranscribe(formData, () => setPhase("transcribing"));
      if (typeof result.text !== "string" || !result.text.trim()) {
        throw new Error("Le backend n'a renvoyé aucune transcription.");
      }
      setTranscription(result.text);
      setTranscriptionDetails({
        language: result.language,
        probability: result.language_probability,
      });
      setMessages((previous) => [
        ...previous,
        { role: "user", source: "voice", text: result.text },
      ]);
      setPhase("analyzing");
      const turn = await api.voiceChat(result.text, conversationId);
      await applyTurn(turn);
    } catch (requestError) {
      if (requestError?.status === 404) {
        setConversationExpired(true);
        setConversationId(null);
        setConversation(null);
      }
      setPhase("error");
      setError(errorMessage(requestError, "conversation"));
      setMessages((previous) => [
        ...previous,
        { role: "system", text: errorMessage(requestError, "conversation") },
      ]);
    }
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
    readAloud(turn.assistant_message, turn.state.language);

    if (turn.ready_to_persist) {
      await persistConfirmedTransactions(turn, id);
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

  async function persistConfirmedTransactions(turn, id) {
    if (saveLockRef.current) return;
    if (!turn.newly_confirmed_transactions?.length) {
      setPhase("error");
      setError("L'assistant n'a confirmé aucune transaction à enregistrer.");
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
          throw new Error(
            `La transaction a été créée (n°${transactionId}) mais sa validation en base a échoué : ${confirmationError.message}`,
          );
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

  async function sendButtonTurn(message, actionLabel, nextPhase) {
    if (!conversationId || isBusy) return;
    setError("");
    setPhase(nextPhase);
    setMessages((previous) => [
      ...previous,
      { role: "user", source: "button", text: actionLabel },
    ]);
    try {
      const turn = await api.voiceChat(message, conversationId);
      await applyTurn(turn);
    } catch (requestError) {
      if (requestError?.status === 404) {
        setConversationExpired(true);
        setConversationId(null);
        setConversation(null);
      }
      setPhase("error");
      const messageText = errorMessage(requestError, "conversation");
      setError(messageText);
      setMessages((previous) => [...previous, { role: "system", text: messageText }]);
    }
  }

  function requestModification() {
    if (isBusy) return;
    setError("");
    setPhase("ready");
    setMessages((previous) => [
      ...previous,
      {
        role: "assistant",
        text: "Dis à voix haute ce que tu souhaites corriger, puis arrête l'enregistrement.",
      },
    ]);
    readAloud(
      "Dis à voix haute ce que tu souhaites corriger, puis arrête l'enregistrement.",
      conversation?.language,
    );
  }

  function startNewCommand() {
    setPhase("ready");
    setElapsed(0);
    setLevel(0);
    setTranscription("");
    setTranscriptionDetails(null);
    setConversationId(null);
    setConversationExpired(false);
    setConversation(null);
    setError("");
    setSavedTransactions([]);
    setPendingDatabaseConfirmation(null);
  }

  const currentStep = progressIndex(phase);
  const progressSteps = ["Écoute", "Envoi", "Whisper", "Analyse IA", "Confirmation", "Enregistrement"];

  return (
    <main className="voice-page">
      <section className="band voice-hero">
        <div className="wrap">
          <p className="voice-eyebrow">La gestion au rythme de votre voix</p>
          <h1>Mon assistant vocal</h1>
          <p className="voice-subtitle">
            Gérez vos revenus et vos dépenses simplement en parlant.
          </p>
          <div className="voice-welcome">
            <p lang="ar-TN" dir="rtl">{WELCOME_MESSAGE}</p>
            <button
              type="button"
              onClick={() => readAloud(WELCOME_MESSAGE, "TUNISIAN_ARABIC")}
              aria-label="Réécouter le message d'accueil en tunisien"
            >
              Réécouter
            </button>
          </div>
          {speechWarning && (
            <p className="voice-speech-warning" role="status">
              {speechWarning}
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
                  <p className="voice-kicker">Parlez naturellement</p>
                  <h2 id="record-title">Votre commande vocale</h2>
                </div>
                <span className={`voice-status voice-status-${phase}`} role="status" aria-live="polite">
                  <i aria-hidden="true" />
                  {STATUS_LABELS[phase] || STATUS_LABELS.ready}
                </span>
              </div>

              <label className="voice-language-selector">
                <span>Langue parlée</span>
                <select
                  value={inputLanguage}
                  onChange={(event) => setInputLanguage(event.target.value)}
                  disabled={isBusy || phase === "recording"}
                >
                  {INPUT_LANGUAGES.map((language) => (
                    <option key={language.value} value={language.value}>
                      {language.label}
                    </option>
                  ))}
                </select>
                <small>Choisissez le tunisien par défaut, ou changez si vous parlez une autre langue.</small>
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
                  disabled={isBusy || conversationExpired}
                  aria-label={
                    phase === "recording"
                      ? "Arrêter l'enregistrement"
                      : "Démarrer l'enregistrement vocal"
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
                    ? "Parlez maintenant, puis arrêtez l'enregistrement."
                    : phase === "requesting"
                      ? "Autorisez l'accès au microphone pour commencer."
                      : "Appuyez sur le microphone et dites ce que vous souhaitez noter."}
                </p>
              </div>

              {phase === "recording" && (
                <div className="recording-actions">
                  <button className="voice-button voice-button-primary" type="button" onClick={() => stopRecording()}>
                    Arrêter et traiter
                  </button>
                  <button className="voice-button voice-button-secondary" type="button" onClick={() => stopRecording(true)}>
                    Recommencer
                  </button>
                </div>
              )}

              <ol className="voice-progress" aria-label="Étapes de traitement">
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

              {error && (
                <div className="voice-alert" role="alert">
                  <strong>Nous n'avons pas pu terminer cette étape.</strong>
                  <span>{error}</span>
                  {pendingDatabaseConfirmation && (
                    <button className="voice-button voice-button-primary" type="button" onClick={retryDatabaseConfirmation}>
                      Retenter la validation en base
                    </button>
                  )}
                  {conversationExpired && (
                    <button className="voice-button voice-button-secondary" type="button" onClick={startNewCommand}>
                      Démarrer une nouvelle conversation
                    </button>
                  )}
                  {!conversationExpired && !pendingDatabaseConfirmation && phase === "error" && (
                    <button className="voice-button voice-button-secondary" type="button" onClick={() => setPhase("ready")}>
                      Réessayer
                    </button>
                  )}
                </div>
              )}

              {phase === "awaiting_details" && (
                <p className="voice-hint" role="status">
                  Il manque une information. Répondez à l'assistant avec le microphone.
                </p>
              )}

              {phase === "waiting_confirmation" && (
                <div className="voice-confirm">
                  <p>Voici la transaction que j'ai comprise. Voulez-vous la confirmer ?</p>
                  <div className="voice-actions">
                    <button
                      className="voice-button voice-button-primary"
                      type="button"
                      onClick={() =>
                        sendButtonTurn(
                          "Oui, je confirme explicitement cette transaction.",
                          "Confirmation avec le bouton",
                          "analyzing",
                        )
                      }
                    >
                      Confirmer
                    </button>
                    <button className="voice-button voice-button-secondary" type="button" onClick={requestModification}>
                      Modifier à la voix
                    </button>
                    <button
                      className="voice-button voice-button-danger"
                      type="button"
                      onClick={() =>
                        sendButtonTurn(
                          "Annule toutes les opérations en attente.",
                          "Annulation avec le bouton",
                          "cancelling",
                        )
                      }
                    >
                      Annuler
                    </button>
                  </div>
                </div>
              )}

              {(phase === "saved" || phase === "cancelled") && (
                <div className={`voice-result-notice ${phase === "saved" ? "is-saved" : ""}`} role="status">
                  <strong>
                    {phase === "saved" ? "C'est enregistré." : "La transaction a été annulée."}
                  </strong>
                  <span>
                    {phase === "saved"
                      ? "Votre transaction est confirmée et visible dans votre tableau de bord."
                      : "Aucune transaction n'a été envoyée à la base de données."}
                  </span>
                  <button className="voice-button voice-button-secondary" type="button" onClick={startNewCommand}>
                    Nouvelle commande
                  </button>
                </div>
              )}
            </section>

            <div className="voice-results">
              <section className="voice-card result-card" aria-labelledby="transcription-title">
                <p className="voice-kicker">Transcription réelle de Whisper</p>
                <h2 id="transcription-title">Ce que j'ai compris</h2>
                {transcription ? (
                  <>
                    <blockquote>{transcription}</blockquote>
                    {transcriptionDetails?.language && (
                      <p className="voice-transcription-meta">
                        Langue reconnue :{" "}
                        {TRANSCRIPTION_LANGUAGE_LABELS[
                          transcriptionDetails.language
                        ] || transcriptionDetails.language}
                        {typeof transcriptionDetails.probability === "number" &&
                          ` · confiance langue ${Math.round(
                            transcriptionDetails.probability * 100,
                          )} %`}
                      </p>
                    )}
                  </>
                ) : (
                  <p className="voice-placeholder">
                    Votre phrase s'affichera ici après la transcription de l'enregistrement.
                  </p>
                )}
              </section>

              {draftTransactions.length > 0 && (
                <section className="voice-card result-card" aria-labelledby="analysis-title">
                  <p className="voice-kicker">Informations extraites par l'assistant</p>
                  <h2 id="analysis-title">Analyse de votre transaction</h2>
                  <div className="transaction-list">
                    {draftTransactions.map((transaction, index) => (
                      <article className="transaction-summary" key={`${index}-${transaction.category_name || "transaction"}`}>
                        <div className="transaction-amount">
                          <span>
                            {transaction.transaction_type === "income" ? "Revenu" : "Dépense"}
                          </span>
                          <strong>{formatAmount(transaction.amount_tnd)}</strong>
                        </div>
                        <dl>
                          <div><dt>Devise</dt><dd>TND</dd></div>
                          <div><dt>Catégorie</dt><dd>{categoryLabel(transaction.category_name)}</dd></div>
                          <div><dt>Description</dt><dd>{transaction.description || "Non précisée"}</dd></div>
                          <div><dt>Date</dt><dd>{formatDate(transaction.transaction_date)}</dd></div>
                        </dl>
                      </article>
                    ))}
                  </div>
                </section>
              )}

              {savedTransactions.length > 0 && (
                <p className="saved-count" role="status">
                  {savedTransactions.length} transaction{savedTransactions.length > 1 ? "s" : ""} confirmée{savedTransactions.length > 1 ? "s" : ""} en base.
                </p>
              )}
            </div>
          </div>

          <section className="voice-card voice-examples" aria-labelledby="examples-title">
            <div>
              <p className="voice-kicker">Quelques exemples</p>
              <h2 id="examples-title">Vous pouvez dire</h2>
            </div>
            <ul>
              {EXAMPLES.map((example) => <li key={example}>« {example} »</li>)}
            </ul>
          </section>

          <section className="voice-card conversation-card" aria-labelledby="conversation-title">
            <div className="voice-card-heading">
              <div>
                <p className="voice-kicker">Votre échange reste visible ici</p>
                <h2 id="conversation-title">Historique de la conversation</h2>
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
                  Effacer l'historique
                </button>
              )}
            </div>
            {messages.length === 0 ? (
              <p className="voice-placeholder">Vos paroles et les réponses de l'assistant apparaîtront ici.</p>
            ) : (
              <ol className="conversation-list" aria-live="polite">
                {messages.map((message, index) => (
                  <li className={`conversation-message message-${message.role}`} key={`${index}-${message.text.slice(0, 20)}`}>
                    <span>
                      {message.role === "assistant"
                        ? "Assistant"
                        : message.role === "welcome"
                          ? "Accueil"
                          : message.role === "confirmation"
                            ? "Confirmation d'enregistrement"
                            : message.role === "system"
                              ? "Information"
                              : message.source === "voice"
                                ? "Vous · transcription Whisper"
                                : "Vous · bouton"}
                    </span>
                    <p dir="auto">{message.text}</p>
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
