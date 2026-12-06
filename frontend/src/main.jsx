import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.jsx";
import { LangProvider } from "./i18n.jsx";

import "./styles.css";
import "./voice-assistant.css";

const USER_ID = 1;

createRoot(document.getElementById("root")).render(
    <StrictMode>
        <LangProvider>
            <App userId={USER_ID} />
        </LangProvider>
    </StrictMode>
);