// Tous les appels au backend FastAPI passent par ce fichier.
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = new Error(`Erreur ${res.status} sur ${path}`);
    err.status = res.status;
    throw err;
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  dashboard: (userId, period = "all") =>
    request(`/dashboard/${userId}?period=${encodeURIComponent(period)}`),

  suggestions: () => request("/assistant/suggestions"),

  resume: (userId, period = "all", lang = "fr") =>
    request(`/assistant/resume/${userId}?period=${encodeURIComponent(period)}&lang=${lang}`),

  ask: (userId, question, historique, lang = "fr") =>
    request("/assistant/ask", {
      method: "POST",
      body: JSON.stringify({ user_id: String(userId), question, historique, lang }),
    }),

  pending: (userId) => request(`/transactions/user/${userId}?status=Pending&limit=20`),
  confirm: (id) => request(`/transactions/${id}/confirm`, { method: "POST" }),
  reject: (id) => request(`/transactions/${id}`, { method: "DELETE" }),
};
