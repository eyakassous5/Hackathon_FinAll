// Tous les appels au backend FastAPI passent par ce fichier.
const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function request(path, options = {}) {
  const { headers: customHeaders = {}, ...requestOptions } = options;
  const isFormData =
    typeof FormData !== "undefined" && requestOptions.body instanceof FormData;
  const res = await fetch(`${API_URL}${path}`, {
    ...requestOptions,
    headers: {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...customHeaders,
    },
  });
  if (!res.ok) {
    const body = await res.text();
    let message = body || `Erreur ${res.status} sur ${path}`;
    let detail;
    if (body) {
      try {
        const parsed = JSON.parse(body);
        detail = parsed.detail;
        if (typeof parsed.detail === "string") {
          message = parsed.detail;
        } else if (Array.isArray(parsed.detail)) {
          message = parsed.detail.map((item) => item.msg).filter(Boolean).join(" ");
        }
      } catch (error) {
        if (!(error instanceof SyntaxError)) throw error;
      }
    }
    const err = new Error(message);
    err.status = res.status;
    err.detail = detail;
    throw err;
  }
  return res.status === 204 ? null : res.json();
}

function transcribeAudio(formData, onUploadComplete) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}/voice/transcribe`);
    xhr.timeout = 240000;
    xhr.upload.addEventListener("load", onUploadComplete, { once: true });
    xhr.addEventListener("load", () => {
      let payload;
      try {
        payload = JSON.parse(xhr.responseText);
      } catch {
        reject(new Error("Le backend a renvoyé une réponse de transcription illisible."));
        return;
      }
      if (xhr.status < 200 || xhr.status >= 300) {
        const error = new Error(
          typeof payload.detail === "string"
            ? payload.detail
            : `Erreur ${xhr.status} pendant la transcription.`,
        );
        error.status = xhr.status;
        reject(error);
        return;
      }
      resolve(payload);
    });
    xhr.addEventListener("error", () => {
      reject(new Error("Impossible de joindre le backend pour transcrire l'audio."));
    });
    xhr.addEventListener("timeout", () => {
      reject(new Error("La transcription a pris trop de temps. Réessaie."));
    });
    xhr.send(formData);
  });
}

async function synthesizeVoiceSpeech(text, language) {
  const res = await fetch(`${API_URL}/voice/speech`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, language }),
  });
  if (!res.ok) {
    const body = await res.text();
    let message = body || `Erreur ${res.status} pendant la synthèse vocale.`;
    if (body) {
      try {
        const parsed = JSON.parse(body);
        if (typeof parsed.detail === "string") message = parsed.detail;
      } catch (error) {
        if (!(error instanceof SyntaxError)) throw error;
      }
    }
    throw new Error(message);
  }
  return res.blob();
}

export const api = {
  environment: () => request("/environment"),
  financePreview: (operation) => financePost("/operations", operation),
  financeConfirm: (operation, acknowledged_duplicates) =>
    financePost("/operations/confirm", { operation, confirmed: true, acknowledged_duplicates }),
  financeOpen: (userId) => request(`/finance/v2/operations/open?user_id=${userId}`),
  financePayment: (id, userId, payment) =>
    financePost(`/operations/${id}/payments?user_id=${userId}`, { payment, confirmed: true }),
  categories: (type) => request(`/transactions/categories?transaction_type=${encodeURIComponent(type)}`),
  dashboard: (userId, period = "all") =>
    request(`/dashboard/${userId}?period=${encodeURIComponent(period)}`),

  financialTwinOrders: (userId) =>
    request(`/financial-twin/${userId}/orders`),

  calculateFinancialTwin: (scenario, options = {}) =>
    request("/financial-twin/calculate", {
      method: "POST",
      body: JSON.stringify(scenario),
      ...options,
    }),

  scoringReadiness: (userId) =>
    request(`/scoring/${userId}`),

  simulateFinancing: (scenario) =>
    request("/scoring/simulate-financing", {
      method: "POST",
      body: JSON.stringify(scenario),
    }),

  transactions: (userId, limit = 500) =>
    request(`/transactions/user/${userId}?limit=${limit}`),

  suggestions: () => request("/assistant/suggestions"),

  resume: (userId, period = "all", lang = "fr") =>
    request(`/assistant/resume/${userId}?period=${encodeURIComponent(period)}&lang=${lang}`),

  ask: (userId, question, historique, lang = "fr") =>
    request("/assistant/ask", {
      method: "POST",
      body: JSON.stringify({ user_id: String(userId), question, historique, lang }),
    }),

  voiceTranscribe: (formData, onUploadComplete) =>
    transcribeAudio(formData, onUploadComplete),

  voiceSpeech: (text, language) => synthesizeVoiceSpeech(text, language),

  voiceChat: (message, conversationId, responseLanguage) =>
    request("/voice/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        ...(conversationId ? { conversation_id: conversationId } : {}),
        ...(responseLanguage ? { response_language: responseLanguage } : {}),
      }),
    }),

  createVoiceTransaction: (transaction) =>
    request("/transactions", {
      method: "POST",
      body: JSON.stringify(transaction),
    }),

  pending: (userId) => request(`/transactions/user/${userId}?status=Pending&limit=20`),
  confirm: (id) => request(`/transactions/${id}/confirm`, { method: "POST" }),
  reject: (id) => request(`/transactions/${id}`, { method: "DELETE" }),
};

function financePost(path, body) {
  return request("/finance/v2" + path, { method: "POST", body: JSON.stringify(body) });
}
