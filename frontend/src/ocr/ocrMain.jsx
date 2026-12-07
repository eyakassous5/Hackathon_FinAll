
import React from "react";
import { createRoot } from "react-dom/client";
import OCRScanner from "./OCRScanner";
import useDatabaseMode from "../useDatabaseMode";
import "../components/finance-review.css";

function OCRPage() {
  const databaseMode = useDatabaseMode();
  if (import.meta.env.VITE_RIZ9I_DB_MODE === "local_v2" && databaseMode !== "local_v2") {
    return <p role="status">{databaseMode === "error" ? "Base locale V2 indisponible." : "Connexion à la base locale V2…"}</p>;
  }
  return (
    <main className="ocr-web-page">
      <OCRScanner databaseMode={databaseMode} />
    </main>
  );
}

createRoot(
  document.getElementById("root")
).render(<OCRPage />);
