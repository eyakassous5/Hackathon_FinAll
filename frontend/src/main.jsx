import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import Dashboard from "./pages/Dashboard.jsx";
import { LangProvider } from "./i18n.jsx";
import "./styles.css";

// Utilisatrice de démo : Baya Ben Salem (user_id 1 dans Supabase)
const USER_ID = 1;

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <LangProvider>
      <Dashboard userId={USER_ID} />
    </LangProvider>
  </StrictMode>
);
