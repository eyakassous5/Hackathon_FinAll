import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";
import "./voice-assistant.css";

// Utilisatrice de démo : Baya Ben Salem (user_id 1 dans Supabase)
const USER_ID = 1;

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App userId={USER_ID} />
  </StrictMode>
);
