export async function scanDocument(file, lang = "fr") {

  const formData = new FormData();

  formData.append("file", file);
  formData.append("lang", lang);

  const baseURL = (
    import.meta.env.VITE_API_URL ||
    "http://localhost:8000"
  ).replace(/\/+$/, "");

  const response = await fetch(
    `${baseURL}/ocr/extract`,
    {
      method: "POST",
      body: formData
    }
  );

  if (!response.ok) {

    const error = await response.json().catch(() => ({}));

    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : `Erreur API OCR (${response.status})`
    );
  }

  return response.json();
}