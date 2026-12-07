const API_URL = (
  import.meta.env.VITE_API_URL ||
  "http://localhost:8000"
).replace(/\/+$/, "");

async function throwApiError(response, fallback) {
  const body = await response.json().catch(() => null);
  const error = new Error(
    typeof body?.detail === "string"
      ? body.detail
      : `${fallback} (${response.status})`
  );
  error.status = response.status;
  throw error;
}

export async function scanDocument(file, lang = "fr") {

  const formData = new FormData();

  formData.append("file", file);
  formData.append("lang", lang);

  const response = await fetch(`${API_URL}/ocr/extract`,
    {
      method: "POST",
      body: formData
    }
  );

  if (!response.ok) {
    await throwApiError(response, "Erreur API OCR");
  }

  return response.json();
}

export async function confirmOcrTransaction(transaction, databaseMode) {
  if (databaseMode !== "supabase_v1") {
    throw new Error("L’endpoint OCR historique est réservé au mode Supabase V1.");
  }

  const response = await fetch(`${API_URL}/ocr/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(transaction),
  });

  if (!response.ok) {
    await throwApiError(response, "Enregistrement impossible");
  }

  return response.json();
}