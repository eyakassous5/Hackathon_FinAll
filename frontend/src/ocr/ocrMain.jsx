
import React from "react";
import { createRoot } from "react-dom/client";
import OCRScanner from "./OCRScanner";

function OCRPage() {
  return (
    <main className="ocr-web-page">
      <OCRScanner />
    </main>
  );
}

createRoot(
  document.getElementById("root")
).render(<OCRPage />);
