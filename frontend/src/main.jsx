import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import Dashboard from "./pages/Dashboard.jsx";
import "./styles.css";

// Utilisatrice de démo : Baya Ben Salem (user_id 1 dans Supabase)
const USER_ID = 1;

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <Dashboard userId={USER_ID} />
  </StrictMode>
);
